#!/bin/bash
# PD20-Cooler-A1 native acceptance replay on the pinned KiCad 10.0.6 oracle (B20 + Board P r3).
#
# Usage: bash scripts/pcb/pd20-cooler/run-native-acceptance.sh <baseline-b20-pcb> <work-dir> <receipt-dir>
#   <baseline-b20-pcb>  pre-cooler B20 bytes (git show 85684a4c:boards/board-b20-draft/board-b20-draft.kicad_pcb > ...)
#   <work-dir>          NEW directory exactly two levels below the root (e.g. tmp/pd20-native); Docker sees it through the repo mount
#   <receipt-dir>       NEW directory for the JSON/log receipts
# Run under the machine heavy guard. Each pcbnew step takes /tmp/kicad-native.lock through kicad-native.sh and
# finalize_refill.py takes the same lock itself; do not add an outer native lock.
#
# Steps: two independent fresh applies (byte-identical unfilled output); finalize_refill.py on the applied board
# (two fresh-process refills, byte-identical, non-fill geometry and native identities unchanged, DRC 0 errors /
# 0 unconnected / 0 parity, only the four reviewed J6/J7/J10/J11 warnings); the same finalizer on the baseline;
# committed-bytes equality; semantic change boundary; native cooler verification with self-test mutations;
# a deliberately defective omitted-layer candidate that both checkers must reject; the B20 mechanics verifier;
# Board P r3 DRC (unchanged baseline findings, reported separately); explicit status parsing into summary.json.
set -euo pipefail
ROOT=$(cd "$(dirname "$0")/../../.." && pwd)
cd "$ROOT"
BASE=$(realpath "$1"); WORK=$(realpath -m "$2"); OUT=$(realpath -m "$3")
[ ! -e "$WORK" ] && [ ! -e "$WORK-board-p" ] && [ ! -e "$OUT" ] || { echo "work and receipt directories must be new" >&2; exit 2; }
# Staged KiCad projects must sit exactly two levels below the root so ${KIPRJMOD}/../../ library paths resolve.
[ "$(realpath -m "$WORK/../..")" = "$ROOT" ] || { echo "work dir must be <top-level-dir>/<name> inside the repository" >&2; exit 2; }
N=scripts/pcb/pd15-cooler/kicad-native.sh
B=boards/board-b20-draft
mkdir -p "$WORK" "$OUT"
"$N" kicad-cli version > "$OUT/kicad-version.txt"
for L in A B; do
  "$N" python3 scripts/pcb/pd20-cooler/apply-pd20-cooler.py "$BASE" "$WORK/apply-$L/applied.kicad_pcb" \
    --receipt "$OUT/apply-receipt-$L.json" > "$OUT/apply-$L.log" 2>&1
done
if cmp -s "$WORK/apply-A/applied.kicad_pcb" "$WORK/apply-B/applied.kicad_pcb"; then echo "apply: two fresh applies byte-identical" > "$OUT/stability.txt"
else echo "apply: two fresh applies DIFFER" > "$OUT/stability.txt"; fi
python3 scripts/pcb/board-b20/finalize_refill.py "$WORK/apply-A/applied.kicad_pcb" "$WORK/candidate.kicad_pcb" \
  --project "$B/board-b20-draft.kicad_pro" --receipt "$OUT/refill-finalization.json" > "$OUT/refill-finalization.log" 2>&1
python3 scripts/pcb/board-b20/finalize_refill.py "$BASE" "$WORK/baseline-final.kicad_pcb" \
  --project "$B/board-b20-draft.kicad_pro" --receipt "$OUT/baseline-refill-finalization.json" > "$OUT/baseline-refill-finalization.log" 2>&1
for R in refill-finalization baseline-refill-finalization; do
  D=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["diagnostics"])' "$OUT/$R.json")
  cp "$D/drc-1.json" "$OUT/$R-drc-1.json"; cp "$D/drc-2.json" "$OUT/$R-drc-2.json"
done
cmp -s "$WORK/candidate.kicad_pcb" "$B/board-b20-draft.kicad_pcb" && echo "candidate: committed B20 equals the fresh replay" >> "$OUT/stability.txt" \
  || echo "candidate: committed B20 DIFFERS from the fresh replay" >> "$OUT/stability.txt"
