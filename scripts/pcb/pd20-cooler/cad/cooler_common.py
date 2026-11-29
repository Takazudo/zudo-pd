"""Shared contract access and plate/patch geometry for the PD20-Cooler-A1 generators.

Every dimension is read from boards/board-b20-draft/cooling/mechanical.json; nothing
here re-declares a contract value. PD15 files are never read.
"""
import hashlib
import json
from pathlib import Path

from shapely.geometry import Point, box

ROOT = Path(__file__).resolve().parents[4]
DEFAULT_CONTRACT = ROOT / 'boards/board-b20-draft/cooling/mechanical.json'
DEFAULT_B20 = ROOT / 'boards/board-b20-draft/board-b20-draft.kicad_pcb'
DEFAULT_BOARD_P = ROOT / 'boards/board-p/board-p.kicad_pcb'
DEFAULT_B20_CONTRACT = ROOT / 'boards/board-b20-draft/mechanical.json'
DEFAULT_THERMAL = ROOT / 'boards/board-b20-draft/thermal-check.json'
DEFAULT_LEG_SPEC = ROOT / '3dp-files/pd20-corner-support/spec.json'
DEFAULT_OUTPUT = ROOT / 'manufacturing/pd20-cooler'
GENERATION_DATE_JST = '2026-11-29'
ALUMINIUM_DENSITY_G_CM3 = 2.70
QUAD_SEGS = 64


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def rel(path):
    path = Path(path).resolve()
    try:
        return path.relative_to(ROOT).as_posix()
    except ValueError:
        return path.as_posix()


def fmt(value, digits=3):
    """Compact decimal text without binary-float tails (15 -> '15', 10.799999 -> '10.8')."""
    text = f'{value:.{digits}f}'.rstrip('0').rstrip('.')
    return '0' if text in ('-0', '') else text


class Contract:
    def __init__(self, path=DEFAULT_CONTRACT):
        self.path = Path(path)
        self.data = json.loads(self.path.read_text())
        self.sha256 = sha256(self.path)
        d = self.data
        if d.get('product') != 'PD20' or d.get('revision') != 'PD20-Cooler-A1':
            raise ValueError(f'{self.path} is not the PD20-Cooler-A1 contract')
        self.revision = d['revision']
        self.pcb = d['pcb']
        self.holes = d['mounts']
        self.plate = d['plate']
        self.pad = d['pad']
        self.mount = d['mount']
        self.stack = d['installed_stack_mm']
        self.thermal = d['thermal_screen']
        self.keepout = d['copper_keepout']
        self.compression = d['compression_model']
        self.board_w = self.pcb['width']
        self.bounds = self.pcb['bounds']
        x0, _, _, y1 = self.plate['bounds']
        # CNC datum: plate lower-left corner in PCB front view (Xcad = X - x0, Ycad = y1 - Y).
        self.cad_origin = (x0, y1)

    def to_cad(self, x, y):
        return (x - self.cad_origin[0], self.cad_origin[1] - y)

    def mirror_x(self, x):
        return self.board_w - x

    def rr(self, bounds, radius):
        x0, y0, x1, y1 = bounds
        return box(x0 + radius, y0 + radius, x1 - radius, y1 - radius).buffer(radius, quad_segs=QUAD_SEGS)

    def relief_geom(self, relief):
        if relief['kind'] == 'roundrect':
            return self.rr(relief['bounds'], relief['radius'])
        if relief['kind'] == 'circle':
            return Point(relief['center']).buffer(relief['radius'], quad_segs=QUAD_SEGS)
        raise ValueError(f"Unknown relief kind {relief['kind']!r}")

    def outline_geom(self):
        return self.rr(self.plate['bounds'], self.plate['corner_radius'])

    def plate_geom(self, mounts=True, witness=True, reliefs=True):
        q = self.outline_geom()
        if reliefs:
            for r in self.plate['through_reliefs']:
                q = q.difference(self.relief_geom(r))
        if mounts:
            for h in self.holes:
                q = q.difference(Point(h['xy']).buffer(self.plate['mount_hole_diameter'] / 2, quad_segs=QUAD_SEGS))
        if witness:
            for h in self.plate['gap_witness_holes']:
                q = q.difference(Point(h['xy']).buffer(h['diameter'] / 2, quad_segs=QUAD_SEGS))
        assert q.geom_type == 'Polygon' and q.is_valid, 'plate profile must be one valid polygon'
        return q

    def patch_poly(self, patch):
        x, y = patch['center']
        w, h = self.pad['cut_size']
        return box(x - w / 2, y - h / 2, x + w / 2, y + h / 2)

    def hole(self, ref):
        return next(h for h in self.holes if h['ref'] == ref)

    def device_ref(self, patch):
        return patch['device'].split()[0]
