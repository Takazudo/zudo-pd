"""A3 landscape drawing pack (vector text and tables plus the reviewed PNG sheets).

ReportLab's invariant mode fixes the creation date and document ID so the PDF is
byte-reproducible. Fonts are the DejaVu files bundled with Matplotlib, so no
host font path is required.
"""
from pathlib import Path

import matplotlib
from reportlab.lib import colors
from reportlab.lib.pagesizes import A3, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from reportlab.platypus import Paragraph, Table, TableStyle

from cooler_common import GENERATION_DATE_JST, fmt

FONT_DIR = Path(matplotlib.get_data_path()) / 'fonts/ttf'
for _name, _file in [('DejaVu', 'DejaVuSans.ttf'), ('DejaVu-Bold', 'DejaVuSans-Bold.ttf'), ('DejaVu-Italic', 'DejaVuSans-Oblique.ttf')]:
    pdfmetrics.registerFont(TTFont(_name, str(FONT_DIR / _file)))
pdfmetrics.registerFontFamily('DejaVu', normal='DejaVu', bold='DejaVu-Bold', italic='DejaVu-Italic', boldItalic='DejaVu-Bold')

W, H = landscape(A3)
INK = colors.HexColor('#183142')
MUTED = colors.HexColor('#546876')
TEAL = colors.HexColor('#07868c')
LIGHT = colors.HexColor('#f2f6f8')
AMBER = colors.HexColor('#fff0d7')
STYLE = ParagraphStyle('body', fontName='DejaVu', fontSize=10, leading=14, textColor=INK, spaceAfter=8)
SMALL = ParagraphStyle('small', parent=STYLE, fontSize=8.5, leading=11.5)
HEAD = ParagraphStyle('head', parent=STYLE, fontName='DejaVu-Bold', fontSize=13, leading=17, textColor=TEAL)
PAGES = 9