cmp -s "$WORK/baseline-final.kicad_pcb" "$BASE" && echo "baseline: fixed point of the finalizer" >> "$OUT/stability.txt" \
  || echo "baseline: refill CHANGED the baseline" >> "$OUT/stability.txt"
set +e
python3 scripts/pcb/pd20-cooler/compare-b20-revisions.py "$BASE" "$WORK/candidate.kicad_pcb" --output "$OUT/change-boundary.json" > "$OUT/change-boundary.log" 2>&1
"$N" python3 scripts/pcb/pd20-cooler/verify-b20-cooler.py "$WORK/candidate.kicad_pcb" --self-test --output "$OUT/cooler-native.json" > "$OUT/cooler-native.log" 2>&1
# Negative control: a candidate whose rule areas omit In2.Cu must be rejected by both checkers.
"$N" python3 scripts/pcb/pd20-cooler/apply-pd20-cooler.py "$BASE" "$WORK/negative/omit-in2.kicad_pcb" --omit-layer In2.Cu \
  --receipt "$OUT/negative-omit-in2-apply.json" > "$OUT/negative-omit-in2-apply.log" 2>&1
"$N" python3 scripts/pcb/pd20-cooler/verify-b20-cooler.py "$WORK/negative/omit-in2.kicad_pcb" --output "$OUT/negative-omit-in2-native.json" > "$OUT/negative-omit-in2-native.log" 2>&1
python3 scripts/pcb/pd20-cooler/compare-b20-revisions.py "$BASE" "$WORK/negative/omit-in2.kicad_pcb" --output "$OUT/negative-omit-in2-boundary.json" > "$OUT/negative-omit-in2-boundary.log" 2>&1
"$N" python3 scripts/pcb/board-b20/verify-mechanics.py "$WORK/candidate.kicad_pcb" --output "$OUT/b20-mechanics.json" > "$OUT/b20-mechanics.log" 2>&1
mkdir -p "$WORK-board-p"; cp boards/board-p/board-p.kicad_pcb boards/board-p/board-p.kicad_pro boards/board-p/board-p.kicad_sch boards/board-p/fp-lib-table boards/board-p/sym-lib-table "$WORK-board-p/"
(cd "$WORK-board-p" && "$ROOT/$N" kicad-cli pcb drc --refill-zones --schematic-parity --format json --severity-all --output "$OUT/board-p-drc.json" board-p.kicad_pcb) > "$OUT/board-p-drc.log" 2>&1
set -e
# Receipts record repository-relative paths only: replace this checkout's absolute root (Docker mounts it at the same path).
{ grep -rlF "$ROOT" "$OUT" || true; } | while read -r f; do sed -i "s#$ROOT#\${REPO}#g" "$f"; done
! grep -rqF "$ROOT" "$OUT" || { echo "absolute checkout path left in receipts" >&2; exit 1; }
python3 - "$OUT" "$BASE" <<'PYEOF'
import collections, hashlib, json, sys
from pathlib import Path
out, base = Path(sys.argv[1]), Path(sys.argv[2])
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
load = lambda n: json.loads((out / n).read_text())
def drc(name):
    d = load(name)
    return {'kicad_version': d.get('kicad_version'), 'errors': sum(v['severity'] == 'error' for v in d['violations']),
            'warnings': sum(v['severity'] == 'warning' for v in d['violations']),
            'unconnected': len(d['unconnected_items']), 'schematic_parity': len(d['schematic_parity']),
            'by_type': dict(sorted(collections.Counter(f"{v['severity']}:{v['type']}" for v in d['violations']).items())),
            'warning_items': sorted(i['description'] for v in d['violations'] if v['severity'] == 'warning' for i in v['items'])}
stability = (out / 'stability.txt').read_text().splitlines()
b20 = {n: drc(n) for n in ('refill-finalization-drc-1.json', 'refill-finalization-drc-2.json',
                           'baseline-refill-finalization-drc-1.json', 'baseline-refill-finalization-drc-2.json')}
