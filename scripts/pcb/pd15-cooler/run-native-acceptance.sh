#!/bin/bash
# PD15-Cooler-A1 native acceptance replay on the pinned KiCad 10.0.6 oracle.
#
# Usage: bash scripts/pcb/pd15-cooler/run-native-acceptance.sh <baseline-pcb> <work-dir> <receipt-dir>
#   <baseline-pcb>  pre-A1 routed Board B bytes (e.g. `git show 914cea18:boards/board-b/board-b.kicad_pcb > ...`)
#   <work-dir>      new path prefix directly under a top-level repository directory (e.g. tmp/a1-native);
#                   each staged project is <work-dir>-<label>/, exactly two levels below the root, so
#                   ${KIPRJMOD}/../../ model and library paths resolve; refilled boards stay there
#   <receipt-dir>   new directory for the JSON/log receipts
# Run under the machine heavy guard; each native step takes /tmp/kicad-native.lock itself.
# Steps: baseline and current Board B refill/save + DRC (schematic parity, all severities) in separate
# fresh directories, a fresh-process second refill, byte-stability comparison, verify-board-b (P15 mating),
# verify-power-layout --self-test, semantic change boundary, P15 net parity and staged P15 DRC,
# and the native owner test on a fresh placement. Assembly export and the cooler screen are separate.
set -euo pipefail
ROOT=$(cd "$(dirname "$0")/../../.." && pwd)
cd "$ROOT"
BASE=$(realpath "$1"); WORK=$2; OUT=$3
[ -z "$(ls -d "$WORK"-* 2>/dev/null)" ] && [ ! -e "$OUT" ] || { echo "work prefix and receipt directory must be new" >&2; exit 2; }
[ "$(realpath -m "$WORK-x/../..")" = "$ROOT" ] || { echo "staged projects must be exactly two levels below the repository root" >&2; exit 2; }
N=scripts/pcb/pd15-cooler/kicad-native.sh
mkdir -p "$OUT"
stage() { mkdir -p "$WORK-$1"; cp boards/board-b/board-b.kicad_pro boards/board-b/board-b.kicad_sch boards/board-b/fp-lib-table boards/board-b/sym-lib-table "$WORK-$1/"; cp "$2" "$WORK-$1/board-b.kicad_pcb"; }
drc() { (cd "$WORK-$1" && "$ROOT/$N" kicad-cli pcb drc --refill-zones --save-board --schematic-parity --format json --severity-all --output "$ROOT/$OUT/$2" board-b.kicad_pcb) > "$OUT/$2.log" 2>&1; }
"$N" kicad-cli version > "$OUT/kicad-version.txt"
stage baseline "$BASE"; drc baseline drc-baseline-pass1.json
stage current boards/board-b/board-b.kicad_pcb; drc current drc-current-pass1.json
for L in baseline current; do stage "$L-pass2" "$WORK-$L/board-b.kicad_pcb"; drc "$L-pass2" "drc-$L-pass2.json"
  cmp -s "$WORK-$L/board-b.kicad_pcb" "$WORK-$L-pass2/board-b.kicad_pcb" && echo "$L: second refill byte-identical" >> "$OUT/refill-stability.txt" \
    || echo "$L: second refill CHANGED" >> "$OUT/refill-stability.txt"; done
cmp -s boards/board-b/board-b.kicad_pcb "$WORK-current/board-b.kicad_pcb" && echo "current: committed bytes equal a fresh refill" >> "$OUT/refill-stability.txt" \
  || echo "current: committed bytes differ from a fresh refill" >> "$OUT/refill-stability.txt"
# Replay the retained one-time A1 patch from the baseline and require it to reproduce the committed PCB after refill.
mkdir -p "$WORK-apply"
"$N" python3 scripts/pcb/pd15-cooler/apply-a1-board-b.py "$BASE" "$WORK-apply/board-b.kicad_pcb" --receipt "$OUT/apply-receipt.json" > "$OUT/apply.log" 2>&1
cp boards/board-b/board-b.kicad_pro boards/board-b/board-b.kicad_sch boards/board-b/fp-lib-table boards/board-b/sym-lib-table "$WORK-apply/"
drc apply drc-apply-replay.json
python3 - "$WORK-apply/board-b.kicad_pcb" boards/board-b/board-b.kicad_pcb >> "$OUT/refill-stability.txt" <<'PYEOF'
import sys
sys.path.insert(0, 'scripts/schgen')
from sexp import atom, load
def strip(node):
    if not isinstance(node, list):
        return atom(node) if isinstance(node, tuple) else node
    if node and isinstance(node[0], tuple) and atom(node[0]) in ('uuid', 'tstamp'):
        return None
    return tuple(v for v in (strip(c) for c in node) if v is not None)
