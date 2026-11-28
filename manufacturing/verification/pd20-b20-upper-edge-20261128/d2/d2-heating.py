#!/usr/bin/env python3
"""Adiabatic pulse heating of the narrowest routed D2 discharge copper on the upper-edge PCB (CALCULATED).

I2t per rail = largest simulated discharge-resistor energy of adopted set G divided by 0.5 ohm (one WSL part; for
-12 V this overstates I2t three-fold, a conservative bound). Copper at 85 C (project board-hot assumption), 1 oz
(35 um) outer/inner tracks, 18 um via plating (the review-20261120 assumption), volumetric heat capacity of copper
3.45 MJ/(m3 K). No conduction into the board is credited (adiabatic). Not measured.

Discharge current flows only on the rail path between the bank (connector) and the switch, and on the exclusive
pulse nets. The rail path widths are the narrowest widths along each lowest-resistance path in loop-resistance.txt;
the pulse nets are read whole from the dump. Narrower rail-net branches (sense and divider taps) carry no discharge.

usage: python3 d2-heating.py <dump.json from tooling/dump.py of the saved PCB>   (writes d2-heating.json here)
"""
import gzip
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
G = REPO / 'manufacturing/sim/board-b20-phase33/d2-threshold-band-results/G.json.gz'
RHO_HOT = 1.72e-8 * (1 + 0.00393 * (85 - 20))
CV = 3.45e6
T_CU, T_PLATE = 35e-6, 18e-6
g = json.load(open(sys.argv[1]))
band = json.load(gzip.open(G))
i2t = {rail: e / 0.5 for rail, e in band['largest_resistor_energy_j'].items()}
import re
NETS = {'+12': ('P12_DX',), '+5': ('P5_DX',), '-12': ('M12_DX', 'M12_DXA', 'M12_DXB')}
RAIL = {'P12_OUT': '+12', 'P5_OUT': '+5', 'M12_OUT': '-12'}
path_w = {}
for line in (HERE / 'loop-resistance.txt').read_text().splitlines():
    path_w[RAIL[line.split()[0]]] = {j: float(w) for _, j, w in re.findall(r"\(([0-9.]+), '(J\d+)', ([0-9.]+)\)", line)}



out = {'record': __doc__.strip().splitlines()[0], 'i2t_a2s': i2t, 'peak_current_a': band['largest_peak_discharge_current_a'],
       'source': str(G.relative_to(REPO)), 'rails': {}}
for rail, nets in NETS.items():
    pulse = sorted({t['w'] for t in g['tracks'] if t['net'] in nets})
    w_min = min(min(path_w[rail].values()), pulse[0])
    vias = [v for v in g['vias'] if v['net'] in nets + (next(k for k, r in RAIL.items() if r == rail),)]
    drill = min((v['drill'] for v in vias), default=None)
    rows = {'pulse_net_track_widths_mm': pulse, 'rail_path_narrowest_width_mm_by_connector': path_w[rail],
            'narrowest_discharge_track_mm': w_min,
            'narrowest_discharge_track_dT_k': i2t[rail] * RHO_HOT / ((w_min * 1e-3 * T_CU) ** 2 * CV)}
    if drill:
        a = math.pi * drill * 1e-3 * T_PLATE
        rows.update({'smallest_via_drill_mm': drill, 'single_via_barrel_dT_k': i2t[rail] * RHO_HOT / (a * a * CV)})
    out['rails'][rail] = rows
(HERE / 'd2-heating.json').write_text(json.dumps(out, indent=1) + '\n')
print(json.dumps(out['rails'], indent=1))
