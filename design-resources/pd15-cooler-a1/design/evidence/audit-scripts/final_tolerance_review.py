#!/usr/bin/env python3
"""Independent supplemental review of final washer, gauge and tolerance stack."""
import hashlib,json,math
from pathlib import Path
import cadquery as cq
import ezdxf
from shapely.geometry import Point,box,LineString
from shapely.ops import polygonize
from shapely.affinity import scale,translate

BASE=Path('/workspace/scratch/f9d19db4e08b')
ART=BASE/'PD15-Cooler-A1';OUT=BASE/'verification_baseline'
D=json.loads((ART/'source/design.json').read_text())
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
inputs=[ART/'source/design.json',ART/'cad/PD15-FW-A1.step',ART/'cad/PD15-AG-A1.step',ART/'cad/PD15-plate-A1.dxf']
hashes={str(p.relative_to(BASE)):digest(p) for p in inputs}
def bounds(s):
 b=s.BoundingBox();return [b.xmin,b.ymin,b.zmin,b.xmax,b.ymax,b.zmax]
parts={}
fw=D['mount']['front_washer'];ag=D['mount']['alignment_tool'];cs=D['mount']['custom_stop'];pl=D['plate'];pc=D['pcb']
specs=[
 ('PD15-FW-A1',[-fw['od']/2,-fw['od']/2,0,fw['od']/2,fw['od']/2,fw['thickness']],math.pi/4*(fw['od']**2-fw['bore']**2)*fw['thickness']),
 ('PD15-AG-A1',[-ag['handle_od']/2,-ag['handle_od']/2,-ag['plate_pilot_length']-ag['stop_tip_length'],ag['handle_od']/2,ag['handle_od']/2,ag['handle_length']],math.pi/4*(ag['handle_od']**2*ag['handle_length']+ag['plate_pilot_od']**2*ag['plate_pilot_length']+ag['stop_tip_od']**2*ag['stop_tip_length']))]
for name,bb,vol in specs:
 s=cq.importers.importStep(str(ART/'cad'/(name+'.step'))).val()
 assert s.isValid() and len(s.Solids())==1
 assert max(abs(a-b) for a,b in zip(bounds(s),bb))<1e-6
 assert abs(s.Volume()-vol)<1e-6
 parts[name]={'valid':True,'solid_count':len(s.Solids()),'bounds_mm':bounds(s),'volume_mm3':s.Volume(),'analytic_volume_mm3':vol,'absolute_volume_difference_mm3':abs(s.Volume()-vol)}

# Reconstruct the complete DXF, including every line/arc, independently.
dx=ezdxf.readfile(ART/'cad/PD15-plate-A1.dxf');lines=[]
for e in dx.modelspace():
 t=e.dxftype()
 if t=='LINE':pts=[(e.dxf.start.x,e.dxf.start.y),(e.dxf.end.x,e.dxf.end.y)]
 elif t in ('ARC','CIRCLE'):
  assert tuple(e.dxf.extrusion)==(0.,0.,1.)
  start=0 if t=='CIRCLE' else e.dxf.start_angle
  span=360 if t=='CIRCLE' else (e.dxf.end_angle-start)%360
  steps=max(2,math.ceil(span/.1))
  pts=[(e.dxf.center.x+e.dxf.radius*math.cos(math.radians(start+span*i/steps)),e.dxf.center.y+e.dxf.radius*math.sin(math.radians(start+span*i/steps))) for i in range(steps+1)]
 else:raise AssertionError('Unexpected DXF entity '+t)
 lines.append(LineString([(round(x,8),round(y,8)) for x,y in pts]))
poly=max(polygonize(lines),key=lambda p:p.area)
def rr(b,r):return box(b[0]+r,b[1]+r,b[2]-r,b[3]-r).buffer(r,quad_segs=256)
q=rr(pl['bounds'],pl['corner_radius'])
for r in pl['through_reliefs']:
 q=q.difference(rr(r['bounds'],r['radius']) if r['kind']=='roundrect' else Point(r['center']).buffer(r['radius'],quad_segs=512))
for h in D['holes']:q=q.difference(Point(h['xy']).buffer(pl['mount_hole_diameter']/2,quad_segs=512))
for h in pl['gap_witness_holes']:q=q.difference(Point(h['xy']).buffer(h['diameter']/2,quad_segs=512))
target=translate(scale(q,xfact=1,yfact=-1,origin=(0,0)),xoff=-8,yoff=84)
diff=poly.symmetric_difference(target).area
assert diff<.002,('Complete DXF outline difference',diff)

