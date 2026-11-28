# PD15 backside cooling plate — A1 design review

**Revision:** PD15-Cooler-A1  
**Date:** 2026-11-29 JST  
**Base:** Takazudo/zudo-pd main, 914cea18c6c792f3506d6a41e77a4960e44e7303  
**Assembly:** Board B + Board P15 only  
**Disposition:** Concrete design candidate. Native KiCad 10.0.6 acceptance and physical qualification remain open. Do not order from the supplied UNFILLED candidate.

## 1. Recommendation and scope

Add H8–H11 to Board B and use one 94 × 83 × 3 mm machined 6061-T6 aluminium plate, four reinforced insulating thermal-pad patches, four M2 PEEK fasteners, and four positive PEEK compression stops. The proposed holes fit the existing 110 × 85 mm board outline. No component moves are needed. One top-edge, 1.0 mm F.Cu GND connection must be detoured around H9.

The four patches cover the existing U6, U7, U8 and U4 thermal-via fields. U3 has no dedicated thermal-via array in this source and receives no direct pad or quantified plate-cooling credit. The single plate shares spreading area between the devices; U6 and U7 do not each receive a separate full-board GND heatsink in the calculation.

The plate is intentionally electrically floating. The selected thermal pad and unfilled PEEK hardware provide the solid insulation paths; clearances and full-depth reliefs protect all remaining exposed conductors. Anodize, soldermask and silkscreen receive no insulation credit.

This package provides a candidate PCB, editable parameterized CAD, individual part STEP files, a CNC outline, pad layout, dimensioned drawings, source-bound geometric evidence and a native-verification handoff. It does not adopt a repository change, refresh a frozen manufacturing package, authorize ordering, or establish measured thermal performance.

## 2. Current design and evidence boundary

Main was refreshed and matches the requested commit. The inspected design is:

| Item | Current source |
|---|---|
| Main PCB | boards/board-b/board-b.kicad_pcb |
| Input module | boards/board-p15/board-p15-draft.kicad_pcb |
| Board B SHA-256 | 359aeab7dd1f05d4edeb0c1563b39fe2aaa449233f9cfa136cf69f12ab5d9462 |
| P15 SHA-256 | 97acc5f4c712f0be01dbc5d6809a5bd17ecdceb97f3e6a831bef94500117d065 |
| Candidate PCB SHA-256 | 9185acb7fd64b32ddb2f44013cde51159e1575439771ed051ec91ab10bb8f290 |

Instructions inspected include AGENTS.md, CLAUDE.md, circuit/WORKFLOW.md and the current orchestration, PD15 architecture, P15 shared-input, release-readiness and project-state documents. Mechanical, layout, thermal/power, existing cooler-concept and adhesive-leg sources were inspected directly. Current boards/board-p is the PD20 module and is not substituted for P15.

Issue #218 records historical alternatives; it did not adopt a plate or hole pattern. Its objection about lacking spare holes is addressed here by four additional holes. PD20 issue #336 is a later reuse target, not an implementation target for A1.

Board B remains 110 × 85 × 1.6 mm, with front/component face DOWN and rear face UP. Its source has two 0.07 mm copper layers, no rear SMD components, and both-side via tenting without filled/plugged thermal vias. Actual through-hole terminals, pads, tails, existing screw heads and rear labels still constrain the plate.

The three existing P15 mounting holes and four adhesive-leg holes retain their jobs. The current 18 mm leg seating height, Ø7 mm pole and 4.5 mm blind bore remain unchanged. An M3 × 5 leg screw has 3.4 mm nominal engagement after the 1.6 mm PCB. M3 × 8 is not suitable for that bore, and the existing Ø3.0 mm leg holes are not evidence of qualified M3 clearance.

## 3. Hole pattern and the minimum PCB change

All coordinates below are in **Board B front-view millimetres**, with (0,0) at the top-left, X right and Y down. The installed rear overlay mirrors X: Xdisplay = 110 − Xpcb. Do not machine from the mirrored display coordinates.

| Ref | PCB X | PCB Y | Rear display X | Plate CNC X | Plate CNC Y | Nominal finished-hole edge to PCB edge |
|---|---:|---:|---:|---:|---:|---:|
| H8 | 15.000 | 21.500 | 95.000 | 7.000 | 62.500 | 13.400 |
| H9 | 77.000 | 4.000 | 33.000 | 69.000 | 80.000 | 2.400 |
| H10 | 11.500 | 80.500 | 98.500 | 3.500 | 3.500 | 2.900 |
| H11 | 98.900 | 80.500 | 11.100 | 90.900 | 3.500 | 2.900 |

