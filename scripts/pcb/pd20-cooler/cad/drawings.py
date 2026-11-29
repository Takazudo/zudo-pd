"""Review drawings (SVG + PNG) and CSV tables for PD20-Cooler-A1.

Overlays, the pad map and the mount-site survey are drawn from the parsed saved B20
(native filled copper, pads, tracks, vias, rule areas, courtyards, rear silkscreen)
and the Board P r3 outline. Plate, patch, relief and hardware geometry come from the
PD20 contract only.
"""
import csv
import io

import matplotlib

matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import Circle, PathPatch, Polygon as MPolygon, Rectangle  # noqa: E402
from matplotlib.path import Path as MPath  # noqa: E402
from shapely.geometry import Polygon, box  # noqa: E402

from cooler_common import GENERATION_DATE_JST, fmt  # noqa: E402
from pcb_geometry import footprint, layer_fills, on_layer, polygons  # noqa: E402
from screens import EXISTING_HEAD_DIAMETER_MM, courtyard_polygons  # noqa: E402

PNG_DPI = 120
COL = {'ink': '#183142', 'muted': '#546876', 'plate': '#07868c', 'cooler': '#743bd4', 'bp': '#2f62a8',
       'leg': '#2e7d32', 'gnd': '#5f9b8f', 'neg': '#d79855', 'other': '#8aa1b1', 'hot': '#d65b35',
       'bg': '#f6f8fa', 'board': '#eef5ef', 'pad': '#c3a86d', 'pth': '#a18656', 'bad': '#c62828', 'peek': '#e9d6a8',
       'steel': '#b7bfc6'}

matplotlib.rcParams.update({'svg.hashsalt': 'PD20-Cooler-A1', 'svg.fonttype': 'path', 'font.family': 'DejaVu Sans',
                            'path.simplify': False})

COORD_FRONT = 'PCB front view: origin top-left, X right, Y down (mm); B20 outline x 0..110, y -10..85'
COORD_REAR = 'MIRRORED installed rear view: X_display = 110 - X_pcb, Y down (mm)'
STATUS_NOTE = 'Design files for fabrication review. Not physically qualified. Native KiCad verification is recorded separately.'


class Ctx:
    def __init__(self, contract, board, board_p, bp_outline, patches, screen, leg, survey, compression):
        self.c, self.board, self.bp, self.bp_outline = contract, board, board_p, bp_outline
        self.patches, self.screen, self.leg, self.survey, self.compression = patches, screen, leg, survey, compression

    def stamp(self):
        return (f"{self.c.revision} | {GENERATION_DATE_JST} JST | contract {self.c.sha256[:12]} | "
                f"B20 PCB {self.board['sha256'][:12]} | Board P r3 PCB {self.bp['sha256'][:12]}")


def title_block(fig, ctx, coord, note=STATUS_NOTE):
    fig.text(.02, .038, ctx.stamp(), fontsize=8.5, color=COL['ink'], fontweight='bold')
    fig.text(.02, .018, f'Coordinates: {coord}.  {note}', fontsize=8, color=COL['muted'])


def headline(fig, title, subtitle):
    fig.text(.02, .962, title, fontsize=18, fontweight='bold', color=COL['ink'], va='top')
    fig.text(.02, .918, subtitle, fontsize=10, color=COL['muted'], va='top')


def save(fig, out_dir, name, dpi=PNG_DPI):
    svg = io.BytesIO()
    fig.savefig(svg, format='svg', facecolor=fig.get_facecolor(), metadata={'Date': None})
    (out_dir / f'{name}.svg').write_bytes(svg.getvalue())
    png = io.BytesIO()
    fig.savefig(png, format='png', dpi=dpi, facecolor=fig.get_facecolor(), metadata={'Software': None})
    (out_dir / f'{name}.png').write_bytes(png.getvalue())
    plt.close(fig)
    return [out_dir / f'{name}.svg', out_dir / f'{name}.png']


def plot_poly(ax, geom, fc='none', ec='black', alpha=1.0, lw=.5, z=1, tx=lambda x: x, ls='-', hatch=None):
    for g in polygons(geom):
        verts, codes = [], []
        for ring in [g.exterior, *g.interiors]:
            coords = list(ring.coords)
            verts.extend((tx(x), y) for x, y in coords)
            codes.extend([MPath.MOVETO] + [MPath.LINETO] * (len(coords) - 2) + [MPath.CLOSEPOLY])
        ax.add_patch(PathPatch(MPath(verts, codes), facecolor=fc, edgecolor=ec, alpha=alpha, lw=lw, zorder=z, ls=ls,
                               hatch=hatch))


def net_color(net):
    if net == 'GND':
        return COL['gnd']
    if net == 'M12_RAW':
        return COL['neg']
    return COL['other']


def board_axes(fig, rect, mirror):
    ax = fig.add_axes(rect)
    ax.set_facecolor('white')
    ax.set_aspect('equal')
    ax.set_xlim(-6, 116)
    ax.set_ylim(91, -16)
    ax.set_xticks(np.arange(0, 111, 10))
    ax.set_yticks(np.arange(-10, 86, 10))
    ax.grid(color='#e8edf0', lw=.5, zorder=0)
    ax.tick_params(labelsize=8, colors=COL['muted'])
    ax.set_xlabel('X_display = 110 - X_pcb (mm)' if mirror else 'X_pcb (mm)', fontsize=9)
    ax.set_ylabel('Y_pcb (mm)', fontsize=9)
    return ax


def draw_copper(ax, ctx, side, mirror, components):
    b, c = ctx.board, ctx.c
    tx = (lambda x: c.board_w - x) if mirror else (lambda x: x)
    plot_poly(ax, b['edge'], fc=COL['board'], ec='#344d42', lw=1.1, z=1, tx=tx)
    for net, g in layer_fills(b, side):
        plot_poly(ax, g, fc=net_color(net), ec='none', alpha=.30, z=2, tx=tx)
    for t in b['tracks']:
        if t['layer'] == side:
            plot_poly(ax, t['geom'], fc='#486b72', ec='none', alpha=.55, z=3, tx=tx)
    for p in b['pads']:
        through = p['type'] == 'thru_hole'
        if p['type'] == 'np_thru_hole' or (not through and not on_layer(p['layers'], side)):
            continue
        plot_poly(ax, p['geom'], fc=COL['pth'] if through else COL['pad'], ec='#7d693e', lw=.25, alpha=.85, z=4, tx=tx)
        if through and p['drill']:
            ax.add_patch(Circle((tx(p['position'][0]), p['position'][1]), p['drill'] / 2, fc='white', ec='#5c5138', lw=.3, zorder=5))
    for v in b['vias']:
        x, y = v['position']
        ax.add_patch(Circle((tx(x), y), v['size'] / 2, fc='#c3ad7c', ec='#4f686d', lw=.25, zorder=4))
        ax.add_patch(Circle((tx(x), y), v['drill'] / 2, fc='white', ec='none', zorder=5))
    if components:
        hot = {c.device_ref(p) for p in c.pad['patches']} | {'D1', 'D3'}
        for f in b['footprints']:
            if f['ref'].startswith(('H', 'TP')) or f['ref'] == 'P1' or not f['courtyard_bbox'] or f['layer'] != side:
                continue
            is_hot = f['ref'] in hot
            plot_poly(ax, box(*f['courtyard_bbox']), fc='#fff1e0' if is_hot else '#e2e7e7', ec='#475560',
                      alpha=.80 if is_hot else .55, lw=.5, z=6, tx=tx)
            x, y = f['position']
            ax.text(tx(x), y, f['ref'], ha='center', va='center', fontsize=7.5 if is_hot else 4.8,
                    fontweight='bold' if is_hot else 'normal', color=COL['ink'], zorder=7)


