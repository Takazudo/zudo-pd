"""Read copper, holes, rule areas, silkscreen and outline geometry from a KiCad PCB file.

Pure Python: the repository S-expression reader (scripts/schgen/sexp.py) plus Shapely.
Coordinates are KiCad board millimetres (front view, X right, Y down). Pad `at`
angles in KiCad 6+ files are absolute; footprint-local offsets rotate with the
footprint. Native KiCad remains the authority for fills, DRC and connectivity;
this reader only consumes what the saved file already contains.
"""
import math
import sys
from pathlib import Path

from shapely import make_valid
from shapely.geometry import LineString, MultiPolygon, Point, Polygon, box
from shapely.ops import polygonize, unary_union

from cooler_common import ROOT, QUAD_SEGS, sha256

sys.path.insert(0, str(ROOT / 'scripts/schgen'))
from sexp import atom, find_all, load  # noqa: E402


def _vals(node, key):
    found = find_all(node, key)
    return [atom(x) for x in found[0][1:] if not isinstance(x, list)] if found else []


def _xy(node, key):
    v = _vals(node, key)
    return (float(v[0]), float(v[1])) if v else None


def _net(node):
    v = _vals(node, 'net')
    if not v:
        return None
    # KiCad 10 stores the name; older files store (net <code> "<name>").
    name = v[-1]
    return name.replace('{slash}', '/')


def _rotate(point, origin, angle_deg):
    c, s = math.cos(math.radians(angle_deg)), math.sin(math.radians(angle_deg))
    x, y = point
    return (origin[0] + c * x + s * y, origin[1] - s * x + c * y)


def _pts(node):
    out = []
    for p in find_all(node, 'pts'):
        for n in find_all(p, 'xy'):
            out.append((float(atom(n[1])), float(atom(n[2]))))
    return out


def _poly(points):
    geom = make_valid(Polygon(points))
    parts = [g for g in getattr(geom, 'geoms', [geom]) if g.geom_type in ('Polygon', 'MultiPolygon')]
    return unary_union(parts) if parts else Polygon()


def _arc_points(start, mid, end, steps=24):
    (x1, y1), (x2, y2), (x3, y3) = start, mid, end
    d = 2 * (x1 * (y2 - y3) + x2 * (y3 - y1) + x3 * (y1 - y2))
    if abs(d) < 1e-12:
        return [start, end]
    ux = ((x1**2 + y1**2) * (y2 - y3) + (x2**2 + y2**2) * (y3 - y1) + (x3**2 + y3**2) * (y1 - y2)) / d
    uy = ((x1**2 + y1**2) * (x3 - x2) + (x2**2 + y2**2) * (x1 - x3) + (x3**2 + y3**2) * (x2 - x1)) / d
    r = math.hypot(x1 - ux, y1 - uy)
    a1, a2, a3 = (math.atan2(p[1] - uy, p[0] - ux) for p in (start, mid, end))

    def ccw(a, b):
        return (b - a) % (2 * math.pi)
    sweep = ccw(a1, a3)
    if ccw(a1, a2) > sweep:
        sweep -= 2 * math.pi
    return [(ux + r * math.cos(a1 + sweep * i / steps), uy + r * math.sin(a1 + sweep * i / steps)) for i in range(steps + 1)]


def pad_shape(shape, center, size, angle, rratio=0.0):
    w, h = size
    if shape == 'circle':
        return Point(center).buffer(w / 2, quad_segs=QUAD_SEGS)
    if shape == 'oval':
        r = min(w, h) / 2
        local = LineString([(-(w / 2 - r), 0), (w / 2 - r, 0)] if w >= h else [(0, -(h / 2 - r)), (0, h / 2 - r)]).buffer(r, quad_segs=QUAD_SEGS)
    elif shape == 'roundrect':
        r = rratio * min(w, h)
        local = box(-w / 2 + r, -h / 2 + r, w / 2 - r, h / 2 - r).buffer(r, quad_segs=QUAD_SEGS) if r > 0 else box(-w / 2, -h / 2, w / 2, h / 2)
    elif shape in ('rect', 'trapezoid', 'custom'):
        local = box(-w / 2, -h / 2, w / 2, h / 2)
    else:
        raise ValueError(f'Unsupported pad shape {shape!r}')
    return Polygon([_rotate(p, center, angle) for p in local.exterior.coords])


