#!/usr/bin/env python3
"""Re-run the eight worst set-G ngspice decks (d2_threshold_posthoc.py, unchanged) with the upper-edge corners.

Only the resistance corners change: d2-resistance-corners.json (this directory) replaces the review-20261120
values. Decks run in the pinned ngspice image through d2_threshold_band.run (native lock).

usage: d2-posthoc.py prepare|run|analyze   (work dir tmp/d2-posthoc-upper-edge, output d2-posthoc.json here)
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
sys.path.insert(0, str(REPO / 'manufacturing/sim/board-b20-phase33'))
import d2_threshold_band as tb  # noqa: E402
import d2_threshold_posthoc as ph  # noqa: E402

# Vendor models are rebuilt locally (never committed) from the hash-recorded TI archives by
# extract_reference.build_models into tmp/d2-models/lib; .spiceinit is c12_compensation.INIT.
tb.LIB = REPO / 'tmp/d2-models/lib'
tb.SPICEINIT = REPO / 'tmp/d2-models/char/.spiceinit'
ph.R = json.loads((HERE / 'd2-resistance-corners.json').read_text())['resistance_corners']
run = REPO / 'tmp/d2-posthoc-upper-edge'
if sys.argv[1] == 'prepare':
    tb.SETS['posthoc'] = ph.cases
    tb.prepare(run, 'posthoc')
    for label, c in ph.cases().items():
        p = run / label / 'nomR.cir'
        p.write_text(ph.parasitic(p.read_text(), c['edge']))
elif sys.argv[1] == 'run':
    sys.exit(tb.run(run))
else:
    out = tb.analyze(run)
    out['resistance_corners_source'] = 'd2-resistance-corners.json'
    (HERE / 'd2-posthoc.json').write_text(json.dumps(out, indent=1, default=str) + '\n')
    for k, r in out['cases'].items():
        print(k, r['status'], r.get('pass'), round(r['min_abs_m12_while_p12_present'], 3),
              round(r['max_abs_m12_once_p12_absent'], 3))
