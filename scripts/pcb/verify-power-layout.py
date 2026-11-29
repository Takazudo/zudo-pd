#!/usr/bin/env python3
"""Check the renewal Board B's explicit power paths and filled thermal copper.

Run with KiCad's Python interpreter. This checks geometry, not current capacity,
thermal resistance, transient behavior, or assembly qualification.
"""
import argparse
import collections
import hashlib
import json
import math
import re
from pathlib import Path
import sys

import wx
_KICAD_APP = wx.App(False)
import pcbnew as p
from pcb_common import pcb_net_name
from board_b_layout import GROUND_CORRIDOR, GROUND_STITCHES
import board_b_cooler as cooler

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts/schgen'))
import board_b_spec as spec

EPS_MM = .001
LAYERS = (p.F_Cu, p.B_Cu)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def xy(vector):
    return (int(vector.x), int(vector.y))


def mm(point):
    return [round(p.ToMM(value), 6) for value in point]


def point(x, y):
    return p.VECTOR2I(p.FromMM(x), p.FromMM(y))


def layer_name(layer):
    return 'F.Cu' if layer == p.F_Cu else 'B.Cu'


def on_segment(pt, start, end):
    """Centerline incidence, with a 1 um numeric tolerance, including tees."""
    dx, dy = end[0] - start[0], end[1] - start[1]
    length2 = dx * dx + dy * dy
    if not length2:
        return sum((a - b) ** 2 for a, b in zip(pt, start)) <= p.FromMM(EPS_MM) ** 2
    ratio = max(0., min(1., ((pt[0] - start[0]) * dx + (pt[1] - start[1]) * dy) / length2))
    return (pt[0] - start[0] - ratio * dx) ** 2 + (pt[1] - start[1] - ratio * dy) ** 2 <= p.FromMM(EPS_MM) ** 2


def main_path(board, source, capacitor, fuse, minimum_width_mm=1.0):
    """Prove a minimum-width trace path without zones or thin sense traces.

Pad copper joins centerline vertices within that pad. Track tees and split
segments are supported. This is intentionally conservative about arbitrary
edge-only copper contact, which should be reviewed rather than silently accepted.
"""
    net = source.GetNetCode()
    require(net > 0 and capacitor.GetNetCode() == net and fuse.GetNetCode() == net,
            'Output, capacitor and PTC do not share the expected net')
    tracks, vias, nodes = [], [], set()
    for item in board.GetTracks():
        if item.GetNetCode() != net:
            continue
        if isinstance(item, p.PCB_VIA):
            diameter, drill = p.ToMM(item.GetWidth(p.F_Cu)), p.ToMM(item.GetDrill())
            if diameter < 1.0 - EPS_MM or (diameter - drill) / 2 < .25 - EPS_MM:
                continue
            if not all(item.IsOnLayer(layer) for layer in LAYERS):
                continue
            vias.append(item)
            nodes.update((*xy(item.GetPosition()), layer) for layer in LAYERS)
        elif isinstance(item, p.PCB_TRACK) and not isinstance(item, p.PCB_ARC):
            if p.ToMM(item.GetWidth()) < minimum_width_mm - EPS_MM:
                continue
            tracks.append(item)
            nodes.update(((*xy(item.GetStart()), item.GetLayer()), (*xy(item.GetEnd()), item.GetLayer())))
    required_pads = (source, capacitor, fuse)
    for pad in required_pads:
        require(pad.IsOnLayer(p.F_Cu), 'Expected front-side power terminal')
        nodes.add((*xy(pad.GetPosition()), p.F_Cu))
    # An output route may change layers through a plated socket/terminal pad.
    # Include actual same-net pad copper as graph edges, just like via annuli;
    # omitting these would reject a physically continuous wide route.
    pads=[pad for fp in board.GetFootprints() for pad in fp.Pads() if pad.GetNetCode()==net]
    for pad in pads:
        for layer in LAYERS:
            if pad.IsOnLayer(layer):nodes.add((*xy(pad.GetPosition()),layer))
    graph = collections.defaultdict(set)

    def connect(group):
        group = list(group)
        if not group:
            return
        first = group[0]
        for other in group[1:]:
            graph[first].add(other)
            graph[other].add(first)

    for track in tracks:
        connect(node for node in nodes if node[2] == track.GetLayer()
                and on_segment(node[:2], xy(track.GetStart()), xy(track.GetEnd())))
    for via in vias:
        connect((*xy(via.GetPosition()), layer) for layer in LAYERS)
    for pad in pads:
        for layer in LAYERS:
            if pad.IsOnLayer(layer):
                connect(node for node in nodes if node[2]==layer
                        and pad.HitTest(p.VECTOR2I(node[0],node[1])))
        if pad.GetAttribute()==p.PAD_ATTRIB_PTH:
            connect((*xy(pad.GetPosition()),layer) for layer in LAYERS if pad.IsOnLayer(layer))
    start = (*xy(source.GetPosition()), p.F_Cu)
    target = (*xy(fuse.GetPosition()), p.F_Cu)
    capacitor_node = (*xy(capacitor.GetPosition()), p.F_Cu)
    seen, todo = {start}, collections.deque([start])
    while todo:
        for node in sorted(graph[todo.popleft()]):
            if node not in seen:
                seen.add(node)
                todo.append(node)
    # Reachability is sufficient; the mandatory capacitor copper must be in the
    # same wide network, while the DRC verifies all other board connections.
    require(target in seen and capacitor_node in seen,
            f'No complete >={minimum_width_mm:g} mm output-to-capacitor/PTC power path')
    return {'minimum_trace_width_mm': minimum_width_mm, 'narrow_feedback_and_zones_excluded': True,
            'capacitor_and_ptc_reachable': True, 'qualifying_tracks': len(tracks),
            'qualifying_vias': len(vias)}