def _graphic(node, origin, rot):
    kind = atom(node[0])
    layer = _vals(node, 'layer')
    layer = layer[0] if layer else None
    width_v = find_all(node, 'stroke')
    width = float(_vals(width_v[0], 'width')[0]) if width_v and _vals(width_v[0], 'width') else 0.0
    fill_v = _vals(node, 'fill')
    filled = bool(fill_v) and fill_v[0] in ('yes', 'solid')
    t = (lambda p: _rotate(p, origin, rot)) if origin is not None else (lambda p: p)
    if kind.endswith('_line'):
        pts = [t(_xy(node, 'start')), t(_xy(node, 'end'))]
    elif kind.endswith('_rect'):
        (x0, y0), (x1, y1) = _xy(node, 'start'), _xy(node, 'end')
        pts = [t(p) for p in [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)]]
    elif kind.endswith('_circle'):
        c, e = _xy(node, 'center'), _xy(node, 'end')
        r = math.dist(c, e)
        pts = [t((c[0] + r * math.cos(2 * math.pi * i / 72), c[1] + r * math.sin(2 * math.pi * i / 72))) for i in range(73)]
    elif kind.endswith('_arc'):
        pts = [t(p) for p in _arc_points(_xy(node, 'start'), _xy(node, 'mid'), _xy(node, 'end'))]
    elif kind.endswith('_poly'):
        pts = [t(p) for p in _pts(node)]
        if pts:
            pts.append(pts[0])
    else:
        return None
    return {'kind': kind, 'layer': layer, 'points': pts, 'width': width, 'filled': filled}


def _text_box(text, at, size, thickness, angle):
    """Approximate stroke-font extent; KiCad's glyph widths are not reproduced exactly."""
    lines = text.split('\\n') if '\\n' in text else text.split('\n')
    w = max(len(s) for s in lines) * size[0] * 0.85 + thickness
    h = len(lines) * size[1] * 1.4 - size[1] * 0.4 + thickness
    local = box(-w / 2, -h / 2, w / 2, h / 2)
    return Polygon([_rotate(p, at, angle) for p in local.exterior.coords])


