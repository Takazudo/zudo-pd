#!/usr/bin/env python3
"""Build the A1 review drawing pack. Vector text/tables plus reviewed plot PNGs."""
from pathlib import Path
import json
from reportlab.pdfgen import canvas
from reportlab.lib import colors
from reportlab.lib.pagesizes import A3,landscape
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph,Table,TableStyle
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.utils import ImageReader

ROOT=Path(__file__).resolve().parents[1]
D=json.loads((ROOT/'source/design.json').read_text())
T=json.loads((ROOT/'evidence/thermal-sensitivity.json').read_text())
for name,file in [('DejaVu','DejaVuSans.ttf'),('DejaVu-Bold','DejaVuSans-Bold.ttf'),('DejaVu-Italic','DejaVuSans-Oblique.ttf')]:
    pdfmetrics.registerFont(TTFont(name,'/usr/share/fonts/truetype/dejavu/'+file))
pdfmetrics.registerFontFamily('DejaVu',normal='DejaVu',bold='DejaVu-Bold',italic='DejaVu-Italic',boldItalic='DejaVu-Bold')
W,H=landscape(A3)
INK=colors.HexColor('#183142'); MUTED=colors.HexColor('#546876')
TEAL=colors.HexColor('#07868c'); PURPLE=colors.HexColor('#743bd4')
LIGHT=colors.HexColor('#f2f6f8'); AMBER=colors.HexColor('#fff0d7')
OUT=ROOT/'PD15-Cooler-A1-Drawings.pdf'
c=canvas.Canvas(str(OUT),pagesize=(W,H))
c.setTitle('PD15-Cooler-A1 — dimensioned design review')
c.setAuthor('PD15 design review')
style=ParagraphStyle('body',fontName='DejaVu',fontSize=10,leading=14,textColor=INK,spaceAfter=8)
small=ParagraphStyle('small',parent=style,fontSize=8.5,leading=11.5)
head=ParagraphStyle('head',parent=style,fontName='DejaVu-Bold',fontSize=13,leading=17,textColor=TEAL)

def p(text,x,y,width=230,sty=style):
    z=Paragraph(text,sty);w,h=z.wrap(width,999)
    if y-h<35:raise ValueError(('Page content below footer',text[:90],y,h))
    z.drawOn(c,x,y-h)
    return y-h-10

def table(rows,x,y,widths,fs=9,header=True):
    st=ParagraphStyle('cell',parent=style,fontSize=fs,leading=fs+3)
    processed=[[Paragraph(str(v),st) for v in row] for row in rows]
    q=Table(processed,colWidths=widths,hAlign='LEFT')
    cmds=[('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),7),('RIGHTPADDING',(0,0),(-1,-1),7),
          ('TOPPADDING',(0,0),(-1,-1),6),('BOTTOMPADDING',(0,0),(-1,-1),6),
          ('LINEBELOW',(0,0),(-1,0),.6,TEAL),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,LIGHT])]
    if header:cmds += [('BACKGROUND',(0,0),(-1,0),colors.HexColor('#dceeed'))]
    q.setStyle(TableStyle(cmds));tw,th=q.wrap(sum(widths),999)
    if y-th<35:raise ValueError(('Table below footer',y,th))
    q.drawOn(c,x,y-th)
    return y-th-14

def footer(page):
    c.setStrokeColor(colors.HexColor('#cdd7dc'));c.line(30,28,W-30,28)
    c.setFont('DejaVu',8);c.setFillColor(MUTED)
    c.drawString(30,15,'PD15-Cooler-A1 | 2026-11-29 JST | Base 914cea18 | mm | DO NOT SCALE | Native/physical gates open')
    c.drawRightString(W-30,15,f'{page} / 8')
    c.showPage()

def title(text,sub):
    c.setFillColor(INK);c.setFont('DejaVu-Bold',25);c.drawString(40,H-54,text)
    c.setFont('DejaVu',11);c.setFillColor(MUTED);c.drawString(40,H-77,sub)

