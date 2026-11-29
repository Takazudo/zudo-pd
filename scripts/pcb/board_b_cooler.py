"""PD15-only Board B cooler mounts (PD15-Cooler-A1).

The canonical definition is boards/board-b/cooling/mechanical.json. This module is
opt-in: board_b_layout.MOUNTING_HOLES and SUPPORT_REFS stay H1-H7 because B20
imports those shared constants. Only PD15 Board B owners import this module.

Pure-Python helpers work without pcbnew; the pcbnew helpers take the imported
pcbnew module as an argument so importing this file never starts KiCad.
"""
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CONTRACT_PATH = ROOT / 'boards/board-b/cooling/mechanical.json'
CONTRACT = json.loads(CONTRACT_PATH.read_text())

COOLER_HOLES = [(hole['ref'], tuple(hole['xy'])) for hole in CONTRACT['holes']]
COOLER_REFS = {ref for ref, _ in COOLER_HOLES}
FOOTPRINT = CONTRACT['holes'][0]['footprint']
DRILL_MM = CONTRACT['pcb']['drill']
KEEPOUT = CONTRACT['copper_keepout']
KEEPOUT_PREFIX = KEEPOUT['rule_area_name_prefix']
KEEPOUT_MIN_RADIUS_MM = CONTRACT['pcb']['keepout_diameter'] / 2
GND_DETOUR = CONTRACT['gnd_detour']
EPS_MM = .001

assert len(COOLER_HOLES) == 4 and COOLER_REFS == {'H8', 'H9', 'H10', 'H11'}, 'Unreviewed cooler hole set'
assert KEEPOUT['minimum_inscribed_radius_mm'] >= KEEPOUT_MIN_RADIUS_MM


def keepout_points(center):
    """Circumscribed regular polygon; its minimum radius stays >= 3.5 mm."""
    count, radius = KEEPOUT['polygon_vertices'], KEEPOUT['polygon_circumradius_mm']
    assert radius * math.cos(math.pi / count) >= KEEPOUT_MIN_RADIUS_MM - 1e-9
    x, y = center
    return [(round(x + radius * math.cos(2 * math.pi * i / count), 6),
             round(y + radius * math.sin(2 * math.pi * i / count), 6)) for i in range(count)]


def detour_segments():
    path = GND_DETOUR['path']
    return list(zip(path, path[1:]))


def rule_area_name(ref):
    return KEEPOUT_PREFIX + ref


# ---- pcbnew helpers -------------------------------------------------------

def _mm(p, x, y):
    return p.VECTOR2I(p.FromMM(x), p.FromMM(y))


def add_to_board(board, p, library):
    """Add the four board-only cooler footprints and their copper rule areas."""
    existing = {fp.GetReference() for fp in board.GetFootprints()}
    if existing & COOLER_REFS:
        raise ValueError('Cooler references already present: ' + ', '.join(sorted(existing & COOLER_REFS)))
    name = FOOTPRINT.split(':', 1)[1]
    for ref, (x, y) in COOLER_HOLES:
        fp = p.FootprintLoad(str(library), name)
        if not fp:
            raise ValueError('Missing cooler footprint ' + FOOTPRINT)
        fp.SetFPID(p.LIB_ID(*FOOTPRINT.split(':', 1)))
        fp.SetReference(ref)
        fp.SetAttributes(p.FP_BOARD_ONLY | p.FP_EXCLUDE_FROM_BOM | p.FP_EXCLUDE_FROM_POS_FILES)
        fp.SetPosition(_mm(p, x, y))
        fp.Value().SetVisible(False)
        fp.Reference().SetVisible(False)
        board.Add(fp)
        zone = p.ZONE(board)
        zone.SetIsRuleArea(True)
        zone.SetZoneName(rule_area_name(ref))
        layers = p.LSET()
        for layer in (p.F_Cu, p.B_Cu):
            layers.AddLayer(layer)
        zone.SetLayerSet(layers)
        zone.SetDoNotAllowTracks(True)
        zone.SetDoNotAllowVias(True)
        zone.SetDoNotAllowPads(True)
        zone.SetDoNotAllowZoneFills(True)
        zone.SetDoNotAllowFootprints(False)
        outline = zone.Outline()
        outline.NewOutline()
        for px, py in keepout_points((x, y)):
            outline.Append(p.FromMM(px), p.FromMM(py))
        board.Add(zone)


def verify_support_roles(board, p, mounting_holes, support_refs):
    """H1-H7 keep their footprints and positions; the cooler never takes their indices."""
    fps = {fp.GetReference(): fp for fp in board.GetFootprints()}
    rows = []
    for i, (x, y) in enumerate(mounting_holes, 1):
        ref = 'H' + str(i)
        expected = 'zudo-pd:MountingHole_HC11_3mm' if ref in support_refs else 'zudo-pd:MountingHole_M3'
        if ref not in fps or fps[ref].GetFPIDAsString() != expected:
            raise ValueError(f'{ref}: role changed')
        pos = fps[ref].GetPosition()
        if abs(p.ToMM(pos.x) - x) > EPS_MM or abs(p.ToMM(pos.y) - y) > EPS_MM:
            raise ValueError(f'{ref}: moved')
        rows.append({'reference': ref, 'footprint': expected, 'center_mm': [x, y]})
    return rows