def read_pcb(path):
    path = Path(path)
    tree = load(path)
    result = {'path': path, 'sha256': sha256(path), 'footprints': [], 'pads': [], 'tracks': [], 'vias': [],
              'zones': [], 'texts': [], 'graphics': [], 'edge': None}
    for f in find_all(tree, 'footprint'):
        props = {atom(p[1]): atom(p[2]) for p in find_all(f, 'property')}
        ref = props.get('Reference', '')
        at = _vals(f, 'at')
        pos = (float(at[0]), float(at[1]))
        rot = float(at[2]) if len(at) > 2 else 0.0
        fp = {'ref': ref, 'value': props.get('Value'), 'position': pos, 'rotation': rot,
              'layer': _vals(f, 'layer')[0], 'attributes': _vals(f, 'attr'), 'lib_id': atom(f[1]),
              'graphics': [], 'pads': []}
        for node in f:
            if isinstance(node, list) and node and atom(node[0]) in ('fp_line', 'fp_rect', 'fp_circle', 'fp_arc', 'fp_poly'):
                g = _graphic(node, pos, rot)
                if g:
                    fp['graphics'].append(g)
        for p in find_all(f, 'pad'):
            head = [atom(x) for x in p[1:4]]
            pat = _vals(p, 'at')
            center = _rotate((float(pat[0]), float(pat[1])), pos, rot)
            angle = float(pat[2]) if len(pat) > 2 else 0.0
            size = tuple(float(v) for v in _vals(p, 'size')[:2])
            rr = _vals(p, 'roundrect_rratio')
            drill = _vals(p, 'drill')
            drill_d = None
            if drill:
                nums = [v for v in drill if v not in ('oval',)]
                drill_d = float(nums[0]) if nums else None
            pad = {'ref': ref, 'number': head[0], 'type': head[1], 'shape': head[2], 'position': center,
                   'angle': angle, 'size': size, 'drill': drill_d, 'net': _net(p), 'layers': _vals(p, 'layers')}
            pad['geom'] = pad_shape(pad['shape'], center, size, angle, float(rr[0]) if rr else 0.0)
            fp['pads'].append(pad)
            result['pads'].append(pad)
        crt = [pt for g in fp['graphics'] if g['layer'] and 'CrtYd' in g['layer'] for pt in g['points']]
        fab = [pt for g in fp['graphics'] if g['layer'] and 'Fab' in g['layer'] for pt in g['points']]
        pts = crt or fab
        fp['courtyard_bbox'] = ((min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts))
                                if pts else None)
        result['footprints'].append(fp)
    for s in find_all(tree, 'segment'):
        a, b = _xy(s, 'start'), _xy(s, 'end')
        w = float(_vals(s, 'width')[0])
        result['tracks'].append({'start': a, 'end': b, 'width': w, 'layer': _vals(s, 'layer')[0], 'net': _net(s),
                                 'geom': LineString([a, b]).buffer(w / 2, quad_segs=16)})
    for s in find_all(tree, 'arc'):
        a, m, b = _xy(s, 'start'), _xy(s, 'mid'), _xy(s, 'end')
        w = float(_vals(s, 'width')[0])
        result['tracks'].append({'start': a, 'end': b, 'width': w, 'layer': _vals(s, 'layer')[0], 'net': _net(s),
                                 'geom': LineString(_arc_points(a, m, b)).buffer(w / 2, quad_segs=16)})
    for v in find_all(tree, 'via'):
        pos = _xy(v, 'at')
        size = float(_vals(v, 'size')[0])
        result['vias'].append({'position': pos, 'size': size, 'drill': float(_vals(v, 'drill')[0]),
                               'layers': _vals(v, 'layers'), 'net': _net(v),
                               'geom': Point(pos).buffer(size / 2, quad_segs=QUAD_SEGS)})
    for z in find_all(tree, 'zone'):
        layers = _vals(z, 'layers') or _vals(z, 'layer')
        name = _vals(z, 'name')
        zone = {'name': name[0] if name else None, 'net': _net(z), 'layers': layers,
                'rule_area': bool(find_all(z, 'keepout')), 'outline': [], 'filled': []}
        for poly in find_all(z, 'polygon'):
            zone['outline'].append(_pts(poly))
        if zone['rule_area']:
            k = find_all(z, 'keepout')[0]
            zone['keepout'] = {atom(n[0]): atom(n[1]) for n in k if isinstance(n, list)}
        for fp in find_all(z, 'filled_polygon'):
            zone['filled'].append({'layer': _vals(fp, 'layer')[0], 'geom': _poly(_pts(fp))})
        result['zones'].append(zone)
    edge = []
    for g in tree:
        if not (isinstance(g, list) and g and isinstance(atom(g[0]), str) and atom(g[0]).startswith('gr_')):
            continue
        kind = atom(g[0])
        layer = _vals(g, 'layer')
        layer = layer[0] if layer else None
        if kind == 'gr_text':
            at = _vals(g, 'at')
            pos = (float(at[0]), float(at[1]))
            angle = float(at[2]) if len(at) > 2 else 0.0
            eff = find_all(g, 'effects')
            size, thick, mirror = (1.0, 1.0), 0.15, False
            if eff:
                font = find_all(eff[0], 'font')
                if font:
                    sv = _vals(font[0], 'size')
                    size = (float(sv[0]), float(sv[1])) if sv else size
                    tv = _vals(font[0], 'thickness')
                    thick = float(tv[0]) if tv else thick
                mirror = 'mirror' in _vals(eff[0], 'justify')
            text = atom(g[1])
            result['texts'].append({'text': text, 'position': pos, 'angle': angle, 'layer': layer, 'size': size,
                                    'mirror': mirror, 'geom': _text_box(text, pos, size, thick, angle)})
            continue
        gg = _graphic(g, None, 0)
        if gg is None:
            continue
        if layer == 'Edge.Cuts':
            edge.append(gg)
        else:
            result['graphics'].append(gg)
    lines = [LineString(e['points']) for e in edge if len(e['points']) >= 2]
    polys = list(polygonize(unary_union(lines))) if lines else []
    result['edge'] = max(polys, key=lambda p: p.area) if polys else None
    return result


def footprint(geom, ref):
    return next(f for f in geom['footprints'] if f['ref'] == ref)


def layer_fills(geom, layer):
    """[(net, polygon)] for every filled copper polygon on one layer, rule areas excluded."""
    out = []
    for z in geom['zones']:
        if z['rule_area']:
            continue
        for f in z['filled']:
            if f['layer'] == layer and not f['geom'].is_empty:
                out.append((z['net'], f['geom']))
    return out


def on_layer(layers, layer):
    return layer in layers or '*.Cu' in layers or ('F&B.Cu' in layers and layer in ('F.Cu', 'B.Cu'))


def polygons(geom):
    if geom.is_empty:
        return []
    if isinstance(geom, Polygon):
        return [geom]
    if isinstance(geom, MultiPolygon):
        return list(geom.geoms)
    return [g for g in getattr(geom, 'geoms', []) if isinstance(g, Polygon)]


def input_projection(board_p, transform):
    """Board P r3 Edge.Cuts outline mapped into B20 coordinates with the reviewed stack transform."""
    if board_p['edge'] is None:
        raise ValueError('Board P outline not found')
    return Polygon([transform(p) for p in board_p['edge'].exterior.coords])
