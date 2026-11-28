import json,sys,math,hashlib
from pathlib import Path
import shapely
from shapely.geometry import Point,LineString,Polygon,box
from shapely.ops import unary_union
OUT=Path(__file__).resolve().parent;ROOT=Path('/workspace/scratch/f9d19db4e08b/zudo-pd')
sys.path.insert(0,str(ROOT/'scripts/schgen'));from sexp import load,find_all,atom
D=json.loads((OUT/'board-b-geometry.json').read_text());P=json.loads((OUT/'board-p15-geometry.json').read_text())
pat=[('H8',15,21.5),('H9',77,4),('H10',11.5,80.5),('H11',98.9,80.5)]
tree=load(ROOT/'boards/board-b/board-b.kicad_pcb');segs=find_all(tree,'segment')
changes=[]
for i in [97,127]:
 t=D['tracks'][i];uuid=atom(find_all(segs[i],'uuid')[0][1]);changes.append({**t,'uuid':uuid,'extraction_index':i})
route=json.loads((OUT/'h9-reroute-final.json').read_text())
obs=[]
for p in D['pads']:
 g=Point(p['position']).buffer(p['size'][0]/2,quad_segs=128) if p['shape']=='circle' or p['type']=='np_thru_hole' else Polygon(p['corners'])
 obs.append((p['ref']+'.'+p['number'],g,'pad',p['net'],p['layers']))
for i,t in enumerate(D['tracks']):obs.append(('segment-'+str(i),LineString([t['start'],t['end']]).buffer(t['width']/2,quad_segs=128),'track',t['net'],[t['layer']]))
for i,v in enumerate(D['vias']):obs.append(('via-'+str(i),Point(v['position']).buffer(v['size']/2,quad_segs=128),'via',v['net'],v['layers']))
comp=[(f['ref'],box(*f['courtyard_bbox'])) for f in D['footprints'] if f['courtyard_bbox'] is not None]
newobs=[o for o in obs if o[0] not in ('segment-97','segment-127')]
newobs.append(('rerouted-GND',LineString(route['path']).buffer(.5,quad_segs=128),'track','GND',['F.Cu']))
voids=unary_union([Point(x,y).buffer(3.5,quad_segs=256) for r,x,y in pat]);holes=[]
for ref,x,y in pat:
 pt=Point(x,y);c=sorted((pt.distance(g),name) for name,g in comp);cu=sorted((pt.distance(g),name) for name,g,k,n,l in newobs)
 existingleg=[]
 for f in D['footprints']:
  if f['ref'] in ('H4','H5','H6','H7'):
   dist=math.dist([x,y],f['position']);existingleg.append({'ref':f['ref'],'center_distance_mm':dist,'front_washer_to_leg_pole_gap_mm':dist-2.5-3.5,'rear_stop_flange_to_leg_pole_gap_mm':dist-2.25-3.5,'design_envelope_to_leg_pole_gap_mm':dist-3-3.5})
 holes.append({'ref':ref,'xy_mm':[x,y],'pcb_drill_mm':3.2,'plating':'NPTH','hardware_envelope_diameter_mm':6,'all_copper_keepout_diameter_mm':7,'nearest_board_edge_mm':min(x,110-x,y,85-y),'finished_hole_edge_to_board_edge_nominal_mm':min(x,110-x,y,85-y)-1.6,'minimum_front_courtyard_distance_from_center_mm':c[0][0],'nearest_front_component':c[0][1],'front_hardware_envelope_to_courtyard_clearance_mm':c[0][0]-3,'minimum_explicit_copper_distance_from_center_after_reroute_mm':cu[0][0],'nearest_explicit_copper_item':cu[0][1],'baseline_explicit_copper_inside_keepout':[{'item':name,'net':n,'layer':l,'minimum_center_distance_mm':pt.distance(g)} for name,g,k,n,l in obs if pt.distance(g)<3.5-1e-6],'candidate_explicit_copper_inside_keepout':[name for name,g,k,n,l in newobs if pt.distance(g)<3.5-1e-6],'nearby_legs':sorted(existingleg,key=lambda v:v['center_distance_mm'])[:1]})
zone_metrics=[];polys=[]
for zi,z in enumerate(D['zones']):
 for pi,p in enumerate(z['polygons']):
  g=shapely.make_valid(Polygon(p['points']));cut=g.difference(voids)
  polys.append((zi,pi,z['net'][0],z['layer'][0],g))
  zone_metrics.append({'zone_index':zi,'polygon_index':pi,'net':z['net'][0],'layer':z['layer'][0],'baseline_area_mm2':g.area,'area_after_geometric_void_subtraction_mm2':cut.area,'removed_area_mm2':g.area-cut.area,'baseline_geometry_type':g.geom_type,'candidate_geometry_type':cut.geom_type})