def split_zones(board):
    """Return (copper zones, rule areas); a rule area is never filled copper."""
    copper, rules = [], []
    for zone in board.Zones():
        (rules if zone.GetIsRuleArea() else copper).append(zone)
    return copper, rules


def require_unflooded_placement(board, p):
    """Reject any copper pour on a placement while permitting only the reviewed cooler rule areas."""
    copper, rules = split_zones(board)
    if copper:
        raise ValueError('Use the unflooded placement, not an already routed board')
    verify_rule_areas(board, p)


def is_cooler_rule_area(zone, p):
    return zone.GetIsRuleArea() and zone.GetZoneName().startswith(KEEPOUT_PREFIX)


def verify_rule_areas(board, p, copper_layers=None):
    """Require exactly the four reviewed cooler exclusions; return a report."""
    copper_layers = copper_layers or [layer for layer in board.GetEnabledLayers().CuStack()]
    _, rules = split_zones(board)
    by_name = {}
    for zone in rules:
        name = zone.GetZoneName()
        if not name.startswith(KEEPOUT_PREFIX):
            raise ValueError(f'Unreviewed rule area {name!r}')
        if name in by_name:
            raise ValueError(f'Duplicate cooler rule area {name}')
        by_name[name] = zone
    expected = {rule_area_name(ref): xy for ref, xy in COOLER_HOLES}
    if set(by_name) != set(expected):
        raise ValueError(f'Cooler rule areas missing/extra: missing={sorted(set(expected)-set(by_name))} '
                         f'extra={sorted(set(by_name)-set(expected))}')
    rows = []
    for name, (x, y) in sorted(expected.items()):
        zone = by_name[name]
        missing_layers = [p.BOARD.GetStandardLayerName(layer) for layer in copper_layers if not zone.IsOnLayer(layer)]
        if missing_layers:
            raise ValueError(f'{name}: copper exclusion missing on {missing_layers}')
        if not (zone.GetDoNotAllowTracks() and zone.GetDoNotAllowVias() and zone.GetDoNotAllowPads()
                and zone.GetDoNotAllowZoneFills()):
            raise ValueError(f'{name}: rule area must forbid tracks, vias, pads and copper pours')
        outline = zone.Outline()
        if outline.OutlineCount() != 1:
            raise ValueError(f'{name}: expected one outline')
        chain = outline.COutline(0)
        points = [chain.CPoint(i) for i in range(chain.PointCount())]
        cx, cy = p.FromMM(x), p.FromMM(y)
        center = p.VECTOR2I(cx, cy)
        if not outline.Contains(center):
            raise ValueError(f'{name}: rule area does not contain its hole centre')
        # Minimum distance from the hole centre to the polygon boundary, not vertex radius.
        minimum = min(p.ToMM(int(chain.Segment(i).Distance(center))) for i in range(chain.SegmentCount()))
        if minimum < KEEPOUT_MIN_RADIUS_MM - EPS_MM:
            raise ValueError(f'{name}: copper exclusion radius {minimum:.4f} mm below {KEEPOUT_MIN_RADIUS_MM} mm')
        rows.append({'rule_area': name, 'center_mm': [x, y], 'vertices': len(points),
                     'minimum_boundary_radius_mm': round(minimum, 4),
                     'layers': [p.BOARD.GetStandardLayerName(layer) for layer in copper_layers]})
    return rows


def verify_holes(board, p):
    """Require the four board-only Ø3.2 NPTH cooler mounts at their contract positions."""
    fps = {fp.GetReference(): fp for fp in board.GetFootprints()}
    rows = []
    for ref, (x, y) in COOLER_HOLES:
        if ref not in fps:
            raise ValueError(f'Missing cooler mount {ref}')
        fp = fps[ref]
        if fp.GetFPIDAsString() != FOOTPRINT:
            raise ValueError(f'{ref}: footprint {fp.GetFPIDAsString()} is not {FOOTPRINT}')
        attributes = fp.GetAttributes()
        for flag, label in [(p.FP_BOARD_ONLY, 'board-only'), (p.FP_EXCLUDE_FROM_BOM, 'BOM exclusion'),
                            (p.FP_EXCLUDE_FROM_POS_FILES, 'CPL exclusion')]:
            if not attributes & flag:
                raise ValueError(f'{ref}: missing {label}')
        pads = list(fp.Pads())
        if len(pads) != 1 or pads[0].GetAttribute() != p.PAD_ATTRIB_NPTH:
            raise ValueError(f'{ref}: expected exactly one NPTH')
        pad = pads[0]
        pos = pad.GetPosition()
        if abs(p.ToMM(pos.x) - x) > EPS_MM or abs(p.ToMM(pos.y) - y) > EPS_MM:
            raise ValueError(f'{ref}: hole at {p.ToMM(pos.x):g},{p.ToMM(pos.y):g} is not at the contract position {x:g},{y:g}')
        drill = pad.GetDrillSize()
        if abs(p.ToMM(drill.x) - DRILL_MM) > EPS_MM or abs(p.ToMM(drill.y) - DRILL_MM) > EPS_MM:
            raise ValueError(f'{ref}: drill is not Ø{DRILL_MM} mm')
        if pad.GetNetCode() != 0:
            raise ValueError(f'{ref}: mechanical hole must not carry a net')
        rows.append({'reference': ref, 'center_mm': [x, y], 'drill_mm': DRILL_MM, 'plating': 'NPTH',
                     'board_only': True, 'bom_excluded': True, 'cpl_excluded': True})
    return rows


