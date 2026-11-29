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
PAGES = 10


class Pack:
    def __init__(self, path, ctx, drawings_dir):
        self.ctx, self.dir = ctx, Path(drawings_dir)
        self.c = canvas.Canvas(str(path), pagesize=(W, H), invariant=1, pageCompression=1)
        self.c.setTitle(f'{ctx.c.revision} - drawing pack')
        self.c.setAuthor('zudo-pd PD20 cooler generator')
        self.c.setSubject('Design files for fabrication review; not physically qualified')
        self.c.setCreator('scripts/pcb/pd20-cooler/cad/generate-cooler-cad.py')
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


def build_pack(ctx, drawings_dir, path, screen, thermal, compression):
    c = ctx.c
    k = Pack(path, ctx, drawings_dir)
    pl, pad, m = c.plate, c.pad, c.mount
    x0, y0, x1, y1 = pl['bounds']
    s = m['custom_stop']

    k.title(f'{c.revision} - PD20 B20 backside cooling plate', 'B20 + Board P r3, component face down / rear up. Drawing pack generated from the canonical contract and the final PCB.')
    k.c.setFillColor(AMBER)
    k.c.roundRect(40, H - 140, W - 80, 44, 7, fill=1, stroke=0)
    k.p('<b>Status: design files for fabrication review.</b> Not physically qualified (fit, insulation, compression, retention, thermal). '
        'Native KiCad verification of the PCB is recorded separately and is not established by this pack.', 54, H - 104, W - 108)
    y = H - 166
    y = k.p('Construction', 40, y, 540, HEAD)
    y = k.p(f"One {x1 - x0:g} x {y1 - y0:g} x {pl['thickness']:g} mm 6061-T6 plate, electrically FLOATING, clamped at the four existing B20 "
            f"corner supports H4-H7 (no new PCB hole). Two {pad['cut_size'][0]:g} x {pad['cut_size'][1]:g} mm {pad['product']} patches "
            f"({pad['nominal_thickness']} mm) over U1/D1 and the U3/D3 inverter island. Per corner: {m['screw']}, {m['washer']}, "
            f"PEEK stop {s['part']} ({s['height']:.2f} mm), printed 18 mm corner support.", 40, y, 540)
    y = k.table([['Ref', 'PCB X', 'PCB Y', 'CNC X', 'CNC Y']] +
                [[h['ref'], f"{h['xy'][0]:.3f}", f"{h['xy'][1]:.3f}", f"{c.to_cad(*h['xy'])[0]:.3f}", f"{c.to_cad(*h['xy'])[1]:.3f}"] for h in c.holes],
                40, y, [70, 112, 112, 112, 112], 10)
    y = k.p(f"<b>PCB:</b> existing Ø{c.pcb['hole_diameter']:.2f} NPTH H4-H7, unchanged; Ø{c.pcb['keepout_diameter']:g} copper void on "
            f"{', '.join(c.keepout['layers'])}; five GND stitching vias inside the H5/H6 voids removed.<br/>"
            f"<b>Plate:</b> Ø{pl['mount_hole_diameter']:.2f} +{pl['mount_hole_tolerance_plus']:.2f}/-{pl['mount_hole_tolerance_minus']:.2f} "
            f"mount holes, true position Ø{pl['hole_true_position_diameter']:.2f}.", 40, y, 540, SMALL)
    y = k.p('Drawing index', 40, y, 540, HEAD)
    k.table([['Sheet', 'Contents'], ['2', 'Front overlay on the final PCB'], ['3', 'Installed rear overlay (mirrored)'],
             ['4', 'Dimensioned plate and CNC datum'], ['5', 'Pad contact map from native rear fills'], ['6', 'Corner clamp section'],
             ['7', 'Custom PEEK stop and standard hardware'], ['8', 'Installed stack elevation and exploded mount'],
             ['9', 'Mount-site survey (why the corners are shared)'], ['10', 'Screens, compression and thermal sensitivity']], 40, y, [70, 470], 8.5)
    k.figure('02-rear-overlay', 640, 330, width=520)
    yy = k.p('Thermal - calculated sensitivity', 620, 312, 540, HEAD)
    gen = [r for r in thermal['rows'] if r['basis'] == 'generic sensitivity step']
    k.p(f"{thermal['label']}. At {c.thermal['ambient_C']} °C ambient with h={c.thermal['natural_convection_h_W_m2K']} W/m²K and "
        f"emissivity {c.thermal['emissivity']}, the plate upper face alone ({thermal['plate_net_area_used_mm2']:.1f} mm²) reaches "
        + ', '.join(f"{r['plate_temperature_C']:.1f} °C at {r['heat_into_plate_W']:g} W" for r in gen)
        + '. These are not junction-temperature predictions or measurements.', 620, yy, 540)
    k.footer()

    def sheet(name, paras):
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

    sheet('01-front-overlay', [
        ('h', 'FRONT / COMPONENT FACE'),
        ('b', 'Top-left PCB datum; X right, Y down. B20 outline 110 x 95 x 1.6 mm, y -10..85.'),
        ('b', 'Purple dashed polygons are the actual PD20_COOLER_* rule areas (Ø7, F.Cu, In1.Cu, In2.Cu and B.Cu).'),
        ('h', 'Shared corners'),
        ('b', 'H4-H7 keep their position, Ø3.0 drill and footprint. The support screw now also clamps the plate.'),
        ('h', 'Board P r3'),
        ('b', 'H1-H3 stay Board P r3 stack holes; their rear heads sit in reliefs R1 and R3.'),
    ])
    sheet('02-rear-overlay', [
        ('h', 'REAR VIEW IS MIRRORED'),
        ('b', '<b>X_display = 110 - X_pcb.</b> Machine only from the unmirrored PCB/CNC tables.'),
        ('h', 'Plate state: FLOATING'),
        ('b', 'Single aluminium plate; two separate reinforced insulating patches; PEEK stops. The metal support screws touch only the plate, '
              'the copper-free hole walls and the insulating supports.'),
        ('b', 'No insulation credit from soldermask, silkscreen, anodize or oxide.'),
        ('s', f"Minimum plate-to-PTH copper clearance at J5/J6/J7/J10/J11: {screen['minimum_relief_clearance_mm']:.3f} mm."),
    ])
    sheet('03-dimensioned-plate', [
        ('h', 'MACHINING DATUM'),
        ('b', f'CNC origin at PCB ({fmt(x0)}, {fmt(y1)}).<br/>Xcad = X - {fmt(x0)}<br/>Ycad = {fmt(y1)} - Y<br/>Units mm; no mirroring.'),
        ('h', 'CONTACT FACE'),
        ('b', f"STEP +Z face at z={fmt(pl['thickness'])} faces the PCB, pads and stops; z=0 is exposed upward in service."),
        ('s', f"Net area {screen['plate']['net_area_mm2']:.2f} mm²; nominal mass {screen['plate']['nominal_mass_g']:.1f} g."),
    ])
    sheet('04-pad-contact-map', [
        ('h', 'TWO PAD PATCHES'),
        ('b', f"{pad['manufacturer']} {pad['product']}, IDH {pad['manufacturer_idh']}. {pad['reinforcement']}."),
        ('b', f"Each {pad['cut_size'][0]:g} x {pad['cut_size'][1]:g}, cut ±{pad['cut_tolerance']:.2f}, placement ±{pad['placement_tolerance']:.2f}."),
        ('s', '<br/>'.join(f"{r['patch']}/{r['device']}: {r['connected_rear_fill_in_patch_mm2']:.2f} mm² connected {r['net']}; "
                           f"{r['device_thermal_holes']} thermal holes" for r in screen['patches'])),
    ])
    sheet('05-clamp-section', [('h', 'CORNER STACK'), ('b', 'Installed heights follow the contract installed_stack_mm.')])
    sheet('06-custom-parts', [('h', 'PEEK STOP'), ('b', 'Natural/unfilled PEEK only. Screws and washers are standard parts.')])
    sheet('07-stack-exploded', [('h', 'INSTALLED STACK'), ('b', f"Plate transform: {c.stack['installed_plate_transform']}.")])
    sheet('08-mount-site-survey', [('h', 'WHY THE CORNERS'), ('b', 'The saved B20 front face has no interior area for any fastener head; see mount-site-survey.json.')])

    k.title('Screens, compression and thermal sensitivity', 'Nominal 2D screens of the saved files and calculated sensitivities; physical acceptance remains open.')
    left, right, y = 40, 616, H - 104
    yl = k.p('Geometric screen (generated)', left, y, 530, HEAD)
    yl = k.table([['Patch', 'Connected mm²', 'Net', 'Land mm', 'Hole cover after reg. mm']] +
                 [[r['patch'], f"{r['connected_rear_fill_in_patch_mm2']:.2f}", r['net'], f"{r['nominal_plate_edge_or_witness_land_mm']:.2f}",
                   f"{r['thermal_hole_land_coverage_after_registration_mm']:.3f}"] for r in screen['patches']], left, yl, [60, 110, 110, 90, 160], 8.5)
    yl = k.table([['Item', 'Result']] +
                 [[f"Relief {r['reference']}", f"{r['plate_to_actual_PTH_pad_copper_mm']:.3f} mm (≥{r['required_min_mm']})"] for r in screen['through_hole_reliefs']] +
                 [[f"Head {h['reference']}", f"{h['plate_edge_gap_mm']:.3f} mm (≥{h['required_min_mm']})"] for h in screen['input_module_heads']] +
                 [[f"Seats {s_['hole']}", f"stop {s_['stop_od_seat_missing_area_mm2']:.3g} / washer {s_['washer_od_seat_missing_area_mm2']:.3g} mm² missing"] for s_ in screen['mount_seats']],
                 left, yl, [200, 330], 8)
    ck = compression['checks']
    yl = k.p('Compression (calculated)', left, yl, 530, HEAD)
    k.p(f"Stop alone: gap {ck['stop_alone_gap_mm'][0]:.2f}-{ck['stop_alone_gap_mm'][1]:.2f} mm. With the nominal "
        f"{s['height']:.2f} mm stop the calculated interior gap spans {ck['calculated_gap_range_nominal_stop_mm'][0]:.3f}-"
        f"{ck['calculated_gap_range_nominal_stop_mm'][1]:.3f} mm ({ck['calculated_gap_range_nominal_stop_with_flatness_mm'][0]:.3f}-"
        f"{ck['calculated_gap_range_nominal_stop_with_flatness_mm'][1]:.3f} mm with flatness), so the stop is chosen from the set "
        f"{', '.join(f'{v:.2f}' for v in ck['stop_set'])} mm by measuring W1/W3. Total pad force up to {ck['maximum_total_force_N']:.2f} N; "
        f"pad-induced bow {ck['pad_induced_bow_range_mm'][0]:.3f}-{ck['pad_induced_bow_range_mm'][1]:.3f} mm against the {ck['bow_limit_mm']:.2f} mm limit "
        f"(OPEN decisions: {', '.join(o['id'] for o in compression['open_items']) or 'none'}). {compression['label']}.", left, yl, 530, SMALL)
    yr = k.p('Thermal sensitivity', right, y, 530, HEAD)
    yr = k.table([['Heat into plate W', 'Basis', 'Plate °C']] + [[f"{r['heat_into_plate_W']:g}", r['basis'][:70], f"{r['plate_temperature_C']:.1f}"] for r in thermal['rows']],
                 right, yr, [90, 360, 80], 7.5)
    yr = k.p(f"{thermal['label']}. " + ' '.join(thermal['limits']), right, yr, 530, SMALL)
    yr = k.table([['Item', 'Requirement'],
                  ['Installed local pad gap', f"{pad['installed_gap_min']:.2f} ... {pad['installed_gap_max']:.2f} (witness holes)"],
                  ['Stop height / matched spread', f"{s['height']:.2f} ±{s['height_tolerance']:.2f} / ≤{s['matched_set_height_spread_max']:.2f}"],
                  ['Plate-to-PCB registration', f"≤{pl['maximum_assembly_registration_radial']:.2f} radial"],
                  ['Force before stops seat', f"≤{m['maximum_total_closing_force_N']:g} N total"],
                  ['Additional PCB bow', f"≤{m['maximum_added_board_bow_mm']:.2f}"],
                  ['Unpadded conductor clearance', f"≥{pl['minimum_measured_unpadded_conductor_clearance']:.2f} measured"]],
                 right, yr, [220, 310], 8.5)
    k.p(m['torque_status'] + ' Native KiCad verification is separate; physical fit, insulation, compression, retention and '
        'thermal qualification remain open.', right, yr, 530, SMALL)
    k.footer()
    if k.page != PAGES:
        raise ValueError(f'pack has {k.page} pages, expected {PAGES}')
    k.save()
