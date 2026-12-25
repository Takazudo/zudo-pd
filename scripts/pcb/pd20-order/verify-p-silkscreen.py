"""Check the PD20 Board P silkscreen supplement against the locked November release."""

import argparse
import collections
import hashlib
import json
from pathlib import Path
import sys
import zipfile


ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts/schgen"))
from sexp import atom, find_all, parse, tokenize

OLD = ROOT / "manufacturing/releases/pd20-cooler-a1-review-20261130"
NEW = ROOT / "manufacturing/verification/pd20-board-p-silk-20261215"
PCB = ROOT / "boards/board-p/board-p.kicad_pcb"
PROOFS = PCB.parent / "r3-draft"
MANIFEST_SHA = "5b4cf5168a069b82f3fcc4d7d7212decf347b413225229f8b7dda901fa7554cd"
DOT = "30c9e71b-55aa-5861-96e8-8b35e05c2171"
SILK = {"board-p-F_Silkscreen.gto", "board-p-B_Silkscreen.gbo"}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def tree(text, layer, fab=()):
    """Ignore only Reference placement/layer and the one shield dot layer."""
    root = parse(tokenize(text))
    seen = set()
    dots = 0
    for fp in find_all(root, "footprint"):
        (field,) = [v for v in find_all(fp, "property") if atom(v[1]) == "Reference"]
        ref = atom(field[2])
        require(ref not in seen, "Duplicate reference")
        seen.add(ref)
        if ref not in {"Q3", "D13"}:
            side = atom(find_all(fp, "layer")[0][1]).split(".")[0]
            expected = side + (".Fab" if ref in fab else ".SilkS")
            require(atom(find_all(field, "layer")[0][1]) == expected, "Unexpected reference layer: " + ref)
            for key in ("at", "layer"):
                (item,) = find_all(field, key)
                field.remove(item)
        if ref == "J1":
            for circle in find_all(fp, "fp_circle"):
                if atom(find_all(circle, "uuid")[0][1]) != DOT:
                    continue
                (item,) = find_all(circle, "layer")
                require(atom(item[1]) == layer, "Wrong J1 dot layer")
                circle.remove(item)
                dots += 1
    require(dots == 1 and len(seen) == 53, "Unexpected board identity")
    return root


def normalized(name, data):
    if name.endswith(".gbrjob"):
        obj = json.loads(data)
        del obj["Header"]["CreationDate"]
        return obj
    # Ignore only KiCad's two timestamp records, never coordinates or apertures.
    prefixes = (
        b"%TF.CreationDate,",
        b"G04 Created by KiCad (PCBNEW 10.0.6) date ",
        b"; DRILL file KiCad 10.0.6 date ",
        b"; #@! TF.CreationDate,",
    )
    return [line for line in data.splitlines() if not line.startswith(prefixes)]


