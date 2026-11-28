#!/usr/bin/env python3
"""Build a lightweight, indexed mesh preview of the isolated PD15 Cooler A1.

Read-only inputs: current Board B/P15, their individual fitted STEP models,
the individual adhesive-leg STEP and A1 standalone parts. No combined STEP is
created. This is a visual reconstruction, not native KiCad or physical proof.

Run: python3 source/build_scene.py --repo ../zudo-pd --design ../PD15-Cooler-A1
Requires cadquery and numpy. Geometries are reused; part matrices are column
major and authoritative. Explosion vectors are full-slider world displacements.
"""
from pathlib import Path
import argparse, collections, hashlib, json, math, re, sys, time
import cadquery as cq
import numpy as np

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
BASE = OUT.parent
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--repo', type=Path, default=BASE/'zudo-pd')
parser.add_argument('--design', type=Path, default=BASE/'PD15-Cooler-A1')
args = parser.parse_args()
REPO, DESIGN = args.repo.resolve(), args.design.resolve()
sys.path.insert(0, str(REPO/'scripts/schgen'))
from sexp import load, atom, find_all

TOL, ANGLE, QUANT = .12, .25, .004
START = time.time()
scene = {'units':'mm', 'revision':'PD15-Cooler-A1', 'geometries':[], 'parts':[], 'labels':[]}
report = {'kind':'Supplemental visual mesh generation; not native verification',
          'source_commit':'914cea18c6c792f3506d6a41e77a4960e44e7303',
          'cadquery_version':cq.__version__, 'tessellation_linear_tolerance_mm':TOL,
          'tessellation_angular_tolerance_rad':ANGLE, 'vertex_quantization_mm':QUANT,
          'source_sha256':{}, 'boards':{}, 'model_material_associations':[],
          'model_bbox_comparisons':[], 'omissions':[], 'assumptions':[]}
geom_cache, model_cache, shape_cache = {}, {}, {}
model_counts = collections.Counter()
design = json.loads((DESIGN/'source/design.json').read_text())
receipt = json.loads((DESIGN/'evidence/mount-model-screen.json').read_text())
expected_models = {x['ref']:x for x in receipt['model_details']}

def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def source(p):
    p=Path(p)
    try: key='repo/'+str(p.relative_to(REPO))
    except ValueError:
        try: key='design/'+str(p.relative_to(DESIGN))
        except ValueError: key=str(p)
    report['source_sha256'][key]=sha(p)
    return key

def vals(n,k):
    q=find_all(n,k)
    return [atom(v) for v in q[0][1:]] if q else []

def vec(n,k):
    return list(map(float,vals(find_all(n,k)[0],'xyz')))

def T(x=0,y=0,z=0):
    m=np.eye(4); m[:3,3]=[x,y,z]; return m

def Rz(deg):
    a=math.radians(deg);c,s=math.cos(a),math.sin(a)
    return np.array([[c,-s,0,0],[s,c,0,0],[0,0,1,0],[0,0,0,1]],float)

RX=np.diag([1.,-1.,-1.,1.])
INST=T(z=18)@RX
# P15 transform in the repo's right-handed KiCad model world.
PSTACK=np.array([[0,-1,0,-.5],[-1,0,0,-12],[0,0,-1,11.1],[0,0,0,1]],float)
# Local substrate coordinates have positive PCB X/Y and positive thickness.
BOARD_M={'board-b':T(z=18),
         'board-p15':np.array([[0,1,0,-.5],[1,0,0,12],[0,0,-1,6.9],[0,0,0,1]],float)}

def matrix_list(m):
    a=np.round(np.asarray(m,dtype=float),10);a[np.abs(a)<1e-10]=0
    return a.flatten(order='F').tolist()