def verify_copper_exclusion(board, p):
    """No copper item, graphic or filled polygon may enter any Ø7 exclusion on any copper layer."""
    layers = list(board.GetEnabledLayers().CuStack())
    name = p.BOARD.GetStandardLayerName
    rows = []
    for ref, (x, y) in COOLER_HOLES:
        center = p.VECTOR2I(p.FromMM(x), p.FromMM(y))
        radius = p.FromMM(KEEPOUT_MIN_RADIUS_MM)
        intruders = []

        def hit(item, label):
            for layer in layers:
                if item.IsOnLayer(layer) and item.GetEffectiveShape(layer).Collide(center, radius):
                    intruders.append(f'{label} on {name(layer)}')
        for item in board.GetTracks():
            hit(item, f'{item.GetClass()} {item.GetNetname()}')
        for item in board.Drawings():
            hit(item, f'board {item.GetClass()}')
        for fp in board.GetFootprints():
            if fp.GetReference() == ref:
                continue
            for pad in fp.Pads():
                hit(pad, f'pad {fp.GetReference()}.{pad.GetNumber()}')
            for item in fp.GraphicalItems():
                hit(item, f'{fp.GetReference()} {item.GetClass()}')
        for zone in board.Zones():
            if zone.GetIsRuleArea():
                continue
            for layer in layers:
                if zone.IsOnLayer(layer) and zone.GetFilledPolysList(layer).Collide(center, radius):
                    intruders.append(f'filled zone {zone.GetNetname()} on {name(layer)}')
        if intruders:
            raise ValueError(f'{ref}: copper inside the Ø{2 * KEEPOUT_MIN_RADIUS_MM:g} mm exclusion: {sorted(set(intruders))}')
        rows.append({'reference': ref, 'exclusion_diameter_mm': 2 * KEEPOUT_MIN_RADIUS_MM,
                     'copper_layers': [name(l) for l in layers], 'copper_items_inside': 0, 'filled_copper_inside': 0})
    return rows


def verify_gnd_detour(board, p):
    """Require the reviewed 1.0 mm F.Cu GND detour by geometry, not by UUID."""
    tracks = [t for t in board.GetTracks() if isinstance(t, p.PCB_TRACK) and not isinstance(t, (p.PCB_VIA, p.PCB_ARC))]
    rows = []
    for a, b in detour_segments():
        matches = []
        for track in tracks:
            s, e = track.GetStart(), track.GetEnd()
            ends = {(round(p.ToMM(s.x), 3), round(p.ToMM(s.y), 3)), (round(p.ToMM(e.x), 3), round(p.ToMM(e.y), 3))}
            if ends == {tuple(round(v, 3) for v in a), tuple(round(v, 3) for v in b)}:
                matches.append(track)
        if len(matches) != 1:
            raise ValueError(f'GND detour segment {a}->{b}: expected one track, found {len(matches)}')
        track = matches[0]
        if (track.GetNetname() != GND_DETOUR['net'] or track.GetLayer() != p.F_Cu
                or abs(p.ToMM(track.GetWidth()) - GND_DETOUR['width_mm']) > EPS_MM):
            raise ValueError(f'GND detour segment {a}->{b}: wrong net/layer/width')
        rows.append({'start_mm': a, 'end_mm': b, 'net': 'GND', 'layer': 'F.Cu', 'width_mm': GND_DETOUR['width_mm']})
    for old in GND_DETOUR['replaces']:
        for track in tracks:
            s, e = track.GetStart(), track.GetEnd()
            ends = {(round(p.ToMM(s.x), 3), round(p.ToMM(s.y), 3)), (round(p.ToMM(e.x), 3), round(p.ToMM(e.y), 3))}
            if ends == {tuple(old['start']), tuple(old['end'])}:
                raise ValueError(f'Replaced GND segment {old["start"]}->{old["end"]} is still present')
    return rows
