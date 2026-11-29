"""PD20-only B20 cooler mounts (PD20-Cooler-A1).

The canonical definition is boards/board-b20-draft/cooling/mechanical.json. This
module is opt-in and never reads or changes the PD15 cooler helper
(scripts/pcb/board_b_cooler.py) or the shared Board B mounting constants.

PD20-Cooler-A1 adds no hole: it shares the existing B20 corner support holes
H4-H7 and adds one Ø7 mm copper rule area per hole on all four copper layers.

Pure-Python helpers work without pcbnew; the pcbnew helpers take the imported
pcbnew module as an argument so importing this file never starts KiCad.
"""
import json
import math
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
CONTRACT_PATH = ROOT / 'boards/board-b20-draft/cooling/mechanical.json'
CONTRACT = json.loads(CONTRACT_PATH.read_text())
B20_CONTRACT_PATH = ROOT / 'boards/board-b20-draft/mechanical.json'

assert CONTRACT['product'] == 'PD20' and CONTRACT['revision'] == 'PD20-Cooler-A1', 'Not the PD20 cooler contract'
MOUNTS = [(m['ref'], tuple(m['xy'])) for m in CONTRACT['mounts']]
MOUNT_REFS = {ref for ref, _ in MOUNTS}
SUPPORT_FOOTPRINT = 'zudo-pd:MountingHole_HC11_3mm'
HOLE_MM = CONTRACT['pcb']['hole_diameter']
KEEPOUT = CONTRACT['copper_keepout']
KEEPOUT_PREFIX = KEEPOUT['rule_area_name_prefix']
KEEPOUT_LAYERS = KEEPOUT['layers']
KEEPOUT_MIN_RADIUS_MM = CONTRACT['pcb']['keepout_diameter'] / 2
REMOVED_VIAS = CONTRACT['removed_vias']
EPS_MM = .001

assert MOUNT_REFS == {'H4', 'H5', 'H6', 'H7'}, 'Unreviewed PD20 cooler mount set'
assert KEEPOUT_LAYERS == ['F.Cu', 'In1.Cu', 'In2.Cu', 'B.Cu'], 'PD20 exclusions must cover all four copper layers'
assert KEEPOUT['minimum_inscribed_radius_mm'] >= KEEPOUT_MIN_RADIUS_MM


def _check_support_positions():
    b20 = json.loads(B20_CONTRACT_PATH.read_text())
    placements = b20['corner_supports']['placements']
    for ref, xy in MOUNTS:
        if tuple(placements[ref]) != xy:
            raise AssertionError(f'{ref} differs from the B20 corner-support contract')


_check_support_positions()


def keepout_points(center):
    """Circumscribed regular polygon; its minimum radius stays >= 3.5 mm."""
    count, radius = KEEPOUT['polygon_vertices'], KEEPOUT['polygon_circumradius_mm']
    assert radius * math.cos(math.pi / count) >= KEEPOUT_MIN_RADIUS_MM - 1e-9
    x, y = center
    return [(round(x + radius * math.cos(2 * math.pi * i / count), 6),
             round(y + radius * math.sin(2 * math.pi * i / count), 6)) for i in range(count)]


def rule_area_name(ref):
    return KEEPOUT_PREFIX + ref


# ---- pcbnew helpers -------------------------------------------------------

def layer_ids(p, names=None):
    table = {'F.Cu': p.F_Cu, 'In1.Cu': p.In1_Cu, 'In2.Cu': p.In2_Cu, 'B.Cu': p.B_Cu}
    return [table[name] for name in (names or KEEPOUT_LAYERS)]


def add_rule_areas(board, p, layers=None):
    """Add one PD20_COOLER_<ref> copper rule area per shared mount on the given layers (default: all four)."""
    existing = {z.GetZoneName() for z in board.Zones()}
    clash = existing & {rule_area_name(ref) for ref in MOUNT_REFS}
    if clash:
        raise ValueError('PD20 cooler rule areas already present: ' + ', '.join(sorted(clash)))
    for ref, (x, y) in MOUNTS:
        zone = p.ZONE(board)
        # Stable identity so two fresh applies save byte-identical boards (KiCad orders zones by UUID).
        zone.m_Uuid.Clone(p.KIID(str(uuid.uuid5(uuid.NAMESPACE_URL, 'zudo-pd/pd20-cooler-a1/' + rule_area_name(ref)))))
        zone.SetIsRuleArea(True)
        zone.SetZoneName(rule_area_name(ref))
        lset = p.LSET()
        for layer in layer_ids(p, layers):
            lset.AddLayer(layer)
        zone.SetLayerSet(lset)
        zone.SetDoNotAllowTracks(True)
        zone.SetDoNotAllowVias(True)
        zone.SetDoNotAllowPads(False)
        zone.SetDoNotAllowZoneFills(True)
        zone.SetDoNotAllowFootprints(False)
        outline = zone.Outline()
        outline.NewOutline()
        for px, py in keepout_points((x, y)):
            outline.Append(p.FromMM(px), p.FromMM(py))
        board.Add(zone)


def matching_removed_vias(board, p):
    """Return the native vias named by the contract, matched by position/net/size/drill."""
    found = []
    for spec in REMOVED_VIAS['vias']:
        hits = []
        for item in board.GetTracks():
            if not isinstance(item, p.PCB_VIA):
                continue
            pos = item.GetPosition()
            if (abs(p.ToMM(pos.x) - spec['at'][0]) <= EPS_MM and abs(p.ToMM(pos.y) - spec['at'][1]) <= EPS_MM
                    and item.GetNetname() == REMOVED_VIAS['net']
                    and abs(p.ToMM(item.GetWidth(p.F_Cu)) - spec['size']) <= EPS_MM
                    and abs(p.ToMM(item.GetDrillValue()) - spec['drill']) <= EPS_MM):
                hits.append(item)
        found.append((spec, hits))
    return found


