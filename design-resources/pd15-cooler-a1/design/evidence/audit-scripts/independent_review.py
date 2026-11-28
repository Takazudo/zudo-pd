import json,math,sys,hashlib
from pathlib import Path
import shapely
from shapely.geometry import Point,Polygon,LineString,box
from shapely.ops import unary_union
import ezdxf
ROOT=Path('/workspace/scratch/f9d19db4e08b/PD15-Cooler-A1');REPO=Path('/workspace/scratch/f9d19db4e08b/zudo-pd');OUT=Path(__file__).resolve().parent
sys.path.insert(0,str(REPO/'scripts/schgen'));from sexp import load,find_all,atom
D=json.loads((ROOT/'source/design.json').read_text());G=json.loads((ROOT/'evidence/board-b-geometry.json').read_text());PAT=json.loads((OUT/'pattern-a1.json').read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def vals(n,k):
 x=find_all(n,k);return [atom(v) for v in x[0][1:]] if x else []
def tag(n):return atom(n[0]) if isinstance(n,list) and n else ''
def props(f):return {atom(n[1]):atom(n[2]) for n in find_all(f,'property')}
def rr(b,r):return box(b[0]+r,b[1]+r,b[2]-r,b[3]-r).buffer(r,quad_segs=128)
# independent plate polygon from the release design dimensions
plate=rr(D['plate']['bounds'],D['plate']['corner_radius'])
for r in D['plate']['through_reliefs']:
 q=rr(r['bounds'],r['radius']) if r['kind']=='roundrect' else Point(r['center']).buffer(r['radius'],quad_segs=256)
 plate=plate.difference(q)
for h in D['plate']['gap_witness_holes']:plate=plate.difference(Point(h['xy']).buffer(h['diameter']/2,quad_segs=256))
result={'reviewer':'independent geometry agent','base_commit':D['base_commit'],'file_hashes':{'design_json':sha(ROOT/'source/design.json'),'generator':sha(ROOT/'source/generate_design.py'),'candidate':sha(ROOT/'candidate/board-b-cooler-A1-UNFILLED.kicad_pcb'),'plate_DXF':sha(ROOT/'cad/PD15-plate-A1.dxf')},'findings':[]}
def test(ok,name,data=None):
 result.setdefault('checks',[]).append({'name':name,'pass':bool(ok),'data':data})
 if not ok:result['findings'].append(name)
old=load(REPO/'boards/board-b/board-b.kicad_pcb');new=load(ROOT/'candidate/board-b-cooler-A1-UNFILLED.kicad_pcb')
of={props(f)['Reference']:f for f in find_all(old,'footprint')};nf={props(f)['Reference']:f for f in find_all(new,'footprint')}
test(all(nf.get(r)==f for r,f in of.items()),'All89 original footprints unchanged')
test(find_all(old,'via')==find_all(new,'via'),'All106 original vias unchanged')
oldzones=find_all(old,'zone');newzones=find_all(new,'zone');test(len(oldzones)==6 and len(newzones)==10 and all([n for n in a if tag(n) not in ('filled_polygon','filled_areas_thickness')]==b for a,b in zip(oldzones,newzones[:6])),'All six original zone outlines/settings preserved; only cached fills removed')
test(not any(find_all(z,'filled_polygon') for z in newzones),'No stale filled polygon left in UNFILLED candidate')
test(all(find_all(old,k)==find_all(new,k) for k in set(tag(n) for n in old)-{'footprint','segment','zone'}),'Other original top-level source unchanged')
oldseg={vals(s,'uuid')[0]:s for s in find_all(old,'segment')};newseg={vals(s,'uuid')[0]:s for s in find_all(new,'segment')}
removed=set(oldseg)-set(newseg);expected={r['uuid'] for r in PAT['reroute']['remove']};test(removed==expected,'Only two approved GND segments removed',sorted(removed))
added={k:s for k,s in newseg.items() if k not in oldseg};test(len(added)==4,'Exactly four replacement GND segments')
for h in D['holes']:
 expected=next(x for x in PAT['holes'] if x['ref']==h['ref'])['xy_mm'];actual=[float(v) for v in vals(nf[h['ref']],'at')[:2]]
 test(actual==h['xy']==expected,'Final hole '+h['ref']+' matches final agreed coordinates',actual)
 p=find_all(nf[h['ref']],'pad')[0];test(atom(p[2])=='np_thru_hole' and vals(p,'drill')==['3.2'],h['ref']+' NPTH3.2')
for z in find_all(new,'zone')[-4:]:
 pts=find_all(find_all(z,'polygon')[0],'pts')[0];q=Polygon([[float(atom(v)) for v in p[1:]] for p in find_all(pts,'xy')]);rad=q.centroid.distance(q.boundary)
 test(rad>=3.5,'Keepout minimum radius '+str(vals(z,'name')),rad)
# all added track copper relative to actual keepout polygon
for uuid,s in added.items():
 line=LineString([[float(v) for v in vals(s,k)] for k in ('start','end')]);copper=line.buffer(float(vals(s,'width')[0])/2,quad_segs=128)
 for h in D['holes']:
  test(copper.distance(Point(h['xy']))>=3.5,'Added segment clears '+h['ref']+' keepout',copper.distance(Point(h['xy'])))
patches=[]
for p in D['pad']['patches']:
 x,y=p['center'];w,h=D['pad']['cut_size'];q=box(x-w/2,y-h/2,x+w/2,y+h/2);margin=q.distance(plate.boundary);loss=q.difference(plate).area
 m=next(p0 for p0 in PAT['patches'] if p0['ref']==p['device']);poly=shapely.make_valid(Polygon(G['zones'][m['zone_index']]['polygons'][m['polygon_index']]['points']));area=q.intersection(poly).area
 annulus_margin=min(min(v['position'][0]-q.bounds[0],q.bounds[2]-v['position'][0],v['position'][1]-q.bounds[1],q.bounds[3]-v['position'][1])-v['size']/2 for v in m['thermal_vias'])
 # conservative per-edge cut allowance .10, in-plane placement .20, plate-profile .15 and break .30
 patches.append({'id':p['id'],'nominal_land_margin':margin,'residual_land_margin':margin-.75,'same_net_contact_area':area,'thermal_via_annulus_margin':annulus_margin,'annulus_margin_after_cut_placement_registration':annulus_margin-.1-.2-.2})
 test(loss<1e-8 and margin>=.75,'Pad '+p['id']+' supported after cut/place/profile/edge-break allowances',patches[-1])
 test(abs(area-p['connected_rear_fill_in_patch_mm2'])<.01,'Pad '+p['id']+' area matches actual filled polygon',area)
 test(annulus_margin>=.5,'Pad '+p['id']+' retains all12 thermal-via annuli after stated placement/registration',annulus_margin)
result['patch_details']=patches
# registered stop full flat land, allowing radius +.015, position .05, profile .15, eccentricity .15, local chamfer .10
seats=[]
for h in D['holes']:
 rad=D['mount']['custom_stop']['flange_od']/2;q=Point(h['xy']).buffer(rad,quad_segs=256);margin=q.distance(plate.boundary)
 row={'ref':h['ref'],'nominal_outer_land_margin':margin,'residual_after_registered_tolerance_budget':margin-.465};seats.append(row)
 test(q.difference(plate).area<1e-8 and margin>=.465,'Full flat stop land '+h['ref']+' after stated registered tolerance stack',row)
result['stop_details']=seats
# Actual DXF rather than exporter-side assumption
cad=ezdxf.readfile(ROOT/'cad/PD15-plate-A1.dxf');circles=[(float(e.dxf.center.x),float(e.dxf.center.y),float(e.dxf.radius)) for e in cad.modelspace().query('CIRCLE')]
for h in D['holes']:
 expect=(h['xy'][0]-8,84-h['xy'][1],D['plate']['mount_hole_diameter']/2);dist=min(math.dist(expect,c) for c in circles)
 test(dist<1e-5,'DXF machining coordinates '+h['ref'],{'expected':expect,'minimum_circle_error':dist})
result['native_checks']='NOT RUN; cannot establish native KiCad acceptance'
result['physical_checks']='NOT RUN; assembly registration, force, flatness, insulation and thermal qualification remain gates'
result['verdict']='GEOMETRIC REVIEW ACCEPTED WITH STATED NATIVE AND PHYSICAL GATES' if not result['findings'] else 'CHANGES REQUIRED'
(OUT/'final-independent-review.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'verdict':result['verdict'],'findings':result['findings'],'patch_details':patches,'stop_details':seats},indent=2))
