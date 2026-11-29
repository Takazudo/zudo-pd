#!/usr/bin/env python3
"""Recompute the D2 routed-parasitic resistance corners on the upper-edge PCB.

Reuses geometry(), loop_copper() and resistances() from review-20261120/sensitivity.py unchanged (same sourced
values and stated project assumptions: 85 C board, copper TCR, hot RDS(on) factor, In1 spreading factor, via
plating). Only the routed-copper inputs change: the canonical PCB (saved upper-edge revision) and this directory's
loop-resistance.txt, recomputed by the unchanged loop-resistance.py from a dump of that PCB.

The review's ideal-threshold timing grid is not re-run: its gate RC needles predate the adopted threshold-band
values (RDG12/RDG5 4.02k, CDG12/CDG5 27 nF C0G). Firing timing is re-checked instead by the post-hoc ngspice decks
(d2-posthoc.py) that use the adopted set-G circuit with these corners.

usage: python3 d2-layout-sensitivity.py   (writes d2-resistance-corners.json next to this file)
"""
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
REVIEW = REPO / 'manufacturing/verification/pd20-native-d2-layout-20261114/review-20261120'
sys.path.insert(0, str(REVIEW))
import sensitivity as s  # noqa: E402

s.LOOP = str((HERE / 'loop-resistance.txt').relative_to(REPO))
previous = json.loads((REVIEW / 'sensitivity.json').read_text())


def sha(p):
    return hashlib.sha256((REPO / p).read_bytes()).hexdigest()


geo = s.geometry(REPO)
loop = s.loop_copper(REPO)
R = s.resistances(geo, loop)
compare = {rail: {k: {'previous': previous['resistance_corners'][rail][k], 'upper_edge': R[rail][k]}
                  for k in ('switch_max_ohm', 'worst_total_ohm', 'worst_increase_pct')}
           | {'bank_side_hot_ohm': {'previous': previous['resistance_corners'][rail]['bank_side_hot_ohm'],
                                    'upper_edge': R[rail]['bank_side_hot_ohm']}}
           for rail in R}
out = {'record': 'D2 routed-parasitic resistance corners on the upper-edge PCB (CALCULATED from saved copper with '
                 'the review-20261120 method; not simulated here, not measured)',
       'inputs_sha256': {p: sha(p) for p in (s.PCB, s.LOOP, 'manufacturing/verification/pd20-native-d2-layout-20261114/'
                                             'review-20261120/sensitivity.py',
                                             'manufacturing/verification/pd20-native-d2-layout-20261114/loop-resistance.py')},
       'assumptions': {'board_hot_c': s.T_HOT, 'board_cold_c': s.T_COLD, 'cu_tcr_per_k': s.CU_TCR,
                       'via_plating_m': s.PLATING_T, 'in1_spreading_factor_PA': s.SPREAD_FACTOR,
                       'rds_on_hot_factor_PA': s.RDS_HOT_FACTOR},
       'geometry': geo, 'loop_copper_20c_ohm': loop, 'resistance_corners': R, 'comparison_with_review_20261120': compare}
(HERE / 'd2-resistance-corners.json').write_text(json.dumps(out, indent=1, default=float) + '\n')
for rail, c in compare.items():
    print(rail, {k: (round(v['previous'], 4), round(v['upper_edge'], 4)) for k, v in c.items() if k != 'bank_side_hot_ohm'},
          'J11 bank', round(c['bank_side_hot_ohm']['previous']['J11'], 4), round(c['bank_side_hot_ohm']['upper_edge']['J11'], 4))
