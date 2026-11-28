#!/usr/bin/env python3
"""Regenerate PD15-Cooler-A1 plate/stop CAD, drawings and isolated PCB candidate.

Usage: python source/generate_design.py --repo /path/to/zudo-pd
Requires cadquery, shapely, matplotlib, numpy, ezdxf. Never edits the input repo.
STEP exports are individual custom parts only, not populated PCB assemblies.
Native KiCad refill/DRC is deliberately NOT substituted by this program.
"""
from pathlib import Path
import argparse, copy, csv, hashlib, json, math, shutil, sys, uuid
import numpy as np
import cadquery as cq
import ezdxf
from shapely.geometry import Point, Polygon, LineString, box
from shapely.ops import unary_union
from shapely import make_valid
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon as MPolygon, Circle, Rectangle, FancyArrowPatch
from matplotlib.path import Path as MPath
from matplotlib.patches import PathPatch

ROOT=Path(__file__).resolve().parents[1]
D=json.loads((ROOT/'source/design.json').read_text())
G=json.loads((ROOT/'evidence/board-b-geometry.json').read_text())
P=json.loads((ROOT/'evidence/pattern-a1.json').read_text())
OUT=ROOT/'drawings'; CAD=ROOT/'cad'
COL={'ink':'#183142','muted':'#546876','plate':'#07868c','hole':'#743bd4','gnd':'#639b92','neg':'#d79855','hot':'#d65b35','copper':'#78909c'}

def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def uid(s): return str(uuid.uuid5(uuid.NAMESPACE_URL,'PD15-Cooler-A1/'+s))
def rr(b,r):
    x0,y0,x1,y1=b
    return box(x0+r,y0+r,x1-r,y1-r).buffer(r,quad_segs=32)
def patch_poly(p):
    x,y=p['center']; w,h=D['pad']['cut_size']; return box(x-w/2,y-h/2,x+w/2,y+h/2)
def plate_geom(mounts=True,witness=True):
    q=rr(D['plate']['bounds'],D['plate']['corner_radius'])
    for r in D['plate']['through_reliefs']:
        c=rr(r['bounds'],r['radius']) if r['kind']=='roundrect' else Point(r['center']).buffer(r['radius'],quad_segs=64)
        q=q.difference(c)
    if mounts:
        for h in D['holes']: q=q.difference(Point(h['xy']).buffer(D['plate']['mount_hole_diameter']/2,quad_segs=64))
    if witness:
        for h in D['plate']['gap_witness_holes']: q=q.difference(Point(h['xy']).buffer(h['diameter']/2,quad_segs=64))
    assert q.geom_type=='Polygon' and q.is_valid
    return q

def plot_poly(ax,geom,fc='none',ec='black',alpha=1,lw=.5,z=1,mirror=False):
    if geom.is_empty:return
    if geom.geom_type in ('MultiPolygon','GeometryCollection'):
        for g in geom.geoms: plot_poly(ax,g,fc,ec,alpha,lw,z,mirror)
        return
    if geom.geom_type!='Polygon':return
    verts=[];codes=[]
    for ring in [geom.exterior,*geom.interiors]:
        coords=list(ring.coords)
        verts.extend([(110-x if mirror else x,y) for x,y in coords]);codes.extend([MPath.MOVETO]+[MPath.LINETO]*(len(coords)-2)+[MPath.CLOSEPOLY])
    ax.add_patch(PathPatch(MPath(verts,codes),facecolor=fc,edgecolor=ec,alpha=alpha,lw=lw,zorder=z))

def base_ax(title,subtitle,figsize=(12,10)):
    fig,ax=plt.subplots(figsize=figsize)
    fig.patch.set_facecolor('#f6f8fa');ax.set_facecolor('white')
    ax.set_aspect('equal');ax.set_xlim(-7,117);ax.set_ylim(92,-7)
    ax.set_xticks(np.arange(0,111,10));ax.set_yticks(np.arange(0,86,10));ax.grid(color='#e8edf0',lw=.5)
    ax.tick_params(labelsize=8,colors=COL['muted']);ax.set_xlabel('X (mm)',fontsize=10);ax.set_ylabel('Y (mm)',fontsize=10)
    fig.suptitle(title,fontsize=19,fontweight='bold',x=.12,ha='left',y=.97,color=COL['ink'])
    fig.text(.12,.932,subtitle,fontsize=10,color=COL['muted'])
    fig.text(.12,.025,'PD15-Cooler-A1 | 2026-11-29 JST | Base 914cea18 | DESIGN REVIEW - native refill/DRC pending',fontsize=8,color=COL['muted'])
    fig.subplots_adjust(top=.89,bottom=.10,left=.10,right=.96)
    return fig,ax

def savefig(fig,name):
    fig.savefig(OUT/(name+'.png'),dpi=190,facecolor=fig.get_facecolor())
    fig.savefig(OUT/(name+'.svg'),facecolor=fig.get_facecolor())
    plt.close(fig)

