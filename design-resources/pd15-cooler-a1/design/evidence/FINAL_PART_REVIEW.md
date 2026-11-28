# Independent final part and assembly review — PD15-Cooler-A1

Review date: 2026-11-29 JST. Baseline: `914cea18c6c792f3506d6a41e77a4960e44e7303`.

**Result:** The final four-hole arrangement, exact exported custom-part STEP files and machining DXF pass the supplemental geometry checks described below. This is a design-review receipt, not a native KiCad verification receipt or fabrication/physical qualification approval.

Final mounting coordinates in the Board B front-view datum, millimetres:

| Ref | X | Y |
|---|---:|---:|
| H8 | 15.00 | 21.50 |
| H9 | 77.00 | 4.00 |
| H10 | 11.50 | 80.50 |
| H11 | 98.90 | 80.50 |

The reviewed `source/design.json` SHA-256 is `0f0beae2df12ed8f1b3b82b192899e27d22e209241e310149830214cde97cfff`. Every reviewed part/drawing input is hashed in `final-part-review.json` or `final-tolerance-review.json`; the scripts reject changes to those inputs during a run.

## Assembly and both-face screen

The earlier independent `mount_model_screen.py` run considered 98 fitted component models: 75 on Board B and 23 on P15, with DNP parts excluded. It imported the current custom STEP models, separately transformed current WRL vertices, and used the union of their bounds. All reconstructed STEP bounds agree with the retained native P15 assembly bounds within 0.0000001 mm. This is a cross-check of transform implementation, not a claim to have rerun native export. The retained receipt's full dependency hash set does not match the current repository, so its old overall PASS was not reused.

The screen also included explicit conservative envelopes for input-module spacers, adhesive legs, existing screw heads, and specification maxima where larger than rendered models. Each new front fastener was screened as a full Ø5 mm cylinder over its complete 1.8 mm projection; the final custom Ø5 × 0.5 mm front washer fits this envelope. The rear screen covered the complete hardware, including the M2 × 10 screw tip.

Minimum model/envelope distances for the final hole pattern:

| Ref | Front clearance | Rear clearance | Limiting observation |
|---|---:|---:|---|
| H8 | 5.800 mm | 6.017 mm | Input-module spacer; P15 substrate still blocks direct screwdriver access |
| H9 | 4.400 mm | 4.696 mm | U6 region |
| H10 | 1.500 mm | 2.000 mm | Existing H5 leg post / screw head |
| H11 | 0.940 mm | 0.940 mm | Conservative J11 model envelope |

Expanding both obstacle and hardware envelopes by 0.25 mm still produced no overlap; the minimum residual was 0.440 mm at H11. This is an explicit 3D envelope screen, not a manufacturing tolerance proof. At H8, the closest overhead P15 model is 8.810 mm above the new front hardware; the P15 board substrate is 9.300 mm above it. Install the H8 screw before mating P15 and remove P15 for later front-side screw access.

## Exact exported part and drawing checks

The exact final plate and stop STEP files reimport as valid single solids. Their dimensions and volumes agree with the independently reconstructed nominal design. Plate STEP local coordinates are X=0…94, Y=0…83, Z=0…3 mm. Its **+Z face at Z=3 mm is the PCB-facing pad/stop contact face**. Installation in the PCB model coordinate frame uses translation `(8, -84, -5.8)` at nominal thicknesses. The stop uses its own PCB-seat datum Z=0 and installs with a 180° X rotation followed by translation `(X, -Y, -1.6)`.

The full machining DXF, comprising 25 lines, 21 arcs and 8 circles, was reconstructed independently. It has millimetre units and bounds X=0…94, Y=0…83. Its complete profile differs from the independently generated target by only 0.000226 mm² after fine tessellation. Mount and witness-hole coordinates, pad DXF positions, and PCB/rear-view/CAD CSV coordinate mappings all match the final JSON. The former DXF recentering error is resolved.

The actual plate solid has volume 20,971.577005 mm³, equivalent to 6,990.525668 mm² plan area at 3 mm thickness. Small differences from low-resolution polygon area estimates are tessellation effects.

Every fitted model was screened against the installed plate. J5, J6, J7, J10 and J11 are the only current models requiring exact rear tail-solid intersection tests; all five have **zero intersection volume** with the plate. Conservative Ø6 × 3 mm envelopes for each existing H1–H7 rear screw head also have zero overlap, as do the four installed custom stops.

