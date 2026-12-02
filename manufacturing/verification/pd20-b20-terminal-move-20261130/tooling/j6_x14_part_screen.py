"""DS-259 screen: J6 at (14.0, -4.0) and the three parts allowed to move (host, stdlib). usage: j6_x14_part_screen.py BASE.dump OUT.json

Names each part's role, measures each bypass capacitor to the supply pad it serves, and searches every translation of
at most 5.0 mm (0.25 mm grid, rotation kept) for a position whose courtyard is clear of the new J6 courtyard, every other
courtyard, the rule areas, the three hot-loop boxes and the board edge. Geometric screen only; nothing is moved.
"""
import json, math, sys
d = json.load(open(sys.argv[1])); F = d['footprints']
J6C = [14 - 6.075, -4 - 5.895, 14 + 5.475, -4 + 4.895]
BOXES = {'A (+12 V buck)': [44.062, 4.52, 56.3, 13.45], 'B (+5 V buck)': [72.062, 4.52, 84.3, 13.45], 'C (-12 V inverter)': [24.062, 39.6, 39.3, 50.45]}
PARTS = {'C19': {'builder_name': 'C4D', 'role': '100 nF supply bypass of U4 (dual op amp of the SV12 / SV5 sense amplifiers) on P5_SUP', 'serves': ('U4', '8')},
         'C23': {'builder_name': 'C11D', 'role': '100 nF supply bypass of U11 (INA301, +12 V current limit) on P5_SUP', 'serves': ('U11', '1')},
         'CSO3': {'builder_name': 'CSO3', 'role': '47 uF 25 V polymer output capacitor of the P5_SUP supervisory buck U14 (AP63201); bulk on P5_SUP, not a stage input capacitor', 'serves': None}}
MOVE, STEP, BYPASS_MAX = 5.0, 0.25, 3.0
ov = lambda a, b: a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]
rules = [[min(q[0] for q in z['outline']), min(q[1] for q in z['outline']), max(q[0] for q in z['outline']), max(q[1] for q in z['outline'])] for z in d['zones'] if z['rule']]
ex0 = min(e[0] for e in d['edge']); ex1 = max(e[2] for e in d['edge']); ey0 = min(min(e[1], e[3]) for e in d['edge']); ey1 = max(max(e[1], e[3]) for e in d['edge'])


def clear(ref, c, placed):
    if c[0] < ex0 + 0.3 or c[2] > ex1 - 0.3 or c[1] < ey0 + 0.3 or c[3] > ey1 - 0.3 or ov(c, J6C): return False
    if any(ov(c, r) for r in rules) or any(ov(c, b) for b in BOXES.values()): return False
    for o, f in F.items():
        if o in (ref, 'J6', 'J7') or o in PARTS and o in placed: continue
        if ov(c, f['courtyard']): return False
    return all(not ov(c, p) for p in placed.values())


out = {'schema_version': 1, 'status': 'GEOMETRIC SCREEN, NOTHING MOVED. One bounded attempt under OSC decision DS-259.',
       'j6': {'center_mm': [14.0, -4.0], 'rotation_deg': 0, 'courtyard_mm': J6C}, 'parts': {}, 'failed_limits': []}
n = int(MOVE / STEP)
for ref, info in PARTS.items():
    f = F[ref]; c0 = f['courtyard']; rail = next(q['at'] for q in f['pads'].values() if q['net'] == 'P5_SUP')
    row = {'builder_name': info['builder_name'], 'role': info['role'], 'at_mm': f['at'], 'courtyard_mm': c0,
           'switching_stage_input_capacitor': False, 'inside_a_hot_loop_box': any(ov(c0, b) for b in BOXES.values()),
           'overlaps_the_new_j6_courtyard': ov(c0, J6C)}
    if info['serves']:
        u, pin = info['serves']; sp = F[u]['pads'][pin]['at']
        row['serves_supply_pad'] = f'{u}.{pin} at {sp}'; row['rail_pad_to_supply_pad_mm_saved'] = round(math.dist(rail, sp), 2)
        row['closest_possible_after_a_5_mm_move_mm'] = round(math.dist(rail, sp) - MOVE, 2)
        row['bypass_rule_3_mm_can_hold'] = row['closest_possible_after_a_5_mm_move_mm'] <= BYPASS_MAX
        if not row['bypass_rule_3_mm_can_hold']:
            out['failed_limits'].append(f"{ref} ({info['builder_name']}): its rail pad is {row['rail_pad_to_supply_pad_mm_saved']} mm from {u}.{pin} on the saved board; no move of 5 mm brings it within 3.0 mm")
    free = []
    for i in range(-n, n + 1):
        for j in range(-n, n + 1):
            dx, dy = i * STEP, j * STEP
            if math.hypot(dx, dy) > MOVE + 1e-9: continue
            c = [c0[0] + dx, c0[1] + dy, c0[2] + dx, c0[3] + dy]
            if clear(ref, c, {}): free.append((round(math.hypot(dx, dy), 3), dx, dy))
    free.sort()
    row['clear_positions_within_5_mm'] = len(free)
    row['nearest_clear_move_mm'] = None if not free else {'distance': free[0][0], 'dx': free[0][1], 'dy': free[0][2]}
    if not free: out['failed_limits'].append(f'{ref}: no position within 5.0 mm is clear of the new J6 courtyard and every neighbour')
    out['parts'][ref] = row
out['result'] = 'STOP' if out['failed_limits'] else 'PARTS CAN BE PLACED'
json.dump(out, open(sys.argv[2], 'w'), indent=1)
print(out['result']); [print(' -', x) for x in out['failed_limits']]
for r, v in out['parts'].items(): print(r, v['inside_a_hot_loop_box'], v.get('rail_pad_to_supply_pad_mm_saved'), v['clear_positions_within_5_mm'], v['nearest_clear_move_mm'])