def ground_width_screen(polygon, policy):
    """Sample separate same-net runs; aggregate width is not one continuous plane."""
    require(policy['minimum_aggregate_mm'] >= 20 and policy['minimum_largest_mm'] >= 10,
            'Ground screening policy is weaker than the reviewed 20/10 mm thresholds')
    require(policy['x_end'] > policy['x_start'] and policy['ys'], 'Invalid ground sample range')
    result = []
    for y in policy['ys']:
        runs, start, end, active_polygon = [], None, None, None
        for index in range(round((policy['x_end']-policy['x_start'])/.5)+1):
            x = policy['x_start'] + index * .5
            matches = [i for i in range(polygon.OutlineCount()) if polygon.Contains(point(x,y),i)]
            require(len(matches)<=1, 'Ambiguous ground sample belongs to multiple polygons')
            current_polygon = matches[0] if matches else None
            # Never combine adjacent samples from different polygons as a run.
            if start is not None and current_polygon != active_polygon:
                runs.append({'x_start_mm':start,'x_end_mm':end,'width_mm':end-start,'polygon_index':active_polygon})
                start = None
            if current_polygon is not None:
                if start is None:start=x
                end=x;active_polygon=current_polygon
        if start is not None:
            runs.append({'x_start_mm':start,'x_end_mm':end,'width_mm':end-start,'polygon_index':active_polygon})
        aggregate = sum(run['width_mm'] for run in runs)
        largest = max((run['width_mm'] for run in runs), default=0)
        require(aggregate >= policy['minimum_aggregate_mm'],
                f'Back GND aggregate sampled width {aggregate:g} mm below {policy["minimum_aggregate_mm"]:g} mm at y={y}')
        require(largest >= policy['minimum_largest_mm'],
                f'Back GND largest sampled run {largest:g} mm below {policy["minimum_largest_mm"]:g} mm at y={y}')
        result.append({'y_mm':y,'aggregate_sampled_width_mm':aggregate,
                       'largest_sampled_run_mm':largest,'runs':runs})
    return result