patches=[]
for ref in ['U6','U7','U8','U4','U3']:
 pad=next(p for p in D['pads'] if p['ref']==ref and p['number']=='6');cx,cy=pad['position'];pcx,pcy={'U8':(73.444,59.5),'U4':(18.34,60)}.get(ref,(cx,cy));rect=box(pcx-7,pcy-8,pcx+7,pcy+8)
 matching=[(zi,pi,g) for zi,pi,n,l,g in polys if n==pad['net'] and l=='B.Cu' and g.covers(Point(cx,cy))];assert len(matching)==1
 zi,pi,g=matching[0];via_list=[]
 if ref!='U3':
  sx,sy=pad['size'];rx,ry=sx/2+1,sy/2+1
  want=[(cx+s*rx,cy+de) for s in [-1,1] for de in [-3,0,3]]+[(cx+de,cy+s*ry) for s in [-1,1] for de in [-2.5,0,2.5]]
  for xy in want:
   vs=[v for v in D['vias'] if math.dist(v['position'],xy)<1e-5];assert len(vs)==1
   v=vs[0];via_list.append({**v,'rear_filled_polygon_contains_center':g.covers(Point(v['position'])),'patch_contains_annulus':rect.covers(Point(v['position']).buffer(v['size']/2))})
 th=[p['ref']+'.'+p['number'] for p in D['pads'] if p['type']=='thru_hole' and rect.intersects(Polygon(p['corners']).buffer(1))]
 btexts=[x for x in D['texts'] if x['layer']==['B.SilkS'] and rect.covers(Point(x['position']))]
 patches.append({'ref':ref,'tab_center_mm':[cx,cy],'tab_net':pad['net'],'patch_center_mm':[pcx,pcy],'patch_bbox_mm':list(rect.bounds),'nominal_patch_area_mm2':rect.area,'rear_tab_connected_fill_area_within_patch_mm2':g.intersection(rect).area,'rear_tab_connected_fill_total_mm2':g.area,'rear_tab_connected_fill_within_patch_after_void_subtraction_mm2':g.difference(voids).intersection(rect).area,'zone_index':zi,'polygon_index':pi,'thermal_vias':via_list,'thermal_via_count':len(via_list),'all_vias_within_patch':[v for v in D['vias'] if rect.contains(Point(v['position']))],'nearby_through_hole_tails_with_1mm_pad_expansion':th,'rear_label_centers_inside_patch':btexts,'qualification':'Contact area only; full shared GND plane is not allocated independently to each regulator. U3 has no specified 12-via thermal array and receives no quantified thermal-via credit.'})
# Rear features that need access/relief. Through-hole rows use actual pad bounds plus1.5mm service/solder allowance.
reliefs=[]
for ref in ['J5','J6','J7','J10','J11']:
 pp=[p for p in D['pads'] if p['ref']==ref and p['type']=='thru_hole'];g=unary_union([Polygon(p['corners']) for p in pp]);bb=g.bounds;reliefs.append({'ref':ref,'pad_bbox_mm':list(bb),'suggested_plate_through_relief_bbox_mm':[bb[0]-1.5,bb[1]-1.5,bb[2]+1.5,bb[3]+1.5],'pad_centers_mm':[p['position'] for p in pp],'qualification':'XY relief clears current copper-pad envelope plus1.5mm. Tail/solder envelope not physically measured; terminal max4.7mm depth retained. Slots must be through plate, not shallow pockets.'})
report={'revision':'PD15-Cooler-A1','review_iteration':'final geometry after pad/stop tolerance review','supersedes':'Exploratory H10(11,80.5),H11(99.25,80.5) and centred U8/U4 pads; use only this final pattern','mount_conditions':{'pcb_hole_true_position_diameter_mm':.2,'plate_hole_true_position_diameter_mm':.1,'stop_flange_od_mm':4.5,'stop_pilot_od_mm':2.8,'front_washer_od_mm':5,'stop_to_plate_hole_eccentricity_max_mm':.15,'assembled_plate_to_PCB_registration_max_mm':.2},'source_commit':'914cea18c6c792f3506d6a41e77a4960e44e7303','source_sha256':{'board-b':D['sha256'],'board-p15':P['sha256']},'analysis_tool':'Committed KiCad 10 S-expression parse + Shapely2.2.0; no native refill/DRC claimed','coordinates':'KiCad front-view x right/y down, originPCB top-left; rear-view mirror x_display=110-x','holes':holes,'reroute':{'remove':changes,'add':route,'clearance_scope':'All unlike F.Cu pads/tracks and through vias screened. Minimum0.290mm at retained originalPTCendpoint; new U6ADJ separation0.472359mm. Native DRC pending.'},'cached_fill_geometric_difference_only':zone_metrics,'patches':patches,'through_hole_reliefs':reliefs,'P15_interference_screen':{'front_head_washer_max_height_mm':1.8,'nominal_board_plane_separation_mm':11.1,'max_catalog_body_height_excluding_JOUT1_mm':3.160014,'conservative_minimum_clearance_mm':11.1-3.160014-1.8,'JOUT1_exclusion':'Existing J5 XY envelope screened; no candidate overlap. H8 is under P15 but shall be fitted before mounting P15. Full native exact-model stack screen remains pending.','limits':'P15 stack seat and package models are nominal not measured.'}}
(OUT/'pattern-a1.json').write_text(json.dumps(report,indent=2));print('written',OUT/'pattern-a1.json')
for p in patches:print(p['ref'],p['patch_bbox_mm'],p['rear_tab_connected_fill_area_within_patch_mm2'],len(p['thermal_vias']),p['rear_label_centers_inside_patch'])
for h in holes:print(h['ref'],h['xy_mm'],h['front_hardware_envelope_to_courtyard_clearance_mm'],h['minimum_explicit_copper_distance_from_center_after_reroute_mm'])