The through-hole pad outlines were additionally expanded by 1 mm to screen projected solder fillet spread. The residual projected clearance is 1.1 mm at J5/J10/J11 and 1.3 mm at J6/J7. The 1 mm spread and existing head envelopes are assumptions for this screen; actual joints and actual hardware must be inspected. Through-cut reliefs avoid any dependence on tail axial length within this projected clearance screen.

## Final pad lands

All four 14 × 16 mm pad patches fit entirely on the plate. P8 is centred at (73.444, 59.5) and P4 at (18.34, 60.0). Pad placement is referenced to the plate contact face, with separate plate-to-PCB registration acceptance.

| Patch | Nominal edge margin | Remaining after 0.75 mm pad/cut/profile/edge budget |
|---|---:|---:|
| P6 | 1.00 mm | 0.25 mm |
| P7 | 1.50 mm | 0.75 mm |
| P8 | 1.00 mm | 0.25 mm |
| P4 | 1.00 mm | 0.25 mm |

The specified incoming local pad thickness 1.45–1.60 mm and measured installed gap 1.12–1.28 mm correspond to a calculated local compression range of 11.72–30.00%. These are geometric bounds, not measured pad pressure or qualification of compressed insulation.

## New washer, gauge and stop tolerance screen

`PD15-FW-A1.step` is a valid single annular washer, OD 5.0 mm, bore 2.2 mm, thickness 0.5 mm. Its analytic and imported volumes agree within 2×10⁻¹³ mm³. `PD15-AG-A1.step` is a valid single stepped alignment tool, with bounds (-3, -3, -5.2)…(3, 3, 4) mm; its analytic and imported volumes agree within 3×10⁻¹² mm³.

The temporary alignment fixture's maximum centring uncertainty is 0.080 mm at the plate pilot plus 0.045 mm at the stop tip plus 0.015 mm axis error, totalling **0.140 mm**, below the specified 0.150 mm stop-to-plate-hole eccentricity limit. The plate pilot shoulder retains at least 0.050 mm axial clearance before the stop, and the tip enters the stop at least 2.000 mm at worst specified lengths. Four tools are required simultaneously; replace them one at a time. This controls local centring but does not prove that manufactured four-hole patterns will mate without force.

After maximum hole diameter, flange diameter, relative eccentricity and the local C0.10 edge break, the stop retains at least **0.635 mm continuous radial bearing** around the plate opening. External flat-land margins, including flange-size, eccentricity, hole true position, profile and local edge-break budgets, are:

| Ref | Nominal sharp margin | Total budget | Remaining flat land |
|---|---:|---:|---:|
| H8 | 4.750 mm | 0.465 mm | 4.285 mm |
| H9 | 0.750 mm | 0.465 mm | 0.285 mm |
| H10 | 1.250 mm | 0.465 mm | 0.785 mm |
| H11 | 0.850 mm | 0.465 mm | 0.385 mm |

On the PCB, the worst-case circular NPTH/pilot geometry leaves 0.320 mm continuous radial stop-seat bearing. The lower pilot remains recessed at least 0.110 mm from the front surface for the specified 1.44 mm minimum PCB thickness. Those thin minimum lands require the specified low-force assembly procedure and physical seating/creep assessment; geometric bearing area alone does not establish a safe clamp load.

## Open gates

The installed KiCad 9.0.2 cannot read the current KiCad 10 board format, and Docker is unavailable. Native KiCad 10.0.6 refill, DRC, source parity and complete Board B + P15 assembly verification were **not run**. The baseline README records the exact pinned image, failed attempts and native handoff. No historical manufacturing package or dated native receipt was overwritten, and no assembled STEP was uploaded.

Manufactured part fit, finish, roundness, flatness, roughness, PEEK material, retention/creep, PCB bending, pad closing pressure, pad insulation after compression, complete assembly electrical isolation and thermal performance remain physical verification tasks. The 0.015 N·m starting torque and 0.020 N·m process ceiling are project process proposals, not measured preload or retention qualification. The 8 N force limit applies to closing the pad stack before the stops seat, not final screw preload.

Reproduction commands:

```bash
python3 /workspace/scratch/f9d19db4e08b/verification_baseline/final_part_review.py
python3 /workspace/scratch/f9d19db4e08b/verification_baseline/final_tolerance_review.py
```

The imported component checks use the shared current repository and the final A1 artifact paths recorded in the scripts. They do not mutate those inputs.