def verify_ground_stitches(board, ground, expected_centers):
    """Prove the seven intentional plated returns without permitting via-in-paste."""
    require(len(expected_centers)==7 and len({tuple(v) for v in expected_centers})==7,
            'Expected exactly seven distinct ground stitch positions')
    vias = [item for item in board.GetTracks() if isinstance(item,p.PCB_VIA)]
    paste_pads = [(fp.GetReference()+'.'+pad.GetNumber(),pad) for fp in board.GetFootprints()
                  for pad in fp.Pads() if pad.IsOnLayer(p.F_Paste) or pad.IsOnLayer(p.B_Paste)]
    result=[]
    for x,y in expected_centers:
        center=point(x,y)
        matches=[v for v in vias if abs(v.GetPosition().x-center.x)<=p.FromMM(EPS_MM)
                 and abs(v.GetPosition().y-center.y)<=p.FromMM(EPS_MM)]
        require(len(matches)==1,f'Missing/duplicate required GND stitch at {x},{y}')
        via=matches[0]
        require(via.GetNetname()=='GND',f'Ground stitch at {x},{y} has wrong net')
        require(abs(p.ToMM(via.GetWidth(p.F_Cu))-1.0)<EPS_MM and abs(p.ToMM(via.GetDrill())-.4)<EPS_MM,
                f'Ground stitch at {x},{y} must be 1.0/0.4 mm')
        polygons=[]
        for layer in LAYERS:
            indices=[i for i in range(ground[layer].OutlineCount()) if ground[layer].Contains(center,i)]
            require(via.IsOnLayer(layer) and len(indices)==1,
                    f'Ground stitch at {x},{y} does not join a filled {layer_name(layer)} ground polygon')
            polygons.append({'layer':layer_name(layer),'polygon_index':indices[0]})
        for ref,pad in paste_pads:
            box=pad.GetBoundingBox();box.Inflate(p.FromMM(.7))
            require(not box.Contains(center),f'Ground stitch at {x},{y} enters the expanded paste-pad box of {ref}')
        result.append({'center_mm':[x,y],'net':'GND','diameter_mm':1.0,'drill_mm':.4,
                       'connected_polygons':polygons,'outside_paste_pad_boxes_plus_0_7mm':True})
    return result


def pad_contact_map(board, fps, filled, via_items):
    """Intersect each A1 pad patch with the actual connected rear fill of its regulator tab.

    Shared GND copper is reported per patch only as the connected polygon inside that
    patch; patch areas are not summed into independent heatsinks. Other-net rear copper
    under a patch is listed because the insulating pad must also cover it.
    """
    registration = cooler.CONTRACT['plate']['maximum_assembly_registration_radial']
    allowance = registration + cooler.CONTRACT['pad']['cut_tolerance'] + cooler.CONTRACT['pad']['placement_tolerance']
    width, height = cooler.CONTRACT['pad']['cut_size']
    rows = []
    for patch in cooler.CONTRACT['pad']['patches']:
        ref = patch['device']
        tab = next(pad for pad in fps[ref].Pads() if pad.GetNumber() == '6')
        def norm(net):
            return re.sub(r'[^0-9A-Za-z.+-]', '', net.replace('{slash}', '/').split('/')[-1]).upper()
        require(norm(patch['net']) == norm(tab.GetNetname()), f'{ref}: tab net {tab.GetNetname()} disagrees with patch net {patch["net"]}')
        cx, cy = patch['center']
        rect = p.SHAPE_POLY_SET()
        rect.NewOutline()
        for x, y in [(cx-width/2, cy-height/2), (cx+width/2, cy-height/2), (cx+width/2, cy+height/2), (cx-width/2, cy+height/2)]:
            rect.Append(p.FromMM(x), p.FromMM(y))
        matches = [(zone, poly) for zone, poly in filled
                   if zone.GetLayer() == p.B_Cu and zone.GetNetname() == tab.GetNetname() and poly.Contains(tab.GetPosition())]
        require(len(matches) == 1, f'{ref}: rear tab copper polygon not found')
        polygon = matches[0][1]
        index = [i for i in range(polygon.OutlineCount()) if polygon.Contains(tab.GetPosition(), i)]
        require(len(index) == 1, f'{ref}: ambiguous rear tab polygon')
        connected = polygon.UnitSet(index[0])
        inside = p.SHAPE_POLY_SET(connected)
        inside.BooleanIntersection(rect)
        area = inside.Area() / 1e12
        require(area > 150, f'{patch["id"]}: only {area:.1f} mm2 of connected rear {tab.GetNetname()} fill under the patch')
        tx, ty = mm(xy(tab.GetPosition()))
        sx, sy = mm(xy(tab.GetSize()))
        rx, ry = sx / 2 + 1.0, sy / 2 + 1.0
        array = [(tx + sign * rx, ty + delta) for sign in (-1, 1) for delta in (-3, 0, 3)]
        array += [(tx + delta, ty + sign * ry) for sign in (-1, 1) for delta in (-2.5, 0, 2.5)]
        margins = []
        for ax, ay in array:
            found = [v for v in via_items if abs(p.ToMM(v.GetPosition().x) - ax) <= EPS_MM and abs(p.ToMM(v.GetPosition().y) - ay) <= EPS_MM]
            require(len(found) == 1 and found[0].GetNetname() == tab.GetNetname(), f'{patch["id"]}: {ref} array via at {ax:g},{ay:g} missing')
            r = p.ToMM(found[0].GetWidth(p.B_Cu)) / 2
            margins.append(min(ax - r - (cx - width/2), (cx + width/2) - ax - r, ay - r - (cy - height/2), (cy + height/2) - ay - r))
        thermal = margins
        require(min(thermal) >= allowance,
                f'{patch["id"]}: thermal via annuli lack {allowance:g} mm cut/placement/registration coverage')
        others = []
        for item in board.GetTracks():
            if item.GetNetname() == tab.GetNetname() or not item.IsOnLayer(p.B_Cu):
                continue
            shape = item.GetEffectiveShape(p.B_Cu)
            if rect.Collide(shape):
                others.append({'item': 'via' if isinstance(item, p.PCB_VIA) else 'track', 'net': item.GetNetname(),
                               'center_mm': mm(xy(item.GetPosition()))})
        for zone, poly in filled:
            if zone.GetLayer() != p.B_Cu or zone.GetNetname() == tab.GetNetname():
                continue
            overlap = p.SHAPE_POLY_SET(poly)
            overlap.BooleanIntersection(rect)
            if overlap.Area() > 0:
                others.append({'item': 'filled zone', 'net': zone.GetNetname(), 'area_mm2': round(overlap.Area() / 1e12, 3)})
        rows.append({'patch': patch['id'], 'device': ref, 'center_mm': [cx, cy], 'size_mm': [width, height],
                     'tab_net': tab.GetNetname(), 'connected_rear_fill_in_patch_mm2': round(area, 3),
                     'design_screen_mm2': round(patch['connected_rear_fill_in_patch_mm2'], 3),
                     'thermal_vias_under_patch': len(thermal), 'minimum_via_annulus_margin_mm': round(min(thermal), 4),
                     'residual_after_cut_placement_registration_mm': round(min(thermal) - allowance, 4),
                     'other_net_rear_copper_under_patch': [dict(zip(('item', 'net', 'count'), (*key, n)))
                                                           for key, n in sorted(collections.Counter((o['item'], o['net']) for o in others).items())]})
    return {'status': 'PASS', 'via_annulus_allowance_mm': {'registration': registration, 'cut': cooler.CONTRACT['pad']['cut_tolerance'],
                                                           'placement': cooler.CONTRACT['pad']['placement_tolerance']}, 'patches': rows,
            'u3': 'No dedicated pad or quantified direct-cooling credit',
            'limits': ['Areas are actual native filled polygons on B.Cu containing each tab, clipped to the nominal patch rectangle.',
                       'P6 and P7 lie on the same connected GND plane; their areas are not independent heatsinks.',
                       'Soldermask/silkscreen and anodize are not credited as insulation; the reinforced pad must cover every listed conductor.']}


