#!/usr/bin/env python3
"""Independent read-only A1 part import, coordinate and collision review."""
import ast,csv,hashlib,itertools,json,math,sys
from pathlib import Path
import cadquery as cq
import ezdxf
from ezdxf import bbox as dxf_bbox
from shapely.geometry import Point,box,Polygon
from shapely.ops import unary_union

BASE=Path('/workspace/scratch/f9d19db4e08b')
ROOT=BASE/'zudo-pd'; ART=BASE/'PD15-Cooler-A1'; OUT=BASE/'verification_baseline'
D=json.loads((ART/'source/design.json').read_text());G=json.loads((ART/'evidence/board-b-geometry.json').read_text())
M=json.loads((OUT/'mount-model-screen.json').read_text())
inputs=[ART/'source/design.json',ART/'cad/PD15-plate-A1.step',ART/'cad/PD15-CS-A1.step',ART/'cad/PD15-plate-A1.dxf',ART/'cad/PD15-pad-contact-map-A1.dxf',ART/'cad/PCB-and-plate-hole-table.csv',ART/'cad/Pad-contact-table.csv']
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
hashes={str(p.relative_to(BASE)):sha(p) for p in inputs}
def bounds(s):
 b=s.BoundingBox();return [b.xmin,b.ymin,b.zmin,b.xmax,b.ymax,b.zmax]
def overlap(a,b):return all(a[k]<b[k+3] and a[k+3]>b[k] for k in range(3))
def rr(b,r):return box(b[0]+r,b[1]+r,b[2]-r,b[3]-r).buffer(r,quad_segs=128)
q=rr(D['plate']['bounds'],D['plate']['corner_radius'])
for r in D['plate']['through_reliefs']:
 c=rr(r['bounds'],r['radius']) if r['kind']=='roundrect' else Point(r['center']).buffer(r['radius'],quad_segs=256)
 q=q.difference(c)
for h in D['holes']:q=q.difference(Point(h['xy']).buffer(D['plate']['mount_hole_diameter']/2,quad_segs=256))
for h in D['plate']['gap_witness_holes']:q=q.difference(Point(h['xy']).buffer(h['diameter']/2,quad_segs=256))

plate=cq.importers.importStep(str(ART/'cad/PD15-plate-A1.step')).val()
stop=cq.importers.importStep(str(ART/'cad/PD15-CS-A1.step')).val()
assert plate.isValid() and len(plate.Solids())==1 and stop.isValid() and len(stop.Solids())==1
expected=[0,0,0,D['plate']['bounds'][2]-8,84-D['plate']['bounds'][1],D['plate']['thickness']]
assert max(abs(a-b) for a,b in zip(bounds(plate),expected))<1e-5
assert abs(plate.Volume()-q.area*D['plate']['thickness'])<.01
cs=D['mount']['custom_stop']; stop_expected=[-cs['flange_od']/2,-cs['flange_od']/2,-cs['pilot_length'],cs['flange_od']/2,cs['flange_od']/2,cs['height']]
assert max(abs(a-b) for a,b in zip(bounds(stop),stop_expected))<1e-5
stop_analytic=math.pi/4*((cs['flange_od']**2-cs['bore']**2)*cs['height']+(cs['pilot_od']**2-cs['bore']**2)*cs['pilot_length'])
assert abs(stop.Volume()-stop_analytic)<1e-5