For every new hole:

- PCB drill: **Ø3.20 +0.10/−0.05 mm NPTH**, with no copper annulus.
- PCB hole true position: **diametral Ø0.20 mm** relative to the board outline datums; this is not ±0.20 in each axis.
- Plate hole: **Ø2.60 +0.10/−0 mm**, true position **diametral Ø0.10 mm** to the plate machining datums.
- Reserve a **Ø6.0 mm hardware envelope on both PCB faces**.
- Exclude copper pads, tracks, vias and filled copper within **Ø7.0 mm on every copper layer**. A1 has F.Cu/B.Cu only; a future layer-count change must carry the keepout to new copper layers.
- Keep the mechanical footprints board-only and excluded from electronic BOM/CPL.

The Ø3.2 PCB opening accommodates the custom insulating stop pilot and pattern tolerance; it does not adopt M3 cooler hardware.

M2 is selected because its small head and Ø5 front bearing washer fit the inspected front-side space. A typical larger M3 washer would exceed the reserved envelope at the tight H11/J11 location. The four pads require only a small calculated closing force; the mechanical qualification concern is controlled compression and long-term polymer retention, rather than obtaining a larger bolt.

H9 requires replacing two original GND segments, UUIDs a4a28696-1f3b-4633-be61-2c937ce64765 and d2dd1693-d5f7-41b6-b5cd-9989dbf2097c, with this 1.0 mm F.Cu GND polyline:

(102.240, 3.365) → (83.365, 3.365) → (79.400, 7.330) → (78.400, 7.900) → (72.944, 9.666).

The new branch is approximately 31.37 mm long versus 31.91 mm for the two replaced segments, with the same width and copper layer. It does not introduce a longer resistive trace; the material consequence is its new local clearance and the four GND pour voids, which still need native connectivity/current-path acceptance.

The candidate keeps every original component footprint, via, zone outline, setup and outline edge. It adds four holes and four keepout areas, removes two route segments and adds four. Cached filled polygons are deliberately removed so an unrefilled file cannot masquerade as verified copper.

Geometric screening finds the rerouted copper edge 3.5517 mm from H9, outside its 3.5 mm copper-exclusion radius. The nearby U6 ADJ clearance is approximately 0.472 mm; the retained endpoint's approximately 0.290 mm PTC1.2 clearance already existed and is above the project's 0.25 mm rule. Native DRC remains required.

The four voids affect only the common GND fill in the source-cached geometry. They do not intersect the U4/U8 negative thermal islands, the selected pad contact areas, the sampled ground-return corridor or its seven required stitching vias. Polygon subtraction is not a replacement for a native refill and connectivity check.

## 4. Both-face and complete-assembly fit

The full B + P15 model screen used 31 unique STEP models and all 98 fitted instances (75 Board B, 23 P15), with the source transforms and STEP/WRL datum comparison. It did not infer front clearance from an empty rear view.

| New mount | Closest conservative front item in model screen | Nominal gap from Ø5 × 1.8 mm front envelope |
|---|---|---:|
| H8 | P15 H1 spacer envelope | 5.800 mm |
| H9 | U6 body envelope | 4.400 mm |
| H10 | H5 leg pole | 1.500 mm |
| H11 | J11 conservative body envelope | 0.940 mm |

Expanding both compared envelopes by 0.25 mm still leaves approximately 0.440 mm at the tightest final location. This is a CAD screen using source models and stated hardware envelopes, not physical tolerance qualification.

H8 lies within P15's XY projection. Its head and front washer fit below the module: the nearest modeled P15 body above it has about 8.81 mm vertical gap, and the P15 substrate gap is about 9.3 mm. However, P15 obstructs driver access. Install and retain H8 before mating P15; remove P15 before servicing that screw.

The plate's openings clear J5, J6, J7, J10 and J11 through-hole fields. H3 has a circular tool/head opening merged with J5's slot. H1/H2 and the four leg screw heads lie outside the plate. The drawing uses a conservative Ø6 mm existing-head envelope; actual screw heads, fillets and tails must be measured before hardware release. Do not assume the older leg screws also clamp the plate.

## 5. Plate specification and reliefs

Use ordinary **6061-T6 aluminium sheet**, machined to:

- Blank extent: X = 8…102, Y = 1…84 mm on the PCB coordinate system.
- Overall envelope: **94.00 × 83.00 mm**.
- Thickness: **3.00 ±0.10 mm** after finish.
- Outer corner radius: **R1.5 mm**.
- Profile tolerance: **±0.15 mm**.
- Pad contact surfaces and stop seats: Ra ≤1.6 µm, with combined contact/seat coplanarity ≤0.05 mm.
- General edge break: 0.30 mm; remove all burrs.
- At mounting-hole rims and adjacent profile edges within 5 mm of each mount, limit the **PCB-facing edge break to ≤0.10 mm**, preserving the flat stop bearing land.
- Black anodize after machining. Mask the four pad areas plus a 0.5 mm boundary and the four stop seats on the PCB-facing surface. Finish is not an electrical barrier.

Nominal net plate area is **6,990.54 mm²** and calculated mass is **56.6 g**, using 2.70 g/cm³. The solid is intentionally exported before edge breaking; the drawing defines that finishing operation.

The 3 mm thickness is chosen for stiffness across the offset mounts and connector cutouts. For the same material and planar shape, bending rigidity scales approximately with thickness cubed: 3 mm gives about 3.38 times the rigidity of 2 mm, at 1.5 times the sheet mass. This comparison does not replace a plate/PCB deflection measurement.

CNC coordinates are Xcad = Xpcb − 8, Ycad = 84 − Ypcb. The plate STEP is z = 0…3; its **+Z face at z = 3 is the PCB-facing contact face**. The outer upward exposed face in service is z = 0. The DXF and hole table use this same XY datum.

| Relief | Construction in PCB coordinates | Purpose |
|---|---|---|
| R1 | Rounded rectangle X53…73.7, Y−5…7, R1; clipped by top edge | Top pogo/probe-row access |
| R2 | Rounded rectangle X−5…10.3, Y42…67.5, R1; clipped by left edge | J6/J7 tails and solder |
| R3 | Rounded rectangle X34.2…40.2, Y15.5…34.5, R1 | J5 tails |
| R4 | Circle at (32.1,24.8), R5; union with R3 | Existing H3 screw and tool |
| R5 | Rounded rectangle X29.5…53.3, Y68.5…77.05, R1 | J10 tails and probe access |
| R6 | Rounded rectangle X69.6…93.4, Y68.5…77.05, R1 | J11 tails and probe access |

All reliefs are **through cuts**, so they do not depend on trimming tails to a guessed height. The source PTH pad edges have at least 2.1 mm clearance to the J5/J10/J11 openings and 2.3 mm at J6/J7. R1 provides a smaller, deliberate 1.52 mm nominal opening beyond TP5's actual pad edge; confirm the chosen probe tip/tool fits.

Four Ø3 mm plate-only witness holes are at W6 (80.444,16), W7 (83.444,34), W8 (83.444,60), W4 (27.84,60). They support gap inspection and temperature-instrument access. They are not extra PCB holes and are not general permission to probe blindly into a powered assembly.

Repeat the covered output-rail legends on the visible plate as shown in the rear overlay. Keep the underlying PCB labels; their thickness is included in the measured contact-gap acceptance. Mark revision and FLOATING on the exposed surface.

### Why not an aluminium-PCB blank?

A bare aluminium plate has a defined bulk alloy, thickness and machined face. A metal-core PCB blank normally adds dielectric, copper and coating layers and has exposed core at routed edges and drilled holes. Those layers change contact resistance, electrical contact paths, stiffness and finishing options. A blank panel can be a separately engineered construction, but its soldermask or unspecified dielectric is not an interchangeable substitute for A1's reinforced pad and PEEK mounting scheme. A1 therefore specifies ordinary sheet.

### Why retain one plate?

A single plate provides more shared spreading area and a simpler four-stop clamping arrangement. Splitting it does not remove the need to insulate screws, edges and mixed-net copper. Here, the reinforced patches and all-insulating fasteners make one floating plate justifiable. A split is only worth reopening if subsequent tests reveal an insulation, force-distribution or service problem that it specifically solves.

## 6. Pad contact map and heat-path ownership

Use **Henkel BERGQUIST GAP PAD TGP 3500ULM, fiberglass-reinforced 60 mil / 1.524 mm**, manufacturer IDH **2193745**. Require the reinforced construction, natural tack on both faces and a manufacturer/distributor certificate identifying the exact material. Do not use an unidentified listing with the same claimed conductivity.