def check(native=None):
    require(sha(OLD / "manifest.json") == MANIFEST_SHA, "Baseline manifest changed")
    manifest = json.loads((OLD / "manifest.json").read_text())
    checks = {}
    for line in (NEW / "SHA256SUMS").read_text().splitlines():
        digest, name = line.split("  ", 1)
        require(name not in checks and Path(name).name == name, "Invalid checksum entry")
        checks[name] = digest
    require(
        set(checks)
        == {
            "board-p-gerbers.zip", "bom.csv", "cpl.csv", "reference-policy.json",
            "top.png", "bottom.png", "silk-comparison.png", "cooler-assembly-check.json",
        },
        "Incomplete supplement",
    )
    for name, digest in checks.items():
        require(sha(NEW / name) == digest, "Changed supplement: " + name)
    old = OLD / "board-p"
    for name in (
        "board-p-gerbers.zip",
        "bom.csv",
        "cpl.csv",
        "raw/positions.csv",
        "source/board-p.kicad_pcb",
    ):
        require(sha(old / name) == manifest["artifact_hashes"]["board-p/" + name], f"Stale baseline {name}")
    original = (
        (old / "source/board-p.kicad_pcb")
        .read_text()
        .replace("${KIPRJMOD}/../../../../../footprints/", "${KIPRJMOD}/../../footprints/")
    )
    # The November drawings identify their original PCB. Reconstruct those exact
    # bytes from the pinned release and account for every edit up to today's PCB.
    baseline = next(b for b in manifest["boards"] if b["board"] == "board-p")
    baseline_hash = baseline["source_hashes"][str(PCB.relative_to(ROOT))]
    require(hashlib.sha256(original.encode()).hexdigest() == baseline_hash, "Wrong drawing source")
    policy = json.loads((NEW / "reference-policy.json").read_text())
    require(tree(original, "F.SilkS") == tree(PCB.read_text(), "Cmts.User", policy["fab"]), "Outside artwork scope")
    for name in ("bom.csv", "cpl.csv"):
        require(sha(NEW / name) == sha(old / name), "Changed assembly input: " + name)
    with zipfile.ZipFile(old / "board-p-gerbers.zip") as a, zipfile.ZipFile(NEW / "board-p-gerbers.zip") as b:
        require(
            len(a.namelist()) == 12
            and len(b.namelist()) == 12
            and len(set(a.namelist())) == 12
            and set(a.namelist()) == set(b.namelist()),
            "Plot inventory changed",
        )
        changed = set()
        for name in b.namelist():
            new = b.read(name)
            if normalized(name, a.read(name)) != normalized(name, new):
                changed.add(name)
            if native:
                require(
                    normalized(name, (native / "gerbers" / name).read_bytes()) == normalized(name, new),
                    f"Disagrees with native plot: {name}",
                )
        require(changed == SILK, f"Unexpected plot delta: {changed}")
    if native:
        require(sha(native / "positions.csv") == sha(old / "raw/positions.csv"), "Native positions changed")
    receipt = json.loads((PROOFS / "native-drc-receipt.json").read_text())
    require(
        receipt["pcb_sha256"] == sha(PCB) and receipt["report_sha256"] == sha(PROOFS / "native-drc.json"),
        "Native DRC is stale",
    )
    drc = json.loads((PROOFS / "native-drc.json").read_text())
    require(
        not drc["unconnected_items"] and all(v["severity"] == "warning" for v in drc["violations"]),
        "Native errors, exclusions or opens",
    )
    parity = sorted((v["type"], v["items"][0]["description"]) for v in drc["schematic_parity"])
    require(parity == [("extra_footprint", f"Footprint MH{i}") for i in (1, 2, 3)], "Unexpected parity")
    inventory = collections.Counter(v["type"] for v in drc["violations"])
    require(
        inventory == {"lib_footprint_issues": 3, "lib_footprint_mismatch": 4, "via_dangling": 2},
        "Review warning changes",
    )
    proof = json.loads((PROOFS / "probe-silk-check.json").read_text())
    require(proof["pcb_sha256"] == sha(PCB) and proof["unchanged_except_approved_artwork"], "Stale layout")
    for path, digest in proof["source_hashes"].items():
        require(sha(ROOT / path) == digest, "Stale layout input: " + path)
    preview = ROOT / "boards/board-b20-draft/assembly-preview/verification.json"
    cooler = json.loads((NEW / "cooler-assembly-check.json").read_text())
    require(
        cooler["status"] == "PASS" and all(cooler["checks"].values())
        and cooler["native_receipt_sha256"] == sha(preview)
        and cooler["pcb_sha256"] == {
            "board-p": sha(PCB),
            "board-b20-draft": sha(ROOT / "boards/board-b20-draft/board-b20-draft.kicad_pcb"),
        },
        "Stale or failed complete cooler assembly check",
    )
    fields = [v for v in proof["changed_items"] if "position_mm" in v]
    expected = {
        v["reference"]: v["position_mm"] + [v["angle_degrees"]] for v in fields if "Fab" not in v["layer"]
    }
    fab = {v["reference"] for v in fields if "Fab" in v["layer"]}
    require(
        len(fields) == 51
        and len(expected) == 38
        and policy["positions"] == expected
        and set(policy["fab"]) == fab,
        "Policy differs from the saved Board P layout",
    )
    print("PASS: 38 printed references, 13 Fab transfers and one shield dot. Only GTO/GBO artwork differs.")
    print("PASS: BOM/CPL identical. Native DRC has 0 silk findings, 0 errors and 0 opens.")
    if native:
        print("PASS: all 12 fresh plots/job files and original placement CSV verified.")
    return baseline_hash


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--native", type=Path, help="Fresh export with gerbers/ and positions.csv")
    check(parser.parse_args().native)