def draw_rear_silk(ax, ctx, tx):
    for t in ctx.board['texts']:
        if t['layer'] == 'B.SilkS':
            plot_poly(ax, t['geom'], fc='none', ec='#6b7780', lw=.4, ls=':', z=5, tx=tx)
            x, y = t['position']
            ax.text(tx(x), y, t['text'], ha='center', va='center', fontsize=5.5, color='#3d4850', zorder=6)


HOLE_LABEL_OFFSET = {'H1': (5.5, 0), 'H2': (5.5, 0), 'H3': (0, -6.3), 'H4': (-5.5, 6.0), 'H5': (6.0, -5.0),
                     'H6': (-6.0, -5.0), 'H7': (5.5, 6.0)}


def draw_holes(ax, ctx, mirror, side):
    c, b = ctx.c, ctx.board
    tx = (lambda x: c.board_w - x) if mirror else (lambda x: x)
    label_box = {'facecolor': 'white', 'edgecolor': 'none', 'alpha': .9, 'pad': 1.0}
    for ref in ('H1', 'H2', 'H3'):
        f = footprint(b, ref)
        x, y = f['position']
        drill = next(p['drill'] for p in f['pads'] if p['type'] == 'np_thru_hole')
        ax.add_patch(Circle((tx(x), y), EXISTING_HEAD_DIAMETER_MM / 2, fill=False, ec=COL['bp'], ls=':', lw=.8, zorder=9))
        ax.add_patch(Circle((tx(x), y), drill / 2, fc=COL['bp'], ec='white', lw=.4, alpha=.85, zorder=10))
        dx, dy = HOLE_LABEL_OFFSET[ref]
        ax.text(tx(x) + (dx if not mirror else -dx), y + dy, ref, ha='center', va='center', fontsize=8, fontweight='bold',
                color=COL['bp'], zorder=15, bbox=label_box)
    for h in c.holes:
        x, y = h['xy']
        zone = next(z for z in b['zones'] if z['rule_area'] and z['name'] == c.keepout['rule_area_name_prefix'] + h['ref'])
        plot_poly(ax, Polygon(zone['outline'][0]), fc='white', ec=COL['cooler'], ls='--', lw=.9, alpha=.9, z=9, tx=tx)
        env = c.pcb['front_support_envelope_diameter'] if side == 'F.Cu' else c.pcb['rear_stop_envelope_diameter']
        ax.add_patch(Circle((tx(x), y), env / 2, fill=False, ec=COL['leg'] if side == 'F.Cu' else COL['cooler'], lw=.7, zorder=10))
        ax.add_patch(Circle((tx(x), y), c.pcb['hole_diameter'] / 2, fc=COL['cooler'], ec='white', lw=.5, zorder=11))
        dx, dy = HOLE_LABEL_OFFSET[h['ref']]
        ax.text(tx(x) + (dx if not mirror else -dx), y + dy, h['ref'], ha='center', va='center', fontsize=9, fontweight='bold',
                color=COL['cooler'], zorder=15, bbox=label_box)


RELIEF_LABEL_AT = {'R1': (5.2, 25.5), 'R2': (37.2, 33.0), 'R3': (28.0, 20.0), 'R4': (41.4, 66.6), 'R5': (81.5, 66.6), 'R6': (78.0, 16.6)}


def draw_plate_features(ax, ctx, mirror, filled):
    c = ctx.c
    tx = (lambda x: c.board_w - x) if mirror else (lambda x: x)
    plate = c.plate_geom()
    if filled:
        plot_poly(ax, plate, fc='#45bbc2', ec=COL['plate'], alpha=.14, lw=1.4, z=7, tx=tx)
    else:
        plot_poly(ax, plate, fc='none', ec=COL['plate'], lw=1.2, z=8, tx=tx)
    for r in c.plate['through_reliefs']:
        x, y = RELIEF_LABEL_AT[r['id']]
        ax.text(tx(x), y, r['id'], ha='center', va='center', fontsize=7.5, fontweight='bold', color=COL['plate'], zorder=14,
                bbox={'facecolor': 'white', 'edgecolor': COL['plate'], 'lw': .5, 'pad': .8, 'alpha': .9})
    for w in c.plate['gap_witness_holes']:
        x, y = w['xy']
        ax.add_patch(Circle((tx(x), y), w['diameter'] / 2, fc='white', ec=COL['plate'], lw=.9, zorder=12))
        ax.plot([tx(x) - .9, tx(x) + .9], [y, y], color=COL['plate'], lw=.5, zorder=13)
        ax.plot([tx(x), tx(x)], [y - .9, y + .9], color=COL['plate'], lw=.5, zorder=13)
        ax.text(tx(x), y - 2.6, w['id'], ha='center', va='center', fontsize=6.5, color=COL['plate'], fontweight='bold', zorder=14,
                bbox={'facecolor': 'white', 'edgecolor': 'none', 'pad': .4, 'alpha': .85})
    for p in c.pad['patches']:
        plot_poly(ax, c.patch_poly(p), fc=COL['hot'] if filled else 'none', ec='#a94427', alpha=.28 if filled else 1,
                  lw=1.1, ls='-' if filled else '--', z=8, tx=tx)
        x, y = p['center']
        ax.text(tx(x), y + 6.0, f"{p['id']} / {c.device_ref(p)}", fontsize=8, fontweight='bold', ha='center', va='center',
                color='#7d331e', zorder=14, bbox={'facecolor': 'white', 'edgecolor': 'none', 'pad': .6, 'alpha': .85})


def draw_board_p(ax, ctx, mirror):
    tx = (lambda x: ctx.c.board_w - x) if mirror else (lambda x: x)
    plot_poly(ax, ctx.bp_outline, fc='#698bbb', ec=COL['bp'], alpha=.10, lw=1.3, ls='-.', z=8, tx=tx)
    x0, y0, x1, y1 = ctx.bp_outline.bounds
    left = min(tx(x0), tx(x1))
    ax.text(left + 1, y1 - 1.2, 'Board P r3 projection (below B20 in service)', fontsize=7, color=COL['bp'], ha='left', zorder=14,
            bbox={'facecolor': 'white', 'edgecolor': 'none', 'pad': .5, 'alpha': .8})


def legend(ax, extra, c=None):
    w, h = (c.pad['cut_size'] if c else (0, 0))
    handles = [
        Line2D([], [], color=COL['cooler'], marker='o', ls='--', ms=7,
               label='H4-H7 shared support + cooler mount: existing Ø3.0 NPTH,\nPD20_COOLER_* Ø7 all-layer rule area (dashed)'),
        Line2D([], [], color=COL['bp'], marker='o', ls=':', ms=6, label='H1-H3 Board P r3 stack holes (Ø6 head envelope)'),
        Line2D([], [], color=COL['plate'], lw=1.4, label=f"Plate outline with reliefs R1-R{len(c.plate['through_reliefs']) if c else ''}"),
        Line2D([], [], color=COL['plate'], marker='o', mfc='white', ls='none', ms=6, label='W1/W3/W5 plate-only gap witness holes'),
        Line2D([], [], color='#a94427', lw=1.2, label=f'Pad patches P1/P3 ({fmt(w)} x {fmt(h)})'),
        Line2D([], [], color=COL['bp'], lw=1.2, ls='-.', label='Board P r3 outline projection'),
        MPolygon([[0, 0]], fc=COL['gnd'], alpha=.5, label='Filled copper: GND'),
        MPolygon([[0, 0]], fc=COL['neg'], alpha=.5, label='Filled copper: M12_RAW (inverter)'),
    ] + extra
    ax.legend(handles=handles, loc='upper left', bbox_to_anchor=(1.01, 1.0), fontsize=7.5, frameon=True, borderaxespad=0,
              labelspacing=1.0, handlelength=2.2)