def draw_board(ax,side,mirror=False,components=True):
    transform=lambda x:110-x if mirror else x
    plot_poly(ax,box(0,0,110,85),fc='#eef5ef',ec='#344d42',lw=1,z=1,mirror=mirror)
    for z in G['zones']:
        if side not in z['layer']:continue
        color=COL['gnd'] if z['net']==['GND'] else COL['neg']
        for p in z['polygons']:
            if side not in p['layer']:continue
            plot_poly(ax,make_valid(Polygon(p['points'])),fc=color,ec='none',alpha=.32,z=2,mirror=mirror)
    removed={r['uuid'] for r in P['reroute']['remove']}
    # Extracted tracks carry geometry but no UUID in some generator versions.
    old_pairs={(tuple(r['start']),tuple(r['end'])) for r in P['reroute']['remove']}
    for t in G['tracks']:
        if side not in t['layer']:continue
        if (tuple(t['start']),tuple(t['end'])) in old_pairs:continue
        xy=[t['start'],t['end']]
        ax.plot([transform(x) for x,y in xy],[y for x,y in xy],color='#486b72',lw=max(.23,t['width']*.75),alpha=.50,zorder=3)
    if side=='F.Cu':
        xy=P['reroute']['add']['path'];ax.plot([transform(x) for x,y in xy],[y for x,y in xy],color=COL['hole'],lw=2.1,zorder=7)
    for p in G['pads']:
        through=p['type'] in ('thru_hole','np_thru_hole')
        if not through and side not in p['layers']:continue
        plot_poly(ax,Polygon(p['corners']),fc='#a18656' if through else '#c3a86d',ec='#7d693e',lw=.25,alpha=.80,z=4,mirror=mirror)
        if through:
            x,y=p['position'];dr=p['drill'][0] if p['drill'] else 1
            if isinstance(dr,str):dr=.8
            ax.add_patch(Circle((transform(x),y),float(dr)/2,fc='white',ec='#5c5138',lw=.3,zorder=5))
    for v in G['vias']:
        x,y=v['position'];ax.add_patch(Circle((transform(x),y),v['size']/2,fc='#c3ad7c',ec='#4f686d',lw=.25,zorder=4))
        ax.add_patch(Circle((transform(x),y),v['drill']/2,fc='#edf4ee',ec='none',zorder=5))
    if components:
        for f in G['footprints']:
            if f['ref'].startswith(('H','FID','TP')) or f['ref']=='P1':continue
            b=f.get('courtyard_bbox')
            if not b:continue
            hot=f['ref'] in ('U3','U4','U6','U7','U8')
            plot_poly(ax,box(*b),fc='#fff1e0' if hot else '#e2e7e7',ec='#475560',alpha=.88 if hot else .78,lw=.6,z=6,mirror=mirror)
            x,y=f['position'];ax.text(transform(x),y,f['ref'],ha='center',va='center',fontsize=6 if not hot else 8,fontweight='bold' if hot else 'normal',color=COL['ink'],zorder=7)
    for h in D['holes']:
        x,y=h['xy'];x=transform(x)
        ax.add_patch(Circle((x,y),3.5,fc='white',ec=COL['hole'],ls='--',lw=1,alpha=.90,zorder=9))
        ax.add_patch(Circle((x,y),3,fill=False,ec=COL['hole'],lw=.55,zorder=10))
        ax.add_patch(Circle((x,y),1.6,fc=COL['hole'],ec='white',lw=.5,zorder=11))
        dy=6 if y<10 else -6
        ax.text(x,y+dy,h['ref'],ha='center',va='center',fontsize=9,fontweight='bold',color=COL['hole'],zorder=15,bbox={'facecolor':'white','edgecolor':'none','alpha':.90,'pad':1.2})

def overlays():
    fig,ax=base_ax('Four dedicated mounts - front / component face','Actual PCB copper, pads and front courtyards. P15 is projected on this face; heads are below P15 in Z.')
    draw_board(ax,'F.Cu',False,True)
    plot_poly(ax,box(-.5,12,39.5,39),fc='#698bbb',ec='#405b86',alpha=.12,lw=1.4,z=8)
    ax.text(5,13.3,'P15 projection',fontsize=8,color='#294b76',zorder=12)
    plot_poly(ax,plate_geom(False,False),fc='none',ec=COL['plate'],lw=1.0,z=8)
    ax.annotate('H8 head fits below P15.\nFit before mating P15.',xy=(15,21.5),xytext=(3,44),fontsize=8,color=COL['ink'],arrowprops={'arrowstyle':'->','color':COL['hole']},bbox={'facecolor':'white','edgecolor':'none','alpha':.95},zorder=20)
    ax.annotate('1.0 mm GND reroute\nonly; no component move',xy=(80,7),xytext=(84,26),fontsize=8,color=COL['ink'],arrowprops={'arrowstyle':'->','color':COL['hole']},bbox={'facecolor':'white','edgecolor':'none','alpha':.95},zorder=20)
    savefig(fig,'01-front-overlay')
    fig,ax=base_ax('Installed rear view - mirrored','View from the exposed rear: Xdisplay = 110 - Xpcb. Hole and pad identifiers refer to front-view coordinate tables.')
    draw_board(ax,'B.Cu',True,False)
    plot_poly(ax,plate_geom(),fc='#45bbc2',ec=COL['plate'],alpha=.18,lw=1.5,z=6,mirror=True)
    for p in D['pad']['patches']:
        plot_poly(ax,patch_poly(p),fc=COL['hot'],ec='#a94427',alpha=.30,lw=1.2,z=8,mirror=True)
        x,y=p['center'];ax.text(110-x,y,p['id']+' / '+p['device'],fontsize=9,fontweight='bold',ha='center',color='#7d331e',zorder=10)
    for h in D['plate']['gap_witness_holes']:
        x,y=h['xy'];ax.add_patch(Circle((110-x,y),1.5,fc='white',ec=COL['plate'],lw=.8,zorder=10))
        ax.text(110-x,y-2.4,h['id'],ha='center',fontsize=6,color=COL['plate'],zorder=11)
    for text,y in [('-12V',45.46),('GND',50.54),('+12V',56.7),('+5V',64.0)]:
        ax.text(110-16.7,y,text+' >',fontsize=7.0,ha='center',va='center',color='#173943',fontweight='bold',zorder=12,bbox={'facecolor':'white','edgecolor':'none','alpha':.75,'pad':1})
    ax.text(110-17.84,36,'U3: no pad\nno direct cooling credit',ha='center',fontsize=8,color=COL['muted'],zorder=12,bbox={'facecolor':'white','edgecolor':'none','alpha':.8,'pad':2})
    ax.text(56,48,'Single floating aluminium plate\nFour separate insulating pad patches',ha='center',fontsize=10,fontweight='bold',color=COL['plate'],zorder=12,bbox={'facecolor':'white','edgecolor':'none','alpha':.9,'pad':3})
    savefig(fig,'02-rear-overlay')

