"""Review drawings (SVG + PNG) and CSV tables for PD15-Cooler-A1.

Overlays and the pad map are drawn from the parsed final Board B (native filled
copper, pads, tracks, vias, rule areas, rear silkscreen) and the P15 outline.
Plate, patch, relief and hardware geometry come from the contract only.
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

PNG_DPI = 120
COL = {'ink': '#183142', 'muted': '#546876', 'plate': '#07868c', 'cooler': '#743bd4', 'p15': '#2f62a8',
       'leg': '#2e7d32', 'gnd': '#5f9b8f', 'neg': '#d79855', 'other': '#8aa1b1', 'hot': '#d65b35',
       'bg': '#f6f8fa', 'board': '#eef5ef', 'pad': '#c3a86d', 'pth': '#a18656', 'bad': '#c62828', 'peek': '#e9d6a8'}

matplotlib.rcParams.update({'svg.hashsalt': 'PD15-Cooler-A1', 'svg.fonttype': 'path', 'font.family': 'DejaVu Sans',
                            'path.simplify': False})

COORD_FRONT = 'PCB front view: origin top-left, X right, Y down (mm)'
COORD_REAR = 'MIRRORED installed rear view: X_display = 110 - X_pcb, Y down (mm)'


class Ctx:
    def __init__(self, contract, board, p15, p15_outline, patches, screen, leg):
        self.c, self.board, self.p15, self.p15_outline = contract, board, p15, p15_outline
        self.patches, self.screen, self.leg = patches, screen, leg

    def stamp(self):
        return (f"{self.c.revision} | {GENERATION_DATE_JST} JST | contract {self.c.sha256[:12]} | "
                f"Board B PCB {self.board['sha256'][:12]} | P15 PCB {self.p15['sha256'][:12]}")


def title_block(fig, ctx, coord, note='Design files for fabrication review. Not physically qualified. Native KiCad verification is recorded separately.'):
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
    if net and net.endswith('-14.145V PRE'):
        return COL['neg']
    return COL['other']


def board_axes(fig, rect, mirror):
    ax = fig.add_axes(rect)
    ax.set_facecolor('white')
    ax.set_aspect('equal')
    ax.set_xlim(-6, 116)
    ax.set_ylim(91, -7)
    ax.set_xticks(np.arange(0, 111, 10))
    ax.set_yticks(np.arange(0, 86, 10))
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
        through = p['type'] in ('thru_hole', 'np_thru_hole')
        if p['type'] == 'np_thru_hole':
            continue
        if not through and not on_layer(p['layers'], side):
            continue
        plot_poly(ax, p['geom'], fc=COL['pth'] if through else COL['pad'], ec='#7d693e', lw=.25, alpha=.85, z=4, tx=tx)
        if through and p['drill']:
            ax.add_patch(Circle((tx(p['position'][0]), p['position'][1]), p['drill'] / 2, fc='white', ec='#5c5138', lw=.3, zorder=5))
    for v in b['vias']:
        x, y = v['position']
        ax.add_patch(Circle((tx(x), y), v['size'] / 2, fc='#c3ad7c', ec='#4f686d', lw=.25, zorder=4))
        ax.add_patch(Circle((tx(x), y), v['drill'] / 2, fc='white', ec='none', zorder=5))
    if components:
        skip = ('H', 'FID', 'TP')
        hot = {p['device'] for p in c.pad['patches']} | {'U3'}
        for f in b['footprints']:
            if f['ref'].startswith(skip) or f['ref'] == 'P1' or not f['courtyard_bbox'] or f['layer'] != side:
                continue
            is_hot = f['ref'] in hot
            plot_poly(ax, box(*f['courtyard_bbox']), fc='#fff1e0' if is_hot else '#e2e7e7', ec='#475560',
                      alpha=.80 if is_hot else .55, lw=.5, z=6, tx=tx)
            x, y = f['position']
            ax.text(tx(x), y, f['ref'], ha='center', va='center', fontsize=7.5 if is_hot else 5.5,
                    fontweight='bold' if is_hot else 'normal', color=COL['ink'], zorder=7)


def draw_rear_silk(ax, ctx, tx):
    for g in ctx.board['graphics']:
        if g['layer'] == 'B.SilkS' and g['kind'] == 'gr_poly' and len(g['points']) >= 4:
            plot_poly(ax, Polygon(g['points']), fc='#9aa5ab', ec='none', alpha=.28, z=5, tx=tx)
    for t in ctx.board['texts']:
        if t['layer'] == 'B.SilkS':
            plot_poly(ax, t['geom'], fc='none', ec='#6b7780', lw=.4, ls=':', z=5, tx=tx)
            x, y = t['position']
            ax.text(tx(x), y, t['text'], ha='center', va='center', fontsize=5.5, color='#3d4850', zorder=6)


HOLE_LABEL_OFFSET = {'H1': (5.5, 0), 'H2': (5.5, 0), 'H3': (0, -6.3), 'H4': (0, 5.5), 'H5': (0, -5.5),
                     'H6': (0, -5.5), 'H7': (0, 5.5), 'H8': (6, 0), 'H9': (0, 6.5), 'H10': (6.5, 0), 'H11': (-6.5, 0)}


def draw_holes(ax, ctx, mirror, side):
    c, b = ctx.c, ctx.board
    tx = (lambda x: c.board_w - x) if mirror else (lambda x: x)
    label_box = {'facecolor': 'white', 'edgecolor': 'none', 'alpha': .9, 'pad': 1.0}
    for ref in ('H1', 'H2', 'H3', 'H4', 'H5', 'H6', 'H7'):
        f = footprint(b, ref)
        x, y = f['position']
        drill = next(p['drill'] for p in f['pads'] if p['type'] == 'np_thru_hole')
        color = COL['p15'] if ref in ('H1', 'H2', 'H3') else COL['leg']
        if ref in ('H4', 'H5', 'H6', 'H7') and side == 'F.Cu' and ctx.leg:
            ax.add_patch(Circle((tx(x), y), ctx.leg['pole']['diameter_mm'] / 2, fill=False, ec=color, ls='--', lw=.8, zorder=9))
        else:
            ax.add_patch(Circle((tx(x), y), c.pcb['hardware_envelope_diameter'] / 2, fill=False, ec=color, ls=':', lw=.8, zorder=9))
        ax.add_patch(Circle((tx(x), y), drill / 2, fc=color, ec='white', lw=.4, alpha=.85, zorder=10))
        dx, dy = HOLE_LABEL_OFFSET[ref]
        ax.text(tx(x) + (dx if not mirror else -dx), y + dy, ref, ha='center', va='center', fontsize=8, fontweight='bold',
                color=color, zorder=15, bbox=label_box)
    for h in c.holes:
        x, y = h['xy']
        zone = next(z for z in b['zones'] if z['rule_area'] and z['name'] == c.keepout['rule_area_name_prefix'] + h['ref'])
        plot_poly(ax, Polygon(zone['outline'][0]), fc='white', ec=COL['cooler'], ls='--', lw=.9, alpha=.9, z=9, tx=tx)
        ax.add_patch(Circle((tx(x), y), c.pcb['hardware_envelope_diameter'] / 2, fill=False, ec=COL['cooler'], lw=.6, zorder=10))
        ax.add_patch(Circle((tx(x), y), c.pcb['drill'] / 2, fc=COL['cooler'], ec='white', lw=.5, zorder=11))
        dx, dy = HOLE_LABEL_OFFSET[h['ref']]
        ax.text(tx(x) + (dx if not mirror else -dx), y + dy, h['ref'], ha='center', va='center', fontsize=9, fontweight='bold',
                color=COL['cooler'], zorder=15, bbox=label_box)


RELIEF_LABEL_AT = {'R1': (63.35, 4.6), 'R2': (9.2, 54.75), 'R3': (37.2, 32.2), 'R4': (28.2, 20.6), 'R5': (41.4, 66.6),
                   'R6': (81.5, 66.6)}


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
        ax.text(tx(x), y + 5.6, f"{p['id']} / {p['device']}", fontsize=8, fontweight='bold', ha='center', va='center',
                color='#7d331e', zorder=14, bbox={'facecolor': 'white', 'edgecolor': 'none', 'pad': .6, 'alpha': .85})


def draw_p15(ax, ctx, mirror):
    tx = (lambda x: ctx.c.board_w - x) if mirror else (lambda x: x)
    plot_poly(ax, ctx.p15_outline, fc='#698bbb', ec=COL['p15'], alpha=.10, lw=1.3, ls='-.', z=8, tx=tx)
    x0, y0, x1, y1 = ctx.p15_outline.bounds
    left = min(tx(x0), tx(x1))
    ax.text(left + 1, y1 - 1.2, 'P15 projection (component side, below B in service)',
            fontsize=7, color=COL['p15'], ha='left', zorder=14,
            bbox={'facecolor': 'white', 'edgecolor': 'none', 'pad': .5, 'alpha': .8})


def legend(ax, extra):
    handles = [
        Line2D([], [], color=COL['cooler'], marker='o', ls='--', ms=7, label='H8-H11 cooler mount: Ø3.2 NPTH, Ø6 envelope,\nPD15_COOLER_* Ø7 rule area (dashed)'),
        Line2D([], [], color=COL['p15'], marker='o', ls=':', ms=6, label='H1-H3 P15 support holes (Ø6 head envelope)'),
        Line2D([], [], color=COL['leg'], marker='o', ls='--', ms=6, label='H4-H7 adhesive-leg holes'),
        Line2D([], [], color=COL['plate'], lw=1.4, label='Plate outline with reliefs R1-R6'),
        Line2D([], [], color=COL['plate'], marker='o', mfc='white', ls='none', ms=6, label='W4/W6/W7/W8 plate-only witness holes\n(no PCB hole)'),
        Line2D([], [], color='#a94427', lw=1.2, label='Pad patches P6/P7/P8/P4 (14 x 16)'),
        Line2D([], [], color=COL['p15'], lw=1.2, ls='-.', label='P15 outline projection'),
        MPolygon([[0, 0]], fc=COL['gnd'], alpha=.5, label='Filled copper: GND'),
        MPolygon([[0, 0]], fc=COL['neg'], alpha=.5, label='Filled copper: -14.145 V PRE'),
    ] + extra
    ax.legend(handles=handles, loc='upper left', bbox_to_anchor=(1.01, 1.0), fontsize=7.5, frameon=True, borderaxespad=0,
              labelspacing=1.0, handlelength=2.2)


def overlays(ctx, out):
    c = ctx.c
    files = []
    fig = plt.figure(figsize=(15, 10))
    fig.patch.set_facecolor(COL['bg'])
    headline(fig, 'Front / component face - cooler mounts on the final Board B',
             'Actual F.Cu native fills, tracks, pads, vias and front courtyards. Plate, patches and witness holes are on the rear '
             '(shown dashed for registration).')
    ax = board_axes(fig, [.05, .09, .70, .80], False)
    draw_copper(ax, ctx, 'F.Cu', False, True)
    draw_p15(ax, ctx, False)
    draw_plate_features(ax, ctx, False, False)
    draw_holes(ax, ctx, False, 'F.Cu')
    path = c.gnd_detour['path']
    ax.plot([p[0] for p in path], [p[1] for p in path], color=COL['cooler'], lw=2.4, alpha=.8, zorder=12, solid_capstyle='round')
    legend(ax, [Line2D([], [], color=COL['cooler'], lw=2.4, label='1.0 mm F.Cu GND detour (contract path)')])
    fig.text(.765, .30, 'H8 lies inside the P15 projection:\nfit its screw before mating P15;\nremove P15 to service it.\n\n'
             f"H11 at X={fmt(c.hole('H11')['xy'][0])} (moved +0.30 mm from the\n"
             f"design input X={fmt(c.hole('H11')['design_input_xy'][0])} after native DRC).",
             fontsize=8.5, color=COL['ink'], va='top')
    title_block(fig, ctx, COORD_FRONT)
    files += save(fig, out, '01-front-overlay')

    fig = plt.figure(figsize=(15, 10))
    fig.patch.set_facecolor(COL['bg'])
    headline(fig, 'Installed rear view - MIRRORED (X_display = 110 - X_pcb)',
             'Viewed from the exposed rear in service. Actual B.Cu native fills, tracks, pads, vias and B.SilkS. '
             'Use the unmirrored tables for machining.')
    ax = board_axes(fig, [.05, .09, .70, .80], True)
    draw_copper(ax, ctx, 'B.Cu', True, False)
    draw_rear_silk(ax, ctx, lambda x: c.board_w - x)
    draw_p15(ax, ctx, True)
    draw_plate_features(ax, ctx, True, True)
    draw_holes(ax, ctx, True, 'B.Cu')
    ax.text(.985, .985, 'MIRRORED', transform=ax.transAxes, ha='right', va='top', fontsize=13, fontweight='bold',
            color=COL['hot'], zorder=20, bbox={'facecolor': 'white', 'edgecolor': COL['hot'], 'pad': 3})
    legend(ax, [MPolygon([[0, 0]], fc='#9aa5ab', alpha=.6, label='B.SilkS artwork / text (dotted box\n= approximate text extent)')])
    fig.text(.765, .30, 'Single floating aluminium plate;\nfour separate insulating pad patches.\n\n'
             'U3: no pad, no direct cooling credit.\n\nRepeat covered output legends on the\nexposed plate face.',
             fontsize=8.5, color=COL['ink'], va='top')
    title_block(fig, ctx, COORD_REAR)
    files += save(fig, out, '02-rear-overlay')
    return files


def dim(ax, a, b, text, color='#334f60', fs=7.5):
    a, b = np.array(a, float), np.array(b, float)
    ax.annotate('', xy=b, xytext=a, arrowprops={'arrowstyle': '<->', 'lw': .7, 'color': color, 'shrinkA': 0, 'shrinkB': 0})
    mid = (a + b) / 2
    horizontal = abs(a[1] - b[1]) < 1e-9
    box_style = {'facecolor': 'white', 'edgecolor': 'none', 'pad': .6}
    if horizontal:
        up = -0.8 if ax.yaxis_inverted() else 0.15
        ax.text(mid[0], mid[1] + up, text, fontsize=fs, color=color, ha='center', va='bottom', bbox=box_style)
    else:
        ax.text(mid[0] + 0.25, mid[1], text, fontsize=fs, color=color, ha='left', va='center', rotation=90, bbox=box_style)


PLATE_RELIEF_LABEL_AT = {'R1': (63.35, 4.0), 'R2': (9.3, 55), 'R3': (37.2, 30.5), 'R4': (31.2, 24.8), 'R5': (41.4, 72.8),
                         'R6': (81.5, 72.8)}


def plate_drawing(ctx, out):
    c = ctx.c
    p = c.plate
    fig = plt.figure(figsize=(16, 10))
    fig.patch.set_facecolor(COL['bg'])
    x0, y0, x1, y1 = p['bounds']
    headline(fig, 'PD15-plate-A1 - dimensioned plate (contact-face projection)',
             f"Board B front-view coordinates. CNC/DXF datum at PCB ({fmt(x0)}, {fmt(y1)}): Xcad = X - {fmt(x0)}, "
             f"Ycad = {fmt(y1)} - Y, +Ycad up. STEP +Z face (z = {fmt(p['thickness'])}) is the PCB-facing contact face.")
    ax = fig.add_axes([.04, .09, .62, .80])
    ax.set_aspect('equal')
    ax.set_xlim(-2, 112)
    ax.set_ylim(93, -9)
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
        ty = y + 4.5 if y < 10 else y if y > 75 else y - 4.2
        ax.text(x - 3 if right else x + 3, ty, f"{h['ref']}  Ø{fmt(p['mount_hole_diameter'], 2)} THRU\nCNC ({fmt(cx)}, {fmt(cy)})",
                ha='right' if right else 'left', va='center', fontsize=7.5, color=COL['cooler'], zorder=6,
                bbox={'facecolor': 'white', 'edgecolor': 'none', 'pad': .5, 'alpha': .9})
    for r in p['through_reliefs']:
        x, y = PLATE_RELIEF_LABEL_AT[r['id']]
        ax.text(x, y, r['id'], fontsize=8.5, fontweight='bold', ha='center', va='center', color=COL['ink'], zorder=6)
    for patch in c.pad['patches']:
        plot_poly(ax, c.patch_poly(patch), fc='none', ec=COL['hot'], lw=.8, ls='--', z=4)
        x, y = patch['center']
        ax.text(x, y + 4.5, f"{patch['id']} contact area\n{fmt(c.pad['cut_size'][0])} x {fmt(c.pad['cut_size'][1])}",
                ha='center', va='center', fontsize=7.5, color=COL['hot'], zorder=6)
    for w in p['gap_witness_holes']:
        x, y = w['xy']
        ax.text(x + 2, y - 2, f"{w['id']} Ø{fmt(w['diameter'])}", fontsize=7, color=COL['plate'], zorder=6)
    dim(ax, (x0, -5), (x1, -5), f'{x1 - x0:.2f} overall')
    dim(ax, (108, y0), (108, y1), f'{y1 - y0:.2f} overall')
    dim(ax, (0, 89), (x0, 89), f'{x0:.2f}', fs=7)
    ax.plot([x0, x0], [y1, 90], color='#94a3ab', lw=.5, ls=':')
    ax.annotate('CNC datum (0,0)', xy=(x0, y1), xytext=(x0 + 6, 90.5), fontsize=7.5, color=COL['ink'],
                arrowprops={'arrowstyle': '->', 'lw': .6})
    ax.text(48, 47, f"6061-T6 | {p['thickness']:.2f} ±{p['thickness_tolerance']:.2f} thick\n"
            f"Outline R{fmt(p['corner_radius'])}; profile ±{p['profile_tolerance']:.2f}\n"
            f"General edge break {p['edge_break']:.1f}; near mounts ≤{p['local_stop_contact_face_edge_break_max']:.2f}\n"
            f"Contact + stop seats: Ra ≤{fmt(p['contact_surface_Ra_um_max'])} µm, flatness {p['contact_and_stop_flatness']:.2f}\n"
            f"Mount holes true position Ø{p['hole_true_position_diameter']:.2f}",
            fontsize=8, ha='center', va='center', color=COL['ink'], zorder=6,
            bbox={'facecolor': 'white', 'edgecolor': '#cdd7dc', 'pad': 4})
    # Side tables.
    tx = .685
    y = .875
    fig.text(tx, y, 'MOUNT HOLES (plate)', fontsize=10.5, fontweight='bold', color=COL['plate'])
    y -= .03
    fig.text(tx, y, f"{'Ref':<5}{'PCB X':>8}{'PCB Y':>8}{'CNC X':>8}{'CNC Y':>8}", fontsize=8.5, family='DejaVu Sans Mono', color=COL['ink'])
    for h in c.holes:
        y -= .024
        cx, cy = c.to_cad(*h['xy'])
        fig.text(tx, y, f"{h['ref']:<5}{h['xy'][0]:>8.3f}{h['xy'][1]:>8.3f}{cx:>8.3f}{cy:>8.3f}", fontsize=8.5, family='DejaVu Sans Mono', color=COL['ink'])
    y -= .03
    fig.text(tx, y, f"Ø{p['mount_hole_diameter']:.2f} +{p['mount_hole_tolerance_plus']:.2f}/-{p['mount_hole_tolerance_minus']:.2f} THRU, all four", fontsize=8.5, color=COL['ink'])
    y -= .045
    fig.text(tx, y, 'WITNESS HOLES (plate only)', fontsize=10.5, fontweight='bold', color=COL['plate'])
    for w in p['gap_witness_holes']:
        y -= .024
        cx, cy = c.to_cad(*w['xy'])
        fig.text(tx, y, f"{w['id']:<5}{w['xy'][0]:>8.3f}{w['xy'][1]:>8.3f}{cx:>8.3f}{cy:>8.3f}  Ø{fmt(w['diameter'])}", fontsize=8.5, family='DejaVu Sans Mono', color=COL['ink'])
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
    fig.text(tx, y, 'R1/R2 are clipped by the plate profile; R3 and R4 merge.', fontsize=8, color=COL['muted'])
    y -= .045
    fig.text(tx, y, 'FINISH', fontsize=10.5, fontweight='bold', color=COL['plate'])
    y -= .012
    fig.text(tx, y, 'Black anodize after machining. Mask the four pad\ncontact areas (+0.5 mm per edge) and the stop seats\n'
             'on the +Z contact face. No finish is credited as\ninsulation. All dimensions after finish.\n'
             'Use the DXF/STEP for the analytic profile;\ndo not scale this sheet.', fontsize=8.5, color=COL['ink'], va='top', linespacing=1.4)
    title_block(fig, ctx, 'PCB front view (X right, Y down); CNC Xcad = X - 8, Ycad = 84 - Y, +Ycad up; plate STEP +Z/z=3 = PCB-facing contact face')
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
    fig = plt.figure(figsize=(16, 12.5))
    fig.patch.set_facecolor(COL['bg'])
    headline(fig, 'Pad contact map - rear copper under each patch (unmirrored front coordinates)',
             'Actual native B.Cu fills of the final Board B. Strong fill = same-net copper connected to the device thermal vias, '
             'inside the patch. Red = unrelated conductor under the patch. Grey hatch = rear silkscreen ink.')
    plate = c.plate_geom()
    fills = layer_fills(b, 'B.Cu')
    art = [Polygon(g['points']) for g in b['graphics'] if g['layer'] == 'B.SilkS' and g['kind'] == 'gr_poly' and len(g['points']) >= 4]
    slots = [(.04, .50), (.455, .50), (.04, .085), (.455, .085)]
    for (ax_x, ax_y), row in zip(slots, ctx.patches):
        ax = fig.add_axes([ax_x, ax_y, .25, .35])
        ax.set_aspect('equal')
        poly = row['_geom']['patch']
        x0, y0, x1, y1 = poly.bounds
        m = 2.5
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
        plot_poly(ax, row['_geom']['connected'], fc=net_color(row['pcb_net']), ec='#2b3f44', lw=.4, alpha=.95, z=5)
        for g in row['_geom']['unrelated']:
            plot_poly(ax, g, fc=COL['bad'], ec='#7f1010', lw=.4, alpha=.85, z=6)
        for a in art:
            if a.intersects(view):
                plot_poly(ax, a.intersection(view), fc='none', ec='#55606a', lw=.2, alpha=.45, z=7, hatch='////')
        plate_edges = plate.boundary.intersection(view)
        for seg in getattr(plate_edges, 'geoms', [plate_edges]):
            if seg.is_empty:
                continue
            xs, ys = seg.xy
            ax.plot(xs, ys, color=COL['plate'], lw=1.2, zorder=8)
        thermal = {tuple(v['position']) for v in row['_geom']['vias']}
        for v in b['vias']:
            if not v['geom'].intersects(view):
                continue
            x, y = v['position']
            if tuple(v['position']) in thermal:
                ax.add_patch(Circle((x, y), v['size'] / 2, fc='white', ec=COL['ink'], lw=.6, zorder=9))
            elif v['net'] != row['pcb_net'] and v['geom'].intersects(poly):
                ax.add_patch(Circle((x, y), v['size'] / 2, fc=COL['bad'], ec='black', lw=.6, zorder=9))
            else:
                ax.add_patch(Circle((x, y), v['size'] / 2, fc='#c3ad7c', ec='#4f686d', lw=.3, zorder=8))
        for t in b['texts']:
            if t['layer'] == 'B.SilkS' and t['geom'].intersects(view):
                plot_poly(ax, t['geom'].intersection(view), fc='none', ec='#3d4850', ls=':', lw=.8, z=10)
                ax.text(t['position'][0], t['position'][1], f"ink '{t['text']}'", fontsize=6.5, ha='center', va='center',
                        color='#1f2a30', zorder=10, clip_on=True,
                        bbox={'facecolor': 'white', 'edgecolor': 'none', 'pad': .3, 'alpha': .75})
        plot_poly(ax, poly, fc='none', ec=COL['hot'], lw=1.8, z=11)
        ax.set_title(f"{row['patch']} / {row['device']}  -  {short_net(row['pcb_net'])}", fontsize=11, fontweight='bold',
                     color=COL['ink'], loc='left')
        nx, ny = ax_x + .265, ax_y + .35
        fig.text(nx, ny, f"Connected rear fill in patch\n{row['connected_rear_fill_in_patch_mm2']:.2f} mm²\n"
                 f"(contract record {row['contract_recorded_connected_rear_fill_mm2']:.2f})\n"
                 f"Thermal vias: {row['thermal_vias']}\n"
                 f"Plate edge / witness land: {row['nominal_plate_edge_or_witness_land_mm']:.2f} mm\n"
                 f"Via cover after {c.plate['maximum_assembly_registration_radial']:.2f} reg.: "
                 f"{row['thermal_via_annulus_coverage_after_registration_mm']:.3f} mm",
                 fontsize=8, color=COL['ink'], va='top', linespacing=1.4)
        lines = ['Unrelated conductors under patch', '(pad insulates them; excluded', 'from the thermal area):']
        lines += ['  ' + t for t in unrelated_summary(row)] or ['  none']
        ink = ', '.join(f"'{i['text']}'" for i in row['rear_silkscreen_text_under_patch'])
        lines += ['', 'Rear ink under patch:', f"  artwork {row['rear_artwork_polygon_area_under_patch_mm2']:.1f} mm²"]
        if ink:
            lines.append(f"  text {ink}")
        fig.text(nx, ny - .135, '\n'.join(lines), fontsize=7.6, color=COL['bad'] if row['unrelated_conductors_under_patch'] else COL['ink'],
                 va='top', linespacing=1.35)
    fig.text(.875, .86, 'KEY', fontsize=10, fontweight='bold', color=COL['ink'])
    key = [(COL['gnd'], 'GND connected fill'), (COL['neg'], '-14.145 V PRE connected fill'), (COL['bad'], 'unrelated conductor'),
           ('white', 'device thermal via'), (COL['hot'], 'patch 14 x 16 outline'), (COL['plate'], 'plate edge / witness hole')]
    for i, (col, text) in enumerate(key):
        yy = .825 - i * .028
        fig.patches.append(Rectangle((.875, yy), .011, .015, transform=fig.transFigure, fc=col, ec=COL['ink'], lw=.5))
        fig.text(.891, yy + .002, text, fontsize=7.5, color=COL['ink'])
    fig.text(.875, .64, 'Light fills outside the patch are\nthe surrounding native copper.\n\nFill areas come from the saved\n'
             'native fill; refresh after any\nrefill. Rear ink thickness is part\nof the measured contact gap.',
             fontsize=7.5, color=COL['muted'], va='top', linespacing=1.4)
    title_block(fig, ctx, COORD_FRONT + '; rear copper seen through the board (not mirrored)')
    return save(fig, out, '04-pad-contact-map', dpi=100)


def _rect(ax, x, y, w, h, fc, ec='#2d4653', lw=.7, z=2, hatch=None):
    ax.add_patch(Rectangle((x, y), w, h, facecolor=fc, edgecolor=ec, lw=lw, zorder=z, hatch=hatch))


def section(ctx, out):
    c = ctx.c
    m, s, fw = c.mount, c.mount['custom_stop'], c.mount['front_washer']
    st = c.stack
    rear = st['board_b_rear']
    fig = plt.figure(figsize=(14, 8.5))
    fig.patch.set_facecolor(COL['bg'])
    headline(fig, 'Complete insulated clamp stack (section at a cooler mount)',
             'Exact contract thicknesses; local z = 0 at the PCB rear, rear/up positive. Installed heights (leg seat = 0) in brackets.')
    ax = fig.add_axes([.04, .12, .52, .74])
    ax.set_aspect('equal')
    ax.set_xlim(-7.5, 10.5)
    ax.set_ylim(-5.2, 10)
    ax.axis('off')
    t = c.pcb['thickness']
    z = lambda installed: installed - rear  # noqa: E731
    _rect(ax, -7, -t, 14, t, '#d8b97b')
    _rect(ax, -c.pcb['drill'] / 2, -t, c.pcb['drill'], t, COL['bg'], lw=.4)
    _rect(ax, -s['pilot_od'] / 2, -s['pilot_length'], s['pilot_od'], s['pilot_length'], COL['peek'], z=3)
    _rect(ax, -s['flange_od'] / 2, 0, s['flange_od'], s['height'], COL['peek'], z=3)
    plate0, plate1 = z(st['plate'][0]), z(st['plate'][1])
    _rect(ax, -7, plate0, 14, plate1 - plate0, '#95afb8')
    _rect(ax, -c.plate['mount_hole_diameter'] / 2, plate0, c.plate['mount_hole_diameter'], plate1 - plate0, COL['bg'], lw=.4)
    _rect(ax, 4, 0, 3, plate0, '#e78860', z=3)
    ax.text(5.5, plate0 / 2, 'pad', ha='center', va='center', fontsize=7, color='white', zorder=4)
    fw0, fw1 = z(st['front_washer'][0]), z(st['front_washer'][1])
    _rect(ax, -fw['od'] / 2, fw0, fw['od'], fw1 - fw0, COL['peek'], z=3)
    h0, h1 = z(st['screw_head'][0]), z(st['screw_head'][1])
    _rect(ax, -m['screw_head_diameter'] / 2, h0, m['screw_head_diameter'], h1 - h0, '#dbc28e', z=4)
    s0, s1 = z(st['screw_shaft'][0]), z(st['screw_shaft'][1])
    _rect(ax, -1, s0, 2, s1 - s0, '#dbc28e', z=5)
    for yy in np.arange(s0 + .3, s1 - m['thread_pitch'], m['thread_pitch']):
        ax.plot([-.95, .95], [yy, yy + m['thread_pitch'] / 2], color='#a98d5d', lw=.35, zorder=6)
    w0, w1 = z(st['rear_washer'][0]), z(st['rear_washer'][1])
    _rect(ax, -m['washer_od'] / 2, w0, m['washer_od'], w1 - w0, COL['peek'], z=4)
    n0, n1 = z(st['nut'][0]), z(st['nut'][1])
    _rect(ax, -m['nut_across_flats'] / 2, n0, m['nut_across_flats'], n1 - n0, '#dbc28e', z=4)
    ticks = [('nut top', n1), ('washer/nut', w1), ('plate rear face', plate1), ('plate contact face', plate0),
             ('PCB rear', 0.0), ('PCB front', -t), ('screw head outer face', h0), ('screw tip', s1)]
    for label, zz in ticks:
        ax.plot([7.2, 7.6], [zz, zz], color=COL['muted'], lw=.6)
        ax.text(7.8, zz, f'{zz:+.2f} [{zz + rear:.1f}]  {label}', fontsize=7.2, va='center', color=COL['ink'])
    ax.text(-7, -4.9, 'FRONT / components DOWN', fontsize=9, color=COL['ink'])
    ax.text(-7, 9.4, 'REAR / UP in service', fontsize=9, color=COL['ink'])
    fig.text(.635, .84, 'TOP TO BOTTOM', fontsize=11, fontweight='bold', color=COL['plate'])
    lines = [
        ('PEEK nut', f"{m['nut']}, AF{fmt(m['nut_across_flats'])} x {fmt(m['nut_height'])}"),
        ('PEEK rear washer', f"{m['washer']}: Ø{fmt(m['washer_od'])} / Ø{fmt(m['washer_id'])} x {fmt(m['washer_thickness'])}"),
        ('Aluminium plate', f"{c.plate['thickness']:.2f} mm; Ø{fmt(c.plate['mount_hole_diameter'])} passage; FLOATING"),
        ('Positive stop / pilot', f"{s['part']}: flange Ø{fmt(s['flange_od'])} x {s['height']:.2f}; bore Ø{fmt(s['bore'])}"),
        ('Pilot inside PCB', f"Ø{s['pilot_od']:.2f} x {s['pilot_length']:.2f}; short of a ≥{fmt(s['minimum_pcb_thickness'])} mm PCB"),
        ('PCB', f"{fmt(t)} mm nominal; Ø{fmt(c.pcb['drill'])} NPTH; Ø{fmt(c.pcb['keepout_diameter'])} all-copper rule area"),
        ('Front PEEK washer', f"{fw['part']}: Ø{fmt(fw['od'])} / Ø{fmt(fw['bore'])} x {fmt(fw['thickness'])}"),
        ('PEEK screw', f"{m['screw']}: head Ø{fmt(m['screw_head_diameter'])} x {fmt(m['screw_head_height'])}; M2 x {fmt(m['screw_length'])}"),
    ]
    y = .79
    for title, desc in lines:
        fig.text(.635, y, title, fontsize=10, fontweight='bold', color=COL['ink'])
        fig.text(.635, y - .026, desc, fontsize=8.6, color=COL['muted'])
        y -= .072
    fig.text(.635, y - .005, f"Pad: {c.pad['product']}, {c.pad['nominal_thickness']} mm free;\ninstalled gap "
             f"{c.pad['installed_gap_min']:.2f}-{c.pad['installed_gap_max']:.2f} mm (stop height {s['height']:.2f}).",
             fontsize=8.6, color=COL['ink'], va='top')
    fig.text(.04, .085, 'Stops control displacement; torque does not. The section does not prove PCB flatness, pad force, insulation '
             'or screw retention.\nLateral positions are illustrative; the pad is shown beside the mount only to compare heights.',
             fontsize=9, color=COL['ink'])
    title_block(fig, ctx, 'section z: 0 = PCB rear, + toward the plate; [installed z] per contract installed_stack_mm')
    return save(fig, out, '05-clamp-section')


def custom_parts(ctx, out):
    c = ctx.c
    fig = plt.figure(figsize=(14, 9))
    fig.patch.set_facecolor(COL['bg'])
    headline(fig, 'Custom insulating parts and setup gauge',
             'All dimensions mm. Natural / unfilled PEEK, machined. Do not substitute printed, carbon-filled, antistatic or metal parts.')
    s, fw, a = c.mount['custom_stop'], c.mount['front_washer'], c.mount['alignment_tool']
    panels = [(.04, f"{s['part']} | 4 required"), (.36, f"{fw['part']} | 4 required"), (.68, f"{a['part']} | {a['quantity']} temporary")]
    axes = []
    for x, title in panels:
        fig.text(x, .845, title, fontsize=13, fontweight='bold', color=COL['plate'])
        ax = fig.add_axes([x, .38, .28, .44])
        ax.set_aspect('equal')
        ax.axis('off')
        axes.append(ax)

    def rec(ax, x, y, w, h, fc=COL['peek']):
        ax.add_patch(Rectangle((x, y), w, h, fc=fc, ec=COL['ink'], lw=1))

    ax = axes[0]
    ax.set_xlim(-3.6, 5.0)
    ax.set_ylim(-3.2, 4.6)
    r, pr, br = s['flange_od'] / 2, s['pilot_od'] / 2, s['bore'] / 2
    rec(ax, -r, 0, 2 * r, s['height'])
    rec(ax, -pr, -s['pilot_length'], 2 * pr, s['pilot_length'])
    rec(ax, -br, -s['pilot_length'], 2 * br, s['height'] + s['pilot_length'], fc=COL['bg'])
    dim(ax, (-r, 2.2), (r, 2.2), f"Ø{s['flange_od']:.2f} ±{s['general_diameter_tolerance']:.2f}", fs=8)
    dim(ax, (3.3, 0), (3.3, s['height']), f"{s['height']:.2f}", fs=8)
    dim(ax, (3.3, -s['pilot_length']), (3.3, 0), f"{s['pilot_length']:.2f}", fs=8)
    ax.text(0, -2.75, f"Pilot Ø{s['pilot_od']:.2f} ±{s['general_diameter_tolerance']:.2f}; length {s['pilot_length']:.2f} ±{s['pilot_length_tolerance']:.2f}\n"
            f"Bore Ø{s['bore']:.2f} ±{s['general_diameter_tolerance']:.2f} THRU; flange {s['height']:.2f} ±{s['height_tolerance']:.2f}",
            ha='center', fontsize=8, color=COL['ink'])
    ax.text(0, 3.6, 'z = 0 seats on PCB rear\npilot points into the PCB', ha='center', fontsize=8, color=COL['muted'])
    ax = axes[1]
    ax.set_xlim(-3.6, 5.0)
    ax.set_ylim(-3.2, 4.6)
    rec(ax, -fw['od'] / 2, 0, fw['od'], fw['thickness'])
    rec(ax, -fw['bore'] / 2, 0, fw['bore'], fw['thickness'], fc=COL['bg'])
    dim(ax, (-fw['od'] / 2, 2), (fw['od'] / 2, 2), f"Ø{fw['od']:.2f} ±{fw['general_diameter_tolerance']:.2f}", fs=8)
    dim(ax, (3.3, 0), (3.3, fw['thickness']), f"{fw['thickness']:.2f} ±{fw['thickness_tolerance']:.2f}", fs=8)
    ax.text(0, -1.4, f"Bore Ø{fw['bore']:.2f} ±{fw['general_diameter_tolerance']:.2f} THRU\nFlat parallel faces; remove all burrs",
            ha='center', fontsize=8, color=COL['ink'])
    ax.text(0, 3.6, f"Front / screw-head side only\nRear washer: stock {c.mount['washer'].split(',')[0]}", ha='center', fontsize=8, color=COL['muted'])
    ax = axes[2]
    ax.set_xlim(-4.6, 5.0)
    ax.set_ylim(-7.0, 6.0)
    rec(ax, -a['handle_od'] / 2, 0, a['handle_od'], a['handle_length'])
    rec(ax, -a['plate_pilot_od'] / 2, -a['plate_pilot_length'], a['plate_pilot_od'], a['plate_pilot_length'])
    tip0 = -a['plate_pilot_length'] - a['stop_tip_length']
    rec(ax, -a['stop_tip_od'] / 2, tip0, a['stop_tip_od'], a['stop_tip_length'])
    dim(ax, (-a['handle_od'] / 2, 4.9), (a['handle_od'] / 2, 4.9), f"Handle Ø{fmt(a['handle_od'])} x {fmt(a['handle_length'])}", fs=8)
    dim(ax, (2.2, -a['plate_pilot_length']), (2.2, 0), f"{a['plate_pilot_length']:.2f} ±{a['length_tolerance']:.2f}", fs=8)
    dim(ax, (2.2, tip0), (2.2, -a['plate_pilot_length']), f"{a['stop_tip_length']:.2f} ±{a['length_tolerance']:.2f}", fs=8)
    ax.text(-1.8, -a['plate_pilot_length'] / 2, f"Ø{a['plate_pilot_od']:.2f}\n±{a['pilot_diameter_tolerance']:.2f}", ha='right', va='center', fontsize=8, color=COL['ink'])
    ax.text(-1.8, -a['plate_pilot_length'] - a['stop_tip_length'] / 2, f"Ø{a['stop_tip_od']:.2f}\n±{a['pilot_diameter_tolerance']:.2f}", ha='right', va='center', fontsize=8, color=COL['ink'])
    ax.text(0, -6.7, f"Two pilot axes: radial offset ≤{a['maximum_radial_axis_offset']}\nSetup only; remove before service",
            ha='center', fontsize=8, color=COL['muted'])
    notes = [
        ('STOP SET', f"Matched-set height spread ≤{s['matched_set_height_spread_max']:.2f}. Faces Ra ≤1.6 µm.\n"
                     'Edge break ≤0.05; no sharp bore lip.\nPilot must remain short of the PCB front face.'),
        ('WASHER', 'Flat parallel faces; Ra ≤1.6 µm. Edge break ≤0.05.\nSupports the PCB front around the NPTH.\n'
                   'No metal insert. Inspect bearing and creep after cycling.'),
        ('ALIGNMENT', f"Plate pilot ({a['plate_pilot_length']:.2f}) is shorter than the minimum\n"
                      f"plate thickness ({c.plate['thickness'] - c.plate['thickness_tolerance']:.2f}). Verify final stop-to-plate-hole\n"
                      f"eccentricity ≤{c.mount['maximum_stop_to_plate_hole_eccentricity']:.2f}."),
    ]
    for (x, _), (title, body) in zip(panels, notes):
        fig.text(x, .31, title, fontsize=10, fontweight='bold', color=COL['ink'])
        fig.text(x, .295, body, fontsize=8.5, linespacing=1.5, color=COL['muted'], va='top')
    fig.text(.04, .135, 'Assembly: centre the four stops with the four gauges; seat the PCB without force; replace one gauge at a time '
             'with a screw.\nKeep the remaining gauges in place while starting each rear nut. Measure registration and gaps before '
             'tightening in a cross pattern.', fontsize=9.5, color=COL['ink'])
    title_block(fig, ctx, 'each part on its own local datum, axis = Z (STEP files)')
    return save(fig, out, '06-custom-parts')


def stack_exploded(ctx, out):
    c = ctx.c
    st, m = c.stack, c.mount
    s, fw = m['custom_stop'], m['front_washer']
    leg = ctx.leg
    fig = plt.figure(figsize=(16, 11))
    fig.patch.set_facecolor(COL['bg'])
    headline(fig, 'Installed stack - side elevation and exploded mount',
             'Projection on the X-Z plane. X = X_pcb; Z = installed height above the leg seating surface (contract installed_stack_mm). '
             'Board B component face DOWN, P15 below it.')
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
    ax.text(-7, -1.8, 'support surface (leg adhesive face)', fontsize=7.5, color=COL['muted'])
    seat = c.data['installation_assumptions']['leg_seating_height']
    for ref in ('H4', 'H5', 'H6', 'H7'):
        x = footprint(ctx.board, ref)['position'][0]
        if leg:
            bw, bt = leg['base']['width_mm'], leg['base']['thickness_mm']
            _rect(ax, x - bw / 2, 0, bw, bt, '#cfe3d0', ec=COL['leg'], lw=.6, z=2)
            _rect(ax, x - leg['pole']['diameter_mm'] / 2, bt, leg['pole']['diameter_mm'], seat - bt, '#cfe3d0', ec=COL['leg'], lw=.6, z=2)
    b0, b1 = st['board_b_front'], st['board_b_rear']
    _rect(ax, 0, b0, c.board_w, b1 - b0, '#d8b97b', z=3)
    p0, p1 = st['p15_substrate']
    px0, _, px1, _ = ctx.p15_outline.bounds
    _rect(ax, px0, p0, px1 - px0, p1 - p0, '#b9c9e6', ec=COL['p15'], z=3)
    ax.add_patch(Rectangle((px0, p1), px1 - px0, b0 - p1, fc='none', ec=COL['p15'], ls=':', lw=.8, zorder=2))
    ax.text((px0 + px1) / 2, (p1 + b0) / 2, 'P15 components, mating connectors and\nH1-H3 supports (P15 owner; not drawn)',
            ha='center', va='center', fontsize=7, color=COL['p15'])
    pz0, pz1 = st['pad_and_stop']
    for patch in c.pad['patches']:
        x0, _, x1, _ = c.patch_poly(patch).bounds
        _rect(ax, x0, pz0, x1 - x0, pz1 - pz0, '#e78860', ec='#a94427', lw=.5, z=4)
    pl0, pl1 = st['plate']
    x0, _, x1, _ = c.plate['bounds']
    _rect(ax, x0, pl0, x1 - x0, pl1 - pl0, '#95afb8', z=4)

    def mount(ax, x, scale_lw=.5):
        _rect(ax, x - m['screw_head_diameter'] / 2, st['screw_head'][0], m['screw_head_diameter'], st['screw_head'][1] - st['screw_head'][0], '#dbc28e', lw=scale_lw, z=6)
        _rect(ax, x - fw['od'] / 2, st['front_washer'][0], fw['od'], st['front_washer'][1] - st['front_washer'][0], COL['peek'], lw=scale_lw, z=6)
        _rect(ax, x - s['flange_od'] / 2, pz0, s['flange_od'], s['height'], COL['peek'], lw=scale_lw, z=6)
        _rect(ax, x - s['pilot_od'] / 2, pz0 - s['pilot_length'], s['pilot_od'], s['pilot_length'], COL['peek'], lw=scale_lw, z=6)
        _rect(ax, x - m['washer_od'] / 2, st['rear_washer'][0], m['washer_od'], st['rear_washer'][1] - st['rear_washer'][0], COL['peek'], lw=scale_lw, z=6)
        _rect(ax, x - m['nut_across_flats'] / 2, st['nut'][0], m['nut_across_flats'], st['nut'][1] - st['nut'][0], '#dbc28e', lw=scale_lw, z=6)
        _rect(ax, x - 1, st['screw_shaft'][0], 2, st['screw_shaft'][1] - st['screw_shaft'][0], '#dbc28e', lw=scale_lw * .8, z=7)

    for h in c.holes:
        mount(ax, h['xy'][0])
        ax.text(h['xy'][0], st['screw_shaft'][1] + 1.2, h['ref'], ha='center', fontsize=8, fontweight='bold', color=COL['cooler'])
    for ref in ('H4', 'H5'):
        x = footprint(ctx.board, ref)['position'][0]
        ax.text(x, seat / 2, 'leg\n' + ('H4/H6' if ref == 'H4' else 'H5/H7'), ha='center', va='center', fontsize=6.5, color=COL['leg'])
    for label, zz in [('B front', b0), ('B rear', b1), ('plate', pl1), ('P15', p1)]:
        ax.text(112, zz, f'{label} {zz:g}', fontsize=7, va='center', color=COL['ink'])
    ax.annotate('pad P4', xy=(c.pad['patches'][3]['center'][0] + 4, (pz0 + pz1) / 2), xytext=(27, 14.6), fontsize=7.5,
                color='#a94427', arrowprops={'arrowstyle': '->', 'color': '#a94427', 'lw': .7})
    ax.annotate('pads P6/P7/P8 (overlap in this projection)', xy=(70, (pz0 + pz1) / 2), xytext=(52, 14.6), fontsize=7.5,
                color='#a94427', arrowprops={'arrowstyle': '->', 'color': '#a94427', 'lw': .7})
    ax.text((x0 + x1) / 2, (pl0 + pl1) / 2, f"plate {x1 - x0:g} x {c.plate['bounds'][3] - c.plate['bounds'][1]:g} x {c.plate['thickness']:g} "
            '(reliefs not visible in projection)', ha='center', va='center', fontsize=7, color='#1f3440', zorder=5)

    ax2 = fig.add_axes([.05, .09, .40, .36])
    ax2.set_aspect('equal')
    ax2.set_xlim(-9, 9)
    ax2.set_ylim(15.2, 28.6)
    ax2.set_facecolor('white')
    ax2.tick_params(labelsize=7.5, colors=COL['muted'])
    ax2.set_ylabel('installed Z (mm)', fontsize=9)
    ax2.set_xlabel('local X about the mount axis (mm)', fontsize=9)
    ax2.set_title('Assembled mount (to scale)', fontsize=10, loc='left', color=COL['ink'])
    _rect(ax2, -8, b0, 16, b1 - b0, '#d8b97b', z=2)
    _rect(ax2, -c.pcb['drill'] / 2, b0, c.pcb['drill'], b1 - b0, 'white', lw=.4, z=3)
    _rect(ax2, -8, pl0, 16, pl1 - pl0, '#95afb8', z=2)
    _rect(ax2, -c.plate['mount_hole_diameter'] / 2, pl0, c.plate['mount_hole_diameter'], pl1 - pl0, 'white', lw=.4, z=3)
    _rect(ax2, 4.5, pz0, 3.5, pz1 - pz0, '#e78860', ec='#a94427', z=3)
    mount(ax2, 0, .8)
    ticks = sorted({st['screw_head'][0], b0, b1, pl0, pl1, st['nut'][0], st['nut'][1], st['screw_shaft'][1]})
    ax2.set_yticks(ticks)
    ax2.set_yticklabels([f'{t:g}' for t in ticks], fontsize=7)

    ax3 = fig.add_axes([.52, .09, .44, .36])
    ax3.set_xlim(-11, 30)
    ax3.set_ylim(-1, 33)
    ax3.set_aspect('equal')
    ax3.axis('off')
    ax3.set_title('Exploded (separated along Z, not to installed spacing)', fontsize=10, loc='left', color=COL['ink'])
    order = [
        ('screw_head', 'PEEK screw ' + m['screw'], m['screw_head_diameter'], '#dbc28e'),
        ('front_washer', 'front washer ' + fw['part'], fw['od'], COL['peek']),
        ('board', 'Board B (component face down)', 12, '#d8b97b'),
        ('pad_and_stop', 'stop ' + s['part'] + ' (pad patches share this band)', s['flange_od'], COL['peek']),
        ('plate', 'plate PD15-plate-A1 (+Z contact face down)', 12, '#95afb8'),
        ('rear_washer', 'rear washer ' + m['washer'].split(',')[0], m['washer_od'], COL['peek']),
        ('nut', 'nut ' + m['nut'], m['nut_across_flats'], '#dbc28e'),
    ]
    y = 0.0
    for key, label, width, col in order:
        if key == 'board':
            lo, hi = b0, b1
        else:
            lo, hi = st[key]
        h = hi - lo
        _rect(ax3, -width / 2, y, width, h, col, z=3)
        if key == 'pad_and_stop':
            _rect(ax3, -s['pilot_od'] / 2, y - s['pilot_length'], s['pilot_od'], s['pilot_length'], COL['peek'], z=3)
        if key == 'screw_head':
            _rect(ax3, -1, y + h, 2, 2.2, '#dbc28e', z=3)
        ax3.text(7.0, y + h / 2, f'{label}\nz {lo:g} - {hi:g}', fontsize=7.5, va='center', color=COL['ink'])
        y += h + 3.3
    ax3.annotate('', xy=(-8.5, y - 2), xytext=(-8.5, 0), arrowprops={'arrowstyle': '->', 'color': COL['muted']})
    ax3.text(-9.1, y / 2, 'assembly order, rear / up', rotation=90, va='center', ha='right', fontsize=7.5, color=COL['muted'])
    title_block(fig, ctx, 'installed frame: native Board B rotated 180° about X, +18 mm Z; X = X_pcb')
    return save(fig, out, '07-stack-exploded')


def csv_tables(ctx, cad_dir):
    c = ctx.c
    files = []
    path = cad_dir / 'PCB-and-plate-hole-table.csv'
    with path.open('w', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(['Ref', 'PCB_X_mm', 'PCB_Y_mm', 'Rear_display_X_mm', 'CAD_X_mm', 'CAD_Y_mm', 'PCB_NPTH_mm', 'Plate_hole_mm',
                    'All_copper_keepout_dia_mm', 'Both_face_hardware_envelope_dia_mm'])
        for h in c.holes:
            x, y = h['xy']
            cx, cy = c.to_cad(x, y)
            w.writerow([h['ref'], fmt(x), fmt(y), fmt(c.mirror_x(x)), fmt(cx), fmt(cy), fmt(c.pcb['drill']),
                        fmt(c.plate['mount_hole_diameter']), fmt(c.pcb['keepout_diameter']), fmt(c.pcb['hardware_envelope_diameter'])])
    files.append(path)
    path = cad_dir / 'Pad-contact-table.csv'
    with path.open('w', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(['ID', 'Device', 'X_mm', 'Y_mm', 'Width_mm', 'Height_mm', 'Free_thickness_mm', 'Actual_gap_min_mm',
                    'Actual_gap_max_mm', 'Connected_rear_copper_mm2', 'Net'])
        rows = {r['patch']: r for r in ctx.patches}
        for p in c.pad['patches']:
            w.writerow([p['id'], p['device'], fmt(p['center'][0]), fmt(p['center'][1]), fmt(c.pad['cut_size'][0]),
                        fmt(c.pad['cut_size'][1]), fmt(c.pad['nominal_thickness']), fmt(c.pad['installed_gap_min']),
                        fmt(c.pad['installed_gap_max']), fmt(rows[p['id']]['connected_rear_fill_in_patch_mm2']), p['net']])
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
    return files