def add_geom(key,shape):
    if key in geom_cache:return geom_cache[key]
    vv,ff=shape.tessellate(TOL,ANGLE)
    v=np.array([p.toTuple() for p in vv],float)
    f=np.array(ff,dtype=np.int64)
    if not len(f): raise ValueError('Empty tessellation: '+key)
    v=np.round(np.round(v/QUANT)*QUANT,3)
    # Quantization can collapse tiny decorative facets. Drop only zero-area
    # triangles; never simplify or replace a component envelope with a box.
    area2=np.linalg.norm(np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]),axis=1)
    f=f[area2>1e-10]
    ident='g'+str(len(scene['geometries']))
    scene['geometries'].append({'id':ident,'positions':v.ravel().tolist(),'indices':f.ravel().tolist()})
    geom_cache[key]=(ident,v)
    return ident,v

def part(name,geometry,group,color,m=None,explode=(0,0,0),note='',**extra):
    if m is None:m=np.eye(4)
    item={'name':name,'geometry':geometry,'group':group,'color':color,
          'position':[0,0,0],'rotation':[0,0,0],'matrix':matrix_list(m),
          'explode':list(explode),'note':note}
    item.update(extra);scene['parts'].append(item)
    return item

def bounds(shape):
    b=shape.BoundingBox();return np.array([b.xmin,b.ymin,b.zmin,b.xmax,b.ymax,b.zmax])

def tohex(rgb):
    return '#'+''.join(f'{max(0,min(255,round(float(x)*255))):02x}' for x in rgb)

def wrl_styles(path):
    styles=[]
    if not path.exists():return styles
    source(path)
    # Repository WRLs are generated Shape/IndexedFaceSet blocks, with source
    # colours and coordinates in KiCad's 2.54mm VRML model units.
    text=path.read_text()
    for block in re.split(r'\bShape\s*\{',text)[1:]:
        color=re.search(r'\bdiffuseColor\s+([\d.eE+\-]+)\s+([\d.eE+\-]+)\s+([\d.eE+\-]+)',block)
        points=re.search(r'\bpoint\s*\[([^]]+)\]',block,re.S)
        if color is None or points is None:continue
        ns=[float(v) for v in re.findall(r'[-+]?(?:\d*\.\d+|\d+)(?:[Ee][+-]?\d+)?',points.group(1))]
        if len(ns)%3 or not ns:continue
        xyz=np.array(ns).reshape(-1,3)*2.54
        styles.append({'bounds':np.r_[xyz.min(axis=0),xyz.max(axis=0)],
                       'color':tohex(color.groups())})
    return styles

def model_geometry(step,wrl):
    step=step.resolve()
    if step in model_cache:return model_cache[step]
    key=source(step);shape=cq.importers.importStep(str(step)).val()
    if not shape.isValid():raise ValueError('Invalid source STEP: '+str(step))
    solids=shape.Solids() or [shape];styles=wrl_styles(wrl)
    result=[];matches=[]
    for i,solid in enumerate(solids):
        bb=bounds(solid)
        if styles:
            near=min(styles,key=lambda s:float(np.linalg.norm(bb-s['bounds'])))
            color=near['color'];error=float(np.max(np.abs(bb-near['bounds'])))
        else:color='#8d959b';error=None
        gid,v=add_geom(key+':solid:'+str(i),solid)
        result.append((gid,v,color))
        matches.append({'solid':i,'source_WRL_color':color,'bbox_association_error_mm':error})
    report['model_material_associations'].append({'STEP':key,'solids':matches,
        'note':'Visual colour associated by closest same-model WRL part bounds; not material qualification.'})
    model_cache[step]=result
    print('Meshed model',len(model_cache),step.name,'solids',len(solids),flush=True)
    return result

def pad_center(fp,pad):
    f=list(map(float,vals(fp,'at')));p=list(map(float,vals(pad,'at')))
    ang=f[2] if len(f)>2 else 0;c,s=math.cos(math.radians(ang)),math.sin(math.radians(ang))
    return [f[0]+c*p[0]+s*p[1],f[1]-s*p[0]+c*p[1]], (p[2] if len(p)>2 else 0)

def drill_dims(node):
    v=vals(node,'drill')
    if not v:return None
    if v[0]=='oval':return float(v[1]),float(v[2])
    d=float(v[0]);return d,d