def verify(path, cooler_revision='a1'):
    board = p.LoadBoard(str(path))
    fps = {}
    for fp in board.GetFootprints():
        ref = fp.GetReference()
        require(ref not in fps, 'Duplicate footprint reference ' + ref)
        fps[ref] = fp
    expected_nets = {pin: pcb_net_name(net) for net, pins in spec.NETS.items() for pin in pins}

    def pad(ref, number):
        require(ref in fps, 'Missing footprint ' + ref)
        matches = [item for item in fps[ref].Pads() if item.GetNumber() == number]
        require(len(matches) == 1, f'Expected exactly one {ref}.{number} pad')
        require(matches[0].GetNetname() == expected_nets[ref + '.' + number],
                f'{ref}.{number}: incorrect net')
        return matches[0]

    # Rule areas are not filled copper: keep them out of every copper/area/return check
    # and validate the A1 cooler exclusions explicitly below.
    zones, rule_areas = cooler.split_zones(board)
    require(zones and all(zone.IsFilled() for zone in zones), 'Fill all copper zones before checking')
    filled = [(zone, zone.GetFilledPolysList(zone.GetLayer())) for zone in zones]
    for zone, polygon in filled:
        require(zone.GetLayer() in LAYERS and polygon.OutlineCount() >= 1,
                f'{zone.GetNetname()}: empty/disconnected or unsupported filled zone')
    ground = {}
    for layer in LAYERS:
        matches = [(zone, polygon) for zone, polygon in filled
                   if zone.GetNetname() == 'GND' and zone.GetLayer() == layer]
        require(len(matches) == 1, f'Expected one connected GND pour on {layer_name(layer)}')
        ground[layer] = matches[0][1]

    # Header annuli may form separate polygons on one layer. Prove their
    # interlayer connection through GND plated pads/vias to the main pours;
    # a disconnected polygon cannot pass merely because its net is named GND.
    ground_nodes = {(layer,i) for layer,poly in ground.items() for i in range(poly.OutlineCount())}
    ground_graph = collections.defaultdict(set)
    plated = [pad for fp in fps.values() for pad in fp.Pads()
              if pad.GetAttribute() == p.PAD_ATTRIB_PTH and pad.GetNetname() == 'GND']
    plated += [via for via in board.GetTracks() if isinstance(via,p.PCB_VIA) and via.GetNetname() == 'GND']
    for terminal in plated:
        pos=terminal.GetPosition()
        nodes=[(layer,i) for layer,poly in ground.items() for i in range(poly.OutlineCount())
               if terminal.IsOnLayer(layer) and poly.Contains(pos,i)]
        for a in nodes:
            ground_graph[a].update(nodes)
    start=(p.F_Cu,max(range(ground[p.F_Cu].OutlineCount()), key=lambda i:ground[p.F_Cu].COutline(i).Area()))
    connected,todo={start},[start]
    while todo:
        for node in ground_graph[todo.pop()] - connected:
            connected.add(node);todo.append(node)
    require(connected == ground_nodes,'Ground polygon lacks a plated connection to the common return plane')
    stitches = verify_ground_stitches(board,ground,GROUND_STITCHES)
    thermal, area_records = [], []
    via_items = [item for item in board.GetTracks() if isinstance(item, p.PCB_VIA)]
    for ref in ('U4', 'U6', 'U7', 'U8'):
        tab = pad(ref, '6')
        require(tab.GetLocalZoneConnection() == p.ZONE_CONNECTION_FULL,
                f'{ref}: power tab must connect fully to its pour')
        cx, cy = mm(xy(tab.GetPosition()))
        sx, sy = mm(xy(tab.GetSize()))
        rx, ry = sx / 2 + 1.0, sy / 2 + 1.0
        centers = [(cx + sign * rx, cy + delta) for sign in (-1, 1) for delta in (-3, 0, 3)]
        centers += [(cx + delta, cy + sign * ry) for sign in (-1, 1) for delta in (-2.5, 0, 2.5)]
        matching = {}
        for layer in LAYERS:
            matches = [(zone, poly) for zone, poly in filled
                       if zone.GetLayer() == layer and zone.GetNetname() == tab.GetNetname()
                       and poly.Contains(tab.GetPosition())]
            require(len(matches) == 1, f'{ref}: tab not inside its filled pour on {layer_name(layer)}')
            require(matches[0][0].GetPadConnection() == p.ZONE_CONNECTION_FULL,
                    f'{ref}: thermal pour must use full copper connections')
            polygon = matches[0][1]
            indices = [i for i in range(polygon.OutlineCount()) if polygon.Contains(tab.GetPosition(),i)]
            require(len(indices)==1,f'{ref}: ambiguous tab copper polygon')
            matching[layer] = polygon.UnitSet(indices[0])
            if ref in ('U4', 'U8'):
                area_records.append({'regulator': ref, 'layer': layer_name(layer),
                                     'net': tab.GetNetname(), 'filled_zone_area_mm2': matching[layer].Area() / 1e12,
                                     'excluded_other_polygons_mm2':(polygon.Area()-matching[layer].Area())/1e12})
        for x, y in centers:
            position = point(x, y)
            found = [via for via in via_items
                     if abs(via.GetPosition().x - position.x) <= p.FromMM(EPS_MM)
                     and abs(via.GetPosition().y - position.y) <= p.FromMM(EPS_MM)]
            require(len(found) == 1, f'{ref}: missing/duplicate thermal via at {x},{y}')
            via = found[0]
            require(via.GetNetname() == tab.GetNetname(), f'{ref}: wrong thermal-via net')
            require(abs(p.ToMM(via.GetWidth(p.F_Cu)) - 1.0) < EPS_MM
                    and abs(p.ToMM(via.GetDrill()) - .4) < EPS_MM,
                    f'{ref}: thermal via must be 1.0/0.4 mm')
            for layer in LAYERS:
                require(via.IsOnLayer(layer) and matching[layer].Contains(position),
                        f'{ref}: thermal via disconnected from {layer_name(layer)} pour')
        thermal.append({'regulator': ref, 'tab_net': tab.GetNetname(), 'thermal_vias': len(centers),
                        'tab_and_vias_in_connected_pours_both_layers': True})
    output = []
    for ref, cap, cap_pin, fuse in [('U6', 'C40', '1', 'PTC1'), ('U7', 'C41', '1', 'PTC2'), ('U8', 'C42', '2', 'PTC3')]:
        result = main_path(board, pad(ref, '5' if ref == 'U8' else '4'), pad(cap, cap_pin), pad(fuse, '1'))
        output.append({'regulator': ref, 'capacitor': cap, 'ptc': fuse, **result})
    terminal_paths=[]
    for fuse,tvs,tvs_pin,terminal,terminal_pin in [('PTC1','TVS1','1','J7','2'),('PTC2','TVS2','1','J7','1'),('PTC3','TVS3','2','J6','2')]:
        result=main_path(board,pad(fuse,'2'),pad(tvs,tvs_pin),pad(terminal,terminal_pin))
        terminal_paths.append({'ptc':fuse,'terminal':terminal+'.'+terminal_pin,**result})
    for layer,polygon in ground.items():
        require(polygon.Contains(pad('J6','1').GetPosition()),'Screw-terminal ground pad must join both filled ground planes')
    input_paths=[]
    for target,pin in [('J5','2'),('U3','1'),('U4','1'),('C39','1')]:
        result=main_path(board,pad('J5','1'),pad('C5','1'),pad(target,pin),1.5)
        input_paths.append({'source':'J5.1','input_bulk':'C5.1','destination':target+'.'+pin,**result})
    samples = ground_width_screen(ground[p.B_Cu],GROUND_CORRIDOR)
    if cooler_revision == 'a1':
        cooling = {'revision': cooler.CONTRACT['revision'], 'status': 'PASS',
                   'rule_areas': cooler.verify_rule_areas(board, p),
                   'copper_exclusion': cooler.verify_copper_exclusion(board, p),
                   'gnd_detour': cooler.verify_gnd_detour(board, p),
                   'pad_contact_map': pad_contact_map(board, fps, filled, via_items)}
    else:
        require(not rule_areas, 'Pre-A1 comparison must not contain rule areas')
        cooling = 'NOT APPLICABLE: pre-A1 baseline comparison'
    return {'board': 'board-b', 'pcb_sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
            'copper_zone_count': len(zones), 'rule_area_count': len(rule_areas), 'pd15_cooler': cooling,
            'terminal_load_paths':terminal_paths,'terminal_ground_both_planes':'PASS','pd_input_paths':input_paths,
            'status': 'PASS', 'thermal_connections': thermal, 'negative_filled_zone_areas': area_records,
            'ground_filled_zone_areas_mm2': {layer_name(layer): poly.Area() / 1e12 for layer, poly in ground.items()},
            'output_power_paths': output, 'ground_polygons_connected_through_plated_terminals':len(connected),
            'required_ground_stitches':stitches,'back_ground_segmented_samples':samples,'ground_sample_policy':GROUND_CORRIDOR,
            'assumptions': ['Thermal-via centers follow the current tab perimeter plus 1 mm placement rule.',
                            'Thermal area counts only the filled polygon containing the tab; other polygons and separate tracks/pads are excluded. Area is not thetaJA.',
                            'Copper area and connected vias do not qualify continuous current or temperature.',
                            'Power-path checks exclude zones and all traces below 1 mm; narrow sensing branches cannot satisfy them.',
                            f'Ground screen uses {GROUND_CORRIDOR} with 0.5 mm samples. Aggregate width adds separate runs across globally connected polygons; it is not a continuous corridor, current-density proof or current rating.',
                            'All seven ground stitches must join front/back filled ground and remain outside every paste-bearing copper-pad bounding box expanded by 0.7 mm; this conservatively keeps their holes away from solder paste.',
                            'Native DRC, schematic identity, manufacturing checks and electrical bench qualification remain separate.']}


