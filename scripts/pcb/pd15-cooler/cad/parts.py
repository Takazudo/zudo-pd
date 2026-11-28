"""Exact solid CAD for the PD15-Cooler-A1 plate and custom PEEK parts.

Plate machining frame: Xcad = X - 8, Ycad = 84 - Y (contract plate bounds), z = 0..3,
with the +Z face at z = 3 being the PCB-facing pad/stop contact face. The stop,
front washer and alignment gauge use their own local datums (axis on Z).
Exports are individual parts only, never a populated PCB assembly.
"""
import math
import re
import tempfile
from pathlib import Path

import cadquery as cq
import ezdxf

from cooler_common import GENERATION_DATE_JST

STEP_TIMESTAMP = GENERATION_DATE_JST + 'T00:00:00'


def _normalize_step(raw, name):
    text = raw.decode('utf-8')
    # OCCT writes the wall-clock time and the temporary path into FILE_NAME.
    text, n = re.subn(r"FILE_NAME\('[^']*','[^']*'", f"FILE_NAME('{name}','{STEP_TIMESTAMP}'", text, count=1)
    if n != 1:
        raise ValueError('STEP FILE_NAME header not found')
    return text.encode('utf-8')


def export_step(shape, path):
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp) / 'part.step'
        cq.exporters.export(shape, str(t))
        Path(path).write_bytes(_normalize_step(t.read_bytes(), Path(path).name))


def export_stl(shape, path, tolerance, angular):
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp) / 'part.stl'
        cq.exporters.export(shape, str(t), tolerance=tolerance, angularTolerance=angular)
        Path(path).write_bytes(t.read_bytes())


def _cq_rr(contract, bounds, radius, height):
    x0, y0, x1, y1 = bounds
    cx, cy = contract.to_cad((x0 + x1) / 2, (y0 + y1) / 2)
    return cq.Workplane('XY').center(cx, cy).rect(x1 - x0, y1 - y0).extrude(height).edges('|Z').fillet(radius)


def _cq_hole(contract, xy, diameter, height):
    x, y = contract.to_cad(*xy)
    return cq.Workplane('XY').center(x, y).circle(diameter / 2).extrude(height)


def build_plate(contract):
    p = contract.plate
    t = p['thickness']
    s = _cq_rr(contract, p['bounds'], p['corner_radius'], t)
    for r in p['through_reliefs']:
        if r['kind'] == 'roundrect':
            s = s.cut(_cq_rr(contract, r['bounds'], r['radius'], t))
        else:
            s = s.cut(_cq_hole(contract, r['center'], 2 * r['radius'], t))
    for h in contract.holes:
        s = s.cut(_cq_hole(contract, h['xy'], p['mount_hole_diameter'], t))
    for h in p['gap_witness_holes']:
        s = s.cut(_cq_hole(contract, h['xy'], h['diameter'], t))
    assert s.val().isValid() and len(s.solids().vals()) == 1
    return s


def build_stop(contract):
    s = contract.mount['custom_stop']
    flange = cq.Workplane('XY').circle(s['flange_od'] / 2).circle(s['bore'] / 2).extrude(s['height'])
    pilot = cq.Workplane('XY').circle(s['pilot_od'] / 2).circle(s['bore'] / 2).extrude(-s['pilot_length'])
    cs = flange.union(pilot)
    assert cs.val().isValid() and len(cs.solids().vals()) == 1
    return cs


def build_front_washer(contract):
    fw = contract.mount['front_washer']
    w = cq.Workplane('XY').circle(fw['od'] / 2).circle(fw['bore'] / 2).extrude(fw['thickness'])
    assert w.val().isValid() and len(w.solids().vals()) == 1
    return w


def build_gauge(contract):
    a = contract.mount['alignment_tool']
    tool = cq.Workplane('XY').circle(a['handle_od'] / 2).extrude(a['handle_length'])
    tool = tool.union(cq.Workplane('XY').circle(a['plate_pilot_od'] / 2).extrude(-a['plate_pilot_length']))
    tool = tool.union(cq.Workplane('XY').workplane(offset=-a['plate_pilot_length'])
                      .circle(a['stop_tip_od'] / 2).extrude(-a['stop_tip_length']))
    assert tool.val().isValid() and len(tool.solids().vals()) == 1
    return tool