def overlays(ctx, out):
    c = ctx.c
    files = []
    fig = plt.figure(figsize=(15, 11))
    fig.patch.set_facecolor(COL['bg'])
    headline(fig, 'Front / component face - shared corner mounts on the final B20',
             'Actual F.Cu native fills, tracks, pads, vias and front courtyards. The plate, patches and witness holes are on the '
             'rear (dashed here for registration). Green circles: Ø7 support-pole envelope at H4-H7.')
    ax = board_axes(fig, [.05, .09, .70, .80], False)
    draw_copper(ax, ctx, 'F.Cu', False, True)
    draw_board_p(ax, ctx, False)
    draw_plate_features(ax, ctx, False, False)
    draw_holes(ax, ctx, False, 'F.Cu')
    legend(ax, [Line2D([], [], color=COL['leg'], lw=.8, label='Ø7 printed-support pole envelope (front)')], c)
    fig.text(.765, .30, 'No hole is added. H4-H7 keep their Ø3.0 NPTH,\nHC-11 footprint and positions; each gets an\n'
             'all-layer Ø7 copper void and carries the\nplate through the support screw.\n\n'
             'Five GND stitching vias inside the H5/H6\nvoids are removed; nothing else moves.',
             fontsize=8.5, color=COL['ink'], va='top')
    title_block(fig, ctx, COORD_FRONT)
    files += save(fig, out, '01-front-overlay')

    fig = plt.figure(figsize=(15, 11))
    fig.patch.set_facecolor(COL['bg'])
    headline(fig, 'Installed rear view - MIRRORED (X_display = 110 - X_pcb)',
             'Viewed from the exposed rear in service. Actual B.Cu native fills, tracks, pads, vias and B.SilkS text. '
             'Use the unmirrored tables for machining.')
    ax = board_axes(fig, [.05, .09, .70, .80], True)
    draw_copper(ax, ctx, 'B.Cu', True, False)
    draw_rear_silk(ax, ctx, lambda x: c.board_w - x)
    draw_board_p(ax, ctx, True)
    draw_plate_features(ax, ctx, True, True)
    draw_holes(ax, ctx, True, 'B.Cu')
    ax.text(.985, .985, 'MIRRORED', transform=ax.transAxes, ha='right', va='top', fontsize=13, fontweight='bold',
            color=COL['hot'], zorder=20, bbox={'facecolor': 'white', 'edgecolor': COL['hot'], 'pad': 3})
    legend(ax, [Line2D([], [], color=COL['cooler'], lw=.7, label='Ø6 PEEK stop on the rear face')], c)
    fig.text(.765, .30, 'Single floating aluminium plate;\ntwo separate insulating pad patches.\n\n'
             'U2 (+5 V) gets no pad and no direct\ncooling credit.\n\nRepeat covered output legends on the\nexposed plate face.',
             fontsize=8.5, color=COL['ink'], va='top')
    title_block(fig, ctx, COORD_REAR)
    files += save(fig, out, '02-rear-overlay')
    return files


def dim(ax, a, b, text, color='#334f60', fs=7.5):
    a, b = np.array(a, float), np.array(b, float)
    ax.annotate('', xy=b, xytext=a, arrowprops={'arrowstyle': '<->', 'lw': .7, 'color': color, 'shrinkA': 0, 'shrinkB': 0})
    mid = (a + b) / 2
    box_style = {'facecolor': 'white', 'edgecolor': 'none', 'pad': .6}
    if abs(a[1] - b[1]) < 1e-9:
        up = -0.8 if ax.yaxis_inverted() else 0.15
        ax.text(mid[0], mid[1] + up, text, fontsize=fs, color=color, ha='center', va='bottom', bbox=box_style)
    else:
        ax.text(mid[0] + 0.25, mid[1], text, fontsize=fs, color=color, ha='left', va='center', rotation=90, bbox=box_style)


PLATE_RELIEF_LABEL_AT = {'R1': (5.0, 39.0), 'R2': (37.2, 31.0), 'R3': (31.0, 24.8), 'R4': (41.4, 72.8), 'R5': (81.5, 72.8), 'R6': (78.0, 11.0)}