def cooler_controls(path, rejects):
    """Missing, moved, undersized, wrong-layer, permissive and intruded A1 exclusions must fail."""
    def load():
        board = p.LoadBoard(str(path))
        return board, {z.GetZoneName(): z for z in board.Zones() if z.GetIsRuleArea()}
    def reshape(zone, center, radius):
        outline = zone.Outline(); outline.RemoveAllContours(); outline.NewOutline()
        for i in range(128):
            angle = 2 * math.pi * i / 128
            outline.Append(p.FromMM(center[0] + radius * math.cos(angle)), p.FromMM(center[1] + radius * math.sin(angle)))
    board, areas = load(); zone = areas['PD15_COOLER_H9']; board.Remove(zone)
    rejects('missing cooler rule area', lambda: cooler.verify_rule_areas(board, p), 'missing/extra')
    board, areas = load(); reshape(areas['PD15_COOLER_H9'], (78, 4), 3.502)
    rejects('moved cooler rule area', lambda: cooler.verify_rule_areas(board, p), 'below')
    board, areas = load(); reshape(areas['PD15_COOLER_H8'], (15, 21.5), 3.3)
    rejects('undersized cooler rule area', lambda: cooler.verify_rule_areas(board, p), 'below')
    board, areas = load(); layers = p.LSET(); layers.AddLayer(p.F_Cu); areas['PD15_COOLER_H10'].SetLayerSet(layers)
    rejects('cooler rule area missing B.Cu', lambda: cooler.verify_rule_areas(board, p), 'missing on')
    board, areas = load(); areas['PD15_COOLER_H11'].SetDoNotAllowVias(False)
    rejects('cooler rule area permits vias', lambda: cooler.verify_rule_areas(board, p), 'must forbid')
    board, areas = load(); via = p.PCB_VIA(board); via.SetPosition(point(77, 6.6)); via.SetWidth(p.FromMM(1.0)); via.SetDrill(p.FromMM(.4))
    via.SetLayerPair(p.F_Cu, p.B_Cu); via.SetNet(board.FindNet('GND')); board.Add(via)
    rejects('GND via inside H9 copper exclusion', lambda: cooler.verify_copper_exclusion(board, p), 'inside the')
    board, areas = load()
    track = next(t for t in board.GetTracks() if type(t) is p.PCB_TRACK
                 and mm(xy(t.GetStart())) in ([83.365, 3.365], [79.4, 7.33]) and mm(xy(t.GetEnd())) in ([83.365, 3.365], [79.4, 7.33]))
    board.Remove(track)
    rejects('broken GND detour', lambda: cooler.verify_gnd_detour(board, p), 'GND detour segment')
    board, areas = load(); fp = board.FindFootprintByReference('H11'); fp.SetPosition(point(98.9, 80.5))
    rejects('cooler mount at the pre-correction H11 position', lambda: cooler.verify_holes(board, p), 'not at the contract position 99.2,80.5')
    board, areas = load(); areas['PD15_COOLER_H9'].SetDoNotAllowZoneFills(False)
    p.ZONE_FILLER(board).Fill(board.Zones())
    rejects('refilled GND pour inside H9 after losing the pour restriction', lambda: cooler.verify_copper_exclusion(board, p), 'filled zone GND')
    board, areas = load(); board.FindFootprintByReference('R22').SetPosition(point(77, 6.5))
    rejects('component pad moved into the H9 exclusion', lambda: cooler.verify_copper_exclusion(board, p), 'pad R22')