def export_plate_dxf(contract, plate, path):
    """Analytic line/arc profile of the contact plane in the CNC datum, units mm."""
    ezdxf.options.write_fixed_meta_data_for_testing = True
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp) / 'plate.dxf'
        cq.exporters.export(plate.faces('>Z'), str(t))
        doc = ezdxf.readfile(t)
    circles = [e for e in doc.modelspace() if e.dxftype() == 'CIRCLE']
    r_mount = contract.plate['mount_hole_diameter'] / 2
    targets = [contract.to_cad(*h['xy']) for h in contract.holes]
    mounts = sorted(((e.dxf.center.x, e.dxf.center.y) for e in circles if abs(e.dxf.radius - r_mount) < 1e-7))
    if len(mounts) != len(targets):
        raise ValueError('DXF mount circles not found')
    # CadQuery may re-centre an exported face; restore the explicit machining datum.
    dx = sorted(targets)[0][0] - mounts[0][0]
    dy = sorted(targets)[0][1] - mounts[0][1]
    if abs(dx) > 1e-9 or abs(dy) > 1e-9:
        for e in doc.modelspace():
            e.translate(dx, dy, 0)
    circles = [e for e in doc.modelspace() if e.dxftype() == 'CIRCLE']
    for target in targets:
        if not any(abs(e.dxf.radius - r_mount) < 1e-7 and math.dist((e.dxf.center.x, e.dxf.center.y), target) < 1e-7 for e in circles):
            raise ValueError(f'DXF mount circle missing at {target}')
    doc.units = 4
    doc.saveas(path)
    return {'translation_applied_mm': [round(dx, 9), round(dy, 9)], 'mount_circles_verified': len(targets)}


def export_pad_map_dxf(contract, path):
    ezdxf.options.write_fixed_meta_data_for_testing = True
    doc = ezdxf.new('R2010')
    doc.units = 4
    ms = doc.modelspace()
    doc.layers.add('PAD_CUT')
    doc.layers.add('IDENTIFICATION')
    for p in contract.pad['patches']:
        pts = [contract.to_cad(x, y) for x, y in list(contract.patch_poly(p).exterior.coords)[:-1]]
        ms.add_lwpolyline(pts, close=True, dxfattribs={'layer': 'PAD_CUT'})
        cx, cy = contract.to_cad(*p['center'])
        ms.add_text(f"{p['id']} {p['device']}", height=1.8, dxfattribs={'layer': 'IDENTIFICATION'}).set_placement(
            (cx, cy), align=ezdxf.enums.TextEntityAlignment.MIDDLE_CENTER)
    doc.saveas(path)


def export_all(contract, cad_dir):
    cad_dir = Path(cad_dir)
    plate = build_plate(contract)
    parts = {'PD15-plate-A1': plate, 'PD15-CS-A1': build_stop(contract),
             'PD15-FW-A1': build_front_washer(contract), 'PD15-AG-A1': build_gauge(contract)}
    for name, shape in parts.items():
        export_step(shape, cad_dir / f'{name}.step')
    export_stl(plate, cad_dir / 'PD15-plate-A1.stl', .01, .03)
    export_stl(parts['PD15-CS-A1'], cad_dir / 'PD15-CS-A1.stl', .005, .05)
    dxf = export_plate_dxf(contract, plate, cad_dir / 'PD15-plate-A1.dxf')
    export_pad_map_dxf(contract, cad_dir / 'PD15-pad-contact-map-A1.dxf')
    check = {'plate_volume_mm3': plate.val().Volume(), 'plate_dxf': dxf, 'parts': {}}
    for name, shape in parts.items():
        re_ = cq.importers.importStep(str(cad_dir / f'{name}.step')).val()
        bb = re_.BoundingBox()
        check['parts'][name] = {'reimport_valid': re_.isValid(), 'solids': len(cq.Workplane().add(re_).solids().vals()),
                                'volume_mm3': round(re_.Volume(), 6),
                                'volume_difference_vs_built_mm3': round(re_.Volume() - shape.val().Volume(), 9),
                                'bounds_mm': [round(v, 6) + 0.0 for v in (bb.xmin, bb.ymin, bb.zmin, bb.xmax, bb.ymax, bb.zmax)]}
        assert re_.isValid() and abs(re_.Volume() - shape.val().Volume()) < 1e-4
    top = plate.faces('>Z').val()
    check['plate_contact_face'] = {'z_mm': round(top.Center().z, 9), 'normal': [round(v, 9) + 0.0 for v in top.normalAt().toTuple()]}
    return check