def profile(shape,size,height,ratio=.25):
    x,y=size
    if shape=='circle':return cq.Workplane('XY').circle(x/2).extrude(height).val()
    if shape=='oval':
        if abs(x-y)<1e-8:return cq.Workplane('XY').circle(x/2).extrude(height).val()
        return cq.Workplane('XY').slot2D(max(x,y),min(x,y),0 if x>=y else 90).extrude(height).val()
    s=cq.Workplane('XY').rect(x,y).extrude(height)
    if shape=='roundrect':
        rad=min(x,y)*ratio
        if rad>0:s=s.edges('|Z').fillet(min(rad,min(x,y)/2-.0001))
    return s.val()

def hole_tool(dims,x,y,angle=0,z=-.2,height=2.0):
    return profile('oval',dims,height).rotate((0,0,0),(0,0,1),-angle).translate((x,y,z))

def build_board(board,path,local_size):
    source(path);tree=load(path);pads=[];holes=[];vias=[];fitted=0;missing=[];dnp=[]
    for fp in find_all(tree,'footprint'):
        props={atom(n[1]):atom(n[2]) for n in find_all(fp,'property')};ref=props['Reference']
        for pad in find_all(fp,'pad'):
            center,angle=pad_center(fp,pad);dims=drill_dims(pad)
            size=list(map(float,vals(pad,'size')));rr=vals(pad,'roundrect_rratio')
            item={'ref':ref,'number':atom(pad[1]),'type':atom(pad[2]),'shape':atom(pad[3]),
                  'center':center,'angle':angle,'size':size,'drill':dims,'layers':vals(pad,'layers'),
                  'rratio':float(rr[0]) if rr else .25}
            pads.append(item)
            if dims:holes.append(item)
        attrs=vals(fp,'attr')
        if 'dnp' in attrs:dnp.append(ref);continue
        nodes=find_all(fp,'model')
        if not nodes:missing.append(ref);continue
        if vals(fp,'layer')!=['F.Cu'] or len(nodes)!=1:raise ValueError('Unsupported fitted model grouping')
        node=nodes[0];offset,rot,scale=vec(node,'offset'),vec(node,'rotate'),vec(node,'scale')
        if rot[:2]!=[0.,0.] or scale!=[1.,1.,1.]:raise ValueError('Unexpected model transform')
        f=list(map(float,vals(fp,'at')));fa=f[2] if len(f)>2 else 0
        # Candidate has the same relative model paths as the original Board B.
        project=REPO/'boards'/board
        mp=Path(atom(node[1]).replace('${KIPRJMOD}',str(project))).resolve()
        step=mp.with_suffix('.step')
        m=INST@(PSTACK if board=='board-p15' else np.eye(4))@T(f[0],-f[1],.04)@Rz(fa)@T(*offset)@Rz(-rot[2])
        pieces=model_geometry(step,mp.with_suffix('.wrl'));vv=[]
        refkey=('B/' if board=='board-b' else 'P15/')+ref
        for i,(gid,v,color) in enumerate(pieces):
            part(refkey+(f' solid {i+1}' if len(pieces)>1 else ''),gid,board,color,m,
                 note='Actual fitted repository STEP geometry.',component=refkey)
            vv.append(v@m[:3,:3].T+m[:3,3])
        allv=np.concatenate(vv);mb=np.r_[allv.min(axis=0),allv.max(axis=0)]
        old=expected_models[refkey]['step_bounds_mm']
        expected=np.array([old[0],-old[4],18-old[5],old[3],-old[1],18-old[2]])
        delta=float(np.max(np.abs(mb-expected)))
        report['model_bbox_comparisons'].append({'component':refkey,'max_mesh_vs_retained_exact_source_bbox_mm':delta})
        if delta>.20:raise ValueError('Mesh transform/bounds mismatch '+refkey+': '+str(delta))
        fitted+=1;model_counts[board]+=1
    for via in find_all(tree,'via'):
        v={'center':list(map(float,vals(via,'at'))),'drill':(float(vals(via,'drill')[0]),)*2,
           'size':[float(vals(via,'size')[0])]*2,'angle':0}
        vias.append(v);holes.append(v)
    w,h=local_size
    substrate=cq.Workplane('XY').box(w,h,1.6,centered=(False,False,False)).val()
    cutters=[hole_tool(x['drill'],*x['center'],x['angle']) for x in holes]
    substrate=substrate.cut(cq.Compound.makeCompound(cutters)).clean()
    if not substrate.isValid():raise ValueError('Substrate boolean invalid '+board)
    gid,_=add_geom(board+':substrate',substrate)
    part(board+' substrate (actual drill pattern)',gid,board,'#155d46' if board=='board-b' else '#307958',BOARD_M[board],
         note='Nominal 1.6mm visual substrate with actual pad, via and mounting drills; no copper fill implied.',component=board+'/substrate')
    # Real exposed pad profiles and drill apertures make the through-tail reliefs
    # readable without inventing a new filled-copper result for this candidate.
    pad_surfaces=0
    for p in pads:
        if p['type']=='np_thru_hole':continue
        if p['shape'] not in ('rect','roundrect','circle','oval'):
            report['omissions'].append(board+'/'+p['ref']+'.'+p['number']+' custom pad artwork');continue
        layers=p['layers'];both=p['type']=='thru_hole' or '*.Cu' in layers
        faces=['front','back'] if both else (['front'] if 'F.Cu' in layers else ['back'] if 'B.Cu' in layers else [])
        key='pad:'+json.dumps([p['shape'],p['size'],p['drill'],p['rratio']])
        if key not in geom_cache:
            shape=profile(p['shape'],p['size'],.035,p['rratio'])
            if p['drill']:shape=shape.cut(hole_tool(p['drill'],0,0,0,-.1,.3))
            add_geom(key,shape)
        gid,_=geom_cache[key]
        for face in faces:
            z=-.035 if face=='front' else 1.6
            m=BOARD_M[board]@T(*p['center'],z)@Rz(-p['angle'])
            part(board+'/'+p['ref']+'.'+p['number']+' '+face+' pad',gid,board,'#c7ad6c',m,
                 note='Actual PCB pad profile; solder finish shown symbolically.',component=board+'/pads')
            pad_surfaces+=1
    # Via annuli use real via diameters. They are shown as plated copper here;
    # mask/tenting appearance is intentionally not used as insulation evidence.
    for i,v in enumerate(vias):
        key='via:'+json.dumps([v['size'][0],v['drill'][0]])
        if key not in geom_cache:
            add_geom(key,cq.Workplane('XY').circle(v['size'][0]/2).circle(v['drill'][0]/2).extrude(.02).val())
        gid,_=geom_cache[key]
        for face,z in [('front',-.02),('back',1.6)]:
            part(board+f'/via{i+1} '+face,gid,board,'#87966d',BOARD_M[board]@T(*v['center'],z),
                 note='Actual via position/diameters; mask rendering is schematic.',component=board+'/vias')
    report['boards'][board]={'fitted_models':fitted,'excluded_DNP':dnp,'model_less_references':missing,
       'pad_and_mount_drill_count':len(holes)-len(vias),'via_drill_count':len(vias),'visible_pad_surfaces':pad_surfaces,
       'nominal_outline_mm':list(local_size),'substrate_cad_valid':substrate.isValid()}
    print('Completed board',board,report['boards'][board],flush=True)

