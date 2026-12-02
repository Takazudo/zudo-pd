"""Bound and describe the B20 J6 / J7 move candidate (host, stdlib). usage: verify_t.py BASE.dump CAND.dump plan.json routes.json OUT.json

Compares two pcbnew dumps. It proves what changed and what did not; native DRC, parity and refill are separate records.
Resistances and temperature rise are CALCULATED from nominal copper, not measured.
"""
import hashlib, json, math, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2] if (Path(__file__).resolve().parents[2] / 'boards').is_dir() else Path.cwd()
base, cand, plan, routes = (json.load(open(a)) for a in sys.argv[1:5])
TERMINAL_NETS = {'J6': {'1': 'GND', '2': 'M12_OUT'}, 'J7': {'1': 'P5_OUT', '2': 'P12_OUT'}}
LABEL = {'GND': 'GND', 'M12_OUT': '-12V', 'P5_OUT': '+5V', 'P12_OUT': '+12V'}
RAILS = ('P12_OUT', 'P5_OUT', 'M12_OUT')
fail = []
def require(ok, msg):
    if not ok: fail.append(msg)
    return ok
# footprints
changed = sorted(r for r in base['footprints'] if base['footprints'][r] != cand['footprints'].get(r))
require(changed == ['J6', 'J7'] and set(base['footprints']) == set(cand['footprints']), f'footprints changed: {changed}')
terminals = {}
x0 = min(e[0] for e in cand['edge']); x1 = max(e[2] for e in cand['edge']); y0 = min(min(e[1], e[3]) for e in cand['edge']); y1 = max(max(e[1], e[3]) for e in cand['edge'])
for ref, nets in TERMINAL_NETS.items():
    b, c = base['footprints'][ref], cand['footprints'][ref]
    require(b['uuid'] == c['uuid'] and b['footprint'] == c['footprint'] and c['side'] == 'F', f'{ref}: identity or side changed')
    require({n: q['net'] for n, q in c['pads'].items()} == nets == {n: q['net'] for n, q in b['pads'].items()}, f'{ref}: pin nets changed')
    cy = c['courtyard']; at = c['at']
    require(x0 <= cy[0] and cy[2] <= x1 and y0 <= cy[1] and cy[3] <= y1, f'{ref}: courtyard outside the outline')
    entry = '-y (upper edge, y = %g)' % y0 if at[1] - cy[1] > cy[3] - at[1] else '+y'
    require(entry.startswith('-y'), f'{ref}: wire entry does not face the upper edge')
    terminals[ref] = {'center_mm': at[:2], 'rotation_deg': at[2], 'was': b['at'], 'courtyard_mm': cy, 'wire_entry': entry,
                      'courtyard_to_upper_edge_mm': round(cy[1] - y0, 3), 'courtyard_to_usb_edge_mm': round(cy[0] - x0, 3),
                      'pins': {n: {'net': q['net'], 'label': LABEL[q['net']], 'at_mm': q['at']} for n, q in sorted(c['pads'].items())}}
h4 = next(z for z in cand['zones'] if z['name'] == 'PD20_COOLER_H4')
h4x = min(q[0] for q in h4['outline'])
terminals['J6']['courtyard_to_h4_exclusion_mm'] = round(h4x - terminals['J6']['courtyard_mm'][2], 3)
require(terminals['J6']['courtyard_to_h4_exclusion_mm'] > 0, 'J6 courtyard reaches the H4 exclusion')
# copper
key = lambda t: t[-1]
bt, ct = {key(t): t for t in base['tracks']}, {key(t): t for t in cand['tracks']}
bv, cv = {key(t): t for t in base['vias']}, {key(t): t for t in cand['vias']}
removed = [t for u, t in bt.items() if u not in ct] + [t for u, t in bv.items() if u not in cv]
kept_changed = [u for u in bt if u in ct and bt[u] != ct[u]] + [u for u in bv if u in cv and bv[u] != cv[u]]
added_t = [t for u, t in ct.items() if u not in bt]; added_v = [t for u, t in cv.items() if u not in bv]
rip = routes.get('ripped', [])
rip_nets = sorted({r['net'] for r in rip})
rip_keys = {(r['net'], r['l'], round(r['a'][0], 3), round(r['a'][1], 3), round(r['b'][0], 3), round(r['b'][1], 3)) for r in rip}
removed_keys = {(t[0], t[1], round(t[2], 3), round(t[3], 3), round(t[4], 3), round(t[5], 3)) for t in removed if len(t) == 8}
require(not kept_changed and len(removed) == len(rip) and removed_keys == rip_keys, f'existing copper removed or changed beyond the displaced chains: {len(removed)} / {len(kept_changed)}')
require({t[0] for t in added_t + added_v} <= set(RAILS) | set(rip_nets), 'copper added on another net')
require(base['zones'] == cand['zones'] and base['edge'] == cand['edge'], 'zone outlines (cooler exclusions included) or the board outline changed')
# texts
bx = {t['uuid']: t for t in base['texts']}; cx = {t['uuid']: t for t in cand['texts']}
tchanged = sorted(u for u in bx if bx[u] != cx.get(u))
require(set(bx) == set(cx) and len(tchanged) == 9, f'texts changed: {len(tchanged)}')
pins = {q['label']: q['at_mm'] for t in terminals.values() for q in t['pins'].values()}
labels = {'front': {}, 'back': {}}
for u in tchanged:
    t = cx[u]
    if t['text'] in pins:
        side = 'front' if t['layer'] == 'F.Silkscreen' else 'back'
        require(t['mirrored'] == (side == 'back'), f"{side} {t['text']}: mirror state wrong")
        nearest = min(pins, key=lambda k: abs(pins[k][0] - t['at'][0]))
        require(nearest == t['text'], f"{side} label {t['text']} stands nearest the {nearest} pin")
        labels[side][t['text']] = {'at_mm': t['at'], 'angle_deg': t['angle'], 'mirrored': t['mirrored'], 'size_mm': t['size'], 'thickness_mm': t['thickness'],
                                   'pin_x_mm': pins[t['text']][0]}
    else:
        legend = {'was': bx[u]['text'], 'was_at_mm': bx[u]['at'], 'text': t['text'], 'at_mm': t['at'], 'bbox_mm': t['bbox'], 'angle_deg': t['angle'], 'size_mm': t['size']}