# Maximum centring uncertainty of the temporary four-pin setup fixture.
hole_max=pl['mount_hole_diameter']+pl['mount_hole_tolerance_plus']
plate_radial_float=(hole_max-(ag['plate_pilot_od']-ag['pilot_diameter_tolerance']))/2
stop_radial_float=(cs['bore']+cs['general_diameter_tolerance']-(ag['stop_tip_od']-ag['pilot_diameter_tolerance']))/2
gauge_error=plate_radial_float+stop_radial_float+ag['maximum_radial_axis_offset']
assert gauge_error<=D['mount']['maximum_stop_to_plate_hole_eccentricity']
shoulder_min_gap=(pl['thickness']-pl['thickness_tolerance'])-(ag['plate_pilot_length']+ag['length_tolerance'])
assert shoulder_min_gap>0
tip_min_engagement=(ag['stop_tip_length']-ag['length_tolerance'])-((pl['thickness']+pl['thickness_tolerance'])-(ag['plate_pilot_length']-ag['length_tolerance']))
assert tip_min_engagement>cs['height']+cs['height_tolerance']

# Worst-case continuous radial bearing at the plate hole, including its chamfer.
flange_min_r=(cs['flange_od']-cs['general_diameter_tolerance'])/2
land_radial=flange_min_r-hole_max/2-pl['local_stop_contact_face_edge_break_max']-D['mount']['maximum_stop_to_plate_hole_eccentricity']
assert land_radial>0

# Nominal external edge margin minus diameter, assembly, true-position,
# profile and local chamfer budgets. This is not a load/creep qualification.
nominal=json.loads((OUT/'final-part-review.json').read_text())['stop_seats_nominal']
edge_budget=cs['general_diameter_tolerance']/2+D['mount']['maximum_stop_to_plate_hole_eccentricity']+pl['hole_true_position_diameter']/2+pl['profile_tolerance']+pl['local_stop_contact_face_edge_break_max']
edges=[]
for row in nominal:
 residual=row['nominal_external_edge_clearance_mm']-edge_budget
 assert residual>0
 edges.append({'ref':row['ref'],'sharp_nominal_external_margin_mm':row['nominal_external_edge_clearance_mm'],'total_worst_case_consumption_mm':edge_budget,'remaining_flat_external_land_mm':residual})

pcb_hole_max=pc['drill']+pc['drill_tolerance_plus']
lower_pilot_min=cs['pilot_od']-cs['general_diameter_tolerance']
pilot_pcb_float=(pcb_hole_max-lower_pilot_min)/2
pcb_seat_radial=flange_min_r-pcb_hole_max/2-pilot_pcb_float
assert pcb_seat_radial>0
pilot_recess_min=cs['minimum_pcb_thickness']-(cs['pilot_length']+cs['pilot_length_tolerance'])
assert pilot_recess_min>0
pad=D['pad']
compression_min=1-pad['installed_gap_max']/pad['incoming_local_thickness_min']
compression_max=1-pad['installed_gap_min']/pad['incoming_local_thickness_max']

for p in inputs:assert digest(p)==hashes[str(p.relative_to(BASE))],('Input changed during review',p)
report={'status':'SUPPLEMENTAL GEOMETRIC TOLERANCE SCREEN COMPLETE; LOAD/CREEP/FIT/THERMAL QUALIFICATION PENDING','input_sha256':hashes,'part_reimports':parts,'full_DXF_outline_comparison':{'polygon_area_mm2':poly.area,'target_area_mm2':target.area,'symmetric_difference_mm2':diff,'entity_count':len(lines),'units':'mm','tessellation_max_angle_deg':.1},'alignment_tool':{'plate_hole_to_gauge_max_radial_float_mm':plate_radial_float,'stop_bore_to_tip_max_radial_float_mm':stop_radial_float,'maximum_axis_error_mm':ag['maximum_radial_axis_offset'],'total_maximum_centering_error_mm':gauge_error,'allowed_mm':D['mount']['maximum_stop_to_plate_hole_eccentricity'],'minimum_plate_pilot_shoulder_to_stop_gap_mm':shoulder_min_gap,'minimum_tip_engagement_inside_stop_mm':tip_min_engagement},'minimum_plate_stop_hole_continuous_radial_bearing_mm':land_radial,'external_stop_flat_seat_margin_budget':edges,'minimum_PCB_stop_continuous_radial_bearing_mm':pcb_seat_radial,'maximum_lower_pilot_radial_float_in_PCB_mm':pilot_pcb_float,'minimum_lower_pilot_recess_from_front_PCB_mm':pilot_recess_min,'pad_local_compression_fraction_range':[compression_min,compression_max],'limits':['Nominal CAD has sharp edges. Specified finished chamfers, tolerances, material, flatness and roundness require supplier inspection.','Temporary four-gauge setup bounds hole/stop centring; it does not demonstrate that the manufactured four-hole patterns will mate without force. Required native and measured fit gates remain.','Screw preload, PEEK strength/creep, board bending, pad stress and electrical/thermal qualification are not established by geometric fit.','PCB bearing calculation assumes a circular finished NPTH and the specified cylindrical stop pilot. Washer concentricity and both-face seating must be checked during physical assembly.']}
(OUT/'final-tolerance-review.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