def figure(name,x=6,y=48,width=908):
    f=ROOT/'drawings'/f'{name}.png'
    im=ImageReader(str(f));iw,ih=im.getSize();height=width*ih/iw
    c.drawImage(im,x,y,width=width,height=height)
    return height

# 1: drawing index and principal dimensions.
title('PD15 backside cooling plate','A1 design-review candidate — Board B + P15, front down / rear up')
c.setFillColor(AMBER);c.roundRect(40,H-145,W-80,48,7,fill=1,stroke=0)
p('<b>Native acceptance pending.</b> This package resolves a recommended four-hole construction. The isolated PCB is UNFILLED; it is not an ordering package. Physical thermal performance is unqualified.',54,H-107,W-108)
y=H-174
y=p('Recommended construction',40,y,530,head)
y=p('One 94 × 83 × 3 mm 6061-T6 plate; four reinforced 60 mil TGP3500ULM pads; M2 PEEK screws, washers and nuts; 1.20 mm positive PEEK stops. No component moves; one 1.0 mm top-edge GND detour.',40,y,530)
y=table([['Ref','PCB X','PCB Y','Plate X','Plate Y']]+[[h['ref'],f"{h['xy'][0]:.3f}",f"{h['xy'][1]:.3f}",f"{h['xy'][0]-8:.3f}",f"{84-h['xy'][1]:.3f}"] for h in D['holes']],40,y,[70,112,112,112,112],10)
y=p('<b>PCB:</b> Ø3.20 +0.10/−0.05 NPTH; true position Ø0.20. Copper exclusion Ø7 on all layers; both-face hardware envelope Ø6.<br/><b>Plate:</b> Ø2.60 +0.10/−0 mount holes; true position Ø0.10.',40,y,530)
y=p('Drawing index',40,y,530,head)
y=table([['Sheet','Contents'],['2','Actual front overlay and four-mount fit'],['3','Mirrored installed rear overlay'],['4','Dimensioned plate / machining datum'],['5','Pad contact map / actual filled copper'],['6','Complete mounting stack'],['7','Custom PEEK parts and setup gauge'],['8','Manufacturing, assembly and verification notes']],40,y,[70,448],8.5)
figure('02-rear-overlay',650,335,430)
p('Thermal limit — calculated sensitivity',610,310,535,head)
p('At 40°C ambient, assuming h=5 W/m²K and emissivity 0.8, the shared plate would reach about 65 / 88 / 108°C for 2 / 4 / 6 W entering it. These are sensitivity cases, not measured device temperatures. Full rated output is not qualified.',610,282,535)
p('Read DESIGN-REVIEW.md for calculations, assembly sequence, physical checks and primary sources. Use NATIVE-VERIFICATION-HANDOFF.md before any fabrication review. Keep all historical releases unchanged.',610,202,535)
footer(1)

# 2: front.
figure('01-front-overlay')
x=930;y=H-65
y=p('FRONT / COMPONENT FACE',x,y,225,head)
y=p('Coordinates: top-left PCB datum; X right, Y down. Board outline remains 110 × 85 × 1.6 mm.',x,y,225)
y=table([['Ref','X,Y mm']]+[[h['ref'],f"{h['xy'][0]:g}, {h['xy'][1]:g}"] for h in D['holes']],x,y,[52,174],9)
y=p('Purple dashed circles: Ø7 copper exclusion. Solid thin circles: Ø6 hardware reserve. New PCB drills: Ø3.2 NPTH.',x,y,225)
y=p('H8 below P15',x,y,225,head)
y=p('Head + front washer fit vertically. Install H8 before mating P15; remove P15 to service its screw.',x,y,225)
y=p('Current supports',x,y,225,head)
y=p('H1–H3 retain the input-module function. H4–H7 retain the adhesive legs. No existing support screw clamps the plate.',x,y,225)
y=p('One route change',x,y,225,head)
y=p('Replace only the specified top-edge GND branch with the 1.0 mm detour. Component positions, all original vias and power/ground rules are preserved.',x,y,225)
p('Actual source model screen: all 98 B+P15 fitted models considered. Native refill and DRC are still required.',x,y,225,small)
footer(2)

