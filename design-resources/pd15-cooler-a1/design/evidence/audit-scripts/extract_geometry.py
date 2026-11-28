import json,sys,math,re,hashlib
from pathlib import Path
ROOT=Path('/workspace/scratch/f9d19db4e08b/zudo-pd')
OUT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'scripts/schgen'))
from sexp import load,atom,find_all

def vals(n,key):
 a=find_all(n,key);return [atom(x) for x in a[0][1:]] if a else []
def xy(v):return list(map(float,v[:2]))
def trans(p,origin,angle):
 c,s=math.cos(math.radians(angle)),math.sin(math.radians(angle));x,y=p
 return [origin[0]+c*x+s*y,origin[1]-s*x+c*y]
def coords(n,key):return xy(vals(n,key))
def bnd(pts):return [min(p[0] for p in pts),min(p[1] for p in pts),max(p[0] for p in pts),max(p[1] for p in pts)]
def read(path):
 t=load(path);fs=[];pads=[];tracks=[];vias=[];zones=[];drawings=[]
 for f in find_all(t,'footprint'):
  prop={atom(a[1]):atom(a[2]) for a in find_all(f,'property')};ref=prop['Reference'];at=vals(f,'at');pos=xy(at);rot=float(at[2]) if len(at)>2 else 0;layer=vals(f,'layer')[0];attrs=vals(f,'attr');graphics=[]
  for kind in ('fp_line','fp_rect','fp_circle','fp_arc','fp_poly'):
   for g in find_all(f,kind):
    pts=[]
    for q in ('start','mid','end','center'):
     if vals(g,q):pts.append(trans(coords(g,q),pos,rot))
    for a in find_all(g,'pts'):
     pts.extend(trans(xy([atom(x) for x in n[1:]]),pos,rot) for n in find_all(a,'xy'))
    graphics.append({'kind':kind,'layer':vals(g,'layer')[0],'points':pts})
  ps=[]
  for a in find_all(f,'pad'):
   aa=[atom(x) for x in a[:4]];ap=vals(a,'at');p=trans(xy(ap),pos,rot);pangle=(float(ap[2]) if len(ap)>2 else 0);size=xy(vals(a,'size'));drill=vals(a,'drill');net=vals(a,'net');ls=vals(a,'layers');corn=[trans(q,p,pangle) for q in ((-size[0]/2,-size[1]/2),(size[0]/2,-size[1]/2),(size[0]/2,size[1]/2),(-size[0]/2,size[1]/2))]
   pd={'ref':ref,'number':aa[1],'type':aa[2],'shape':aa[3],'position':p,'rotation_deg':pangle,'size':size,'bbox':bnd(corn),'corners':corn,'drill':drill,'net':net[-1] if net else None,'layers':ls}
   pads.append(pd);ps.append(pd)
  model_bounds=[]
  for model in find_all(f,'model'):
   mp=Path(atom(model[1]).replace('${KIPRJMOD}',str(path.parent))).resolve();xyz=[]
   if mp.suffix=='.wrl' and mp.is_file():
    for block in re.findall(r'point\s*\[([^]]+)\]',mp.read_text()):
     nums=[float(v) for v in re.findall(r'[-+]?(?:\d*\.\d+|\d+)(?:[Ee][+-]?\d+)?',block)]
     xyz.extend(tuple(nums[i+k]*2.54 for k in range(3)) for i in range(0,len(nums)-2,3))
   if xyz:
    # Record original bounds + transform metadata. Root can apply exact model rotations.
    model_bounds.append({'path':str(mp.relative_to(ROOT)),'bbox_local_mm':[min(v[k] for v in xyz) for k in range(3)]+[max(v[k] for v in xyz) for k in range(3)],'node':str(model)})
  cy=[g for g in graphics if 'CrtYd' in g['layer']];fab=[g for g in graphics if 'Fab' in g['layer']];boundpts=[p for g in (cy or fab) for p in g['points']]
  fs.append({'ref':ref,'value':prop.get('Value'),'position':pos,'rotation_deg':rot,'layer':layer,'attributes':attrs,'graphics':graphics,'courtyard_bbox':bnd(boundpts) if boundpts else None,'models':model_bounds})
 for a in find_all(t,'segment'):
  net=vals(a,'net');tracks.append({'start':coords(a,'start'),'end':coords(a,'end'),'width':float(vals(a,'width')[0]),'layer':vals(a,'layer')[0],'net':net[0] if net else None})
 for a in find_all(t,'via'):
  net=vals(a,'net');vias.append({'position':coords(a,'at'),'size':float(vals(a,'size')[0]),'drill':float(vals(a,'drill')[0]),'layers':vals(a,'layers'),'net':net[0] if net else None})
 for a in find_all(t,'zone'):
  polys=[]
  for q in find_all(a,'filled_polygon'):
   pts=find_all(q,'pts');polys.append({'layer':vals(q,'layer'),'points': [xy([atom(v) for v in n[1:]]) for n in find_all(pts[0],'xy')]})
  zones.append({'net':vals(a,'net'),'net_name':vals(a,'net_name'),'layer':vals(a,'layer'),'polygons':polys})
 for a in find_all(t,'gr_text'):
  drawings.append({'text':atom(a[1]),'position':coords(a,'at'),'layer':vals(a,'layer')})
 return {'source':str(path.relative_to(ROOT)),'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'footprints':fs,'pads':pads,'tracks':tracks,'vias':vias,'zones':zones,'texts':drawings}
for name,rel in [('board-b','boards/board-b/board-b.kicad_pcb'),('board-p15','boards/board-p15/board-p15-draft.kicad_pcb')]:
 d=read(ROOT/rel);(OUT/(name+'-geometry.json')).write_text(json.dumps(d,indent=2));print(name,len(d['footprints']),len(d['pads']),len(d['tracks']),len(d['vias']),len(d['zones']))