def dimension(ax,a,b,text,offset=0,color='#334f60'):
    a=np.array(a,dtype=float);b=np.array(b,dtype=float)
    ax.annotate('',xy=b,xytext=a,arrowprops={'arrowstyle':'<->','lw':.65,'color':color,'shrinkA':0,'shrinkB':0})
    mid=(a+b)/2
    ax.text(mid[0],mid[1]-1.0 if a[1]==b[1] else mid[1],text,fontsize=7,color=color,ha='center',va='bottom' if a[1]==b[1] else 'center',rotation=0 if a[1]==b[1] else 90,bbox={'facecolor':'white','edgecolor':'none','pad':.6})

def plate_drawing():
    fig,ax=base_ax('Plate drawing - contact-face projection','Coordinates shown are Board B front-view millimetres. CNC/DXF origin: (Xpcb=8, Ypcb=84), +Ycad upward.')
    ax.grid(False)
    plot_poly(ax,plate_geom(),fc='#e7edef',ec='#273b48',lw=1.4,z=2)
    for h in D['holes']:
        x,y=h['xy'];ax.plot([x-2,x+2],[y,y],color=COL['hole'],lw=.5);ax.plot([x,x],[y-2,y+2],color=COL['hole'],lw=.5)
        align='left' if x<20 else 'right' if x>90 else 'left'
        tx=x+4 if align=='left' else x-4;ty=y+5 if y<10 else y-4
        ax.text(tx,ty,f"{h['ref']}  ({x:g}, {y:g})\nplate Ø2.6 +0.10/-0",ha=align,fontsize=8,color=COL['hole'])
    for r in D['plate']['through_reliefs']:
        if r['kind']=='circle':x,y=r['center']
        else:x=(r['bounds'][0]+r['bounds'][2])/2;y=(r['bounds'][1]+r['bounds'][3])/2
        if r['id']=='R2':x=7;y=55
        if r['id']=='R1':y=3
        ax.text(x,y,r['id'],fontsize=8,ha='center',va='center',color=COL['ink'])
    for p in D['pad']['patches']:
        plot_poly(ax,patch_poly(p),fc='none',ec=COL['hot'],lw=.8,z=4)
        x,y=p['center'];ax.text(x,y,p['id']+' contact\n14 × 16',ha='center',fontsize=8,color=COL['hot'])
    for h in D['plate']['gap_witness_holes']:
        x,y=h['xy'];ax.text(x+2,y-2,h['id']+' Ø3',fontsize=6.5,color=COL['plate'])
    dimension(ax,(8,-3),(102,-3),'94.00 overall')
    dimension(ax,(107,1),(107,84),'83.00 overall')
    ax.text(48,47,'6061-T6 | 3.00 ±0.10 thick\nOutline R1.5; relief R1.0 unless circle\nEdge break 0.3; near stop seats ≤0.10\nPad areas + stop seats: Ra ≤1.6 µm\nContact/seat coplanarity 0.05\nSTEP +Z / z=3 is the contact face',fontsize=8,ha='center',va='center',color=COL['ink'])
    ax.text(47,81,'All holes and reliefs THROUGH.\nNo electrical insulation credit from finish.',fontsize=7.5,ha='center',color=COL['muted'])
    savefig(fig,'03-dimensioned-plate')

def pad_map():
    fig,ax=base_ax('Pad map - rear copper in front coordinates','UNMIRRORED projection of source-cached fills. Actual connected copper is shaded; U6/U7 share GND.')
    draw_board(ax,'B.Cu',False,False)
    for p in D['pad']['patches']:
        plot_poly(ax,patch_poly(p),fc='white',ec=COL['hot'],alpha=.62,lw=1.2,z=7)
        match=next(q for q in P['patches'] if q['ref']==p['device'])
        z=G['zones'][match['zone_index']]['polygons'][match['polygon_index']]
        q=make_valid(Polygon(z['points'])).intersection(patch_poly(p))
        plot_poly(ax,q,fc=COL['neg'] if 'PRE' in p['net'] else COL['gnd'],ec='none',alpha=.85,z=8)
        for v in match['thermal_vias']:
            x,y=v['position'];ax.add_patch(Circle((x,y),.55,fc='white',ec=COL['hot'],lw=.7,zorder=9))
        x,y=p['center'];ax.text(x,y,f"{p['device']}\n{q.area:.1f} mm²\n12 vias",ha='center',va='center',fontsize=8,fontweight='bold',color=COL['ink'],zorder=10,bbox={'facecolor':'white','alpha':.8,'edgecolor':'none','pad':1})
    ax.annotate('+12 V via also under P8 edge;\ninsulate it, exclude from\nnegative thermal-area count.',xy=(80.3227,64.7576),xytext=(84,49),fontsize=8,color=COL['ink'],arrowprops={'arrowstyle':'->'},bbox={'facecolor':'white','edgecolor':'none','alpha':.95},zorder=12)
    ax.text(42,49,'P4 overlaps rear +12V / +5V ink.\nRetain ink, account for print thickness,\nand duplicate rail legends on plate.',fontsize=7.5,ha='center',color=COL['muted'],zorder=12,bbox={'facecolor':'white','edgecolor':'none','alpha':.9,'pad':2})
    savefig(fig,'04-pad-contact-map')

