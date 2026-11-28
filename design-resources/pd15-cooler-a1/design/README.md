# PD15-Cooler-A1

Concrete design-review package for the next **PD15 Board B + P15** revision, based on main 914cea18c6c792f3506d6a41e77a4960e44e7303, inspected 2026-11-29 JST.

**Recommended concept:** four new dedicated mounts, one 3 mm aluminium plate, four reinforced insulating thermal-pad patches and all-PEEK fasteners with positive compression stops.

**Status:** supplemental geometry/CAD review passed; native KiCad 10.0.6 refill/DRC and physical qualification remain open. The candidate PCB is deliberately UNFILLED. Do not use it for an order.

## Start here

- [Complete design review](DESIGN-REVIEW.md): reasoning, hole/pad/hardware tables, insulation, tolerances, thermal limits, assembly, freeze items and later physical verification.
- [Dimensioned drawing pack](PD15-Cooler-A1-Drawings.pdf): visual front/rear overlays, plate drawing, contact map and complete stack/custom parts.
- [Native verification handoff](NATIVE-VERIFICATION-HANDOFF.md): exact variant, oracle, source-owner work and remaining checks.
- [Source-owner integration notes](SOURCE-OWNER-HANDOFF.md): layout, footprint, mechanical and verifier ownership.

## Package layout

| Folder / file | Purpose |
|---|---|
| source/design.json | Editable parametric design and tolerances |
| source/generate_design.py | CadQuery/geometry/PCB-candidate and drawing generator |
| source/build_drawing_pack.py | PDF drawing-pack source |
| candidate/ | Isolated Board B UNFILLED PCB, matching project and proposed board-only footprint |
| cad/PD15-plate-A1.step | Individual aluminium plate, exact solid |
| cad/PD15-plate-A1.dxf | Through-profile CNC outline, mm, correct machining origin |
| cad/PD15-CS-A1.step | Individual PEEK compression stop/pilot |
| cad/PD15-FW-A1.step | Individual custom front PEEK washer |
| cad/PD15-AG-A1.step | Temporary stepped alignment gauge |
| cad/PD15-pad-contact-map-A1.dxf | Four installation patch rectangles, with identification on a separate layer |
| cad/*.csv | Exact PCB/plate hole and pad contact tables |
| drawings/ | Editable SVG overlays/drawings and PNG previews |
| evidence/ | Actual check results, source geometry, source hashes and scope explanations |
| SHA256SUMS.txt | Final package file identities |

STL files are geometric exchange previews, not a recommendation to print the plate or substitute printed plastic for machined PEEK.

The plate STEP +Z face at z=3 is the PCB-facing pad/stop contact face. CNC XY: Xcad=Xpcb−8, Ycad=84−Ypcb. The rear overlay is intentionally mirrored; tables use unmirrored front-view PCB coordinates.

## Regeneration

Use Python with cadquery, numpy, shapely, ezdxf, matplotlib and reportlab. Recorded runtime versions are in evidence/runtime-versions.json. No native KiCad verification is performed by the generator.

~~~sh
python3 source/generate_design.py --repo /absolute/path/to/zudo-pd
python3 source/build_drawing_pack.py
~~~

The generator requires the exact base Board B and P15 hashes and refuses source drift. It writes only inside this package. STEP exporter timestamps may change on regeneration; compare geometry as well as file identities.

The candidate retains the source model paths. For native work, install it as boards/board-b/board-b.kicad_pcb in an isolated checkout with the matching project and model/library files. Opening it alone outside that structure does not establish model completeness.

Independent check scripts under evidence/audit-scripts retain the exact original workspace constants used for the receipts. They are evidence of executed checks; adjust the explicitly declared ROOT/BASE/OUT paths and regenerate a new receipt when rerunning elsewhere. Do not relabel an old receipt for new inputs.

## Scope of delivered files

No assembled PCB STEP is included. No existing manufacturing release or dated historical receipt was modified. No repository merge, external publication, order, fabrication, firmware programming or power test was performed.

The next technical action is source-owner integration and native acceptance on the exact Board B + P15 candidate. Physical thermal qualification is a separate later action, even after fabrication-review readiness.
