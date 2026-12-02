"""Scan the DS-258 window for a J6 site on the y = -4 line (host, stdlib). usage: j6_site_scan.py BASE.dump OUT.json

For every J6 centre x from 14 to 72 mm in 0.5 mm steps it lists the footprints whose courtyard the C8465 courtyard would
overlap, and the smallest move (left, right, or toward +y out of the terminal's courtyard) that would clear each one,
ignoring whether that move then collides with another part (an optimistic bound). It is a geometric screen only.
"""
import json, sys
d = json.load(open(sys.argv[1]))
J6 = d['footprints']['J6']; cy0 = J6['courtyard']; at0 = J6['at']
# courtyard relative to the centre at rotation 0 (the saved J6 is at 90 deg: x and y swap, entry toward -x becomes -y)
REL = [-6.075, -5.895, 5.475, 4.895]
MOVE_LIMIT, MOVE_COUNT = 3.0, 4
MOVABLE_FP = ('R0603', 'R0402', 'C0603', 'C0402', 'C0805', 'C1206', 'SOT-23', 'R2512', 'SOD-123')
DISCHARGE_NETS = ('M12_DG', 'M12_DX', 'M12_DXA', 'M12_DXB', 'SEQ_', 'DIS_P')
rows = []
for k in range(int((72 - 14) / 0.5) + 1):
    cx = 14 + 0.5 * k; c = [cx + REL[0], -4 + REL[1], cx + REL[2], -4 + REL[3]]
    blockers = []
    for ref, f in d['footprints'].items():
        if ref in ('J6', 'J7'): continue
        b = f['courtyard']
        if b[0] < c[2] and c[0] < b[2] and b[1] < c[3] and c[1] < b[3]:
            nets = sorted({q['net'] for q in f['pads'].values()})
            movable = f['footprint'].startswith(MOVABLE_FP) and any(n.startswith(DISCHARGE_NETS) for n in nets) and not f['footprint'].startswith('R2512')
            need = round(min(b[2] - c[0], c[2] - b[0], c[3] - b[1]), 3)
            blockers.append({'ref': ref, 'footprint': f['footprint'], 'nets': nets, 'discharge_cell_passive_or_sot23': movable, 'smallest_clearing_move_mm': need,
                             'allowed': movable and need <= MOVE_LIMIT, 'pogo_or_mount': ref.startswith(('P1', 'TP', 'H'))})
    ok = all(b['allowed'] for b in blockers) and len(blockers) <= MOVE_COUNT
    rows.append({'j6_center_x_mm': cx, 'courtyard_mm': [round(v, 3) for v in c], 'blockers': blockers, 'blocker_count': len(blockers),
                 'not_allowed_count': sum(not b['allowed'] for b in blockers), 'largest_move_needed_mm': max((b['smallest_clearing_move_mm'] for b in blockers), default=0),
                 'fits_ds258_part_moves': ok})
fits = [r for r in rows if r['fits_ds258_part_moves']]
clear_of_pogo = [r for r in rows if not any(b['pogo_or_mount'] for b in r['blockers'])]
ranked = sorted(clear_of_pogo, key=lambda r: (r['not_allowed_count'], r['largest_move_needed_mm'], r['blocker_count']))
best = []
for r in ranked:   # three distinct sites, at least 5 mm apart
    if all(abs(r['j6_center_x_mm'] - q['j6_center_x_mm']) >= 5 for q in best): best.append(r)
    if len(best) == 3: break
out = {'schema_version': 1, 'status': 'GEOMETRIC SCREEN of the saved B20 placement. Optimistic: a clearing move is not checked against the other parts.',
       'window': 'J6 centre x 14 to 72 mm on y = -4, rotation 0 (wire entry toward y = -10), C8465 courtyard 11.55 x 10.79 mm',
       'part_move_rule': 'at most four discharge-cell passives or SOT-23 parts, each by at most 3 mm (DS-258); 2512 resistors, electrolytics, FETs in power packages, pogo pads and H7 count as not movable',
       'positions_scanned': len(rows), 'positions_clear_of_the_pogo_pads_and_h7': [clear_of_pogo[0]['j6_center_x_mm'], clear_of_pogo[-1]['j6_center_x_mm']], 'positions_that_fit': [r['j6_center_x_mm'] for r in fits], 'result': 'A SITE EXISTS' if fits else 'NO SITE IN THE WINDOW',
       'best_three': best, 'positions': rows}
json.dump(out, open(sys.argv[2], 'w'), indent=1)
print(out['result'], out['positions_that_fit'])
for r in best: print(r['j6_center_x_mm'], r['blocker_count'], r['not_allowed_count'], r['largest_move_needed_mm'], [(b['ref'], b['smallest_clearing_move_mm'], b['allowed']) for b in r['blockers']])
print(sorted({(r['blocker_count'], r['not_allowed_count']) for r in rows}))