def plate_drawing(ctx, out):
    c = ctx.c
    p = c.plate
    fig = plt.figure(figsize=(16, 11))
    fig.patch.set_facecolor(COL['bg'])
    x0, y0, x1, y1 = p['bounds']
    headline(fig, 'PD20-plate-A1 - dimensioned plate (contact-face projection)',
             f"B20 front-view coordinates. CNC/DXF datum at PCB ({fmt(x0)}, {fmt(y1)}): Xcad = X - {fmt(x0)}, "
             f"Ycad = {fmt(y1)} - Y, +Ycad up. STEP +Z face (z = {fmt(p['thickness'])}) is the PCB-facing contact face.")
    ax = fig.add_axes([.04, .09, .62, .80])
    ax.set_aspect('equal')
    ax.set_xlim(-4, 114)
    ax.set_ylim(95, -17)
    ax.set_facecolor('white')
    ax.tick_params(labelsize=8, colors=COL['muted'])
    ax.set_xlabel('X_pcb (mm)', fontsize=9)
    ax.set_ylabel('Y_pcb (mm)', fontsize=9)
    plot_poly(ax, ctx.board['edge'], fc='none', ec='#b8c4c9', lw=.8, ls=':', z=1)
    plot_poly(ax, c.plate_geom(), fc='#e7edef', ec='#273b48', lw=1.3, z=2)
    for h in c.holes:
        x, y = h['xy']
        ax.plot([x - 2.2, x + 2.2], [y, y], color=COL['cooler'], lw=.5, zorder=4)
        ax.plot([x, x], [y - 2.2, y + 2.2], color=COL['cooler'], lw=.5, zorder=4)
        cx, cy = c.to_cad(x, y)
        right = x > 90
        ax.text(x - 4 if right else x + 4, y + (5 if y < 0 else -5), f"{h['ref']}  Ø{fmt(p['mount_hole_diameter'], 2)} THRU\nCNC ({fmt(cx)}, {fmt(cy)})",
                ha='right' if right else 'left', va='center', fontsize=7.5, color=COL['cooler'], zorder=6,
                bbox={'facecolor': 'white', 'edgecolor': 'none', 'pad': .5, 'alpha': .9})
    for r in p['through_reliefs']:
        x, y = PLATE_RELIEF_LABEL_AT[r['id']]
        ax.text(x, y, r['id'], fontsize=8.5, fontweight='bold', ha='center', va='center', color=COL['ink'], zorder=6)
    for patch in c.pad['patches']:
        plot_poly(ax, c.patch_poly(patch), fc='none', ec=COL['hot'], lw=.8, ls='--', z=4)
        x, y = patch['center']
        ax.text(x, y + 5, f"{patch['id']} contact area\n{fmt(c.pad['cut_size'][0])} x {fmt(c.pad['cut_size'][1])}",
                ha='center', va='center', fontsize=7.5, color=COL['hot'], zorder=6)
    for w in p['gap_witness_holes']:
        x, y = w['xy']
        ax.text(x + 2, y - 2, f"{w['id']} Ø{fmt(w['diameter'])}", fontsize=7, color=COL['plate'], zorder=6)
    dim(ax, (x0, -13.5), (x1, -13.5), f'{x1 - x0:.2f} overall')
    dim(ax, (112, y0), (112, y1), f'{y1 - y0:.2f} overall')
    ax.annotate('CNC datum (0,0)', xy=(x0, y1), xytext=(x0 + 6, 92), fontsize=7.5, color=COL['ink'],
                arrowprops={'arrowstyle': '->', 'lw': .6})
    ax.text(70, 55, f"6061-T6 | {p['thickness']:.2f} ±{p['thickness_tolerance']:.2f} thick\n"
            f"Outline R{fmt(p['corner_radius'])}; profile ±{p['profile_tolerance']:.2f}; edge break {p['edge_break']:.1f}\n"
            f"Contact + stop seats: Ra ≤{fmt(p['contact_surface_Ra_um_max'])} µm, flatness {p['contact_and_stop_flatness']:.2f}\n"
            f"Overall flatness {p['overall_flatness']:.2f}; mount holes true position Ø{p['hole_true_position_diameter']:.2f}",
            fontsize=8, ha='center', va='center', color=COL['ink'], zorder=6,
            bbox={'facecolor': 'white', 'edgecolor': '#cdd7dc', 'pad': 4})
    tx = .685
    y = .875
    mono = {'fontsize': 8.5, 'family': 'DejaVu Sans Mono', 'color': COL['ink']}
    fig.text(tx, y, 'MOUNT HOLES (plate; shared with H4-H7)', fontsize=10.5, fontweight='bold', color=COL['plate'])
    y -= .03
    fig.text(tx, y, f"{'Ref':<5}{'PCB X':>8}{'PCB Y':>8}{'CNC X':>9}{'CNC Y':>9}", **mono)
    for h in c.holes:
        y -= .024
        cx, cy = c.to_cad(*h['xy'])
        fig.text(tx, y, f"{h['ref']:<5}{h['xy'][0]:>8.3f}{h['xy'][1]:>8.3f}{cx:>9.3f}{cy:>9.3f}", **mono)
    y -= .03
    fig.text(tx, y, f"Ø{p['mount_hole_diameter']:.2f} +{p['mount_hole_tolerance_plus']:.2f}/-{p['mount_hole_tolerance_minus']:.2f} THRU, all four",
             fontsize=8.5, color=COL['ink'])
    y -= .045
    fig.text(tx, y, 'WITNESS HOLES (plate only)', fontsize=10.5, fontweight='bold', color=COL['plate'])
    for w in p['gap_witness_holes']:
        y -= .024
        cx, cy = c.to_cad(*w['xy'])
        fig.text(tx, y, f"{w['id']:<5}{w['xy'][0]:>8.3f}{w['xy'][1]:>8.3f}{cx:>9.3f}{cy:>9.3f}  Ø{fmt(w['diameter'])}", **mono)
    y -= .045
    fig.text(tx, y, 'THROUGH RELIEFS (PCB coordinates)', fontsize=10.5, fontweight='bold', color=COL['plate'])
    for r in p['through_reliefs']:
        y -= .024
        if r['kind'] == 'circle':
            spec = f"circle c=({fmt(r['center'][0])}, {fmt(r['center'][1])}) R{fmt(r['radius'])}"
        else:
            b = r['bounds']
            spec = f"X {fmt(b[0])}..{fmt(b[2])}  Y {fmt(b[1])}..{fmt(b[3])}  R{fmt(r['radius'])}"
        fig.text(tx, y, f"{r['id']}  {spec}", fontsize=8.2, family='DejaVu Sans Mono', color=COL['ink'])
    y -= .024
    fig.text(tx, y, 'R1 is clipped by the plate profile; R2 and R3 merge.', fontsize=8, color=COL['muted'])
    y -= .045
    fig.text(tx, y, 'FINISH', fontsize=10.5, fontweight='bold', color=COL['plate'])
    y -= .012
    fig.text(tx, y, 'Black anodize after machining. Mask the two pad\ncontact areas (+0.5 mm per edge) and the four stop\n'
             'seats on the +Z contact face. No finish is credited\nas insulation. All dimensions after finish.\n'
             'Use the DXF/STEP for the analytic profile;\ndo not scale this sheet.', fontsize=8.5, color=COL['ink'], va='top', linespacing=1.4)
    x0p, _, _, y1p = p['bounds']
    title_block(fig, ctx, f'PCB front view (X right, Y down); CNC Xcad = X - {fmt(x0p)}, Ycad = {fmt(y1p)} - Y, +Ycad up; '
                f'plate STEP +Z/z={fmt(p["thickness"])} = PCB-facing contact face')
    return save(fig, out, '03-dimensioned-plate')


def short_net(net):
    return (net or 'no net').split('/')[-1]


def unrelated_summary(row):
    groups = {}
    for u in row['unrelated_conductors_under_patch']:
        g = groups.setdefault(short_net(u['net']), {'kinds': {}, 'area': 0.0})
        kind = u['kind'].replace('B.Cu ', '')
        g['kinds'][kind] = g['kinds'].get(kind, 0) + 1
        g['area'] += u['area_mm2']
    lines = []
    for net in sorted(groups):
        g = groups[net]
        kinds = ', '.join(f"{n} {k}{'s' if n > 1 else ''}" for k, n in sorted(g['kinds'].items()))
        lines.append(f"{net}: {kinds}, {g['area']:.2f} mm²")
    return lines