Cut four **14.0 × 16.0 mm** patches, cut tolerance ±0.10 mm, placement ±0.20 mm to the plate contact-face datum. Independently verify assembled plate registration to the PCB within 0.20 mm radial across the mounts and thermal fields.

The 60 mil construction supports a roughly 1.2 mm installed stand-off and a more useful gap allowance around rear print and surface variation. A 40 mil construction compressed by about 20% would leave only about 0.81 mm. The selected thicker pad adds approximately 0.52 K/W of calculated bulk resistance per 224 mm² patch at 20% strain; that is an accepted trade for the larger mechanical clearance and tolerance window.

| Patch | Device | Centre X,Y | Bounds X / Y | Same-net rear filled copper inside patch | Thermal vias | Copper net |
|---|---|---|---|---:|---:|---|
| P6 | U6 | 70.444,16.000 | 63.444…77.444 / 8…24 | 201.34 mm² | 12 | GND |
| P7 | U7 | 73.444,34.000 | 66.444…80.444 / 26…42 | 209.32 mm² | 12 | GND |
| P8 | U8 | 73.444,59.500 | 66.444…80.444 / 51.5…67.5 | 208.97 mm² | 12 | −14.145 V PRE |
| P4 | U4 | 18.340,60.000 | 11.340…25.340 / 52…68 | 221.87 mm² | 12 | −14.145 V PRE |

These areas come from intersections with the actual connected source-filled polygons, not the bounding rectangles or whole shared ground plane. They must be refreshed against final native fills before a fabrication review. The U8 and U4 patches are intentionally offset 0.5 mm from the tab-centred starting rectangles to preserve flat plate land while retaining all thermal via annuli.

P8 also lies over part of an unrelated +12 V via near (80.3227,64.7576). The pad must insulate that conductor too; it is excluded from the negative thermal-area total. Exposed copper outside the patches remains separated by the defined air gap, not by assumed mask strength. P4 overlaps rear +12 V/+5 V printed labels, so the actual compressed contact surface includes those height variations.

Minimum nominal pad-to-profile/witness-hole land is 1.00 mm after the offsets. Subtracting cut, placement, profile and 0.30 mm edge-break allowances leaves at least 0.25 mm flat support. Via-annulus coverage separately includes the 0.20 mm plate-to-PCB registration allowance; the tightest residual coverage is about 0.166 mm at P8 and 0.250 mm at P4.

Henkel's primary TDS reports typical conductivity 3.5 W/mK, a very low modulus and dielectric strength greater than 5,000 VAC under its stated coupon conditions. Those are material reference data, not a certified working-voltage or assembled insulation rating. The actual compressed assembly must be checked for punctures, contamination and all alternative contact paths.

The intended path is regulator/tab copper → the existing 12-via arrays → connected rear copper → reinforced insulating pad → shared aluminium plate. Soldermask contributes additional, unquantified resistance. No via filling or soldermask-opening change is required by A1; introducing either would be a separate fabrication/process review.

## 7. Complete mounting stack and bill of materials

Installed from FRONT/down to REAR/up:

1. NBK PEEK M2 × 10 pan-head screw.
2. Custom Ø5 × 0.5 mm PEEK front washer.
3. 1.6 mm PCB with Ø3.2 NPTH.
4. Custom PEEK stop: 1.20 mm flange above the rear, with a 1.30 mm pilot entering the PCB hole.
5. 3.00 mm aluminium plate.
6. NBK Ø4 × 0.5 mm PEEK rear washer.
7. NBK PEEK M2 nut.

At each thermal field, the reinforced pad occupies the stop-controlled PCB-to-plate gap. At all other locations the plate is air-separated from conductors.

| Qty | Part | Specification |
|---:|---|---|
| 1 | PD15-plate-A1 | 6061-T6, 94 × 83 × 3 mm envelope, machined profile and finish above |
| 4 | P6/P7/P8/P4 | Reinforced TGP3500ULM, 14 × 16 × 1.524 mm |
| 4 | NBK SPE-M2-10-P | Unfilled PEEK; head Ø3.5 × 1.3 mm; M2 pitch 0.4 |
| 4 | NBK SPE-M2-N | PEEK; AF4 × 1.6 mm |
| 4 | NBK SPE-2-W | Rear PEEK washers only; Ø4 / Ø2.1 × 0.5 mm |
| 4 | PD15-FW-A1 | Custom front washer; natural PEEK; Ø5.00 ±0.03 / bore Ø2.20 ±0.03 × 0.50 ±0.03 mm |
| 4 | PD15-CS-A1 | Custom natural PEEK compression-stop/pilot, detailed below |
| 4 setup tools | PD15-AG-A1 | Temporary stepped PEEK alignment pins; remove before service |

