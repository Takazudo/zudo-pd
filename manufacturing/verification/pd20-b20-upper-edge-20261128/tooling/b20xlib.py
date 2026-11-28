"""Front-side placement model for the B20 upper-edge extension (working copy)."""
import json, math
from pathlib import Path
from shapely.geometry import box as sbox, Point, LineString, Polygon
from shapely.strtree import STRtree
HERE = Path(__file__).resolve().parent
LOC = json.load(open(HERE / 'fplocal.json'))
REAR = ['C44','C45','CDG12','CDG5','D4','D5','Q13','Q51','Q52','Q55','Q7','Q8','Q9','R76','R81','R82','RDG12','RDG5',
        'RSQ1','RSQ2','RSQ3','RSQ4','RX12','RX5','RXN2','RXN3']
FRONT_MOVED = ['CSO3', 'C19', 'C23']
SHIFTED = ['H4', 'H7', 'P1', 'TP3', 'TP4', 'TP5']   # move by (0, -delta)
EXCLUSIVE = {'P12_DX','P5_DX','M12_DX','M12_DXA','M12_DXB','P12_DG','P5_DG','SEQ_EN_N','SEQ_G','SEQ_PD','SEQ_RG','SEQ_Z'}

def xf(x, y, X, Y, rot):
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    return X + x * c + y * s, Y - x * s + y * c

def part_geom(ref, X, Y, rot, nets=None):
    L = LOC[ref]
    cy = Polygon([xf(a, b, X, Y, rot) for a, b in L['cy']])
    pads = []
    for p in L['pads']:
        poly = Polygon([xf(a, b, X, Y, rot) for a, b in p['poly']]) if p['poly'] else Point(xf(*p['c'], X, Y, rot)).buffer(0.5)
        pads.append({'num': p['num'], 'net': (nets or {}).get(p['num'], p['net']), 'poly': poly, 'c': xf(*p['c'], X, Y, rot)})
    return {'ref': ref, 'at': (X, Y, rot), 'cy': cy, 'pads': pads}

class Board:
    def __init__(self, geom, delta, reroute_nets=()):
        g = json.load(open(geom)); self.g = g; self.delta = delta
        moving = set(REAR) | set(FRONT_MOVED)
        self.nets = {f['ref']: {p['num']: p['net'] for p in f['pads']} for f in g['fps']}
        self.hard = []; self.gvias = []
        for t in g['tracks']:
            free_bl = t['net'] in ('P5_SUP', 'GND') and all(0 <= q[0] <= 16 and 72 <= q[1] <= 85 for q in (t['a'], t['b']))
            if t['l'] == 'F.Cu' and t['net'] not in EXCLUSIVE and t['net'] not in reroute_nets and not free_bl:
                self.hard.append((LineString([t['a'], t['b']]).buffer(t['w'] / 2), t['net'], 'track'))
        for v in g['vias']:
            if v['net'] in EXCLUSIVE or v['net'] in reroute_nets: continue
            if v['net'] == 'P5_SUP' and 0 <= v['c'][0] <= 16 and 72 <= v['c'][1] <= 85: continue
            geo = Point(v['c']).buffer(v['d'] / 2)
            if v['net'] == 'GND': self.gvias.append(geo)
            else: self.hard.append((geo, v['net'], 'via'))
        self.fixed_cy = []
        for f in g['fps']:
            if f['ref'] in moving: continue
            dy = -delta if f['ref'] in SHIFTED else 0
            cy = Polygon([(x, y + dy) for x, y in f['cy']]) if f['cy'] else None
            if cy is not None and f['side'] == 'F': self.fixed_cy.append((cy, f['ref']))
            for p in f['pads']:
                b = sbox(p['bbox'][0], p['bbox'][1] + dy, p['bbox'][2], p['bbox'][3] + dy)
                if p['drill'] > 0 or 'F' in p['layers']:
                    self.hard.append((b, p['net'] or '#NC', 'pad'))
        # probe stubs and legend
        for x in (58.73, 61.27, 66.35, 68.89, 71.43):
            self.hard.append((LineString([(x, 1.8 - delta), (x, 3.2)]).buffer(0.35), '#STUB', 'track'))
        self.hard.append((sbox(78.9, 0.35 - delta, 105.5, 2.05 - delta), '#SILK', 'silk'))
        self.edge = sbox(0.5, 0.5 - delta, 109.5, 84.5)
        self.tree = STRtree([h[0] for h in self.hard]); self.ctree = STRtree([c[0] for c in self.fixed_cy])
        self.vtree = STRtree(self.gvias) if self.gvias else None
        self.placed = []

    def check(self, part, gap=0.05):
        cy = part['cy']
        if not self.edge.contains(cy): return None
        for i in self.ctree.query(cy):
            if self.fixed_cy[i][0].intersection(cy).area > 1e-4: return None
        for q in self.placed:
            if q['cy'].distance(cy) < gap: return None
        for p in part['pads']:
            for i in self.tree.query(p['poly'].buffer(0.3)):
                geo, net, kind = self.hard[i]
                if net == p['net'] and kind != 'silk': continue
                if geo.distance(p['poly']) < (0.0 if kind == 'silk' else 0.25): return None
        rem = []
        if self.vtree is not None:
            for p in part['pads']:
                for i in self.vtree.query(p['poly'].buffer(0.3)):
                    if p['net'] != 'GND' and self.gvias[i].distance(p['poly']) < 0.25: rem.append(i)
        return sorted(set(rem))

    def why(self, part):
        out = []
        cy = part['cy']
        if not self.edge.contains(cy): out.append('edge')
        for i in self.ctree.query(cy):
            if self.fixed_cy[i][0].intersection(cy).area > 1e-4: out.append(('cy', self.fixed_cy[i][1]))
        for q in self.placed:
            if q['cy'].distance(cy) < 0.05: out.append(('placed', q['ref']))
        for p in part['pads']:
            for i in self.tree.query(p['poly'].buffer(0.3)):
                geo, net, kind = self.hard[i]
                if net == p['net'] and kind != 'silk': continue
                d = geo.distance(p['poly'])
                if d < (0.0 if kind == 'silk' else 0.25): out.append((p['num'], kind, net, round(d, 2), [round(v, 1) for v in geo.bounds]))
        return out

def place(board, plan, step=0.25):
    out = []
    for item in plan:
        ref = item['ref']; x0, y0, x1, y1 = item['region']; best = None
        for rot in item.get('rots', (0, 90, 180, 270)):
            X = x0
            while X <= x1 + 1e-9:
                Y = y0
                while Y <= y1 + 1e-9:
                    part = part_geom(ref, X, Y, rot, board.nets.get(ref))
                    rem = board.check(part)
                    if rem is not None:
                        score = 1.0 * len(rem)
                        for p in part['pads']:
                            tg = list(item.get('attract', {}).get(p['net'], []))
                            tg += [q['c'] for o in board.placed for q in o['pads'] if q['net'] == p['net'] and q['net'] != 'GND']
                            if tg: score += min(math.dist(p['c'], t) for t in tg) * item.get('w', {}).get(p['net'], 1.0)
                        score += item.get('ypull', 0) * Y + item.get('xpull', 0) * X
                        if best is None or score < best[0]: best = (score, part, rem)
                    Y += step
                X += step
        if best is None:
            print('NO SITE', ref); out.append((ref, None)); continue
        board.placed.append(best[1]); out.append((ref, best[1]['at'], best[2]))
        print(ref, [round(v, 2) for v in best[1]['at']], 'rmvias', len(best[2]), 'score', round(best[0], 2))
    return out