def pad_map(ctx, out):
    c, b = ctx.c, ctx.board
    fig = plt.figure(figsize=(16, 9))
    fig.patch.set_facecolor(COL['bg'])
    headline(fig, 'Pad contact map - rear copper under each patch (unmirrored front coordinates)',
             'Actual native B.Cu fills of the final B20. Strong fill = same-net copper connected to the device thermal holes, '
             'inside the patch. Red = unrelated conductor under the patch.')
    plate = c.plate_geom()
    fills = layer_fills(b, 'B.Cu')
    slots = [(.04, .12), (.455, .12)]
    for (ax_x, ax_y), row in zip(slots, ctx.patches):
        ax = fig.add_axes([ax_x, ax_y, .25, .70])
        ax.set_aspect('equal')
        poly = row['_geom']['patch']
        x0, y0, x1, y1 = poly.bounds
        m = 3.0
        ax.set_xlim(x0 - m, x1 + m)
        ax.set_ylim(y1 + m, y0 - m)
        ax.set_facecolor('white')
        ax.tick_params(labelsize=7, colors=COL['muted'])
        view = box(x0 - m, y0 - m, x1 + m, y1 + m)
        plot_poly(ax, b['edge'].intersection(view), fc=COL['board'], ec='none', z=1)
        for net, g in fills:
            plot_poly(ax, g.intersection(view), fc=net_color(net), ec='none', alpha=.22, z=2)
        for t in b['tracks']:
            if t['layer'] == 'B.Cu' and t['geom'].intersects(view):
                plot_poly(ax, t['geom'].intersection(view), fc='#486b72', ec='none', alpha=.35, z=3)
        for p in b['pads']:
            if p['type'] != 'np_thru_hole' and on_layer(p['layers'], 'B.Cu') and p['geom'].intersects(view):
                plot_poly(ax, p['geom'], fc=COL['pth'], ec='#7d693e', lw=.3, alpha=.8, z=4)
        plot_poly(ax, row['_geom']['connected'], fc=net_color(row['net']), ec='#2b3f44', lw=.4, alpha=.95, z=5)
        for g in row['_geom']['unrelated']:
            plot_poly(ax, g, fc=COL['bad'], ec='#7f1010', lw=.4, alpha=.85, z=6)
        edges = plate.boundary.intersection(view)
        for seg in getattr(edges, 'geoms', [edges]):
            if not seg.is_empty:
                xs, ys = seg.xy
                ax.plot(xs, ys, color=COL['plate'], lw=1.2, zorder=8)
        for h in row['_geom']['holes']:
            x, y = h['position']
            ax.add_patch(Circle((x, y), max(h['size']) / 2, fc='white', ec=COL['ink'], lw=.6, zorder=9))
        for v in b['vias']:
            if v['geom'].intersects(view):
                x, y = v['position']
                bad = v['net'] != row['net'] and v['geom'].intersects(poly)
                ax.add_patch(Circle((x, y), v['size'] / 2, fc=COL['bad'] if bad else '#c3ad7c', ec='#4f686d', lw=.3, zorder=8))
        plot_poly(ax, poly, fc='none', ec=COL['hot'], lw=1.8, z=11)
        ax.set_title(f"{row['patch']} / {row['device']}  -  {short_net(row['net'])}", fontsize=11, fontweight='bold',
                     color=COL['ink'], loc='left')
        nx, ny = ax_x + .265, ax_y + .70
        fig.text(nx, ny, f"{row['description']}\n\nConnected rear fill in patch\n{row['connected_rear_fill_in_patch_mm2']:.2f} mm²\n"
                 f"Device thermal holes: {row['device_thermal_holes']}\n"
                 f"Plate edge / witness land: {row['nominal_plate_edge_or_witness_land_mm']:.2f} mm\n"
                 f"Hole land cover after {c.plate['maximum_assembly_registration_radial']:.2f} reg.: "
                 f"{row['thermal_hole_land_coverage_after_registration_mm']:.3f} mm",
                 fontsize=8, color=COL['ink'], va='top', linespacing=1.4, wrap=True)
        lines = ['Unrelated conductors under patch', '(pad insulates them; excluded', 'from the thermal area):']
        lines += ['  ' + t for t in unrelated_summary(row)] or ['  none']
        fig.text(nx, ny - .30, '\n'.join(lines[:22]), fontsize=7.4, color=COL['bad'] if row['unrelated_conductors_under_patch'] else COL['ink'],
                 va='top', linespacing=1.3)
    fig.text(.875, .82, 'KEY', fontsize=10, fontweight='bold', color=COL['ink'])
    key = [(COL['gnd'], 'GND connected fill'), (COL['neg'], 'M12_RAW connected fill'), (COL['bad'], 'unrelated conductor'),
           ('white', 'device thermal hole'), (COL['hot'], f"patch {fmt(c.pad['cut_size'][0])} x {fmt(c.pad['cut_size'][1])} outline"), (COL['plate'], 'plate edge / witness hole')]
    for i, (col, text) in enumerate(key):
        yy = .785 - i * .035
        fig.patches.append(Rectangle((.875, yy), .011, .02, transform=fig.transFigure, fc=col, ec=COL['ink'], lw=.5))
        fig.text(.891, yy + .003, text, fontsize=7.5, color=COL['ink'])
    fig.text(.875, .53, 'Fill areas come from the saved\nnative fill; refresh after any\nrefill. Rear ink thickness is part\n'
             'of the measured contact gap.\n\nM12_RAW is the inverter IC ground\n(about -12 V to GND); the pad, not\n'
             'soldermask, insulates it from\nthe floating plate.', fontsize=7.5, color=COL['muted'], va='top', linespacing=1.4)
    title_block(fig, ctx, COORD_FRONT + '; rear copper seen through the board (not mirrored)')
    return save(fig, out, '04-pad-contact-map', dpi=100)


def _rect(ax, x, y, w, h, fc, ec='#2d4653', lw=.7, z=2, hatch=None):
    ax.add_patch(Rectangle((x, y), w, h, facecolor=fc, edgecolor=ec, lw=lw, zorder=z, hatch=hatch))


def section(ctx, out):
    c = ctx.c
    m, s, st, sup = c.mount, c.mount['custom_stop'], c.stack, c.mount['support']
    rear = st['b20_rear']
    fig = plt.figure(figsize=(14, 9))
    fig.patch.set_facecolor(COL['bg'])
    headline(fig, 'Corner clamp stack (section through H4-H7)',
             'Contract thicknesses; local z = 0 at the PCB rear, rear/up positive. Installed heights (support seat = 0) in brackets.')
    ax = fig.add_axes([.04, .10, .52, .76])
    ax.set_aspect('equal')
    ax.set_xlim(-8.5, 10.5)
    ax.set_ylim(-9.5, 8.0)
    ax.axis('off')
    t = c.pcb['thickness']
    z = lambda installed: installed - rear  # noqa: E731
    pole = ctx.leg['pole']['diameter_mm'] if ctx.leg else 7.0
    _rect(ax, -pole / 2, -t - 6.4, pole, 6.4, '#cfe3d0', ec=COL['leg'])
    bore0 = z(st['support_bore_floor'])
    _rect(ax, -1.5, bore0, 3.0, -t - bore0, 'white', ec=COL['leg'], lw=.4, z=3)
    _rect(ax, -8, -t, 16, t, '#d8b97b')
    _rect(ax, -c.pcb['hole_diameter'] / 2, -t, c.pcb['hole_diameter'], t, COL['bg'], lw=.4)
    _rect(ax, -s['od'] / 2, 0, s['od'], s['height'], COL['peek'], z=3)
    plate0, plate1 = z(st['plate'][0]), z(st['plate'][1])
    _rect(ax, -8, plate0, 16, plate1 - plate0, '#95afb8')
    _rect(ax, -c.plate['mount_hole_diameter'] / 2, plate0, c.plate['mount_hole_diameter'], plate1 - plate0, COL['bg'], lw=.4)
    w0, w1 = z(st['washer'][0]), z(st['washer'][1])
    _rect(ax, -m['washer_od'] / 2, w0, m['washer_od'], w1 - w0, COL['steel'], z=4)
    h0, h1 = z(st['screw_head'][0]), z(st['screw_head'][1])
    _rect(ax, -m['screw_head_diameter'] / 2, h0, m['screw_head_diameter'], h1 - h0, COL['steel'], z=4)
    s0, s1 = z(st['screw_shaft'][0]), z(st['screw_shaft'][1])
    _rect(ax, -1.5, s0, 3.0, s1 - s0, COL['steel'], z=5)
    _rect(ax, 4.6, 0, 3.0, plate0, '#e78860', z=3)
    ax.text(6.1, plate0 / 2, 'pad\n(nearest\npatch)', ha='center', va='center', fontsize=6, color='white', zorder=4)
    ticks = [('screw head top', h1), ('washer / head', w1), ('plate rear face', plate1), ('plate contact face', plate0),
             ('PCB rear', 0.0), ('PCB front = support seat', -t), ('screw tip', s0), ('support bore floor', bore0)]
    for label, zz in ticks:
        ax.plot([7.9, 8.3], [zz, zz], color=COL['muted'], lw=.6)
        ax.text(8.5, zz, f'{zz:+.2f} [{zz + rear:.2f}]  {label}', fontsize=7, va='center', color=COL['ink'])
    ax.text(-8, -9.2, 'FRONT / components DOWN; printed support pole below', fontsize=8.5, color=COL['ink'])
    ax.text(-8, 7.5, 'REAR / UP in service', fontsize=9, color=COL['ink'])
    fig.text(.635, .84, 'TOP TO BOTTOM', fontsize=11, fontweight='bold', color=COL['plate'])
    lines = [
        ('Screw (metal)', m['screw'].split(' (')[0]),
        ('Washer (metal)', f"{m['washer']}: Ø{fmt(m['washer_od'])} / Ø{fmt(m['washer_id'])} x {fmt(m['washer_thickness'])}"),
        ('Aluminium plate', f"{c.plate['thickness']:.2f} mm; Ø{fmt(c.plate['mount_hole_diameter'])} passage; FLOATING"),
        ('Positive stop', f"{s['part']}: PEEK Ø{fmt(s['od'])} / Ø{fmt(s['bore'])} x {s['height']:.2f}"),
        ('B20', f"{fmt(t)} mm nominal; existing Ø{fmt(c.pcb['hole_diameter'])} NPTH; Ø{fmt(c.pcb['keepout_diameter'])} copper void on F/In1/In2/B"),
        ('Corner support', f"printed leg, {fmt(sup['seat_height'])} mm seat, {fmt(sup['blind_bore_depth'])} mm blind M3 bore"),
    ]
    y = .79
    for title, desc in lines:
        fig.text(.635, y, title, fontsize=10, fontweight='bold', color=COL['ink'])
        fig.text(.635, y - .026, desc, fontsize=8.4, color=COL['muted'])
        y -= .072
    fig.text(.635, y - .005, f"Nominal screw insertion {fmt(sup['nominal_insertion'])} mm; tip to bore floor {fmt(sup['nominal_tip_to_floor'])} mm.\n"
             f"Pad {c.pad['product']}, {c.pad['nominal_thickness']} mm free; installed gap\n"
             f"{c.pad['installed_gap_min']:.2f}-{c.pad['installed_gap_max']:.2f} mm measured at the witness holes.",
             fontsize=8.6, color=COL['ink'], va='top')
    fig.text(.04, .065, 'The stop sets the corner gap; interior pad gaps follow PCB bow and must be measured. The metal screw touches only the '
             'floating plate, the copper-free hole wall and the insulating support.', fontsize=9, color=COL['ink'])
    title_block(fig, ctx, 'section z: 0 = PCB rear, + toward the plate; [installed z] per contract installed_stack_mm')
    return save(fig, out, '05-clamp-section')