Stop details: flange Ø4.50 ±0.03, through bore Ø2.20 ±0.03, height 1.20 ±0.02, matched-set height spread ≤0.02, face parallelism 0.02 and Ra ≤1.6 µm. Pilot Ø2.80 ±0.03 × 1.30 ±0.03 remains short of even a 1.44 mm PCB. Small edge breaks ≤0.05 mm on custom PEEK parts; no burrs.

This is an insulating bushing and compression stop in one part. The screw itself is insulating, so a separate full-length metal-screw sleeve is not needed. Carbon-filled or antistatic PEEK and metal substitutions invalidate the insulation review.

The nominal front projection is 1.8 mm. The nominal rear screw-tip projection is 7.9 mm above the PCB rear. The stack under the screw head to the nut's outer face is 8.4 mm, leaving approximately 1.6 mm of screw beyond the nut. With the current 18 mm leg seat, the plate top is about 23.8 mm and screw tips about 27.5 mm above the supporting surface, excluding adhesive thickness.

### Registration and positive-stop operation

Use four temporary stepped pins to centre the stops: plate pilot Ø2.55 ±0.01 × 2.80 ±0.05 mm, stop tip Ø2.15 ±0.01 × 2.40 ±0.05, with radial axis offset ≤0.015 mm. The larger pilot is shorter than the 2.90 mm minimum plate thickness so it cannot bottom against the stop.

Worst radial clearance plus axis offset is 0.080 + 0.045 + 0.015 = 0.140 mm. Require final stop-to-plate-hole eccentricity ≤0.15 mm. A plain M2 pin through both holes does not enforce that centring.

Place all four gauges, seat the PCB on the lower stop pilots without force, and replace gauges one at a time with the permanent screws, keeping the others in place. The wider front washer supports the PCB around the NPTH. With measured centring and the local underside edge-break rule, the tightest finished flat-seat margin is approximately 0.285 mm at H9. Pilot clearance and the specified hole pattern tolerances must still be confirmed on real parts; do not pull a misaligned pattern together using nuts.

## 8. Compression, tolerance and insulation acceptance

Specify incoming local free pad thickness **1.45–1.60 mm** and an installed local contact gap **1.12–1.28 mm**. These are project acceptance limits to verify, not an assertion that every supplier sheet is guaranteed to that thickness.

The resulting strain envelope is:

- Least compression: 1 − 1.28/1.45 = **11.72%**.
- Most compression: 1 − 1.12/1.60 = **30.00%**.
- Nominal compression: 1 − 1.20/1.524 = **21.26%**.

Stops set displacement. Nut torque does not measure pad strain. Start the later process trial at 0.015 N·m, with a provisional ceiling of 0.020 N·m, below NBK's published reference-based 0.0355 N·m ceiling. These are development settings, not validated retention or preload values.

Four patches have 896 mm² total nominal area. A simple modulus extrapolation gives about 4.93 N at 20% strain and 7.39 N at 30%. Require **≤8 N force to close the pads before the stops seat** and **≤0.10 mm additional PCB bow**. The 8 N limit is not the bolt preload after seating. A simple 60 mm span, 40 mm width FR-4 beam estimate is already near 0.09 mm deflection at 8 N, which is why actual board/gap measurement is a release gate.

Use a matched stop set and cross-pattern tightening. Measure the plate and PCB surface maps, stop heights and local gaps; witness holes provide samples but cannot prove every point under a patch. Use removable contact/pressure media on a development coupon or controlled disassembly imprint to verify uniform contact, then remove test media before thermal tests. If the gap or bow limits cannot be met, revise the stop/pad arrangement; do not use extra torque to force compliance.

Require at least **0.75 mm actual clearance from every uncovered conductive feature**, including tails, fillets, stray solder, screw heads, plate edges and plate-hole walls. Check the entire underside, not only four witness points. This is a project mechanical clearance criterion for the low-voltage assembly, not a certified creepage/clearance rating.

Inspect every insulating path: pad under all compressed thermal contacts; PEEK at every screw, nut, washer and stop; all-layer copper void around the NPTH; clearance at plate cut edges and existing hardware; no conductive swarf, pad tearing, unqualified shim, metal insert or accidental probe contact. Maintain floating electrical state. Reassess EMI/capacitive coupling during later powered testing; floating does not mean electrically irrelevant.