def section():
    fig=plt.figure(figsize=(13,8));fig.patch.set_facecolor('#f6f8fa')
    ax=fig.add_axes([.06,.16,.50,.70]);ax.set_aspect('equal');ax.set_xlim(-7,9);ax.set_ylim(-5,10);ax.axis('off')
    def rect(x,y,w,h,c,ec='#2d4653',lw=.7):ax.add_patch(Rectangle((x,y),w,h,facecolor=c,edgecolor=ec,lw=lw))
    # z=0 at PCB rear, installed rear/up is positive.
    rect(-7,-1.6,14,1.6,'#d8b97b');rect(-1.6,-1.6,3.2,1.6,'#f6f8fa')
    stop=D['mount']['custom_stop']; fw=D['mount']['front_washer']
    rect(-stop['pilot_od']/2,-1.3,stop['pilot_od'],1.3,'#e9d6a8');rect(-stop['flange_od']/2,0,stop['flange_od'],1.2,'#e9d6a8')
    rect(-1.1,-1.3,2.2,2.5,'#f6f8fa')
    rect(-7,1.2,14,3,'#95afb8');rect(-1.3,1.2,2.6,3,'#f6f8fa')
    rect(4,0,3,1.2,'#e78860')
    rect(-fw['od']/2,-2.1,fw['od'],.5,'#e9d6a8');rect(-fw['bore']/2,-2.1,fw['bore'],.5,'#f6f8fa')
    rect(-1.75,-3.4,3.5,1.3,'#dbc28e');rect(-1,-2.1,2,10,'#dbc28e')
    rect(-2,4.2,4,.5,'#e9d6a8');rect(-2,4.7,4,1.6,'#dbc28e')
    for y in np.arange(-1.8,7.7,.4):ax.plot([-.95,.95],[y,y+.19],color='#a98d5d',lw=.4)
    ax.text(-6.8,-4.25,'FRONT / components down',fontsize=9,color=COL['ink'])
    ax.text(-6.8,9.2,'REAR / upward in service',fontsize=9,color=COL['ink'])
    ax.annotate('',xy=(7.9,8.1),xytext=(7.9,0),arrowprops={'arrowstyle':'<->'});ax.text(8.3,4,'7.9 tip above rear',rotation=90,va='center',fontsize=8)
    fig.text(.06,.94,'Complete insulated clamp stack',fontsize=20,fontweight='bold',color=COL['ink'])
    fig.text(.60,.83,'TOP TO BOTTOM',fontsize=11,fontweight='bold',color=COL['plate'])
    lines=[
      ('PEEK nut','NBK SPE-M2-N, AF4 × 1.6'),
      ('PEEK washer','NBK SPE-2-W, Ø4 / Ø2.1 × 0.5'),
      ('Aluminium plate','6061-T6, 3.00 mm; Ø2.6 passage'),
      ('Positive stop / pilot','PD15-CS-A1, flange Ø4.5 × 1.20; bore Ø2.2'),
      ('Pilot inside PCB','Ø2.80 × 1.30; no bottoming in ≥1.44 PCB'),
      ('PCB','1.6 mm nominal; Ø3.2 NPTH, Ø7 copper void'),
      ('Front PEEK washer','PD15-FW-A1: Ø5 / Ø2.2 × 0.5; head projects 1.8'),
      ('PEEK screw','SPE-M2-10-P, head Ø3.5 × 1.3; M2 × 10'),
    ]
    y=.78
    for title,desc in lines:
        fig.text(.60,y,title,fontsize=10,fontweight='bold',color=COL['ink']);fig.text(.60,y-.025,desc,fontsize=8.6,color=COL['muted']);y-=.073
    fig.text(.06,.075,'At the heat field (right of section): reinforced 1.524 mm pad compressed to 1.12–1.28 mm.\nStops control displacement. They do not prove PCB flatness, pad force, insulation or screw retention.',fontsize=10,color=COL['ink'])
    fig.text(.06,.025,'PD15-Cooler-A1 | Section schematic: exact thicknesses; lateral cut is illustrative, not a component location.',fontsize=8,color=COL['muted'])
    savefig(fig,'05-clamp-section')

def cq_rr(b,r,height):
    # Machining coords: X=xpcb-8, Y=84-ypcb. Plate +Z/z=3 contact face.
    x0,y0,x1,y1=b;cx=(x0+x1)/2-8;cy=84-(y0+y1)/2
    return cq.Workplane('XY').center(cx,cy).rect(x1-x0,y1-y0).extrude(height).edges('|Z').fillet(r)