def cad_part(key,path):
    source(path);shape=cq.importers.importStep(str(path)).val()
    return add_geom(key,shape)[0]

def primitive(key,shape):return add_geom(key,shape)[0]

def cyl(d,h):return cq.Workplane('XY').circle(d/2).extrude(h).val()

def ring(od,inner,h):return cq.Workplane('XY').circle(od/2).circle(inner/2).extrude(h).val()

candidate=DESIGN/'candidate/board-b-cooler-A1-UNFILLED.kicad_pcb'
build_board('board-b',candidate,(110,85))
build_board('board-p15',REPO/'boards/board-p15/board-p15-draft.kicad_pcb',(27,40))
assert sum(model_counts.values())==98,model_counts

plate=cad_part('A1plate',DESIGN/'cad/PD15-plate-A1.step')
part('A1 single aluminium plate',plate,'plate','#303a40',T(8,84,23.8)@RX,(0,0,25),
     'Exact A1 STEP. Local +Z contact face points down at installed Z20.8. Black anodize represented symbolically; masked bare contact patches are not separately colored.',metalness=.8,roughness=.36)
stop=cad_part('A1stop',DESIGN/'cad/PD15-CS-A1.step')
front_washer=cad_part('A1frontwasher',DESIGN/'cad/PD15-FW-A1.step')
rear_washer=primitive('NBK-rear-washer',ring(4,2.1,.5))
nut=primitive('NBK-M2-nut',cq.Workplane('XY').polygon(6,4/math.cos(math.pi/6)).circle(1).extrude(1.6).val())
screw_head=cyl(3.5,1.3)
# Nominal pan head and nominal major-diameter shaft, without fictional thread
# helix or drive-slot dimensions. The exact selected envelope is preserved.
screw=primitive('NBK-M2x10',screw_head.fuse(cyl(2,10).translate((0,0,1.3))))
peek='#d4c3a1'
for hole in design['holes']:
    name=hole['ref'];x,y=hole['xy']
    part(name+' PEEK compression stop',stop,'cooler-hardware',peek,T(x,y,19.6),(0,0,4),
         'Exact PD15-CS-A1 STEP: lower pilot enters PCB, flange fixes nominal1.2mm gap.')
    part(name+' PEEK front washer',front_washer,'cooler-hardware',peek,T(x,y,17.5),(0,0,-6),'Exact PD15-FW-A1 STEP.')
    part(name+' NBK rear washer',rear_washer,'cooler-hardware',peek,T(x,y,23.8),(0,0,30),'Nominal SPE-2-W dimensions.')
    part(name+' NBK M2 nut',nut,'cooler-hardware',peek,T(x,y,24.3),(0,0,34),'Nominal SPE-M2-N AF4×1.6; thread omitted.')
    part(name+' NBK M2×10 screw',screw,'cooler-hardware',peek,T(x,y,16.2),(0,0,-12),
         'Nominal SPE-M2-10-P envelope; unverified drive/thread detail omitted.')
    scene['labels'].append({'text':name,'position':[x,y,28.5],'group':'mount','explode':[0,0,25]})