require(all(len(v) == 4 for v in labels.values()), 'not all eight rail labels moved')
# new trunks (router items only; the joints at the old pad positions are listed separately)
RHO, T_CU, VIA_MOHM = 1.72e-8, 35e-6, 1.17
current = plan['load_A']
trunks = {}
route_items = routes['items'][:routes['route_item_count']]
for net in RAILS:
    segs = [i for i in route_items if i['net'] == net and i['k'] == 't' and not i.get('bar')]; vias = [i for i in route_items if i['net'] == net and i['k'] == 'v']
    by_w = {}
    for s in segs: by_w[s['w']] = by_w.get(s['w'], 0) + math.dist(s['a'], s['b'])
    rep = next(x for x in routes['report'] if x['net'] == net and not x.get('reroute_of'))
    per_change = len(vias) // rep['layer_changes'] if rep['layer_changes'] else 0
    r = sum(RHO * (l * 1e-3) / (w * 1e-3 * T_CU) for w, l in by_w.items()) * 1e3 + (VIA_MOHM / per_change * rep['layer_changes'] if per_change else 0)
    wmin = min(by_w); area_mil2 = (wmin / 0.0254) * (35e-3 / 0.0254)
    rise = lambda amp: round((amp / (0.048 * area_mil2 ** 0.725)) ** (1 / 0.44), 1)
    trunks[net] = {'from': 'existing same-net trunk copper' , 'to': next(f'{r_}.{n}' for r_, t in terminals.items() for n, q in t['pins'].items() if q['net'] == net),
                   'length_mm': round(sum(by_w.values()), 3), 'length_by_width_mm': {str(w): round(l, 3) for w, l in sorted(by_w.items())}, 'layer_changes': rep['layer_changes'], 'vias_per_layer_change': per_change,
                   'layers_mm': {l: round(sum(math.dist(s['a'], s['b']) for s in segs if s['l'] == l), 3) for l in ('F.Cu', 'B.Cu')},
                   'added_resistance_mohm_calculated': round(r, 1), 'continuous_A': current[net]['continuous'], 'maximum_A': current[net]['maximum'],
                   'added_drop_mV_at_continuous': round(r * current[net]['continuous'], 1),
                   'ipc2221_external_rise_C_narrowest_width': {'width_mm': wmin, 'at_continuous': rise(current[net]['continuous']), 'at_maximum': rise(current[net]['maximum'])}}
t12 = plan['p12_targets']; p12 = trunks['P12_OUT']
target = {'source': t12['source'], 'checks': {
    'width_mm_min': [min(float(w) for w in p12['length_by_width_mm']), t12['width_mm'], min(float(w) for w in p12['length_by_width_mm']) >= t12['width_mm']],
    'vias_per_layer_change_min': [p12['vias_per_layer_change'], t12['vias_per_change'], p12['layer_changes'] == 0 or p12['vias_per_layer_change'] >= t12['vias_per_change']],
    'layer_changes_max': [p12['layer_changes'], t12['layer_changes'], p12['layer_changes'] <= t12['layer_changes']],
    'added_resistance_mohm_max': [p12['added_resistance_mohm_calculated'], t12['resistance_mohm'], p12['added_resistance_mohm_calculated'] <= t12['resistance_mohm']],
    'drop_mV_at_1p7A_max': [p12['added_drop_mV_at_continuous'], t12['drop_mV'], p12['added_drop_mV_at_continuous'] <= t12['drop_mV']],
    'rise_C_at_2p1A_max': [p12['ipc2221_external_rise_C_narrowest_width']['at_maximum'], t12['rise_C'], p12['ipc2221_external_rise_C_narrowest_width']['at_maximum'] <= t12['rise_C']]}}