dx=ezdxf.readfile(ART/'cad/PD15-plate-A1.dxf'); assert dx.units==4
bb=dxf_bbox.extents(dx.modelspace());actual_ext=[bb.extmin.x,bb.extmin.y,bb.extmax.x,bb.extmax.y]
assert max(abs(a-b) for a,b in zip(actual_ext,[0,0,expected[3],expected[4]]))<1e-5,('DXF origin wrong',actual_ext)
circles=[(float(e.dxf.center.x),float(e.dxf.center.y),float(e.dxf.radius)) for e in dx.modelspace().query('CIRCLE')]
wanted=[(h['xy'][0]-8,84-h['xy'][1],D['plate']['mount_hole_diameter']/2) for h in D['holes']]+[(h['xy'][0]-8,84-h['xy'][1],h['diameter']/2) for h in D['plate']['gap_witness_holes']]
assert len(circles)==len(wanted)
for c in wanted:assert any(max(abs(a-b) for a,b in zip(c,v))<1e-6 for v in circles),('missing DXF hole',c)
csv_rows=list(csv.DictReader((ART/'cad/PCB-and-plate-hole-table.csv').open()))
for h in D['holes']:
 row=next(r for r in csv_rows if r['Ref']==h['ref']);x,y=h['xy']
 for k,v in [('PCB_X_mm',x),('PCB_Y_mm',y),('Rear_display_X_mm',110-x),('CAD_X_mm',x-8),('CAD_Y_mm',84-y)]:assert abs(float(row[k])-v)<1e-6

# Fit plate's +Z face against PCB rear via unmirrored declared XY translation.
th=D['pcb']['thickness'];gap=cs['height'];thplate=D['plate']['thickness']
world=plate.translate((8,-84,-th-gap-thplate));wb=bounds(world)
model_screen=[];cache={}
for m in M['model_details']:
 if not overlap(wb,m['envelope_mm']):continue
 assert m['ref'].startswith('B/'),'Unexpected P15 intrusion into rear plate height'
 ref=m['ref'].split('/')[1];f=next(f for f in G['footprints'] if f['ref']==ref);md=f['models'][0];node=ast.literal_eval(md['node']);pr={n[0][1]:[float(v[1]) for v in n[1][1:]] for n in node[2:]}
 path=ROOT/m['step_source']
 if path not in cache:cache[path]=cq.importers.importStep(str(path)).val()
 shape=cache[path].rotate((0,0,0),(0,0,1),-pr['rotate'][2]).translate(tuple(pr['offset'])).rotate((0,0,0),(0,0,1),f['rotation_deg']).translate((f['position'][0],-f['position'][1],.04))
 volume=world.intersect(shape).Volume();assert volume<1e-7,(ref,volume)
 model_screen.append({'reference':ref,'intersection_volume_mm3':volume,'basis':'Actual current STEP model with full saved transform; native receipt bounds cross-check was independent earlier'})

tails=[]
for ref in ('J5','J6','J7','J10','J11'):
 pads=[p for p in G['pads'] if p['ref']==ref and p['type']=='thru_hole']
 padshape=unary_union([Polygon(p['corners']) for p in pads]);distance=q.distance(padshape)
 # Inflate every pad by 1.0 mm for a deliberately conservative projected fillet
 # envelope; through-reliefs make axial tail length irrelevant to this test.
 fillet=padshape.buffer(1.0,quad_segs=64);distance_fillet=q.distance(fillet)
 assert q.intersection(fillet).area<1e-9
 tails.append({'reference':ref,'pad_count':len(pads),'copper_pad_edge_clearance_mm':distance,'pad_plus_1mm_project_fillets_clearance_mm':distance_fillet,'tail_axial_length_for_through_relief':'Unbounded in this projected clearance screen; assumed extra1mm fillet spread is not a measured joint tolerance'})

oldheads=[]
for f in G['footprints']:
 if f['ref'] not in ('H1','H2','H3','H4','H5','H6','H7'):continue
 x,y=f['position'];s=cq.Workplane('XY').center(x,-y).circle(3).extrude(3).translate((0,0,-4.6)).val();v=world.intersect(s).Volume();assert v<1e-7
 oldheads.append({'ref':f['ref'],'assumed_diameter_mm':6,'assumed_height_mm':3,'intersection_volume_mm3':v,'projected_edge_clearance_mm':q.distance(Point(x,y).buffer(3,quad_segs=128))})