# 3: rear.
figure('02-rear-overlay')
x=930;y=H-65
y=p('REAR VIEW IS MIRRORED',x,y,225,head)
y=p('<b>Xdisplay = 110 − Xpcb.</b> This view shows the exposed rear in service. Use unmirrored PCB/CNC tables for machining.',x,y,225)
y=p('Plate state: FLOATING',x,y,225,head)
y=p('Single aluminium plate; four separate reinforced insulating patches. All cooler fasteners and stops are natural/unfilled PEEK.',x,y,225)
y=p('No insulation credit from soldermask, silkscreen, anodize or an assumed oxide film.',x,y,225)
y=p('Access and relief',x,y,225,head)
y=p('R1 opens the top probe row. R2 clears J6/J7. R3/R4 clear J5 and H3. R5/R6 clear J10/J11. All reliefs are full depth.',x,y,225)
y=p('W4/W6/W7/W8 are Ø3 plate-only gap/instrument witness holes. They do not add PCB holes.',x,y,225)
y=p('Repeat the hidden output legends on the exposed plate. Retain original PCB ink and include its thickness in measured pad gap.',x,y,225)
p('Actual unpadded conductor clearance ≥0.75 mm everywhere. Check real tails, fillets, heads, plate edges and screw openings; no sharp burrs.',x,y,225,small)
footer(3)

# 4: plate.
figure('03-dimensioned-plate')
x=930;y=H-65
y=p('MACHINING DATUM',x,y,225,head)
y=p('CNC origin is PCB (8,84).<br/>Xcad = Xpcb − 8<br/>Ycad = 84 − Ypcb<br/>Units mm; no mirroring.',x,y,225)
y=table([['Ref','CNC X,Y']]+[[h['ref'],f"{h['xy'][0]-8:g}, {84-h['xy'][1]:g}"] for h in D['holes']],x,y,[52,174],9)
y=p('CONTACT FACE',x,y,225,head)
y=p('STEP +Z face at z=3 faces the PCB/pads/stops. STEP z=0 is exposed upward in service. Preserve this face identity for selective finish masking.',x,y,225)
y=p('Profile ±0.15; thickness 3.00 ±0.10. Contact/stop coplanarity 0.05; Ra ≤1.6 µm.',x,y,225)
y=p('General edge break 0.30. On the contact face at mount holes and profile edges within 5 mm of each mount: edge break ≤0.10.',x,y,225)
p('Black anodize after machining; mask pad footprints +0.5 mm and stop seats. All dimensions after finish. Use the supplied DXF for full analytic profile; do not trace this sheet.',x,y,225,small)
footer(4)

# 5: pad map.
figure('04-pad-contact-map')
x=930;y=H-65
y=p('FOUR PAD PATCHES',x,y,225,head)
y=p('Henkel BERGQUIST TGP3500ULM, reinforced 60 mil / 1.524 mm, IDH2193745. Fiberglass reinforcement required.',x,y,225)
y=table([['Patch','Centre X,Y']]+[[q['id']+' / '+q['device'],f"{q['center'][0]:g}, {q['center'][1]:g}"] for q in D['pad']['patches']],x,y,[80,146],8.5)
y=p('Each patch: 14 × 16 mm, cut ±0.10. Place ±0.20 to plate datum. Verify plate-to-PCB registration ≤0.20 radial.',x,y,225)
y=p('Contact ownership',x,y,225,head)
y=p('U6/U7: GND. U8/U4: negative preregulator rail, nominal −14.145 V. Each has 12 thermal vias in this source.',x,y,225)
y=p('U3: no direct patch or quantified cooling credit. Do not count shared GND area twice.',x,y,225)
y=p('P8 also overlaps part of a +12 V via; insulation must cover it. P4 overlaps rear output-label ink.',x,y,225)
p('Incoming local thickness 1.45–1.60; measured installed contact gap 1.12–1.28. Calculated compression 11.72–30.0%. Actual filled areas must be checked after native refill.',x,y,225,small)
footer(5)