def custom_parts(ctx, out):
    c = ctx.c
    s, m = c.mount['custom_stop'], c.mount
    fig = plt.figure(figsize=(14, 9))
    fig.patch.set_facecolor(COL['bg'])
    headline(fig, 'Custom insulating stop and standard hardware',
             'All dimensions mm. The stop is natural / unfilled PEEK, machined. Do not substitute printed, carbon-filled, antistatic or metal stops.')
    fig.text(.04, .845, f"{s['part']} | 4 per height, matched sets {', '.join(f'{v:.2f}' for v in s['selectable_heights'])} mm", fontsize=13, fontweight='bold', color=COL['plate'])
    ax = fig.add_axes([.04, .38, .40, .44])
    ax.set_aspect('equal')
    ax.axis('off')
    ax.set_xlim(-5.5, 7.5)
    ax.set_ylim(-3.5, 4.8)
    r, br = s['od'] / 2, s['bore'] / 2
    ax.add_patch(Rectangle((-r, 0), 2 * r, s['height'], fc=COL['peek'], ec=COL['ink'], lw=1))
    ax.add_patch(Rectangle((-br, 0), 2 * br, s['height'], fc=COL['bg'], ec=COL['ink'], lw=1))
    dim(ax, (-r, 2.6), (r, 2.6), f"Ø{s['od']:.2f} ±{s['general_diameter_tolerance']:.2f}", fs=8)
    dim(ax, (4.0, 0), (4.0, s['height']), f"{s['height']:.2f} ±{s['height_tolerance']:.2f}", fs=8)
    ax.text(0, -1.4, f"Height set {' / '.join(f'{v:.2f}' for v in s['selectable_heights'])} (choose from measured W1/W3 gap)\n"
            f"Bore Ø{s['bore']:.2f} ±{s['general_diameter_tolerance']:.2f} THRU (clears the M3 screw)\n"
            f"Face parallelism {s['face_parallelism']:.2f}; matched-set height spread ≤{s['matched_set_height_spread_max']:.2f}\n"
            'Edge break ≤0.05; remove all burrs', ha='center', fontsize=8.5, color=COL['ink'])
    ax.text(0, 3.9, 'z = 0 seats on the B20 rear inside the Ø7 copper void;\nz = height carries the plate contact face',
            ha='center', fontsize=8, color=COL['muted'])
    fig.text(.52, .845, 'STANDARD AND OTHER PARTS PER MOUNT', fontsize=13, fontweight='bold', color=COL['plate'])
    rows = [('Screw', m['screw'].split(' (')[0]), ('Washer', m['washer']),
            ('Corner support', f"{m['support']['design']} (seat {fmt(m['support']['seat_height'])} mm)"),
            ('Status', 'ISO dimensions are standard nominal values, not retained sources. Confirm against the purchased parts.')]
    y = .79
    for k, v in rows:
        fig.text(.52, y, k, fontsize=10, fontweight='bold', color=COL['ink'])
        fig.text(.52, y - .028, v, fontsize=8.6, color=COL['muted'], wrap=True)
        y -= .08
    fig.text(.04, .20, 'Why PEEK: the stop is the only part bearing on the PCB rear. It sits inside the all-layer copper void, so its\n'
             'insulation is not required for the screw; PEEK keeps the plate-to-board contact non-conductive and repeatable.\n'
             'Inspect for creep after thermal cycling; the stop height, not torque, sets the corner gap.', fontsize=9.5, color=COL['ink'])
    title_block(fig, ctx, 'stop on its own local datum, axis = Z (STEP file)')
    return save(fig, out, '06-custom-parts')