## 9. Thermal reasoning and limits

Assume front down/rear up, still air, at least 20 mm free air above the plate, 40°C ambient and no additional enclosure/chassis heat sink. The electrical load target is +12 V at 1.2 A, −12 V at 0.8 A and +5 V at 0.5 A. The repository's conditioned 14 V input screening case is retained; it is not a simultaneous guaranteed worst case.

| Source item | Screened heat |
|---|---:|
| U6 +12 V LDO | 4.233 W |
| U7 +5 V LDO | 1.952 W |
| U8 −12 V LDO | 3.539 W |
| U4 switch conduction only | 1.721 W |
| Subtotal | 11.444 W |

The LDO subtotal is 9.724 W. U4's value omits switching and other loss terms; this is not the entire board loss. Ground-current bracket and output-tolerance qualifications in power-budget.json remain in force. A nominal pass-element-only calculation is around 4.16 W for the three LDOs, but it omits ground currents and cannot replace the conditioned screen.

For twelve unfilled 0.4 mm plated vias through 1.6 mm FR-4, an assumed 20–25 µm copper barrel and copper conductivity 385–400 W/mK gives approximately **10–13 K/W** through the parallel barrels. Plating thickness is an assumption; spreading and other heat paths act in parallel. This estimate identifies a bottleneck, not an assembled junction-to-plate value.

Using Henkel's 40 mil impedance reference and adding the extra compressed bulk for 60 mil gives roughly **1.8–2.0 K/W per selected contact patch**, depending on actual same-net filled area. This is an engineering estimate: the TDS does not provide the exact assembled 60 mil PCB-mask/pad/aluminium impedance, and area-normalized coupon data is not a model of irregular PCB spreading.

For the shared plate, use its net upward area once. With assumed natural-convection coefficient 5 W/m²K, emissivity 0.8 and no underside/edge credit, solve:

Q = A × [h(Tplate − Tambient) + εσ(Tplate⁴ − Tambient⁴)].

| Heat entering the shared plate | Calculated plate temperature at 40°C ambient |
|---:|---:|
| 2 W | 65.4°C |
| 4 W | 87.8°C |
| 6 W | 107.8°C |
| 11.444 W | 153.6°C |

These are **heat-rejection sensitivity cases**, not predictions that all device losses enter the plate or measured operating temperatures. Actual heat divides among copper, component bodies, air, the plate and the supports. Bare or lower-emissivity metal, less free air or a closed enclosure can perform worse. The calculation also omits local aluminium spreading gradients and the thermal resistance from each junction to the front tab.

The conclusion is limited but useful: A1 can add a real backside heat-spreading path, yet this flat plate cannot be claimed to qualify full rated output at 40°C ambient. U6 is the first likely limiting device, with U8 also important. U4 gets a direct patch; U3, U2, D3, L3 and the input module still need individual temperature checks. If the target load fails qualification, load derating or a different air-side heat sink/ventilation arrangement is required; a larger claimed shared GND area is not a remedy.

## 10. Assembly and service sequence

1. Inspect the unpowered bare/assembled PCB, plate, stops, pads and fasteners against the drawings. Measure actual tail/fillet/head envelopes and remove burrs/swarf. Confirm part identity and all four NPTH locations.
2. Verify no metal-to-copper contact with a dry assembly before applying pads. Check front components, P15 projection and leg-post clearances. Do not fit a thicker head or substitute M3 hardware.
3. On a supported fixture, position the four pads on the plate's marked contact face. Fit the four stops and temporary stepped centring pins.
4. Lower Board B onto the stop pilots without forcing the pattern. Replace one gauge at a time with its front PEEK washer and screw; start the rear washer and nut while other gauges retain alignment.
5. Tighten gradually in a cross pattern. Measure pad-closing force, added bow, stop seating and local gaps. Verify all setup pins have been removed and all four nuts engage fully.
6. Fit/mate P15 only after H8 is retained. Preserve H1–H3's module hardware and H4–H7's leg hardware. Verify J5 engagement and the current 11.1 mm nominal B/P15 plane spacing.
7. Check visible rail labels, connector access, probe access, floating-plate continuity and the complete clearance envelope. Record the build's actual dimensions and materials.
8. For service, disconnect power, remove P15 before accessing H8, loosen in a cross pattern and lift the plate without dragging its edges across the PCB. Inspect or replace disturbed/damaged pad patches; do not rely on tack to preserve old registration.