def self_test(path, cooler_revision='a1'):
    """Positive current board plus independent failures; never save a mutated board."""
    positive=verify(path, cooler_revision)
    cases=[]
    def rejects(name,call,reason):
        try:call()
        except ValueError as error:
            require(reason in str(error),f'{name}: failed for an unintended reason: {error}')
            cases.append(name)
        else:raise AssertionError('Negative control accepted: '+name)
    def fixture():
        board=p.LoadBoard(str(path))
        ground={layer:next(z.GetFilledPolysList(layer) for z in board.Zones()
                          if not z.GetIsRuleArea() and z.GetLayer()==layer and z.GetNetname()=='GND') for layer in LAYERS}
        return board,ground
    def stitch(board):
        center=point(*GROUND_STITCHES[-1])
        return next(v for v in board.GetTracks() if isinstance(v,p.PCB_VIA) and xy(v.GetPosition())==xy(center))
    board,ground=fixture(); omitted=stitch(board); tracks=[v for v in board.GetTracks() if v!=omitted]
    class FilteredBoard:
        def GetTracks(self):return tracks
        def GetFootprints(self):return board.GetFootprints()
    rejects('missing new ground stitch',lambda:verify_ground_stitches(FilteredBoard(),ground,GROUND_STITCHES),'Missing/duplicate')
    board,ground=fixture();stitch(board).SetNet(board.FindNet('ATT'))
    rejects('wrong ground stitch net',lambda:verify_ground_stitches(board,ground,GROUND_STITCHES),'wrong net')
    board,ground=fixture();stitch(board).SetDrill(p.FromMM(.3))
    rejects('wrong ground stitch drill',lambda:verify_ground_stitches(board,ground,GROUND_STITCHES),'1.0/0.4')
    # This rejected design candidate lies inside ground copper but beside L3's
    # paste aperture; connectivity alone must not allow the stitching via.
    board,ground=fixture();via=p.PCB_VIA(board);via.SetPosition(point(52,62));via.SetWidth(p.FromMM(1));via.SetDrill(p.FromMM(.4))
    via.SetLayerPair(p.F_Cu,p.B_Cu);via.SetNet(board.FindNet('GND'));board.Add(via)
    centers=[*GROUND_STITCHES[:-1],(52,62)]
    rejects('ground stitch overlaps paste-pad keepout',lambda:verify_ground_stitches(board,ground,centers),'expanded paste-pad box')
    def polygons(intervals):
        shape=p.SHAPE_POLY_SET()
        for left,right in intervals:
            shape.NewOutline()
            # Put grid samples strictly inside the synthetic polygons so the
            # tests do not depend on KiCad's boundary-containment convention.
            for x,y in [(left-.01,50),(right+.01,50),(right+.01,70),(left-.01,70)]:shape.Append(p.FromMM(x),p.FromMM(y))
        return shape
    policy={**GROUND_CORRIDOR,'x_start':0,'x_end':30}
    ground_width_screen(polygons([(0,10),(12,22)]),policy)
    rejects('aggregate width below 20 mm with a sufficient single run',
            lambda:ground_width_screen(polygons([(0,19)]),policy),'aggregate sampled width')
    rejects('largest run below 10 mm despite sufficient aggregate width',
            lambda:ground_width_screen(polygons([(0,8),(9,17),(18,26)]),policy),'largest sampled run')
    board,ground=fixture()
    pads={f.GetReference()+'.'+pad.GetNumber():pad for f in board.GetFootprints() for pad in f.Pads()}
    pads['J6.2'].SetAttribute(p.PAD_ATTRIB_NPTH)
    pads['J6.2'].SetNet(board.FindNet('-12V rail'))
    rejects('unplated terminal cannot bridge copper layers',
            lambda:main_path(board,pads['PTC3.2'],pads['TVS3.2'],pads['J6.2']),'No complete >=1 mm')
    board,ground=fixture()
    pads={f.GetReference()+'.'+pad.GetNumber():pad for f in board.GetFootprints() for pad in f.Pads()}
    for track in board.GetTracks():
        if isinstance(track,p.PCB_TRACK) and not isinstance(track,p.PCB_VIA) and track.GetNetname()=='+15V INPUT':
            track.SetWidth(p.FromMM(1.0))
    rejects('narrowed PD input feed',
            lambda:main_path(board,pads['J5.1'],pads['C5.1'],pads['U3.1'],1.5),'No complete >=1.5 mm')
    if cooler_revision == 'a1':
        cooler_controls(path, rejects)
    require(hashlib.sha256(path.read_bytes()).hexdigest()==positive['pcb_sha256'],'Source PCB changed during self-test')
    return {'status':'PASS','pcb_sha256':positive['pcb_sha256'],'positive_cases':2,'negative_controls':cases,
            'pcb_and_project_files_not_written':True}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('pcb', type=Path)
    parser.add_argument('--output', type=Path, help='Write the check report as JSON')
    parser.add_argument('--self-test',action='store_true',help='Check the supplied board, then exercise ground-screen and cooler negative controls without saving it')
    parser.add_argument('--cooler',choices=('a1','none'),default='a1',
                        help='PD15-Cooler-A1 exclusions are required on current Board B; "none" only for pre-A1 baseline comparison')
    args = parser.parse_args()
    result = self_test(args.pcb.resolve(), args.cooler) if args.self_test else verify(args.pcb.resolve(), args.cooler)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