def custom_parts_drawing():
    fig=plt.figure(figsize=(14,9));fig.patch.set_facecolor('#f6f8fa')
    fig.text(.055,.945,'Custom insulating parts and setup gauge',fontsize=21,fontweight='bold',color=COL['ink'])
    fig.text(.055,.905,'All dimensions mm. Natural / unfilled PEEK. Machined parts; do not substitute printed, carbon-filled or antistatic material.',fontsize=10,color=COL['muted'])
    panels=[(.06,'PD15-CS-A1 | 4 required'),(.37,'PD15-FW-A1 | 4 required'),(.68,'PD15-AG-A1 | 4 temporary')]
    axes=[]
    for x,title in panels:
        fig.text(x,.855,title,fontsize=13,fontweight='bold',color=COL['plate'])
        ax=fig.add_axes([x,.39,.27,.42]);ax.set_aspect('equal');ax.axis('off');axes.append(ax)
    ax=axes[0];ax.set_xlim(-3.5,4.5);ax.set_ylim(-2.8,4.5)
    def rec(ax,x,y,w,h):ax.add_patch(Rectangle((x,y),w,h,fc='#e9d6a8',ec=COL['ink'],lw=1))
    s=D['mount']['custom_stop'];r=s['flange_od']/2;pr=s['pilot_od']/2;br=s['bore']/2
    rec(ax,-r,0,2*r,s['height']);rec(ax,-pr,-s['pilot_length'],2*pr,s['pilot_length'])
    ax.add_patch(Rectangle((-br,-s['pilot_length']),2*br,s['height']+s['pilot_length'],fc='#f6f8fa',ec=COL['ink'],lw=.7))
    dimension(ax,(-r,2.2),(r,2.2),'Ø4.50 ±0.03')
    dimension(ax,(3.2,0),(3.2,1.2),'1.20')
    dimension(ax,(3.2,-1.3),(3.2,0),'1.30')
    ax.text(0,-2.35,'Pilot Ø2.80 ±0.03; length 1.30 ±0.03\nBore Ø2.20 ±0.03 THROUGH; flange 1.20 ±0.02',ha='center',fontsize=7.5,color=COL['ink'])
    ax.text(0,3.5,'z=0 seats on PCB rear\nPilot points into PCB',ha='center',fontsize=8,color=COL['muted'])
    ax=axes[1];ax.set_xlim(-3.5,4.5);ax.set_ylim(-2.8,4.5)
    fw=D['mount']['front_washer'];rec(ax,-2.5,0,5,.5)
    ax.add_patch(Rectangle((-1.1,0),2.2,.5,fc='#f6f8fa',ec=COL['ink'],lw=.7))
    dimension(ax,(-2.5,2),(2.5,2),'Ø5.00 ±0.03')
    dimension(ax,(3.2,0),(3.2,.5),'0.50 ±0.03')
    ax.text(0,-1.2,'Bore Ø2.20 ±0.03 THROUGH\nFlat parallel faces; remove all burrs',ha='center',fontsize=8,color=COL['ink'])
    ax.text(0,3.5,'Front / screw-head side only\nRear washer: stock NBK SPE-2-W',ha='center',fontsize=8,color=COL['muted'])
    ax=axes[2];ax.set_xlim(-4,4.5);ax.set_ylim(-6.6,5.6)
    a=D['mount']['alignment_tool'];rec(ax,-3,0,6,4);rec(ax,-1.275,-2.8,2.55,2.8);rec(ax,-1.075,-5.2,2.15,2.4)
    dimension(ax,(-3,4.9),(3,4.9),'Handle Ø6 × 4')
    dimension(ax,(2,-2.8),(2,0),'2.80 ±0.05')
    dimension(ax,(2,-5.2),(2,-2.8),'2.40 ±0.05')
    ax.text(-1.7,-1.5,'Ø2.55\n±0.01',ha='right',fontsize=8,color=COL['ink'])
    ax.text(-1.7,-4.3,'Ø2.15\n±0.01',ha='right',fontsize=8,color=COL['ink'])
    ax.text(0,-6.25,'Two pilot axes: radial offset ≤0.015\nSetup only; remove before service',ha='center',fontsize=7.7,color=COL['muted'])
    notes=[
      ('STOP SET','Matched set height spread ≤0.02. Bearing-face parallelism 0.02.\nFaces Ra ≤1.6 µm. Edge break ≤0.05; no sharp bore lip.\nPilot must remain short of the PCB front face.'),
      ('WASHER','Face flatness 0.03; Ra ≤1.6 µm. Edge break ≤0.05.\nSupports the front of the Ø3.2 NPTH. No metal insert.\nInspect local PCB bearing and PEEK creep after cycling.'),
      ('ALIGNMENT','Plate pilot is shorter than 2.90 min plate thickness.\nDiametric clearances + axis offset bound drift to 0.140.\nVerify final stop/plate-hole eccentricity ≤0.15.'),
    ]
    for (x,_),(title,body) in zip(panels,notes):
        fig.text(x,.30,title,fontsize=10,fontweight='bold',color=COL['ink']);fig.text(x,.215,body,fontsize=8.5,linespacing=1.55,color=COL['muted'])
    fig.text(.06,.13,'Assembly: centre four stops with four gauges; seat PCB without force; replace one gauge at a time with a screw.\nKeep the remaining gauges in place while starting the rear nut. Measure registration and gaps before tightening in a cross pattern.',fontsize=10,color=COL['ink'])
    fig.text(.06,.04,'PD15-Cooler-A1 | 2026-11-29 JST | Custom parts are a design candidate; physical fit, force, retention and creep remain unqualified.',fontsize=8,color=COL['muted'])
    savefig(fig,'06-custom-parts')