# 6,7: large section/custom plates.
figure('05-clamp-section',25,78,1140)
footer(6)
figure('06-custom-parts',25,60,1140)
footer(7)

# 8: exact notes and limits.
title('Manufacturing and acceptance notes','All dimensions mm; use with editable CAD, source/design.json and DESIGN-REVIEW.md')
left=40;right=616;y=H-108
yl=p('Through-relief table — PCB front coordinates',left,y,530,head)
rel=[['ID','X bounds / centre','Y bounds / centre','Radius'],
['R1','53 … 73.7','−5 … 7','1'],
['R2','−5 … 10.3','42 … 67.5','1'],
['R3','34.2 … 40.2','15.5 … 34.5','1'],
['R4','centre 32.1','centre 24.8','5'],
['R5','29.5 … 53.3','68.5 … 77.05','1'],
['R6','69.6 … 93.4','68.5 … 77.05','1']]
yl=table(rel,left,yl,[45,190,190,95],9)
yl=p('R1/R2 are clipped by the plate outside profile. R3 and R4 merge into one opening. Witness holes Ø3: W6(80.444,16), W7(83.444,34), W8(83.444,60), W4(27.84,60).',left,yl,530,small)
yl=p('Hardware per assembly',left,yl,530,head)
yl=table([['Qty','Part'],['4','NBK SPE-M2-10-P screw'],['4','NBK SPE-M2-N nut'],['4','NBK SPE-2-W rear washer'],['4','PD15-FW-A1 custom front washer'],['4','PD15-CS-A1 stop/pilot'],['4 setup','PD15-AG-A1 centring gauge; remove before service'],['4','14 × 16 × 1.524 reinforced TGP3500ULM patches']],left,yl,[65,455],9)
p('Natural/unfilled PEEK only. No metal, carbon-filled or antistatic substitution. The plate is ordinary machined sheet, not an unspecified aluminium-PCB blank.',left,yl,530,small)
yr=p('Compression and registration acceptance',right,y,530,head)
yr=table([['Item','Requirement'],['Installed local pad gap','1.12 … 1.28'],['Stop height / matched spread','1.20 ±0.02 / ≤0.02'],['Stop-to-plate-hole eccentricity','≤0.15, stepped gauges then inspection'],['Plate-to-PCB registration','≤0.20 radial across all fields'],['Force before stops seat','≤8 N total for four patches'],['Additional PCB bow','≤0.10'],['Unpadded conductor clearance','≥0.75 actual, every contact path'],['Initial torque / process ceiling','0.015 / 0.020 N·m; provisional']],right,yr,[220,310],9)
yr=p('The 8 N limit is pad-closing force, not final bolt preload. Stops control displacement; torque does not prove strain. Inspect local gaps, bearing, creep, thread retention and pad condition. Do not force a misaligned pattern together.',right,yr,530,small)
yr=p('Freeze before the PCB order',right,yr,530,head)
yr=p('Freeze H8–H11 and the GND detour in source owners; retain all current thermal vias and ground stitches; obtain two-pass native refill, DRC/parity, current-path and complete B+P15 mechanical acceptance on final hashes. Generate a NEW fabrication-review package. Never re-lock historical evidence.',right,yr,530)
yr=p('Evidence boundary',right,yr,530,head)
yr=p('Before/after circuit audits and supplemental geometric/solid-import checks passed. KiCad 10.0.6 native checks are NOT RUN: host 9.0.2 cannot load this source format. Physical fit, insulation, compression, retention and temperature qualification remain separate later work.',right,yr,530)
p('Primary material references: Henkel TGP3500ULM TDS + IDH2193745; NBK SPE-P/SPE-N/SPE-W; Hydro 6061 data. Complete source links and calculation assumptions are in DESIGN-REVIEW.md.',right,yr,530,small)
footer(8)
c.save()
print(OUT)