def stack_exploded(ctx, out):
    c = ctx.c
    st, m = c.stack, c.mount
    s = m['custom_stop']
    leg = ctx.leg
    fig = plt.figure(figsize=(16, 11))
    fig.patch.set_facecolor(COL['bg'])
    headline(fig, 'Installed stack - side elevation and exploded corner mount',
             'Projection on the X-Z plane. X = X_pcb; Z = installed height above the support seating surface (contract installed_stack_mm). '
             'B20 component face DOWN, Board P r3 below it.')
    ax = fig.add_axes([.05, .50, .90, .38])
    ax.set_aspect('equal')
    ax.set_xlim(-8, 118)
    ax.set_ylim(-2.5, 31)
    ax.set_facecolor('white')
    ax.grid(color='#eef2f4', lw=.4)
    ax.tick_params(labelsize=7.5, colors=COL['muted'])
    ax.set_xlabel('X_pcb (mm)', fontsize=9)
    ax.set_ylabel('installed Z (mm)', fontsize=9)
    ax.axhline(0, color='#5d6d75', lw=1.2)
    seat = c.data['installation_assumptions']['support_seat_height']
    for h in c.holes:
        x = h['xy'][0]
        if leg:
            bw, bt = leg['base']['width_mm'], leg['base']['thickness_mm']
            _rect(ax, x - bw / 2, 0, bw, bt, '#cfe3d0', ec=COL['leg'], lw=.6, z=2)
            _rect(ax, x - leg['pole']['diameter_mm'] / 2, bt, leg['pole']['diameter_mm'], seat - bt, '#cfe3d0', ec=COL['leg'], lw=.6, z=2)
    b0, b1 = st['b20_front'], st['b20_rear']
    _rect(ax, 0, b0, c.board_w, b1 - b0, '#d8b97b', z=3)
    p0, p1 = st['board_p_substrate']
    px0, _, px1, _ = ctx.bp_outline.bounds
    _rect(ax, px0, p0, px1 - px0, p1 - p0, '#b9c9e6', ec=COL['bp'], z=3)
    ax.add_patch(Rectangle((px0, p1), px1 - px0, b0 - p1, fc='none', ec=COL['bp'], ls=':', lw=.8, zorder=2))
    ax.text((px0 + px1) / 2, (p1 + b0) / 2, 'Board P r3 components, J5 mating\nand H1-H3 spacers (not drawn)',
            ha='center', va='center', fontsize=7, color=COL['bp'])
    pz0, pz1 = st['stop_and_pad_gap']
    for patch in c.pad['patches']:
        x0, _, x1, _ = c.patch_poly(patch).bounds
        _rect(ax, x0, pz0, x1 - x0, pz1 - pz0, '#e78860', ec='#a94427', lw=.5, z=4)
    pl0, pl1 = st['plate']
    x0, _, x1, _ = c.plate['bounds']
    _rect(ax, x0, pl0, x1 - x0, pl1 - pl0, '#95afb8', z=4)

    def mount(ax, x, lw=.5):
        _rect(ax, x - m['screw_head_diameter'] / 2, st['screw_head'][0], m['screw_head_diameter'], st['screw_head'][1] - st['screw_head'][0], COL['steel'], lw=lw, z=6)
        _rect(ax, x - m['washer_od'] / 2, st['washer'][0], m['washer_od'], st['washer'][1] - st['washer'][0], COL['steel'], lw=lw, z=6)
        _rect(ax, x - s['od'] / 2, pz0, s['od'], s['height'], COL['peek'], lw=lw, z=6)
        _rect(ax, x - 1.5, st['screw_shaft'][0], 3.0, st['screw_shaft'][1] - st['screw_shaft'][0], COL['steel'], lw=lw * .8, z=7)

    for h in c.holes[:2]:
        mount(ax, h['xy'][0])
    ax.text(c.holes[0]['xy'][0], st['screw_head'][1] + 1.3, 'H7/H5', ha='center', fontsize=8, fontweight='bold', color=COL['cooler'])
    ax.text(c.holes[1]['xy'][0], st['screw_head'][1] + 1.3, 'H4/H6', ha='center', fontsize=8, fontweight='bold', color=COL['cooler'])
    for label, zz in [('B20 front', b0), ('B20 rear', b1), ('plate', pl1), ('Board P', p1)]:
        ax.text(111, zz, f'{label} {zz:g}', fontsize=7, va='center', color=COL['ink'])
    ax.annotate('pads P1/P3', xy=(50, (pz0 + pz1) / 2), xytext=(55, 14.6), fontsize=7.5, color='#a94427',
                arrowprops={'arrowstyle': '->', 'color': '#a94427', 'lw': .7})
    ax.text((x0 + x1) / 2, (pl0 + pl1) / 2, f"plate {x1 - x0:g} x {c.plate['bounds'][3] - c.plate['bounds'][1]:g} x {c.plate['thickness']:g} "
            '(reliefs not visible in projection)', ha='center', va='center', fontsize=7, color='#1f3440', zorder=5)

    ax2 = fig.add_axes([.05, .09, .40, .36])
    ax2.set_aspect('equal')
    ax2.set_xlim(-9, 9)
    ax2.set_ylim(12.5, 27.5)
    ax2.set_facecolor('white')
    ax2.tick_params(labelsize=7.5, colors=COL['muted'])
    ax2.set_ylabel('installed Z (mm)', fontsize=9)
    ax2.set_xlabel('local X about the mount axis (mm)', fontsize=9)
    ax2.set_title('Assembled corner mount (to scale)', fontsize=10, loc='left', color=COL['ink'])
    if leg:
        _rect(ax2, -leg['pole']['diameter_mm'] / 2, 12.5, leg['pole']['diameter_mm'], seat - 12.5, '#cfe3d0', ec=COL['leg'], z=2)
    _rect(ax2, -8, b0, 16, b1 - b0, '#d8b97b', z=2)
    _rect(ax2, -c.pcb['hole_diameter'] / 2, b0, c.pcb['hole_diameter'], b1 - b0, 'white', lw=.4, z=3)
    _rect(ax2, -8, pl0, 16, pl1 - pl0, '#95afb8', z=2)
    _rect(ax2, -c.plate['mount_hole_diameter'] / 2, pl0, c.plate['mount_hole_diameter'], pl1 - pl0, 'white', lw=.4, z=3)
    mount(ax2, 0, .8)
    ticks = sorted({st['screw_head'][1], st['screw_head'][0], b0, b1, pl0, pl1, st['screw_shaft'][0], st['support_bore_floor']})
    ax2.set_yticks(ticks)
    ax2.set_yticklabels([f'{t:g}' for t in ticks], fontsize=7)

    ax3 = fig.add_axes([.52, .09, .44, .36])
    ax3.set_xlim(-11, 30)
    ax3.set_ylim(-1, 30)
    ax3.set_aspect('equal')
    ax3.axis('off')
    ax3.set_title('Exploded (separated along Z, not to installed spacing)', fontsize=10, loc='left', color=COL['ink'])
    order = [
        ('support', 'printed corner support (pole top)', 7.0, '#cfe3d0'),
        ('board', 'B20 (component face down)', 12, '#d8b97b'),
        ('stop_and_pad_gap', 'stop ' + s['part'] + ' (pad patches share this band)', s['od'], COL['peek']),
        ('plate', 'plate PD20-plate-A1 (+Z contact face down)', 12, '#95afb8'),
        ('washer', 'washer ' + m['washer'].split(',')[0], m['washer_od'], COL['steel']),
        ('screw_head', 'screw ' + m['screw'].split(',')[0], m['screw_head_diameter'], COL['steel']),
    ]
    y = 0.0
    for key, label, width, col in order:
        lo, hi = ((b0, b1) if key == 'board' else (seat - 2.0, seat) if key == 'support' else st[key])
        h = hi - lo
        _rect(ax3, -width / 2, y, width, h, col, z=3)
        ax3.text(7.0, y + h / 2, f'{label}\nz {lo:g} - {hi:g}', fontsize=7.5, va='center', color=COL['ink'])
        y += h + 3.3
    ax3.annotate('', xy=(-8.5, y - 2), xytext=(-8.5, 0), arrowprops={'arrowstyle': '->', 'color': COL['muted']})
    ax3.text(-9.1, y / 2, 'assembly order, rear / up', rotation=90, va='center', ha='right', fontsize=7.5, color=COL['muted'])
    title_block(fig, ctx, 'installed frame: native B20 rotated 180° about X, +18 mm Z; X = X_pcb')
    return save(fig, out, '07-stack-exploded')


