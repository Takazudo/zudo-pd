#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["cadquery==2.6.1"]
# ///
"""Supplemental model/fastener envelope screen; NOT native KiCad acceptance.

Loads the exact current footprint/model nodes. Imports every fitted STEP model,
applies the saved model offset/rotation and footprint rotation, and independently
reconstructs WRL point bounds. Compares transformed STEP bounds to a retained
native receipt after checking model/PCB hashes and reporting other input drift.
Does not write CAD or reuse a historical full-assembly acceptance status.
"""
import hashlib, itertools, json, math, re, sys
from pathlib import Path
import cadquery as cq

ROOT=Path('/workspace/scratch/f9d19db4e08b/zudo-pd')
OUT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'scripts/schgen'))
from sexp import load,atom,find_all

HOLES={'H8':(15,21.5),'H9':(77,4),'H10':(11.5,80.5),'H11':(98.9,80.5)}
RECEIPT=ROOT/'boards/board-b/assembly-preview-p15/verification.json'
receipt=json.loads(RECEIPT.read_text())

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def vals(node,key):
    a=find_all(node,key)
    return [atom(v) for v in a[0][1:]] if a else []
def vector(node,key):return [float(atom(v)) for v in find_all(find_all(node,key)[0],'xyz')[0][1:]]
def bbox_shape(s):
    b=s.BoundingBox();return [b.xmin,b.ymin,b.zmin,b.xmax,b.ymax,b.zmax]
def bbox_points(ps):return [min(p[k] for p in ps) for k in range(3)]+[max(p[k] for p in ps) for k in range(3)]
def bbox_gap(a,b):return math.sqrt(sum(max(0,a[k]-b[k+3],b[k]-a[k+3])**2 for k in range(3)))
def expanded(b,xy=.25,z=.25):return [b[0]-xy,b[1]-xy,b[2]-z,b[3]+xy,b[4]+xy,b[5]+z]
def union(a,b):return [min(a[k],b[k]) for k in range(3)]+[max(a[k],b[k]) for k in range(3,6)]
def p15_points(ps):return [(-y-.5,-x-12,11.1-z) for x,y,z in ps]
def p15_bbox(b):return bbox_points(p15_points(itertools.product([b[0],b[3]],[b[1],b[4]],[b[2],b[5]])))
def rotation_xy(x,y,a):
    c,s=math.cos(math.radians(a)),math.sin(math.radians(a))
    return x*c-y*s,x*s+y*c

checked={};receipt_drift=[]
for p,expected in {**receipt['model_sources_sha256'],**receipt['verification_sources_sha256']}.items():
    actual=sha(ROOT/p)
    if actual!=expected:
        if p in receipt['model_sources_sha256']:raise ValueError('Retained model source differs: '+p)
        receipt_drift.append({'path':p,'retained_sha256':expected,'current_sha256':actual})
    checked[p]=actual
for key,p in [('board-b','boards/board-b/board-b.kicad_pcb'),('board-p15','boards/board-p15/board-p15-draft.kicad_pcb')]:
    if sha(ROOT/p)!=receipt['pcb_sha256'][key]:raise ValueError('PCB differs from retained receipt')
    checked[p]=sha(ROOT/p)
if sha(ROOT/'boards/board-b/mechanical.json')!=receipt['mechanical_spec_sha256']:raise ValueError('Mechanical spec differs')