import collections
items = lambda path: collections.Counter(repr(strip(child)) for child in load(path))
same = items(sys.argv[1]) == items(sys.argv[2])
print('apply replay: refilled patch output ' + ('equals the committed PCB apart from item UUIDs (filled copper included)' if same else 'DIFFERS from the committed PCB'))
PYEOF
"$N" python3 scripts/pcb/verify-board-b.py "$WORK-current-pass2/board-b.kicad_pcb" --project-dir boards/board-b --board-p board-p15 --cooler a1 --output "$OUT/board-b-mechanics.json" > "$OUT/board-b-mechanics.log" 2>&1
"$N" python3 scripts/pcb/verify-board-b.py "$WORK-baseline-pass2/board-b.kicad_pcb" --project-dir boards/board-b --board-p board-p15 --cooler none --output "$OUT/baseline-board-b-mechanics.json" > "$OUT/baseline-board-b-mechanics.log" 2>&1
"$N" python3 scripts/pcb/verify-power-layout.py "$WORK-current-pass2/board-b.kicad_pcb" --self-test --cooler a1 --output "$OUT/power-layout-self-test.json" > "$OUT/power-layout-self-test.log" 2>&1
"$N" python3 scripts/pcb/verify-power-layout.py "$WORK-current-pass2/board-b.kicad_pcb" --cooler a1 --output "$OUT/power-layout.json" > "$OUT/power-layout.log" 2>&1
"$N" python3 scripts/pcb/verify-power-layout.py "$WORK-baseline-pass2/board-b.kicad_pcb" --cooler none --output "$OUT/baseline-power-layout.json" > "$OUT/baseline-power-layout.log" 2>&1
python3 scripts/pcb/pd15-cooler/compare-board-revisions.py "$WORK-baseline-pass2/board-b.kicad_pcb" "$WORK-current-pass2/board-b.kicad_pcb" --output "$OUT/change-boundary.json" > "$OUT/change-boundary.log"
"$N" python3 scripts/pcb/board-p15/pcb-net-parity.py boards/board-p15/board-p15-draft.kicad_pcb scripts/schgen/board_p15_spec.py "$OUT/p15-net-parity.json" > "$OUT/p15-net-parity.log" 2>&1
mkdir -p "$WORK-p15"; cp boards/board-p15/board-p15-draft.kicad_pcb "$WORK-p15/board-p15.kicad_pcb"
cp boards/board-p15/board-p15.kicad_pro boards/board-p15/board-p15.kicad_sch boards/board-p15/fp-lib-table boards/board-p15/sym-lib-table "$WORK-p15/"
(cd "$WORK-p15" && "$ROOT/$N" kicad-cli pcb drc --refill-zones --schematic-parity --format json --severity-all --output "$ROOT/$OUT/p15-drc.json" board-p15.kicad_pcb) > "$OUT/p15-drc.log" 2>&1
mkdir -p "$WORK-placement"; "$N" python3 scripts/pcb/place-board-b.py "$WORK-placement/placement.kicad_pcb" > "$OUT/placement.log" 2>&1
"$N" python3 scripts/pcb/pd15-cooler/test-native-owners.py "$WORK-placement/placement.kicad_pcb" --output "$OUT/native-owners.json" > "$OUT/native-owners.log" 2>&1
python3 - "$OUT" "$BASE" <<'EOF'
import collections, hashlib, json, sys
from pathlib import Path
out, base = Path(sys.argv[1]), Path(sys.argv[2])
def drc(name):
    d = json.loads((out / name).read_text())
    return {'kicad_version': d.get('kicad_version'), 'errors': sum(v['severity'] == 'error' for v in d['violations']),
            'unconnected': len(d['unconnected_items']), 'schematic_parity': len(d['schematic_parity']),
            'by_type': dict(sorted(collections.Counter(f"{v['severity']}:{v['type']}" for v in d['violations']).items()))}
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
summary = {'schema_version': 1, 'board_b_sha256': sha('boards/board-b/board-b.kicad_pcb'), 'baseline_sha256': sha(base),
           'board_p15_sha256': sha('boards/board-p15/board-p15-draft.kicad_pcb'),
           'drc': {n: drc(n) for n in ('drc-baseline-pass1.json', 'drc-current-pass1.json', 'drc-baseline-pass2.json', 'drc-current-pass2.json', 'drc-apply-replay.json', 'p15-drc.json')},
           'refill_stability': (out / 'refill-stability.txt').read_text().splitlines(),
           'helper_and_contract_sha256': {p: sha(p) for p in ('scripts/pcb/board_b_cooler.py', 'boards/board-b/cooling/mechanical.json',
                                                            'scripts/pcb/verify-board-b.py', 'scripts/pcb/verify-power-layout.py')},
           'statuses': {n: json.loads((out / n).read_text()).get('status') for n in
                        ('board-b-mechanics.json', 'power-layout-self-test.json', 'power-layout.json', 'change-boundary.json', 'native-owners.json')},
           'p15_net_parity': json.loads((out / 'p15-net-parity.json').read_text())}
(out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
print(json.dumps({k: summary[k] for k in ('refill_stability', 'statuses')}, indent=2))
EOF