class Pack:
    def __init__(self, path, ctx, drawings_dir):
        self.ctx, self.dir = ctx, Path(drawings_dir)
        self.c = canvas.Canvas(str(path), pagesize=(W, H), invariant=1, pageCompression=1)
        self.c.setTitle(f'{ctx.c.revision} - drawing pack')
        self.c.setAuthor('zudo-pd PD15 cooler generator')
        self.c.setSubject('Design files for fabrication review; not physically qualified')
        self.c.setCreator('scripts/pcb/pd15-cooler/cad/generate-cooler-cad.py')
        self.page = 0

    def p(self, text, x, y, width=230, sty=STYLE):
        z = Paragraph(text, sty)
        _, h = z.wrap(width, 999)
        if y - h < 35:
            raise ValueError(('Page content below footer', text[:90]))
        z.drawOn(self.c, x, y - h)
        return y - h - 10

    def table(self, rows, x, y, widths, fs=9):
        st = ParagraphStyle('cell', parent=STYLE, fontSize=fs, leading=fs + 3)
        q = Table([[Paragraph(str(v), st) for v in row] for row in rows], colWidths=widths, hAlign='LEFT')
        q.setStyle(TableStyle([('VALIGN', (0, 0), (-1, -1), 'TOP'), ('LEFTPADDING', (0, 0), (-1, -1), 6),
                               ('RIGHTPADDING', (0, 0), (-1, -1), 6), ('TOPPADDING', (0, 0), (-1, -1), 4),
                               ('BOTTOMPADDING', (0, 0), (-1, -1), 4), ('LINEBELOW', (0, 0), (-1, 0), .6, TEAL),
                               ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, LIGHT]),
                               ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#dceeed'))]))
        _, th = q.wrap(sum(widths), 999)
        if y - th < 35:
            raise ValueError('Table below footer')
        q.drawOn(self.c, x, y - th)
        return y - th - 12

    def footer(self):
        self.page += 1
        c, ctx = self.c, self.ctx
        c.setStrokeColor(colors.HexColor('#cdd7dc'))
        c.line(30, 28, W - 30, 28)
        c.setFont('DejaVu', 8)
        c.setFillColor(MUTED)
        c.drawString(30, 15, f"{ctx.stamp()} | mm | DO NOT SCALE | fabrication review; not physically qualified")
        c.drawRightString(W - 30, 15, f'{self.page} / {PAGES}')
        c.showPage()

    def title(self, text, sub):
        self.c.setFillColor(INK)
        self.c.setFont('DejaVu-Bold', 24)
        self.c.drawString(40, H - 54, text)
        self.c.setFont('DejaVu', 11)
        self.c.setFillColor(MUTED)
        self.c.drawString(40, H - 76, sub)

    def figure(self, name, x=10, y=40, width=None, height=None):
        im = ImageReader(str(self.dir / f'{name}.png'))
        iw, ih = im.getSize()
        if width is None and height is None:
            width = W - 20
        if width is None:
            width = height * iw / ih
        height = width * ih / iw
        if y + height > H - 8:
            height = H - 8 - y
            width = height * iw / ih
        self.c.drawImage(im, x, y, width=width, height=height)

    def save(self):
        self.c.save()


def build_pack(ctx, drawings_dir, path, screen, thermal):
    c = ctx.c
    k = Pack(path, ctx, drawings_dir)
    pl, pad, m = c.plate, c.pad, c.mount
    x0, y0, x1, y1 = pl['bounds']

    k.title(f'{c.revision} - PD15 Board B backside cooling plate', 'Board B + P15, component face down / rear up. Drawing pack generated from the canonical contract and the final PCB.')
    k.c.setFillColor(AMBER)
    k.c.roundRect(40, H - 140, W - 80, 44, 7, fill=1, stroke=0)
    k.p('<b>Status: design files for fabrication review.</b> Not physically qualified (fit, insulation, compression, retention, thermal). '
        'Native KiCad verification of the PCB is recorded separately and is not established by this pack.', 54, H - 104, W - 108)
    y = H - 166
    y = k.p('Construction', 40, y, 540, HEAD)
    y = k.p(f"One {x1 - x0:g} x {y1 - y0:g} x {pl['thickness']:g} mm 6061-T6 plate, electrically FLOATING; four "
            f"{pad['cut_size'][0]:g} x {pad['cut_size'][1]:g} mm {pad['product']} patches ({pad['nominal_thickness']} mm); "
            f"{m['screw']} screws, {m['nut']} nuts, rear {m['washer'].split(',')[0]} washers; custom PEEK front washers "
            f"{m['front_washer']['part']} and {m['custom_stop']['height']:.2f} mm stops {m['custom_stop']['part']}.", 40, y, 540)
    y = k.table([['Ref', 'PCB X', 'PCB Y', 'CNC X', 'CNC Y']] +
                [[h['ref'], f"{h['xy'][0]:.3f}", f"{h['xy'][1]:.3f}", f"{c.to_cad(*h['xy'])[0]:.3f}", f"{c.to_cad(*h['xy'])[1]:.3f}"] for h in c.holes],
                40, y, [70, 112, 112, 112, 112], 10)
    h11 = c.hole('H11')
    y = k.p(f"<b>H11</b> moved from the design input X={fmt(h11['design_input_xy'][0])} to X={fmt(h11['xy'][0])} after native DRC; "
            f"its plate hole follows (CNC X {fmt(c.to_cad(*h11['xy'])[0])}).<br/>"
            f"<b>PCB:</b> Ø{c.pcb['drill']:.2f} +{c.pcb['drill_tolerance_plus']:.2f}/-{c.pcb['drill_tolerance_minus']:.2f} NPTH, true position Ø{c.pcb['hole_true_position_diameter']:.2f}; "
            f"Ø{c.pcb['keepout_diameter']:g} copper exclusion on every copper layer; Ø{c.pcb['hardware_envelope_diameter']:g} both-face envelope.<br/>"
            f"<b>Plate:</b> Ø{pl['mount_hole_diameter']:.2f} +{pl['mount_hole_tolerance_plus']:.2f}/-{pl['mount_hole_tolerance_minus']:.2f} mount holes, true position Ø{pl['hole_true_position_diameter']:.2f}.",
            40, y, 540, SMALL)
    y = k.p('Drawing index', 40, y, 540, HEAD)
    k.table([['Sheet', 'Contents'], ['2', 'Front overlay on the final PCB'], ['3', 'Installed rear overlay (mirrored)'],
             ['4', 'Dimensioned plate and CNC datum'], ['5', 'Pad contact map from native rear fills'], ['6', 'Clamp stack section'],
             ['7', 'Custom PEEK parts and setup gauge'], ['8', 'Installed stack elevation and exploded mount'],
             ['9', 'Screens, thermal sensitivity and acceptance notes']], 40, y, [70, 470], 8.5)
    k.figure('02-rear-overlay', 640, 330, width=520)
    yy = k.p('Thermal - calculated sensitivity', 620, 312, 540, HEAD)
    rows = thermal['rows']
    k.p(f"{thermal['label']}. At {c.thermal['ambient_C']} °C ambient with h={c.thermal['natural_convection_h_W_m2K']} W/m²K and "
        f"emissivity {c.thermal['emissivity']}, the plate upper face alone ({thermal['plate_net_area_used_mm2']:.1f} mm²) reaches "
        + ', '.join(f"{r['plate_temperature_C']:.1f} °C at {r['heat_into_plate_W']:g} W" for r in rows)
        + '. These are not junction-temperature predictions or measurements.', 620, yy, 540)
    k.footer()

    def sheet(name, heading, paras):
        im = ImageReader(str(k.dir / f'{name}.png'))
        iw, ih = im.getSize()
        width = 905
        height = min(width * ih / iw, H - 70)
        width = height * iw / ih
        k.figure(name, 10, H - 30 - height, width=width)
        x, y = 930, H - 60
        for kind, text in paras:
            y = k.p(text, x, y, 225, HEAD if kind == 'h' else SMALL if kind == 's' else STYLE)
        k.footer()

    sheet('01-front-overlay', '', [
        ('h', 'FRONT / COMPONENT FACE'),
        ('b', 'Top-left PCB datum; X right, Y down. Board outline 110 x 85 x 1.6 mm.'),
        ('b', 'Purple dashed polygons are the actual PD15_COOLER_* rule areas (Ø7, F.Cu and B.Cu). Thin circles: Ø6 hardware envelope.'),
        ('h', 'H8 below P15'),
        ('b', 'Install H8 before mating P15; remove P15 to service that screw.'),
        ('h', 'Existing supports'),
        ('b', 'H1-H3 keep the P15 function; H4-H7 keep the adhesive legs. No existing support clamps the plate.'),
        ('h', 'One route change'),
        ('b', 'The 1.0 mm F.Cu GND detour from the contract is highlighted.'),
    ])
    sheet('02-rear-overlay', '', [
        ('h', 'REAR VIEW IS MIRRORED'),
        ('b', '<b>X_display = 110 - X_pcb.</b> Machine only from the unmirrored PCB/CNC tables.'),
        ('h', 'Plate state: FLOATING'),
        ('b', 'Single aluminium plate; four separate reinforced insulating patches; all cooler fasteners and stops are natural/unfilled PEEK.'),
        ('b', 'No insulation credit from soldermask, silkscreen, anodize or oxide.'),
        ('h', 'Reliefs and witness holes'),
        ('b', 'R1 probe row, R2 J6/J7, R3/R4 J5 and H3, R5 J10, R6 J11. All through cuts. W4/W6/W7/W8 are plate-only Ø3 witness holes.'),
        ('s', f"Minimum plate-to-PTH copper clearance at J5/J6/J7/J10/J11: {screen['minimum_relief_clearance_mm']:.3f} mm."),
    ])
    sheet('03-dimensioned-plate', '', [
        ('h', 'MACHINING DATUM'),
        ('b', f'CNC origin at PCB ({fmt(x0)}, {fmt(y1)}).<br/>Xcad = X - {fmt(x0)}<br/>Ycad = {fmt(y1)} - Y<br/>Units mm; no mirroring.'),
        ('h', 'CONTACT FACE'),
        ('b', f"STEP +Z face at z={fmt(pl['thickness'])} faces the PCB, pads and stops; z=0 is exposed upward in service."),
        ('b', f"Profile ±{pl['profile_tolerance']:.2f}; thickness {pl['thickness']:.2f} ±{pl['thickness_tolerance']:.2f}; contact/stop flatness {pl['contact_and_stop_flatness']:.2f}."),
        ('s', f"Net area {screen['plate']['net_area_mm2']:.2f} mm²; nominal mass {screen['plate']['nominal_mass_g']:.1f} g at {screen['plate']['density_g_cm3']} g/cm³."),
    ])
    sheet('04-pad-contact-map', '', [
        ('h', 'FOUR PAD PATCHES'),
        ('b', f"{pad['manufacturer']} {pad['product']}, IDH {pad['manufacturer_idh']}. {pad['reinforcement']}."),
        ('b', f"Each {pad['cut_size'][0]:g} x {pad['cut_size'][1]:g}, cut ±{pad['cut_tolerance']:.2f}, placement ±{pad['placement_tolerance']:.2f}."),
        ('h', 'Measured from the final PCB'),
        ('s', '<br/>'.join(f"{r['patch']}/{r['device']}: {r['connected_rear_fill_in_patch_mm2']:.2f} mm² connected; "
                           f"{r['thermal_vias']} vias; land {r['nominal_plate_edge_or_witness_land_mm']:.2f} mm"
                           for r in screen['patches'])),
        ('s', 'Unrelated conductors under a patch must be insulated by the pad and are excluded from the thermal area.'),
    ])
    sheet('05-clamp-section', '', [('h', 'CLAMP STACK'), ('b', 'Installed heights follow the contract installed_stack_mm.')])
    sheet('06-custom-parts', '', [('h', 'CUSTOM PEEK PARTS'), ('b', 'Natural/unfilled PEEK only. STEP files carry each part on its own local datum.')])
    sheet('07-stack-exploded', '', [('h', 'INSTALLED STACK'), ('b', 'Plate transform: Rx(180°) then translate (8, 84, 23.8); never mirror the plate solid.')])

    k.title('Screens, thermal sensitivity and acceptance notes', 'Nominal 2D screens of the saved files; physical acceptance remains open.')
    left, right, y = 40, 616, H - 104
    yl = k.p('Geometric screen (generated)', left, y, 530, HEAD)
    yl = k.table([['Patch', 'Connected mm²', 'Contract mm²', 'Land mm', 'Via cover after reg. mm']] +
                 [[r['patch'], f"{r['connected_rear_fill_in_patch_mm2']:.2f}", f"{r['contract_recorded_connected_rear_fill_mm2']:.2f}",
                   f"{r['nominal_plate_edge_or_witness_land_mm']:.2f}", f"{r['thermal_via_annulus_coverage_after_registration_mm']:.3f}"]
                  for r in screen['patches']], left, yl, [60, 110, 110, 90, 160], 8.5)
    yl = k.table([['Item', 'Result']] +
                 [[f"Relief {r['reference']}", f"{r['plate_to_actual_PTH_pad_copper_mm']:.3f} mm (≥{r['required_min_mm']})"] for r in screen['through_hole_reliefs']] +
                 [[f"Head {h['reference']} ({h['role']})", f"{h['plate_edge_gap_mm']:.3f} mm (≥{h['required_min_mm']})"] for h in screen['existing_heads']] +
                 [[f"Stop seat {s['hole']}", f"missing {s['stop_seat_missing_area_mm2']:.3g} mm²; edge margin {s['nominal_flange_edge_to_nearest_plate_edge_mm']:.3f} mm"] for s in screen['mount_seats']],
                 left, yl, [200, 330], 8)
    yr = k.p('Thermal sensitivity', right, y, 530, HEAD)
    yr = k.table([['Heat into plate W', 'Plate temperature °C']] + [[f"{r['heat_into_plate_W']:g}", f"{r['plate_temperature_C']:.1f}"] for r in rows],
                 right, yr, [200, 200], 9)
    yr = k.p(f"{thermal['label']}. " + ' '.join(c.thermal['limits']), right, yr, 530, SMALL)
    yr = k.p('Compression and registration acceptance', right, yr, 530, HEAD)
    yr = k.table([['Item', 'Requirement'],
                  ['Installed local pad gap', f"{pad['installed_gap_min']:.2f} ... {pad['installed_gap_max']:.2f}"],
                  ['Stop height / matched spread', f"{m['custom_stop']['height']:.2f} ±{m['custom_stop']['height_tolerance']:.2f} / ≤{m['custom_stop']['matched_set_height_spread_max']:.2f}"],
                  ['Stop-to-plate-hole eccentricity', f"≤{m['maximum_stop_to_plate_hole_eccentricity']:.2f}"],
                  ['Plate-to-PCB registration', f"≤{pl['maximum_assembly_registration_radial']:.2f} radial"],
                  ['Force before stops seat', f"≤{m['maximum_total_closing_force_N']:g} N total"],
                  ['Additional PCB bow', f"≤{m['maximum_added_board_bow_mm']:.2f}"],
                  ['Unpadded conductor clearance', f"≥{pl['minimum_measured_unpadded_conductor_clearance']:.2f} measured"],
                  ['Initial torque / process ceiling', f"{m['initial_seating_torque_Nm']} / {m['torque_process_ceiling_Nm']} N·m (provisional)"]],
                 right, yr, [220, 310], 8.5)
    k.p(m['torque_status'] + ' Native KiCad verification is separate; physical fit, insulation, compression, retention and '
        'thermal qualification remain open.', right, yr, 530, SMALL)
    k.footer()
    if k.page != PAGES:
        raise ValueError(f'pack has {k.page} pages, expected {PAGES}')
    k.save()