## 11. Verification status and the PCB-order freeze

The package includes executed baseline checks, exact source hashes, candidate semantic comparison, geometric/polygon screens, model screens and individual CAD reimport checks. See the evidence index and native handoff for the precise scope.

Native KiCad is unavailable here: installed 9.0.2 cannot load this 20260206 format, and the required 10.0.6 container runtime is absent. The baseline DRC attempt failed to load; the B+P15 preview attempt stopped at display initialization. Neither is a PASS. A correct display alone would not solve the version mismatch.

Before calling the revised PCB ready for fabrication review, freeze:

1. H8–H11 IDs, coordinates, NPTH tolerances, true-position datums, both-face envelopes and all-layer keepouts.
2. The one GND detour, exact component/footprint preservation, current-path rules, all seven ground stitches and all four 12-via arrays.
3. A final native-filled Board B candidate paired with the unchanged intended P15, with two-pass refill stability, DRC/parity, zero unrouted connections, polygon/corridor and mechanical acceptance on the exact final hashes.
4. Source-owner integration in the layout/mechanical/footprint/verifier owners so future generation retains the holes and distinguishes keepout rule areas from filled zones.
5. Plate outline/holes/contact-face datum, pad part and offsets, stop/washer/gauge dimensions, actual installation clearance and the no-substitution insulation assumptions.
6. The exact manufacturing revision and a NEW review package/receipt. Historical releases and dated evidence remain untouched.

Supplier capability for the specified drill/profile/flatness tolerances must be confirmed in that fabrication review. The geometric design is concrete now; native evidence is the remaining electronic-CAD gate. Physical temperature, insulation durability, pad compression and screw retention remain later qualification work and are not implied by a successful fabrication review.

## 12. Later physical verification plan

**Unpowered fit and workmanship.** Measure all four PCB/plate holes, component and P15 clearances, front-head height, tail/fillet envelopes, old screw heads, 18 mm leg geometry and plate service access. Confirm the plate is registered within 0.20 mm, stops centred within 0.15 mm, no parts forced into alignment and all unpadded conductor clearances ≥0.75 mm.

**Compression and retention.** Record incoming pad thickness and stop-set height. Measure closing force before seating, local gaps at each field, board bow before/after and contact imprints. Require 1.12–1.28 mm contact gap, ≤8 N pad-closing force and ≤0.10 mm added bow. Establish a repeatable tightening process, then inspect washer bearing, PEEK creep, nut loosening and gap drift after representative handling and thermal cycles. Do not treat the provisional torque as a proven clamp-load value.

**Insulation.** With power disconnected and the assembly discharged, check for unintended continuity from the plate to GND and every accessible power rail. Inspect compressed pads for cuts and conductive contamination. Use a separately defined, current-limited insulation-resistance/coupon test compatible with the electronics; do not apply the material TDS's multi-kilovolt coupon number to a populated PCB. Define the test voltage, leakage limit and fixtures before executing the test. Recheck after disassembly/reassembly and cycling.

**Temperature and electrical behavior.** In a separate authorized powered session, instrument U6/U7/U8/U4, U3/U2, D3/L3, rear copper/pad interfaces, several plate locations and ambient. Compare bare-board and plate-equipped configurations at identical loads and orientation. Start low, increase each rail independently, then combine loads toward +12 V 1.2 A / −12 V 0.8 A / +5 V 0.5 A. Repeat at relevant input-voltage and ambient corners, including 40°C and the intended enclosure/free-air clearance. Log steady-state temperatures, rise rates, outputs, ripple and shutdown behavior. Use manufacturer operating/junction limits and the project's existing electrical acceptance criteria to set stop thresholds before energizing. A thermocouple on the case is not a direct junction-temperature measurement.

A successful result must include the load/ambient/orientation envelope, exact materials, measured gaps/force/temperatures, instrumentation uncertainty and any required derating. “No shutdown” alone does not qualify the design.

## 13. Reuse and source ownership

A1 is explicitly a PD15 result at the pinned B + P15 revision. Preserve its drawing numbers, coordinate convention, pad IDH/construction, hardware selections and verification status when referencing it in PD20 issue #336. Reuse the method and interfaces only after checking the actual PD20 layout and power loss. Do not carry A1 hole coordinates or thermal claims into B20 by assumption.