pad=primitive('compressed-thermal-pad',cq.Workplane('XY').box(14,16,1.2,centered=(True,True,False)).val())
for p in design['pad']['patches']:
    x,y=p['center']
    part(p['id']+' insulating pad — '+p['device'],pad,'pad','#68b7c5',T(x,y,19.6),(0,0,10),
         'Nominal compressed1.2mm shape; free thickness1.524mm. Exploded view retains compressed thickness.',opacity=.85)
    scene['labels'].append({'text':p['id']+' · '+p['device'],'position':[x,y,20.95],'group':'pad','explode':[0,0,10]})

leg=cad_part('adhesive-leg',REPO/'3dp-files/adhesive-leg/generated/adhesive-leg-18mm-m3.step')
leghead=primitive('existing-leg-M3-head',cyl(6,3))
legshaft=primitive('existing-leg-M3x5-shaft',cyl(3,5))
for ref,(x,y) in {'H4':(106,4),'H5':(4,81),'H6':(106,81),'H7':(4,4)}.items():
    part(ref+' adhesive leg',leg,'legs','#346b77',T(x,y,0),note='Exact current individual18mm leg STEP, with actual blind bore.')
    part(ref+' existing M3×5 head envelope',leghead,'supports','#949da4',T(x,y,19.6),
         note='Assumed D6×H3 non-countersunk head; actual selected head is unqualified.')
    part(ref+' existing M3×5 shaft envelope',legshaft,'supports','#949da4',T(x,y,14.6),
         note='Nominal3mm×5mm shaft:3.4mm leg engagement. Existing3.0mm PCB clearance remains unqualified.')