model_cache={};wrl_cache={};parts={};details=[];missing=[];dnp=[];native_max_delta=0
for board,path,key in [('B','boards/board-b/board-b.kicad_pcb','board-b'),('P15','boards/board-p15/board-p15-draft.kicad_pcb','board-p')]:
    pcb=ROOT/path
    for fp in find_all(load(pcb),'footprint'):
        props={atom(p[1]):atom(p[2]) for p in find_all(fp,'property')};ref=props['Reference'];attrs=vals(fp,'attr')
        if 'dnp' in attrs:dnp.append(board+'/'+ref);continue
        models=find_all(fp,'model')
        if not models:missing.append(board+'/'+ref);continue
        if vals(fp,'layer')!=['F.Cu'] or len(models)!=1:raise ValueError('Unsupported side or model grouping: '+board+'/'+ref)
        model=models[0];offset=vector(model,'offset');rotate=vector(model,'rotate');scale=vector(model,'scale');at=list(map(float,vals(fp,'at')));angle=at[2] if len(at)>2 else 0
        if any(rotate[:2]) or scale!=[1.,1.,1.]:raise ValueError('This supplement requires all current rotations to be Z-only and scale 1')
        mp=Path(atom(model[1]).replace('${KIPRJMOD}',str(pcb.parent))).resolve();step=mp.with_suffix('.step')
        if step not in model_cache:model_cache[step]=cq.importers.importStep(str(step)).val()
        shape=model_cache[step].rotate((0,0,0),(0,0,1),-rotate[2]).translate(tuple(offset)).rotate((0,0,0),(0,0,1),angle).translate((at[0],-at[1],.04))
        local=bbox_shape(shape);native=receipt['native_step_datums'][key]['component_bounds_mm'][ref]
        delta=max(abs(a-b) for a,b in zip(local,native));native_max_delta=max(native_max_delta,delta)
        if delta>.003:raise ValueError(f'Independent STEP/native bound discrepancy {board}/{ref}: {delta}: {local} != {native}')
        if mp not in wrl_cache:
            xyz=[]
            for block in re.findall(r'point\s*\[([^]]+)\]',mp.read_text()):
                ns=[float(v) for v in re.findall(r'[-+]?(?:\d*\.\d+|\d+)(?:[Ee][+-]?\d+)?',block)]
                xyz.extend(tuple(ns[i+k]*2.54 for k in range(3)) for i in range(0,len(ns),3))
            wrl_cache[mp]=xyz
        xyz=[]
        for x,y,z in wrl_cache[mp]:
            x,y=rotation_xy(x,y,-rotate[2]);x,y=rotation_xy(x+offset[0],y+offset[1],angle)
            xyz.append((x+at[0],y-at[1],z+offset[2]+.04))
        wrl_bounds=bbox_points(xyz)
        if board=='P15':
            shape=shape.rotate((0,0,0),(1,-1,0),180).translate((-.5,-12,11.1));local=bbox_shape(shape);wrl_bounds=p15_bbox(wrl_bounds)
        envelope=union(local,wrl_bounds)
        parts[board+'/'+ref]=envelope
        details.append({'ref':board+'/'+ref,'step_source':str(step.relative_to(ROOT)),'model_offset_mm':offset,'model_rotate_deg':rotate,'footprint_position_rotation':at,'step_bounds_mm':local,'wrl_bounds_mm':wrl_bounds,'envelope_mm':envelope,'native_local_bbox_difference_mm':delta})
    print(board,'fitted models checked',sum(d['ref'].startswith(board+'/') for d in details),flush=True)

# Entire P15 substrate, including nominal conductor/mask thickness. Outline is
# P x=0..27, y=0..40; its transformed 3D envelope is intentionally conservative.
parts['P15/substrate']=[-.5,-39,11.1,39.5,-12,12.7]
# Conservative envelopes augment, never shrink, the illustrative models.
parts['B/C5_drawing_max']=[12.4,-11.6,0,23.6,-.4,11.0]
for ref,cy in [('J6',48),('J7',61)]:
    parts['B/'+ref+'_drawing_max']=union(parts['B/'+ref],[1.3,-cy-5.9,-4.7,11.7,-cy+5.9,14.2])
# Existing input-module spacers are not dimensionally qualified. A conservative
# 6.4 mm dia full-height envelope is screened and explicitly remains conditional.
supports={}
for ref,(x,y) in {'H1':(3.5,16),'H2':(3.5,35),'H3':(32.1,24.8)}.items():
    supports['P15/'+ref+'_spacer_assumed_D6.4']=[x-3.2,-y-3.2,0,x+3.2,-y+3.2,11.1]
# Printed-leg source dimensions: post radius3.5, total18, base14x14x2.
for ref,(x,y) in {'H4':(106,4),'H5':(4,81),'H6':(106,81),'H7':(4,4)}.items():
    supports['leg/'+ref+'_post_D7']=[x-3.5,-y-3.5,0,x+3.5,-y+3.5,18]
    supports['leg/'+ref+'_base_14x14']=[x-7,-y-7,16,x+7,-y+7,18]
    supports['leg/'+ref+'_rear_M3_head_assumed_D6_H3']=[x-3,-y-3,-4.6,x+3,-y+3,-1.6]