def export_cad():
    p=D['plate'];s=cq_rr(p['bounds'],p['corner_radius'],p['thickness'])
    for r in p['through_reliefs']:
        if r['kind']=='roundrect':c=cq_rr(r['bounds'],r['radius'],p['thickness'])
        else:x,y=r['center'];c=cq.Workplane('XY').center(x-8,84-y).circle(r['radius']).extrude(p['thickness'])
        s=s.cut(c)
    for h in D['holes']:
        x,y=h['xy'];s=s.cut(cq.Workplane('XY').center(x-8,84-y).circle(p['mount_hole_diameter']/2).extrude(p['thickness']))
    for h in p['gap_witness_holes']:
        x,y=h['xy'];s=s.cut(cq.Workplane('XY').center(x-8,84-y).circle(h['diameter']/2).extrude(p['thickness']))
    assert s.val().isValid() and len(s.solids().vals())==1
    cq.exporters.export(s,str(CAD/'PD15-plate-A1.step'))
    cq.exporters.export(s,str(CAD/'PD15-plate-A1.stl'),tolerance=.01,angularTolerance=.03)
    stop=D['mount']['custom_stop']
    cs=cq.Workplane('XY').circle(stop['flange_od']/2).circle(stop['bore']/2).extrude(stop['height'])
    pilot=cq.Workplane('XY').circle(stop['pilot_od']/2).circle(stop['bore']/2).extrude(-stop['pilot_length'])
    cs=cs.union(pilot)
    assert cs.val().isValid() and len(cs.solids().vals())==1
    cq.exporters.export(cs,str(CAD/'PD15-CS-A1.step'))
    cq.exporters.export(cs,str(CAD/'PD15-CS-A1.stl'),tolerance=.005,angularTolerance=.05)
    fw=D['mount']['front_washer']
    washer=cq.Workplane('XY').circle(fw['od']/2).circle(fw['bore']/2).extrude(fw['thickness'])
    a=D['mount']['alignment_tool']
    tool=cq.Workplane('XY').circle(a['handle_od']/2).extrude(a['handle_length'])
    tool=tool.union(cq.Workplane('XY').circle(a['plate_pilot_od']/2).extrude(-a['plate_pilot_length']))
    tool=tool.union(cq.Workplane('XY').workplane(offset=-a['plate_pilot_length']).circle(a['stop_tip_od']/2).extrude(-a['stop_tip_length']))
    for name,shape in [('PD15-FW-A1',washer),('PD15-AG-A1',tool)]:
        assert shape.val().isValid() and len(shape.solids().vals())==1
        cq.exporters.export(shape,str(CAD/(name+'.step')))
    # Exact analytic arc/line DXF from the contact plane.
    cq.exporters.export(s.faces('<Z'),str(CAD/'PD15-plate-A1.dxf'))
    # CadQuery exports this face about its bounding-box centre. Restore the
    # explicit machining datum used by STEP, the tables and pad DXF.
    dxf=ezdxf.readfile(CAD/'PD15-plate-A1.dxf')
    for entity in dxf.modelspace():
        entity.translate(47,41.5,0)
    dxf.saveas(CAD/'PD15-plate-A1.dxf')
    dxf=ezdxf.readfile(CAD/'PD15-plate-A1.dxf')
    circles=[e for e in dxf.modelspace() if e.dxftype()=='CIRCLE']
    for hole in D['holes']:
        x,y=hole['xy']; target=(x-8,84-y)
        assert any(abs(e.dxf.radius-1.3)<1e-7 and math.dist((e.dxf.center.x,e.dxf.center.y),target)<1e-7 for e in circles)
    q=plate_geom();area=q.area
    check={'revision':D['revision'],'plate_valid_solid':True,'plate_solid_count':1,'plate_volume_mm3':s.val().Volume(),'plate_area_from_2d_mm2':area,'analytic_3d_minus_polygon_volume_mm3':s.val().Volume()-area*p['thickness'],'plate_nominal_mass_g':s.val().Volume()*2.70/1000,'stop_valid_solid':True,'stop_volume_mm3':cs.val().Volume(),'plate_DXF_mount_coordinate_check':'PASS after datum restoration','edge_break_note':'Nominal CAD is sharp edged; general 0.3 mm edge break, local contact-face edge break <=0.10 mm near mounts. Finished edge break is a manufacturing operation, not insulation.'}
    assert abs(check['analytic_3d_minus_polygon_volume_mm3'])<.10
    # Reopen actual exported STEP and inspect volume/bounds.
    for name,shape in [('PD15-plate-A1',s),('PD15-CS-A1',cs),('PD15-FW-A1',washer),('PD15-AG-A1',tool)]:
        re=cq.importers.importStep(str(CAD/(name+'.step'))).val();bb=re.BoundingBox()
        check[name]={'reimport_valid':re.isValid(),'volume_difference_mm3':re.Volume()-shape.val().Volume(),'bounds_mm':[bb.xmin,bb.ymin,bb.zmin,bb.xmax,bb.ymax,bb.zmax]}
        assert re.isValid() and abs(re.Volume()-shape.val().Volume())<1e-4
    (ROOT/'evidence/cad-validation.json').write_text(json.dumps(check,indent=2)+'\n')
    # Pad die-cut layout, four same-size patches; positions here are their installation coordinates.
    doc=ezdxf.new('R2010');doc.units=4;ms=doc.modelspace()
    doc.layers.new('PAD_CUT');doc.layers.new('IDENTIFICATION')
    for p0 in D['pad']['patches']:
        pts=[(x-8,84-y) for x,y in patch_poly(p0).exterior.coords]
        ms.add_lwpolyline(pts,close=True,dxfattribs={'layer':'PAD_CUT'})
        x,y=p0['center'];ms.add_text(p0['id']+' '+p0['device'],dxfattribs={'height':1.8,'insert':(x-13,84-y),'layer':'IDENTIFICATION'})
    doc.saveas(CAD/'PD15-pad-contact-map-A1.dxf')
    return check

def csv_tables():
    with (CAD/'PCB-and-plate-hole-table.csv').open('w') as f:
        w=csv.writer(f);w.writerow(['Ref','PCB_X_mm','PCB_Y_mm','Rear_display_X_mm','CAD_X_mm','CAD_Y_mm','PCB_NPTH_mm','Plate_hole_mm','All_copper_keepout_dia_mm','Both_face_hardware_envelope_dia_mm'])
        for h in D['holes']:
            x,y=h['xy'];w.writerow([h['ref'],x,y,110-x,x-8,84-y,3.2,2.6,7,6])
    with (CAD/'Pad-contact-table.csv').open('w') as f:
        w=csv.writer(f);w.writerow(['ID','Device','X_mm','Y_mm','Width_mm','Height_mm','Free_thickness_mm','Actual_gap_min_mm','Actual_gap_max_mm','Connected_rear_copper_mm2','Net'])
        for p in D['pad']['patches']:w.writerow([p['id'],p['device'],*p['center'],14,16,1.524,1.12,1.28,p['connected_rear_fill_in_patch_mm2'],p['net']])