The candidate and generator live outside the canonical main checkout, and an isolated worktree is used for candidate audit. No GitHub write, merge, order, fabrication, firmware programming or power test was performed. No Git LFS or assembled STEP upload is part of this package. Included STEP files are individual cooler parts/setup tools only.

## 14. Primary sources and repository references

Repository references are pinned to the inspected commit:

- [Instructions: AGENTS.md](https://github.com/Takazudo/zudo-pd/blob/914cea18c6c792f3506d6a41e77a4960e44e7303/AGENTS.md), [CLAUDE.md](https://github.com/Takazudo/zudo-pd/blob/914cea18c6c792f3506d6a41e77a4960e44e7303/CLAUDE.md), [circuit workflow](https://github.com/Takazudo/zudo-pd/blob/914cea18c6c792f3506d6a41e77a4960e44e7303/circuit/WORKFLOW.md).
- [PD15 architecture](https://github.com/Takazudo/zudo-pd/blob/914cea18c6c792f3506d6a41e77a4960e44e7303/doc/src/content/docs/architecture/pd15.md), [P15 shared input](https://github.com/Takazudo/zudo-pd/blob/914cea18c6c792f3506d6a41e77a4960e44e7303/doc/src/content/docs/architecture/p15-shared-input.md), [release readiness](https://github.com/Takazudo/zudo-pd/blob/914cea18c6c792f3506d6a41e77a4960e44e7303/doc/src/content/docs/architecture/release-readiness.md).
- [Board B geometry/source](https://github.com/Takazudo/zudo-pd/blob/914cea18c6c792f3506d6a41e77a4960e44e7303/boards/board-b/board-b.kicad_pcb), [mechanical contract](https://github.com/Takazudo/zudo-pd/blob/914cea18c6c792f3506d6a41e77a4960e44e7303/boards/board-b/mechanical.json).
- [Layout owner](https://github.com/Takazudo/zudo-pd/blob/914cea18c6c792f3506d6a41e77a4960e44e7303/scripts/pcb/board_b_layout.py), [placement owner](https://github.com/Takazudo/zudo-pd/blob/914cea18c6c792f3506d6a41e77a4960e44e7303/scripts/pcb/place-board-b.py).
- [Power layout](https://github.com/Takazudo/zudo-pd/blob/914cea18c6c792f3506d6a41e77a4960e44e7303/manufacturing/power-layout.json), [power budget](https://github.com/Takazudo/zudo-pd/blob/914cea18c6c792f3506d6a41e77a4960e44e7303/manufacturing/power-budget.json), [earlier cooler concept](https://github.com/Takazudo/zudo-pd/blob/914cea18c6c792f3506d6a41e77a4960e44e7303/manufacturing/heat-spreader-concept.md), [adhesive legs](https://github.com/Takazudo/zudo-pd/blob/914cea18c6c792f3506d6a41e77a4960e44e7303/3dp-files/adhesive-leg/README.md).
- [Historical issue #218](https://github.com/Takazudo/zudo-pd/issues/218); [future PD20 issue #336](https://github.com/Takazudo/zudo-pd/issues/336).
- [Henkel TGP3500ULM technical data sheet](https://datasheets.tdx.henkel.com/BERGQUIST-GAP-PAD-TGP-3500ULM-en_GL.pdf), [manufacturer IDH 2193745](https://next.henkel-adhesives.com/us/en/products/thermal-management-materials/central-pdp.html/bergquist-gap-pad-tgp-3500ulm/112224IB/variation/2193745.html).
- [NBK SPE-P PEEK screws](https://www.nbk1560.com/en-US/products/specialscrew/nedzicom/miniaturescrew/SPE-P/), [NBK SPE-N PEEK nuts](https://www.nbk1560.com/products/specialscrew/nedzicom/miniaturescrew/SPE-N/?SelectedLanguage=ja-JP), [NBK SPE-W washers](https://www.nbk1560.com/products/specialscrew/nedzicom/heatresistance/SPE-W/?SelectedLanguage=ja-JP).
- [Hydro 6061 alloy primary data](https://www.hydro.com/Document/Index?id=560718&name=Alloy+6061.pdf). Thermal conductivity is used as a typical alloy value; its extrusion mechanical guarantees are not treated as a certificate for purchased sheet.

Primary material pages were inspected as references. Supplier binaries were not copied into the public repository. Retain any later adopted vendor evidence through the repository's designated evidence owner.