reviewed = ['Footprint J10', 'Footprint J11', 'Footprint J6', 'Footprint J7']
statuses = {'change_boundary': load('change-boundary.json')['status'], 'cooler_native': load('cooler-native.json')['status'],
            'negative_omit_in2_native': load('negative-omit-in2-native.json')['status'],
            'negative_omit_in2_boundary': load('negative-omit-in2-boundary.json')['status'],
            'b20_mechanics': load('b20-mechanics.json').get('status')}
fin = load('refill-finalization.json')
checks = {
    'two_fresh_applies_identical': 'apply: two fresh applies byte-identical' in stability,
    'committed_b20_equals_fresh_replay': 'candidate: committed B20 equals the fresh replay' in stability,
    'baseline_is_finalizer_fixed_point': 'baseline: fixed point of the finalizer' in stability,
    'finalizer_two_refills_identical_and_geometry_ids_unchanged': fin['byte_identical_second_refill'] and fin['nonfill_geometry_unchanged'] and fin['native_ids_unchanged'],
    'b20_drc_zero_errors_unconnected_parity': all(r['errors'] == 0 and r['unconnected'] == 0 and r['schematic_parity'] == 0 for r in b20.values()),
    'b20_only_reviewed_warnings': all(r['warnings'] == 4 and r['warning_items'] == reviewed and r['by_type'] == {'warning:lib_footprint_mismatch': 4} for r in b20.values()),
    'change_boundary_pass': statuses['change_boundary'] == 'PASS',
    'cooler_native_pass_with_every_mutation_rejected_for_its_expected_reason': statuses['cooler_native'] == 'PASS' and all(
        r['rejected'] and r['reason_matches'] for r in load('cooler-native.json')['negative_controls']),
    'omitted_layer_rejected_by_native_verifier_for_missing_in2': statuses['negative_omit_in2_native'] == 'FAIL'
        and "copper exclusion missing on ['In2.Cu']" in load('negative-omit-in2-native.json').get('error', ''),
    'omitted_layer_rejected_by_boundary_on_zone_check': statuses['negative_omit_in2_boundary'] == 'FAIL'
        and not load('negative-omit-in2-boundary.json')['checks']['zone_definitions_retained_and_four_all_layer_rule_areas_added']
        and all(load('negative-omit-in2-boundary.json')['checks'][k] for k in ('footprints_unchanged', 'tracks_unchanged', 'only_contract_vias_removed')),
    'b20_mechanics_pass': statuses['b20_mechanics'] == 'PASS',
}
p_drc = drc('board-p-drc.json')
summary = {'schema_version': 1, 'revision': 'PD20-Cooler-A1', 'product': 'PD20',
           'baseline_b20_sha256': sha(base), 'b20_sha256': sha('boards/board-b20-draft/board-b20-draft.kicad_pcb'),
           'board_p_sha256': sha('boards/board-p/board-p.kicad_pcb'),
           'kicad': (out / 'kicad-version.txt').read_text().strip(),
           'stability': stability, 'b20_drc': b20, 'statuses': statuses, 'checks': checks,
           'board_p_r3_drc_separate_baseline': {**p_drc, 'note': 'Unchanged Board P r3; its documented baseline findings are reported separately and are not part of the B20 zero-parity claim.'},
           'source_sha256': {p: sha(p) for p in ('scripts/pcb/pd20-cooler/b20_cooler.py', 'scripts/pcb/board-b20/verify-insert-parts.py', 'scripts/pcb/pd20-cooler/apply-pd20-cooler.py',
                                                 'scripts/pcb/pd20-cooler/compare-b20-revisions.py', 'scripts/pcb/pd20-cooler/verify-b20-cooler.py',
                                                 'scripts/pcb/pd20-cooler/run-native-acceptance.sh', 'scripts/pcb/board-b20/finalize_refill.py',
                                                 'scripts/pcb/board-b20/verify-mechanics.py', 'boards/board-b20-draft/cooling/mechanical.json',
                                                 'boards/board-b20-draft/mechanical.json', 'boards/board-b20-draft/board-b20-draft.kicad_pro')},
           'status': 'PASS' if all(checks.values()) else 'FAIL'}
(out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
print(json.dumps({'status': summary['status'], 'checks': checks, 'statuses': statuses}, indent=2))
sys.exit(0 if summary['status'] == 'PASS' else 1)
PYEOF
