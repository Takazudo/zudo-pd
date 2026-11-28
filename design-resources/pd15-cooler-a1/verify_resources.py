#!/usr/bin/env python3
"""Verify the committed review inputs; this is not an engineering acceptance gate."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path, PurePosixPath


ROOT = Path(__file__).resolve().parent
MANIFEST = ROOT / "resource-manifest.json"


def safe_file(relative: str) -> Path:
    path = PurePosixPath(relative)
    if path.is_absolute() or ".." in path.parts or not path.parts:
        raise ValueError(f"Invalid manifest path: {relative}")
    file = ROOT / path
    if file.is_symlink() or not file.is_file() or not file.resolve().is_relative_to(ROOT):
        raise ValueError(f"Missing or non-regular resource: {relative}")
    return file


def digest(file: Path) -> str:
    return hashlib.sha256(file.read_bytes()).hexdigest()


def main() -> None:
    manifest = json.loads(MANIFEST.read_text())
    expected = set()
    for row in manifest["files"]:
        relative = row["path"]
        if relative in expected:
            raise ValueError(f"Duplicate manifest entry: {relative}")
        expected.add(relative)
        file = safe_file(relative)
        if file.stat().st_size != row["bytes"] or digest(file) != row["sha256"]:
            raise ValueError(f"Resource checksum mismatch: {relative}")
        if file.suffix.lower() == ".zip":
            raise ValueError(f"Unexpected archive: {relative}")
        with file.open("rb") as stream:
            if stream.read(128).startswith(b"version https://git-lfs.github.com/spec/"):
                raise ValueError(f"Unexpected Git LFS pointer: {relative}")

    actual = {
        file.relative_to(ROOT).as_posix()
        for file in ROOT.rglob("*")
        if file.is_file() and file != MANIFEST
    }
    if actual != expected:
        raise ValueError(f"File-set mismatch: missing={sorted(expected-actual)}, "
                         f"extra={sorted(actual-expected)}")

    original_counts = {}
    for folder, count in (("design", 74), ("preview", 22)):
        records = (ROOT / folder / "SHA256SUMS.txt").read_text().splitlines()
        if len(records) != count:
            raise ValueError(f"Unexpected original manifest count: {folder}")
        for line in records:
            sha256, name = line.split(maxsplit=1)
            name = name.lstrip("*")
            if digest(safe_file(f"{folder}/{name}")) != sha256:
                raise ValueError(f"Original input mismatch: {folder}/{name}")
        original_counts[folder] = len(records)

    allowed_steps = {
        f"design/cad/PD15-{part}-A1.step" for part in ("plate", "CS", "FW", "AG")
    }
    steps = {name for name in expected if Path(name).suffix.lower() in (".step", ".stp")}
    if steps != allowed_steps:
        raise ValueError(f"Unexpected STEP set: {sorted(steps)}")

    browser = json.loads((ROOT / "preview/evidence/browser-render-review.json").read_text())
    if len(browser["checks"]) != 8 or browser["browser"] != "143.0.7499.0":
        raise ValueError("Reference browser receipt differs from the inspected input")

    print(json.dumps({
        "status": "PASS - resource delivery integrity only",
        "files_verified": len(expected),
        "bytes_verified": sum(row["bytes"] for row in manifest["files"]),
        "original_manifest_records_verified": original_counts,
        "individual_part_steps": len(steps),
        "reference_browser_observations": len(browser["checks"]),
        "native_kicad_acceptance": "NOT RUN; candidate remains UNFILLED",
        "physical_qualification": "NOT RUN",
    }, indent=2))


if __name__ == "__main__":
    main()