def pcb_candidate(repo):
    sys.path.insert(0,str(repo/'scripts/schgen'))
    from sexp import load,find_all,atom,parse,tokenize
    source=repo/'boards/board-b/board-b.kicad_pcb'
    assert sha(source)==D['board_b_sha256'], 'Source drift: review current source; do not silently apply.'
    assert sha(repo/'boards/board-p15/board-p15-draft.kicad_pcb')==D['board_p15_sha256']
    tree=load(source);work=copy.deepcopy(tree)
    def tag(n):return atom(n[0]) if isinstance(n,list) and n else None
    def ser(n,depth=0):
        if not isinstance(n,list):return json.dumps(n[1],ensure_ascii=False) if n[0]=='str' else n[1]
        if all(not isinstance(v,list) for v in n):return '('+' '.join(ser(v) for v in n)+')'
        return '('+' '.join(ser(v) for v in n if not isinstance(v,list))+''.join('\n'+'\t'*(depth+1)+ser(v,depth+1) for v in n if isinstance(v,list))+'\n'+'\t'*depth+')'
    remove={r['uuid'] for r in P['reroute']['remove']}
    removed=[]
    for node in list(work):
        if tag(node)=='segment' and atom(find_all(node,'uuid')[0][1]) in remove:
            removed.append(copy.deepcopy(node));work.remove(node)
    assert len(removed)==2
    path=P['reroute']['add']['path']
    for i,(a,b) in enumerate(zip(path,path[1:])):
        work.append(parse(tokenize(f'(segment (start {a[0]} {a[1]}) (end {b[0]} {b[1]}) (width 1) (layer "F.Cu") (net "GND") (uuid "{uid("reroute-"+str(i))}"))')))
    fp_template='''(footprint "zudo-pd:Cooler_M2_PEEK_NPTH3.2_A1" (layer "F.Cu") (uuid "{uuid}") (at {x} {y})
      (property "Reference" "{ref}" (at 0 -4 0) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))
      (property "Value" "M2_PEEK_STOP_NPTH3.2" (at 0 4 0) (layer "F.Fab") (hide yes) (effects (font (size 1 1) (thickness 0.15))))
      (attr board_only exclude_from_pos_files exclude_from_bom)
      (fp_circle (center 0 0) (end 3 0) (stroke (width 0.05) (type solid)) (fill no) (layer "F.CrtYd"))
      (fp_circle (center 0 0) (end 3 0) (stroke (width 0.05) (type solid)) (fill no) (layer "B.CrtYd"))
      (fp_circle (center 0 0) (end 2.5 0) (stroke (width 0.05) (type solid)) (fill no) (layer "F.Fab"))
      (fp_circle (center 0 0) (end 2.25 0) (stroke (width 0.05) (type solid)) (fill no) (layer "B.Fab"))
      (pad "" np_thru_hole circle (at 0 0) (size 3.2 3.2) (drill 3.2) (layers "*.Cu" "*.Mask") (uuid "{pad_uuid}"))
      (embedded_fonts no))'''
    for h in D['holes']:
        x,y=h['xy'];ref=h['ref']
        fp=parse(tokenize(fp_template.format(uuid=uid(ref),pad_uuid=uid(ref+'-pad'),ref=ref,x=x,y=y)));work.append(fp)
        points=' '.join(f'(xy {x+3.502*math.cos(2*math.pi*i/128):.6f} {y+3.502*math.sin(2*math.pi*i/128):.6f})' for i in range(128))
        # circumscribed polygon: its minimum radial boundary exceeds 3.5 mm.
        rule=f'''(zone (layers "F.Cu" "B.Cu") (uuid "{uid(ref+'-keepout')}") (name "PD15_COOLER_{ref}") (hatch edge 0.5)
          (connect_pads (clearance 0)) (min_thickness 0.25)
          (keepout (tracks not_allowed) (vias not_allowed) (pads not_allowed) (copperpour not_allowed) (footprints allowed))
          (placement (enabled no) (sheetname ""))
          (fill (thermal_gap 0.5) (thermal_bridge_width 0.5) (island_removal_mode 0))
          (polygon (pts {points})))'''
        work.append(parse(tokenize(rule)))
    # Stale cached fills are removed intentionally: a user cannot mistake them for refill evidence.
    fill_count=0
    for z in find_all(work,'zone'):
        for node in list(z):
            if tag(node) in ('filled_polygon','filled_areas_thickness'):
                z.remove(node);fill_count+=1
    candidate=ROOT/'candidate/board-b-cooler-A1-UNFILLED.kicad_pcb'
    candidate.write_text(ser(work)+'\n')
    parsed=load(candidate)
    assert len(find_all(parsed,'footprint'))==len(find_all(tree,'footprint'))+4
    assert len(find_all(parsed,'segment'))==len(find_all(tree,'segment'))+2
    assert len(find_all(parsed,'via'))==len(find_all(tree,'via'))
    oldfps={atom(next(n for n in find_all(f,'property') if atom(n[1])=='Reference')[2]):f for f in find_all(tree,'footprint')}
    newfps={atom(next(n for n in find_all(f,'property') if atom(n[1])=='Reference')[2]):f for f in find_all(parsed,'footprint')}
    assert all(newfps[k]==v for k,v in oldfps.items())
    assert find_all(parsed,'via')==find_all(tree,'via')
    assert find_all(parsed,'setup')==find_all(tree,'setup')
    assert find_all(parsed,'gr_line')==find_all(tree,'gr_line')
    old_tracks=[x for x in find_all(tree,'segment') if atom(find_all(x,'uuid')[0][1]) not in remove]
    assert all(x in find_all(parsed,'segment') for x in old_tracks)
    for oldz,newz in zip(find_all(tree,'zone'),find_all(parsed,'zone')[:6]):
        assert [x for x in oldz if tag(x) not in ('filled_polygon','filled_areas_thickness')]==newz
    record={'source_sha256':sha(source),'candidate_sha256':sha(candidate),'source_component_footprints_preserved':89,'added_board_only_holes':4,'removed_segments':2,'added_segments':4,'all_original_vias_preserved':len(find_all(tree,'via')),'original_zone_outlines_and_settings_preserved':6,'added_dual_layer_keepout_rule_areas':4,'stale_fill_records_removed':fill_count,'schematic_and_P15_unchanged':True,'source_data_semantic_check':'PASS for stated edit boundary; not native KiCad validation','native_load_refill_DRC':'NOT RUN','note':'Candidate retains source model paths; apply to an isolated checkout at boards/board-b/board-b.kicad_pcb for model resolution. Never export this UNFILLED candidate for order.'}
    (ROOT/'evidence/candidate-edit-boundary.json').write_text(json.dumps(record,indent=2)+'\n')
    shutil.copyfile(repo/'boards/board-b/board-b.kicad_pro',ROOT/'candidate/board-b-cooler-A1-UNFILLED.kicad_pro')
    # Export board-only footprint for source-owner integration; keepout areas are board-level in this candidate.
    fp=fp_template.format(uuid=uid('library'),pad_uuid=uid('library-pad'),ref='REF**',x=0,y=0)
    (ROOT/'candidate/Cooler_M2_PEEK_NPTH3.2_A1.kicad_mod').write_text(fp+'\n')
    return record