target['met'] = all(v[2] for v in target['checks'].values())
require(target['met'], '+12 V branch misses a target')
displaced = [{'net': x['net'], 'what': x['reroute_of'], 'new_length_mm': x['length_mm'], 'width_mm': x['width'], 'vias': x['vias'], 'by_layer_mm': x['by_layer']}
             for x in routes['report'] if x.get('reroute_of')]
joints = [{'net': n, 'at_mm': c, 'vias': 2, 'purpose': 'replaces the plated terminal hole that joined F.Cu and B.Cu copper at the old pad'}
          for n, c in (('P12_OUT', [7, 58.46]), ('P5_OUT', [7, 63.54]), ('M12_OUT', [7, 45.46]))]
# cooler: the tails need a relief the A1 plate does not have
cooler = json.loads((ROOT / 'boards/board-b20-draft/cooling/mechanical.json').read_text())
tails = [q['at_mm'] for t in terminals.values() for q in t['pins'].values()]
def in_relief(pt, r):
    if r['kind'] == 'circle': return math.dist(pt, r['center']) <= r['radius']
    b = r['bounds']; return b[0] <= pt[0] <= b[2] and b[1] <= pt[1] <= b[3]
covered = [any(in_relief(pt, r) for r in cooler['plate']['through_reliefs']) for pt in tails]
pad_r, clr = 1.0, 2.0
clr_h4 = plan['relief']['h4_side_clearance_mm']
need = [round(min(p[0] for p in tails) - pad_r - clr, 2), round(min(p[1] for p in tails) - pad_r - clr, 2), round(max(p[0] for p in tails) + pad_r + clr_h4, 2), round(max(p[1] for p in tails) + pad_r + clr, 2)]
pb = cooler['plate']['bounds']; h4c = next(m['xy'] for m in cooler['mounts'] if m['ref'] == 'H4')
washer_r = cooler['mount']['washer_od'] / 2
plate = {'a1_plate_fits_this_candidate': all(covered), 'tails_inside_an_a1_relief': covered,
         'relief_needed_bounds_mm': need, 'relief_rule': 'tail pad (2.0 mm) plus the 2.0 mm connector relief clearance the A1 geometric screen uses',
         'h4_side_clearance_mm': clr_h4, 'web_to_h4_washer_minimum_mm': plan['relief']['web_minimum_mm'], 'plate_web_to_upper_edge_mm': round(need[1] - pb[1], 2), 'plate_web_to_h4_washer_mm': round(h4c[0] - washer_r - need[2], 2),
         'r1_after_the_move': 'R1 no longer needs to cover J6 / J7; H1 / H2 access still needs it',
         'state': 'NOT CHANGED. The cooler contract, its CAD, drawings, receipts and package still describe the plate for the terminals on the USB edge.'}
require(round(h4c[0] - washer_r - need[2], 2) >= plan['relief']['web_minimum_mm'] and clr_h4 >= 1.0, 'plate web to the H4 washer is under its minimum')
out = {'schema_version': 1, 'status': 'CANDIDATE, NOT ADOPTED. Draft layout; unvalidated.',
       'inputs_sha256': {a: hashlib.sha256(open(a, 'rb').read()).hexdigest() for a in sys.argv[1:5]},
       'result': 'PASS' if not fail else 'FAIL', 'failures': fail, 'outline_mm': [x0, y0, x1, y1],
       'terminals': terminals, 'pin_order_from_the_wire_side_left_to_right': [q['label'] for q in sorted((q for t in terminals.values() for q in t['pins'].values()), key=lambda q: -q['at_mm'][0])],
       'rail_labels': labels, 'p1_legend': legend,
       'footprints_changed': changed, 'copper': {'removed': len(removed), 'removed_are_exactly_the_displaced_chains': removed_keys == rip_keys, 'changed': 0, 'tracks_added': len(added_t), 'vias_added': len(added_v), 'nets': sorted({t[0] for t in added_t + added_v}),
                                                 'gnd_vias_removed': len(routes.get('removed_gnd_vias', []))},
       'zones_and_outline_unchanged': base['zones'] == cand['zones'] and base['edge'] == cand['edge'],
       'p12_targets': target, 'displaced_low_current_nets': displaced, 'new_trunks': trunks, 'old_pad_joints': joints, 'cooling_plate': plate,
       'calculation_basis': 'rho 1.72e-8 ohm m at 20 C, 35 um copper, 1.17 mohm per 0.3 mm via barrel (25 um plating, 1.6 mm); IPC-2221 external-layer rise. CALCULATED, not measured.'}
json.dump(out, open(sys.argv[5], 'w'), indent=1); print(out['result'], fail)