def verify_support_roles(board, p):
    """H4-H7 keep the HC-11 footprint, Ø3.0 NPTH, no net and their contract positions."""
    fps = {fp.GetReference(): fp for fp in board.GetFootprints()}
    rows = []
    for ref, (x, y) in MOUNTS:
        fp = fps.get(ref)
        if fp is None or fp.GetFPIDAsString() != SUPPORT_FOOTPRINT:
            raise ValueError(f'{ref}: shared support footprint changed or missing')
        pads = list(fp.Pads())
        if len(pads) != 1 or pads[0].GetAttribute() != p.PAD_ATTRIB_NPTH:
            raise ValueError(f'{ref}: expected exactly one NPTH')
        pad = pads[0]
        pos = pad.GetPosition()
        if abs(p.ToMM(pos.x) - x) > EPS_MM or abs(p.ToMM(pos.y) - y) > EPS_MM:
            raise ValueError(f'{ref}: moved from the contract position {x:g},{y:g}')
        drill = pad.GetDrillSize()
        if abs(p.ToMM(drill.x) - HOLE_MM) > EPS_MM or abs(p.ToMM(drill.y) - HOLE_MM) > EPS_MM:
            raise ValueError(f'{ref}: drill is not Ø{HOLE_MM} mm')
        if pad.GetNetCode() != 0:
            raise ValueError(f'{ref}: mechanical hole must not carry a net')
        rows.append({'reference': ref, 'center_mm': [x, y], 'drill_mm': HOLE_MM, 'plating': 'NPTH', 'footprint': SUPPORT_FOOTPRINT})
    return rows


def verify_rule_areas(board, p):
    """Require exactly the four reviewed PD20 cooler exclusions on every enabled copper layer."""
    copper_layers = list(board.GetEnabledLayers().CuStack())
    if len(copper_layers) != 4:
        raise ValueError(f'B20 must have four copper layers, found {len(copper_layers)}')
    by_name = {}
    for zone in board.Zones():
        if not zone.GetIsRuleArea() or not zone.GetZoneName().startswith(KEEPOUT_PREFIX):
            continue
        name = zone.GetZoneName()
        if name in by_name:
            raise ValueError(f'Duplicate PD20 cooler rule area {name}')
        by_name[name] = zone
    expected = {rule_area_name(ref): xy for ref, xy in MOUNTS}
    if set(by_name) != set(expected):
        raise ValueError(f'PD20 cooler rule areas missing/extra: missing={sorted(set(expected) - set(by_name))} '
                         f'extra={sorted(set(by_name) - set(expected))}')
    rows = []
    for name, (x, y) in sorted(expected.items()):
        zone = by_name[name]
        missing_layers = [p.BOARD.GetStandardLayerName(layer) for layer in copper_layers if not zone.IsOnLayer(layer)]
        if missing_layers:
            raise ValueError(f'{name}: copper exclusion missing on {missing_layers}')
        if not (zone.GetDoNotAllowTracks() and zone.GetDoNotAllowVias() and zone.GetDoNotAllowZoneFills()):
            raise ValueError(f'{name}: rule area must forbid tracks, vias and copper pours')
        outline = zone.Outline()
        if outline.OutlineCount() != 1:
            raise ValueError(f'{name}: expected one outline')
        chain = outline.COutline(0)
        center = p.VECTOR2I(p.FromMM(x), p.FromMM(y))
        if not outline.Contains(center):
            raise ValueError(f'{name}: rule area does not contain its hole centre')
        minimum = min(p.ToMM(int(chain.Segment(i).Distance(center))) for i in range(chain.SegmentCount()))
        if minimum < KEEPOUT_MIN_RADIUS_MM - EPS_MM:
            raise ValueError(f'{name}: copper exclusion radius {minimum:.4f} mm below {KEEPOUT_MIN_RADIUS_MM} mm')
        rows.append({'rule_area': name, 'center_mm': [x, y], 'vertices': chain.PointCount(),
                     'minimum_boundary_radius_mm': round(minimum, 4),
                     'layers': [p.BOARD.GetStandardLayerName(layer) for layer in copper_layers],
                     'forbids': ['tracks', 'vias', 'copper pours'],
                     'pads': 'allowed natively; every copper pad is excluded by verify_copper_exclusion'})
    return rows


def verify_copper_exclusion(board, p):
    """No copper pad, track, via, graphic or filled polygon may enter any Ø7 exclusion on any copper layer."""
    layers = list(board.GetEnabledLayers().CuStack())
    name = p.BOARD.GetStandardLayerName
    rows = []
    for ref, (x, y) in MOUNTS:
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
            for pad in fp.Pads():
                if pad.GetAttribute() == p.PAD_ATTRIB_NPTH:
                    # An NPTH has no copper; its own hole is the fastener bore.
                    continue
                hit(pad, f'pad {fp.GetReference()}.{pad.GetNumber()}')
            for item in fp.GraphicalItems():
                hit(item, f'{fp.GetReference()} {item.GetClass()}')
            for field in fp.GetFields():
                if field.IsVisible():
                    hit(field, f'{fp.GetReference()} field {field.GetName()}')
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


def verify_removed_vias(board, p):
    rows = []
    for spec, hits in matching_removed_vias(board, p):
        if hits:
            raise ValueError(f'Removed GND via at {spec["at"]} is still present')
        rows.append({'at_mm': spec['at'], 'net': REMOVED_VIAS['net'], 'present': False})
    return rows