def survey_map(ctx, out):
    c, sv = ctx.c, ctx.survey
    fig = plt.figure(figsize=(15, 11))
    fig.patch.set_facecolor(COL['bg'])
    headline(fig, 'Mount-site survey - where could a through-board fastener sit on the B20 front?',
             f"Distance from every F.CrtYd polygon and the Board P r3 C3 keepout. Green: Ø{fmt(sv['envelopes_mm']['minimum_m2_pan_head_plus_placement'])} "
             f"envelope fits; dark green: Ø{fmt(sv['envelopes_mm']['pd15_a1_front_hardware_envelope'])} (PD15-A1) fits.")
    ax = board_axes(fig, [.05, .09, .70, .80], False)
    plot_poly(ax, ctx.board['edge'], fc=COL['board'], ec='#344d42', lw=1.1, z=1)
    for ref, g in courtyard_polygons(ctx.board):
        plot_poly(ax, g, fc='#d8dee2', ec='#7d8a93', lw=.3, alpha=.8, z=2)
    xs, ys, d = sv['_grid']['xs'], sv['_grid']['ys'], sv['_grid']['distance']
    small = d >= sv['envelopes_mm']['minimum_m2_pan_head_plus_placement'] / 2
    large = d >= sv['envelopes_mm']['pd15_a1_front_hardware_envelope'] / 2
    step = xs[1] - xs[0]
    for i, y in enumerate(ys):
        for j, x in enumerate(xs):
            if small[i, j]:
                ax.add_patch(Rectangle((x - step / 2, y - step / 2), step, step, fc='#2e7d32' if large[i, j] else '#8bc34a',
                                       ec='none', alpha=.75, zorder=3))
    for h in c.holes:
        ax.add_patch(Circle(tuple(h['xy']), c.pcb['front_support_envelope_diameter'] / 2, fill=False, ec=COL['cooler'], lw=1.2, zorder=4))
        ax.text(h['xy'][0], h['xy'][1] + (5 if h['xy'][1] < 0 else -5), h['ref'], ha='center', fontsize=9, fontweight='bold', color=COL['cooler'], zorder=5)
    draw_board_p(ax, ctx, False)
    for p in c.pad['patches']:
        plot_poly(ax, c.patch_poly(p), fc='none', ec='#a94427', lw=1.1, ls='--', z=6)
        ax.text(p['center'][0], p['center'][1], f"{p['id']}\n{c.device_ref(p)}", ha='center', va='center', fontsize=8, color='#7d331e', zorder=7)
    lines = ['FRONT-CLEAR REGIONS (Ø4 envelope)', 'copper inside Ø7 at the best centre:']
    for r in sv['free_regions_minimum_envelope']:
        b = r['bounds_mm']
        tag = 'GND stitch only' if r['best_centre_needs_only_gnd_stitch_removal'] else 'pads/signal Cu'
        near = ' near corner' if r['within_15mm_of_a_corner_support'] else ''
        lines.append(f"x {fmt(b[0])}..{fmt(b[2])}, y {fmt(b[1])}..{fmt(b[3])}: {tag}{near}")
    fig.text(.755, .86, '\n'.join(lines), fontsize=7, color=COL['ink'], va='top', family='DejaVu Sans Mono')
    fig.text(.765, .40, 'Every interior front-clear site has\npads or signal/power copper inside\nthe Ø7 exclusion. Copper-feasible\n'
             'sites lie near the corners only, so\nthe cooler shares the four corner\nsupports.',
             fontsize=9, color=COL['ink'], va='top')
    title_block(fig, ctx, COORD_FRONT)
    return save(fig, out, '08-mount-site-survey')


def csv_tables(ctx, cad_dir):
    c = ctx.c
    files = []
    path = cad_dir / 'PCB-and-plate-hole-table.csv'
    with path.open('w', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(['Ref', 'Role', 'PCB_X_mm', 'PCB_Y_mm', 'Rear_display_X_mm', 'CAD_X_mm', 'CAD_Y_mm', 'PCB_NPTH_mm', 'Plate_hole_mm',
                    'Plate_hole_tol_plus_mm', 'All_copper_keepout_dia_mm', 'Copper_layers', 'Rear_stop_OD_mm', 'Front_support_envelope_mm'])
        for h in c.holes:
            x, y = h['xy']
            cx, cy = c.to_cad(x, y)
            w.writerow([h['ref'], h['role'], fmt(x), fmt(y), fmt(c.mirror_x(x)), fmt(cx), fmt(cy), fmt(c.pcb['hole_diameter']),
                        fmt(c.plate['mount_hole_diameter']), fmt(c.plate['mount_hole_tolerance_plus']), fmt(c.pcb['keepout_diameter']),
                        '/'.join(c.keepout['layers']), fmt(c.mount['custom_stop']['od']), fmt(c.pcb['front_support_envelope_diameter'])])
        for wh in c.plate['gap_witness_holes']:
            x, y = wh['xy']
            cx, cy = c.to_cad(x, y)
            w.writerow([wh['id'], 'plate-only gap witness hole', fmt(x), fmt(y), fmt(c.mirror_x(x)), fmt(cx), fmt(cy), '', fmt(wh['diameter']),
                        '', '', '', '', ''])
    files.append(path)
    path = cad_dir / 'Pad-contact-table.csv'
    with path.open('w', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(['ID', 'Device', 'X_mm', 'Y_mm', 'Width_mm', 'Height_mm', 'Free_thickness_mm', 'Installed_gap_min_mm',
                    'Installed_gap_max_mm', 'Connected_rear_copper_mm2', 'Net', 'Device_thermal_holes', 'Unrelated_conductors'])
        rows = {r['patch']: r for r in ctx.patches}
        for p in c.pad['patches']:
            r = rows[p['id']]
            w.writerow([p['id'], c.device_ref(p), fmt(p['center'][0]), fmt(p['center'][1]), fmt(c.pad['cut_size'][0]),
                        fmt(c.pad['cut_size'][1]), fmt(c.pad['nominal_thickness']), fmt(c.pad['installed_gap_min']),
                        fmt(c.pad['installed_gap_max']), fmt(r['connected_rear_fill_in_patch_mm2']), p['net'],
                        r['device_thermal_holes'], len(r['unrelated_conductors_under_patch'])])
    files.append(path)
    path = cad_dir / 'Hardware-and-pad-BOM.csv'
    m, pad = c.mount, c.pad
    with path.open('w', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(['Qty', 'Item', 'Specification', 'Evidence'])
        x0, y0, x1, y1 = c.plate['bounds']
        w.writerow([1, 'PD20-plate-A1', f"6061-T6, {fmt(x1 - x0)} x {fmt(y1 - y0)} x {fmt(c.plate['thickness'])} mm, black anodize, masked contacts",
                    'project design; alloy certificate required'])
        w.writerow([len(pad['patches']), 'Thermal pad patch', f"{pad['manufacturer']} {pad['product']} IDH {pad['manufacturer_idh']}, "
                    f"{fmt(pad['cut_size'][0])} x {fmt(pad['cut_size'][1])} x {pad['nominal_thickness']} mm, fiberglass", 'Henkel TDS / IDH page (retained, pending source PR)'])
        w.writerow([len(c.holes), m['custom_stop']['part'], f"natural PEEK stop Ø{fmt(m['custom_stop']['od'])}/Ø{fmt(m['custom_stop']['bore'])} x {m['custom_stop']['height']:.2f} ±{m['custom_stop']['height_tolerance']:.2f}", 'project design'])
        w.writerow([len(c.holes), 'Screw', m['screw'], 'standard nominal, not a retained source'])
        w.writerow([len(c.holes), 'Washer', m['washer'], 'standard nominal, not a retained source'])
        w.writerow([len(c.holes), 'Corner support', f"{m['support']['design']}, {fmt(m['support']['seat_height'])} mm seat", 'project printed design; fit unmeasured'])
    files.append(path)
    return files


def all_drawings(ctx, out):
    files = []
    files += overlays(ctx, out)
    files += plate_drawing(ctx, out)
    files += pad_map(ctx, out)
    files += section(ctx, out)
    files += custom_parts(ctx, out)
    files += stack_exploded(ctx, out)
    files += survey_map(ctx, out)
    return files