spacer=primitive('P15-spacer-envelope',ring(6.4,3.2,11.1))
for ref,(x,y) in {'H1':(3.5,16),'H2':(3.5,35),'H3':(32.1,24.8)}.items():
    part(ref+' P15 spacer envelope',spacer,'supports','#899ba2',T(x,y,6.9),
         note='Assumed OD6.4 ring spanning nominal11.1mm component-plane separation; installed hardware not selected.',opacity=.6)

scene['metadata']={'title':'PD15 Cooler A1 — Board B + P15',
 'coordinate_frame':'X=PCB X, Y=PCB Y, Z up from adhesive floor; camera up=(0,0,1)',
 'matrix_convention':'16-number column-major matrices, authoritative; position/rotation fields are zero. Add explode*slider to final world translation.',
 'explode_slider':[0,1],'front_plane_z_mm':18,'rear_plane_z_mm':19.6,
 'candidate_sha256':sha(candidate),'fitted_component_count':98,'unique_source_STEP_models':len(model_cache),
 'source_commit':report['source_commit'],'source_kind':'Exact source STEP tessellation plus nominal PCB and selected/assumed hardware dimensions',
 'qualification':'Visual-only A1 candidate. Native KiCad refill/DRC and physical fit/insulation/thermal qualification are pending.'}
scene['labels'] += [
 {'text':'Board B · rear up','position':[53,42.5,19.8],'group':'board-b','explode':[0,0,0]},
 {'text':'P15 · components toward Board B','position':[19.5,25.5,5.0],'group':'board-p15','explode':[0,0,0]},
 {'text':'Aluminium plate · A1','position':[55,43,24.0],'group':'plate','explode':[0,0,25]}]
report['assumptions'] += [
 'All model solids are actual STEP geometry. Source WRL colours are associated by closest sub-body bounds only for display.',
 'Substrates show full nominal1.6mm thickness, actual rectangular outlines and actual pad/via drills. Copper fills are not shown; the candidate is intentionally UNFILLED.',
 'A1 pad meshes show nominal compressed1.2mm; exploded offsets separate these same shapes and do not represent the uncompressed1.524mm thickness.',
 'Existing leg screw head D6×H3 and P15 spacer OD6.4 are explicitly assumed envelopes; not hardware selection or physical qualification.',
 'M2 thread/drive details omitted; selected screw/nut/washer envelopes retained.',
 'J6/J7 catalog STEP tails can be shorter than manufacturer maximum4.7mm; exact visual meshes do not qualify solder-tail clearance.',
 'Adhesive tape thickness, cables, solder fillets and tools are not shown. Temporary alignment gauges are not installed parts.',
 'Native KiCad10.0.6 acceptance, manufactured dimensions and powered thermal performance are not established by this viewer.']
report['omissions'] += [board+'/'+ref+' has no fitted3Dmodel; footprint pads retained' for board,row in report['boards'].items() for ref in row['model_less_references']]
report['geometries']=len(scene['geometries']);report['parts']=len(scene['parts'])
report['unique_mesh_vertices']=sum(len(g['positions'])//3 for g in scene['geometries'])
report['unique_mesh_triangles']=sum(len(g['indices'])//3 for g in scene['geometries'])
byid={g['id']:g for g in scene['geometries']}
report['instanced_triangles']=sum(len(byid[p['geometry']]['indices'])//3 for p in scene['parts'])
report['fitted_component_count']=sum(model_counts.values());report['unique_source_STEP_models']=len(model_cache)
report['max_mesh_bbox_delta_mm']=max(r['max_mesh_vs_retained_exact_source_bbox_mm'] for r in report['model_bbox_comparisons'])
report['elapsed_seconds']=round(time.time()-START,2)
scene_path=OUT/'scene.json';scene_path.write_text(json.dumps(scene,separators=(',',':'))+'\n')
report['scene_sha256']=sha(scene_path);report['scene_bytes']=scene_path.stat().st_size
report['generator_sha256']=sha(Path(__file__))
(OUT/'generation-report.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({k:report[k] for k in ['fitted_component_count','unique_source_STEP_models','geometries','parts','unique_mesh_triangles','instanced_triangles','scene_bytes','elapsed_seconds','max_mesh_bbox_delta_mm']},indent=2))