seats=[]
for h in D['holes']:
 x,y=h['xy'];ss=stop.rotate((0,0,0),(1,0,0),180).translate((x,-y,-th));v=world.intersect(ss).Volume();assert v<1e-7
 # Ignore mount opening itself when calculating exterior relief/edge seat margin.
 ring=Point(x,y).buffer(cs['flange_od']/2,quad_segs=256)
 profile=q.union(Point(x,y).buffer(D['plate']['mount_hole_diameter']/2+.002,quad_segs=256))
 missing=ring.difference(profile).area
 seats.append({'ref':h['ref'],'installed_stop_bounds_mm':bounds(ss),'stop_plate_intersection_volume_mm3':v,'sharp_nominal_flange_outside_plate_mm2':missing,'nominal_external_edge_clearance_mm':ring.distance(profile.boundary),'note':'Finish/relative-registration tolerance screen recorded separately; no assumption that sharp nominal fit proves full bearing.'})

patches=[]
pad_dxf=ezdxf.readfile(ART/'cad/PD15-pad-contact-map-A1.dxf');assert pad_dxf.units==4
pad_rects=[]
for e in pad_dxf.modelspace().query('LWPOLYLINE'):
 p=[tuple(v[:2]) for v in e.get_points()];pad_rects.append([min(x for x,y in p),min(y for x,y in p),max(x for x,y in p),max(y for x,y in p)])
for p in D['pad']['patches']:
 x,y=p['center'];w,h=D['pad']['cut_size'];r=box(x-w/2,y-h/2,x+w/2,y+h/2);margin=r.distance(q.boundary);lost=r.difference(q).area;assert lost<1e-8
 rect=[x-w/2-8,84-(y+h/2),x+w/2-8,84-(y-h/2)];assert any(max(abs(a-b) for a,b in zip(rect,c))<1e-6 for c in pad_rects)
 patches.append({'id':p['id'],'center_mm':p['center'],'nominal_plate_edge_margin_mm':margin,'remaining_after_0_75mm_total_design_margin_mm':margin-.75,'area_outside_plate_mm2':lost})

for p in inputs:assert sha(p)==hashes[str(p.relative_to(BASE))],('Input changed during review',p)
report={'review_status':'SUPPLEMENTAL PART/ASSEMBLY GEOMETRY REVIEW COMPLETE; NATIVE AND PHYSICAL QUALIFICATION PENDING','input_sha256':hashes,'plate_step_valid':True,'plate_step_bounds':bounds(plate),'plate_volume_mm3':plate.Volume(),'plate_analytic_area_mm2':q.area,'stop_step_valid':True,'stop_step_bounds':bounds(stop),'stop_volume_mm3':stop.Volume(),'DXF_units':'mm','DXF_bounds':actual_ext,'DXF_mount_and_witness_circles_match_design':True,'CSV_coordinate_mapping_matches':True,'plate_contact_face':'STEP +Z / z=thickness, assembled translation (8,-84,-PCBthickness-stopheight-platethickness)','plate_installed_bounds_mm':wb,'all_fitted_models_considered':len(M['model_details']),'models_requiring_exact_tail_solid_intersection':model_screen,'through_hole_projected_reliefs':tails,'existing_head_envelopes':oldheads,'stop_seats_nominal':seats,'pad_lands':patches,'limits':['Fresh KiCad10 refill/DRC/full native assembly unavailable; these checks use current exported custom-part STEP, current component STEP, and exact geometry extraction.','1mm fillet inflation and existingheadØ6x3 are explicit screen assumptions; physical joint/head inspection remains.','Part STEP/DXF are sharp nominal outlines. Edge breaks, surface roughness, flatness, material and PEEK properties are specifications, not demonstrated manufacturing results.','Relative plate/stop registration and toleranced seat land require the final explicit design constraint; nominal no-overlap alone is insufficient.']}
(OUT/'final-part-review.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({k:report[k] for k in ['review_status','DXF_bounds','models_requiring_exact_tail_solid_intersection','pad_lands','stop_seats_nominal']},indent=2))