def geometric_checks():
    plate=plate_geom();rows=[]
    for p in D['pad']['patches']:
        q=patch_poly(p);lost=q.difference(plate).area
        margin=q.distance(plate.boundary)
        rows.append({'patch':p['id'],'outside_plate_mm2':lost,'nominal_plate_edge_margin_mm':margin})
        assert lost<1e-8
    tails=[]
    for ref in ('J5','J6','J7','J10','J11'):
        pads=[p for p in G['pads'] if p['ref']==ref]
        shape=unary_union([Polygon(p['corners']) for p in pads]);clearance=plate.distance(shape)
        tails.append({'reference':ref,'plate_to_actual_PTH_pad_edge_mm':clearance,'through_relief':True})
        assert clearance>=2.0-1e-6
    heads=[]
    for f in G['footprints']:
        if f['ref'] not in ('H1','H2','H3','H4','H5','H6','H7'):continue
        x,y=f['position'];gap=plate.distance(Point(x,y).buffer(3.0,quad_segs=64))
        heads.append({'reference':f['ref'],'assumed_head_diameter_mm':6,'plate_edge_gap_mm':gap})
        assert gap>.65
    matches=[]
    for h in D['holes']:
        x,y=h['xy'];match=next(r for r in P['holes'] if r['ref']==h['ref']);assert h['xy']==match['xy_mm']
        stop_ring=Point(x,y).buffer(D['mount']['custom_stop']['flange_od']/2,quad_segs=64).difference(Point(x,y).buffer(1.31,quad_segs=64))
        lost=stop_ring.difference(plate_geom(mounts=False)).area
        matches.append({'hole':h['ref'],'stop_seat_missing_area_mm2':lost});assert lost<1e-7
    # Known uncertainty: real solder fillets/tails, board warpage and support-head dimensions need physical checks.
    result={'scope':'2D geometry against current source pads and stated Ø6 existing-head envelope; exact CAD solid validity checked separately','patches':rows,'through_hole_reliefs':tails,'existing_heads':heads,'mount_seats':matches,'plate_net_area_mm2':plate.area,'status':'PASS - geometric screening only','not_proven':['Native KiCad refill/DRC','Actual solder fillet/tail envelopes','Physical insulation/contact/gap/bow/retention','Thermal performance']}
    (ROOT/'evidence/plate-clearance-screen.json').write_text(json.dumps(result,indent=2)+'\n')
    return result

def thermal_table(area):
    eps=.8;h=5;amb=313.15;sig=5.670374419e-8;A=area*1e-6
    rows=[]
    for q in [2,4,6,11.444]:
        lo=amb;hi=600
        for _ in range(80):
            t=(lo+hi)/2;p=A*(h*(t-amb)+eps*sig*(t**4-amb**4))
            if p<q:lo=t
            else:hi=t
        rows.append({'heat_into_plate_W':q,'plate_temperature_C':(lo+hi)/2-273.15})
    result={'status':'CALCULATED SENSITIVITY, NOT PREDICTION OR MEASUREMENT','top_area_mm2':area,'ambient_C':40,'natural_convection_h_W_m2K':5,'emissivity_assumption':.8,'underside_edge_convection_credit':False,'equation':'Q=A*[h*(Tp-Ta)+epsilon*sigma*(Tp^4-Ta^4)]','rows':rows,'pad_total_area_mm2':896,'calculated_modulus_force_N_at_20_percent':4.928,'calculated_modulus_force_N_at_30_percent':7.392,'strain_min_percent':(1-1.28/1.45)*100,'strain_max_percent':(1-1.12/1.60)*100,'pad_modulus_extrapolation_not_guaranteed':True}
    (ROOT/'evidence/thermal-sensitivity.json').write_text(json.dumps(result,indent=2)+'\n')
    return result

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--repo',type=Path,required=True);args=ap.parse_args()
    for p in (OUT,CAD,ROOT/'evidence',ROOT/'candidate'):p.mkdir(exist_ok=True)
    checks=geometric_checks();cad=export_cad();csv_tables();pcb=pcb_candidate(args.repo.resolve());thermal_table(checks['plate_net_area_mm2'])
    overlays();plate_drawing();pad_map();section();custom_parts_drawing()
    print(json.dumps({'revision':D['revision'],'plate_area_mm2':cad['plate_area_from_2d_mm2'],'plate_mass_g':cad['plate_nominal_mass_g'],'candidate_sha256':pcb['candidate_sha256'],'native_refill_DRC':'NOT RUN'}))

if __name__=='__main__':main()