results=[]
for ref,(x,y) in HOLES.items():
    front=[x-2.5,-y-2.5,0,x+2.5,-y+2.5,1.8]
    rear=[x-2.5,-y-2.5,-9.5,x+2.5,-y+2.5,-1.6]
    # A Ø5 full-height front box encloses both the smaller screw head and washer.
    for face,hw in [('front',front),('rear',rear)]:
        nearest=sorted((bbox_gap(hw,b),name) for name,b in {**parts,**supports}.items())
        guarded=sorted((bbox_gap(expanded(hw),expanded(b)),name) for name,b in {**parts,**supports}.items())
        results.append({'hole':ref,'face':face,'hardware_bounds_mm':hw,'closest_nominal_bbox_gaps_mm':[{'target':name,'gap_mm':gap} for gap,name in nearest[:8]],'closest_with_each_envelope_expanded_0_25mm':[{'target':name,'gap_mm':gap} for gap,name in guarded[:8]],'nominal_bbox_overlap':any(gap==0 for gap,name in nearest),'expanded_bbox_overlap':any(gap==0 for gap,name in guarded)})

report={'status':'SUPPLEMENTAL_ENVELOPE_SCREEN_COMPLETE','not_native_acceptance':True,'source_revision':'914cea18c6c792f3506d6a41e77a4960e44e7303','cadquery_version':cq.__version__,'coordinate_convention':'Right-handed PCB-front view: x=PCB X, world y=-PCB Y; front seating plane z=0; B substrate -1.6..0; P15 component plane z=11.1, substrate 11.1..12.7. Installed assembly is front-down.','p15_transform':'(x,y,z) -> (-y-0.5,-x-12,11.1-z) in world coordinates; equivalent PCB XY (x,y)->(y-0.5,x+12)','model_rotation_convention':'saved model rotation negated, then model offset, then footprint positive rotation, then (PCB X,-PCB Y,0.04) native placement; verified against exact-source retained native component bounds','native_receipt':str(RECEIPT.relative_to(ROOT)),'native_receipt_sha256':sha(RECEIPT),'native_max_reconstructed_bbox_difference_mm':native_max_delta,'checked_source_sha256':checked,'fitted_model_count':len(details),'unique_imported_STEP_models':len(model_cache),'model_less_footprints':missing,'excluded_DNP':dnp,'model_details':details,'support_envelopes_mm':supports,'mount_envelope_screens':results,'limitations':['No fresh native KiCad 10.0.6 export/refill/DRC or assembled STEP replay was possible. Historical full STEP is local-only and absent.','STEP/WRL visualizations do not establish manufacturer tolerance or physical fit. 0.25mm per-envelope expansion is a design screening allowance, not a qualified tolerance stack.','P15 standoff D6.4 and existing M3 rear head D6x3 are explicit maximum-envelope assumptions, not measured selected hardware.','New front washer OD<=5mm, thickness0.5, head OD3.5 and height1.3; total front projection<=1.8 are assumptions supplied for this design screen.','New rear flange/head/nut/screw-tip total axial envelope is conservatively -9.5..-1.6, OD<=5; the plate itself and complete pad shape are not included here.','Screw access to H8 requires removal of P15. This screen does not establish wrench/driver sweep, tolerance retention or pad loads.']}
report['retained_receipt_input_drift']=receipt_drift
report['retained_receipt_full_replay']='NOT PASSED: original assembled STEP absent; evidence source hashes differ. Only exact model/PCB bounds are compared, and all fitted components are independently imported here.'
report['new_washer_actual_OD_mm']=5.0
report['rear_axial_extent_correction']='Full 10mm screw from underhead z=+0.5 ends at -9.5, 1.6mm beyond nut nominal -7.9; full rear envelope includes this tip.'
report['holes_pcb_mm']=HOLES
(OUT/'mount-model-screen.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({k:report[k] for k in ['status','fitted_model_count','unique_imported_STEP_models','native_max_reconstructed_bbox_difference_mm']}))
for r in results:print(r['hole'],r['face'],r['closest_nominal_bbox_gaps_mm'][0],r['expanded_bbox_overlap'])
