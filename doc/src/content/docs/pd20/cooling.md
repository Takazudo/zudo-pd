---
title: PD20 Cooling Plate (A1)
description: PD20-Cooler-A1, a floating aluminium plate clamped at the four existing B20 corner supports with two insulating thermal pads; proposed design for the next B20 revision.
sidebar_position: 2
---

PD20-Cooler-A1 adds a backside cooling plate to **PD20 = Board P r3 + B20**. It is the proposed design for the **next**
B20 revision. Native KiCad and complete-assembly CAD acceptance are recorded below. Physical fit, insulation,
compression, retention and temperature are **not qualified**, and nothing has been ordered, fabricated or energized.

<Note title="Status">

Native and CAD acceptance is recorded on the exact hashes in [verification status](#verification-status). The design is
ready for fabrication review once the [freeze-list](#pre-pcb-order-freeze-list) items are confirmed. That is **not**
physical or thermal qualification. The PD20 load cases (continuous +12 / −12 / +5 V at 1.7 / 1.6 / 0.3 A, 20 ms transient
2.0 / 1.9 / 0.4 A, let-through maxima 2.1 / 2.0 / 0.5 A) are contract demands, not measured ratings.

</Note>

## Decision summary

| Item | A1 selection |
| --- | --- |
| Scope | PD20 only: `boards/board-b20-draft/board-b20-draft.kicad_pcb` with the unchanged `boards/board-p/board-p.kicad_pcb` (Board P r3). PD15 Board B and P15 are out of scope |
| Retention | The four **existing** B20 corner support holes H4–H7 (Ø3.0 mm NPTH, unchanged). Each support screw also clamps the plate. **No new hole** |
| PCB change | Four `PD20_COOLER_H4…H7` Ø7 mm rule areas on **F.Cu, In1.Cu, In2.Cu and B.Cu**; five GND stitching vias inside the H5/H6 exclusions removed. Nothing else changes |
| Plate | 6061-T6 sheet, 109.50 × 94.50 × 3 mm, electrically **floating**, black anodize with masked contacts |
| Pads | Two 14 × 14 mm patches of Henkel/Bergquist GAP PAD TGP 3500ULM, fiberglass-reinforced, 1.524 mm free thickness |
| Corner stack | ISO 7380-1 M3 × 10 A2 button head, ISO 7089 M3 A2 washer, custom PEEK stop PD20-CS-A1 (Ø6 / Ø3.3, selectable 1.02 / 1.08 / 1.14 / 1.20 mm, nominal 1.20), 18 mm PD20 corner support (`3dp-files/pd20-corner-support/`, the adhesive-leg body and exact untapped aperture with a 7.0 mm blind M3 bore) |
| Cooled devices | P1 on U1 (+12 V stage) and the D1 GND land; P3 on U3 and the M12_RAW inverter island under D3. U2 (+5 V, ≤ 0.32 W stage loss) has no pad |
| Corner supports | Must be **screw-retained**: the [PD20 corner support](https://github.com/Takazudo/zudo-pd/tree/main/3dp-files/pd20-corner-support) (the [PD15 adhesive leg](https://github.com/Takazudo/zudo-pd/tree/main/3dp-files/adhesive-leg) body and exact untapped aperture, 7.0 mm blind M3 bore). HC-11 snap supports cannot carry the plate |

The canonical machine-readable contract is
[`boards/board-b20-draft/cooling/mechanical.json`](https://github.com/Takazudo/zudo-pd/blob/main/boards/board-b20-draft/cooling/mechanical.json).
CAD, drawings and verification consume it. The PD15 contract, `scripts/pcb/board_b_cooler.py` and the shared Board B
mounting constants are neither read nor changed. Tracker: [#336](https://github.com/Takazudo/zudo-pd/issues/336).
Prerequisites: B20 front-only enlargement [#338](https://github.com/Takazudo/zudo-pd/pull/338) (merge `102d0b5`, B20
`239e7912…`) and the PD15 reference [#339](https://github.com/Takazudo/zudo-pd/pull/339) (merge `85684a4c`).

## Why the corners, not four new holes

PD15-Cooler-A1 put four dedicated holes next to its regulators. B20 cannot: after the front-only revision, every fitted
part sits on the component face. The [mount-site survey](https://github.com/Takazudo/zudo-pd/blob/main/manufacturing/pd20-cooler/mount-site-survey.json)
maps every candidate hole centre at least 4 mm inside the outline where a fastener's front hardware (minimum Ø4.0 mm, an
M2 pan head plus placement) clears every courtyard and Board P r3's C3 keepout. It then lists the copper inside the Ø7 mm
exclusion on all four layers.

![Mount-site survey on the B20 front face](/assets/pd20-cooler/08-mount-site-survey.svg)

- The only front-clear sites that need no more than GND stitching-via removal are within 15 mm of a corner support
  (the upper strip and the upper-left corner).
- Every interior front-clear site has component pads or signal/power copper inside the exclusion: VIN power tracks under
  Board P, J5, and protection, discharge and sensing nets. A hole there needs a reroute or a placement change.
- Dedicated mounts along the upper edge alone could not hold the plate over the inverter.

A design with interior holes needs a B20 placement revision. That is a separate owner decision, not part of this bounded
PCB change. Sharing H4–H7 also rejects the Board P r3 stack holes H1–H3 as mounts, because they would tie plate service to
the input-module fasteners and their unselected spacers.

## What carries over from PD15 and what differs

| Topic | Reused from PD15-Cooler-A1 | Different for PD20 and why |
| --- | --- | --- |
| Ownership | One canonical contract, product-specific scripts and outputs, native receipts | Separate PD20 contract, `scripts/pcb/pd20-cooler/`, `manufacturing/pd20-cooler/` |
| Copper exclusion | Ø7 mm all-layer rule area, 128-gon with 3.5 mm inscribed radius | Four copper layers. The shared HC-11 footprint declares `*.Cu`, so the rule area allows pads natively and the PD20 verifier rejects every copper pad itself |
| Mounts | Four mounts with positive stops | Existing corners, no new hole (front face fully populated) |
| Plate | Floating 6061-T6, 3 mm, masked black anodize, through reliefs, witness holes | Full-board outline reaching the corners; six reliefs (H1/H2 + J6/J7, J5, H3, J10, J11, U2 thermal holes); three witness holes |
| Pad | TGP 3500ULM IDH 2193745, fiberglass, 1.524 mm, same gap window 1.12–1.28 mm | Two 14 × 14 mm patches on B20's actual fills |
| Fasteners | Insulating positive stop at every mount | Metal M3 support screw and washer, because the support bore needs a thread-forming metal screw. The screw touches only the floating plate, the copper-free hole wall and the insulating support |
| Stop height | Positive stop sets the corner gap | Nominal 1.20 mm sets the gap at the window centre by the stop alone; a matched stop set (1.02–1.20 mm) is selected from the measured W1/W3 gap because the corner-supported PCB bows |
| Thermal | Same plate-only sensitivity equation | B20's own losses from `thermal-check.json`; no PD15 temperatures, dissipation or copper potentials are reused |

## Coordinate conventions

| Frame | Conversion | Use |
| --- | --- | --- |
| PCB front view | X, Y (B20 outline x 0…110, y −10…85) | PCB holes, tables and source |
| Installed rear view (from above, in service) | X_display = 110 − X | Rear overlay only. **Mirrored**; never machine from it |
| Plate CNC / DXF | Xcad = X − 0.25, Ycad = 84.75 − Y | Plate machining |
| Plate STEP | z = 0…3; the **+Z face at z = 3 is the PCB-facing contact face** | Part CAD |

To place the plate in the installed scene, rotate it 180° about X, then translate by (0.25, 84.75, 23.8). Never mirror
the plate solid.

## Mounts H4–H7

| Ref | Role | PCB X | PCB Y | Rear display X | Plate CNC X | Plate CNC Y |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| H7 | corner support + cooler mount | 4.00 | −6.00 | 106.00 | 3.75 | 90.75 |
| H4 | corner support + cooler mount | 106.00 | −6.00 | 4.00 | 105.75 | 90.75 |
| H5 | corner support + cooler mount | 4.00 | 81.00 | 106.00 | 3.75 | 3.75 |
| H6 | corner support + cooler mount | 106.00 | 81.00 | 4.00 | 105.75 | 3.75 |

| Property | Value |
| --- | --- |
| PCB hole | Existing Ø3.00 mm **NPTH**, `zudo-pd:MountingHole_HC11_3mm`, unchanged position, diameter and footprint |
| Copper exclusion | **Ø7.0 mm on F.Cu, In1.Cu, In2.Cu and B.Cu**, four rule areas `PD20_COOLER_H4`…`PD20_COOLER_H7` (128-gon, circumradius 3.502 mm, inscribed 3.500 mm) forbidding tracks, vias and pours |
| Pads in the rule area | The shared HC-11 footprint declares its NPTH on `*.Cu` and is not changed, so the rule area allows pads natively; the PD20 verifier rejects every copper pad, track, via, graphic and filled polygon inside the Ø7 circle on all four layers |
| Rear stop envelope | Ø6.0 mm PEEK stop, inside the copper void |
| Front envelope | Ø7.0 mm support pole on the component face |
| Plate hole | Ø3.40 +0.10/−0 mm, true position Ø0.10 mm |

**Electrical isolation at the shared mounts.** The plate floats. Its only metal contacts are the four M3 support screws
and washers. Each screw passes through a Ø3.0 mm NPTH whose wall has no copper on any layer within 3.5 mm of the hole
centre (2.0 mm from the hole wall) on F.Cu, In1.Cu, In2.Cu and B.Cu, and its thread ends in an insulating printed support.
On the rear face the PEEK stop sits inside the copper void; on the front face the support pole does. No path joins the
plate to any net through the screws. The only intentional plate-to-copper contact is through the insulating pads.

## Overlays

![PD20-Cooler-A1 front overlay: component face, PCB coordinates, not mirrored](/assets/pd20-cooler/01-front-overlay.png)

**Front / component face, not mirrored.** PCB front view on the final native fills. The plate, patches and witness holes
are on the rear and drawn dashed for registration. Green circles mark the Ø7 mm support-pole envelope at H4–H7.

![PD20-Cooler-A1 installed rear overlay, mirrored X_display = 110 − X](/assets/pd20-cooler/02-rear-overlay.png)

**Installed rear view, MIRRORED (X_display = 110 − X).** B.Cu fills, tracks, vias and B.SilkS as seen from above in
service. Use the unmirrored tables for machining.

## PCB change boundary

A semantic comparison against the pre-cooler B20 (`239e7912…`) passes with these changes only (`change-boundary.json`):

- Four `PD20_COOLER_H4…H7` rule areas are added, each on all four copper layers. The seven existing zone definitions,
  including `BOARD_P_R3_C3_KEEPOUT`, are retained.
- Exactly five GND stitching vias are removed: (1.5, 79.5), (1.5, 82.5), (7.5, 79.5), (7.5, 82.5) at H5 and (103.5, 82.5)
  at H6. No via is added; vias go from 845 to 840.
- All 308 footprints, every track, every net, the outline, graphics, text, setup, stackup and layer table are unchanged.
- Every changed fill vertex lies within 6.5 mm of a mount, or on the other revision's fill boundary within 0.01 mm
  (KiCad re-simplification jitter), except one named consequence: the GND_F (F.Cu) sliver between the H6 void and the
  right edge (about x 105.4–109.7, y 74.5–80) loses its connection and is removed as an island (about 16.7 mm²).
  In1.Cu and B.Cu GND still cover that corner, and native DRC reports 0 unconnected items.

The re-derived desk reports keep every loop, current and thermal value; `power-layout-b20.json` shows the GND fill falling
by about 132–139 mm² per layer. No D2 discharge, protection or sensing net copper changed, so the D2 resistance corners
and decks are not re-run. Final B20 SHA-256 `03ca5a249de03a7e755951bcb5a45742dab201d00ddd0205a1d9d620ed2e7da5`; Board P r3 unchanged at
`3cc1affe9901063b3f6a02d5628bd18698304ada89d8e5bfffde3ff600e5782f`.

## Corner stack and exploded view

Installed, from the front (down) to the rear (up), at each corner H4–H7:

```mermaid
flowchart TB
  S["ISO 7380-1 M3 × 10 A2 button head, Ø5.7 × 1.65"] --- W["ISO 7089 M3 A2 washer, Ø7 / Ø3.2 × 0.5"]
  W --- PL["6061-T6 plate, 3.00 mm, Ø3.4 hole"]
  PL --- CS["PD20-CS-A1 PEEK stop, Ø6 / Ø3.3 × 1.20 nominal (set 1.02–1.20)"]
  CS --- PCB["B20, 1.6 mm, existing Ø3.0 NPTH, Ø7 copper void on all four layers"]
  PCB --- L["Printed 18 mm corner support, PD20 7.0 mm blind M3 bore"]
```

The screw head is at the top (rear, up in service) and the support below the component face. At each thermal patch the
pad fills the gap between the PCB and the plate; everywhere else air separates the plate from conductors.

![PD20-Cooler-A1 installed stack and exploded corner mount](/assets/pd20-cooler/07-stack-exploded.svg)

![PD20-Cooler-A1 corner clamp section](/assets/pd20-cooler/05-clamp-section.svg)

Installed heights above the support seating surface (18 mm seat, adhesive excluded):

| Item | Z (mm) |
| --- | --- |
| Support bore floor | 11.00 |
| Screw tip | 14.30 |
| B20 front / rear | 18.00 / 19.60 |
| Pad and stop gap | 19.60…20.80 |
| Plate | 20.80…23.80 |
| Washer | 23.80…24.30 |
| Screw head | 24.30…25.95 |
| Board P r3 substrate | 5.30…6.90 |

Nominal screw insertion into the PD20 support is 3.70 mm with 3.30 mm to the bore
floor. Worst case for bottoming (screw +0.29, thinnest 1.02 mm stop −0.02 −0.05 creep, PCB −10 %, plate and washer −tol, printed bore
−0.20 mm) leaves **2.25 mm**, above the 0.3 mm minimum; worst-case thread engagement (screw −0.29,
thickest 1.20 mm stop +0.02, PCB +10 %, plate and washer +tol) is **3.08 mm**, above 3.0 mm. The
PD15 leg's 4.5 mm bore cannot meet both with the plate stack, so PD20 uses its own corner support
(`3dp-files/pd20-corner-support/`: the same body and exact untapped aperture, 7.0 mm deep; generated STL/STEP with `--check`). Measure the printed parts.

## Plate

Ordinary **6061-T6 aluminium sheet**. A purchased alloy/temper certificate is required.

| Property | Value |
| --- | --- |
| Extent on PCB coordinates | X = 0.25…109.75, Y = −9.75…84.75 (109.50 × 94.50 mm), outer corners R1.5; never beyond the PCB outline |
| Thickness | 3.00 ±0.10 mm after finish |
| Mount holes | Ø3.40 +0.10/−0 mm at H4–H7, true position Ø0.10 mm |
| Profile tolerance | ±0.15 mm |
| Contact surfaces and stop seats | Ra ≤ 1.6 µm, flatness ≤ 0.05 mm; overall flatness ≤ 0.10 mm |
| Edge break | 0.30 mm |
| Finish | Black anodize after machining. Mask the two pad areas (plus 0.5 mm per edge) and the four stop seats on the contact face. Anodize gets **no insulation credit** |
| Electrical state | **FLOATING**; it touches only the four metal support screws, which touch no copper and thread into insulating supports |
| Nominal net area / mass | 9,103.19 mm² / 73.7 g |

### Reliefs and witness holes

All reliefs are **through cuts**.

| Relief | Construction (PCB coordinates) | Purpose |
| --- | --- | --- |
| R1 | Rounded rectangle X −5…10.3, Y 10.5…67.5, R1, clipped by the left edge | H1/H2 Board P r3 stack screw heads and tool access; J6/J7 tails, solder and wiring |
| R2 | Rounded rectangle X 34.2…40.2, Y 15.5…34.5, R1 | J5 tails |
| R3 | Circle at (32.1, 24.8), R5, merged with R2 | H3 Board P r3 stack screw and tool |
| R4 | Rounded rectangle X 29.5…53.3, Y 68.5…77.05, R1 | J10 tails and probe access |
| R5 | Rounded rectangle X 69.6…93.4, Y 68.5…77.05, R1 | J11 tails and probe access |
| R6 | Rounded rectangle X 75.6…80.4, Y 7.3…14.7, R1 | U2's uncovered thermal-hole array and its solder (U2 has no pad) |

Plate-only Ø3 mm witness holes W1 (60.5, 10.0) beside P1, W3 (44.0, 47.5) beside P3 and W5 (72.0, 40.0) at mid-span
support gap inspection. They are not PCB holes. The P1 / TP3–TP5 probe pads are front-only, so the plate needs no probe
relief at the top edge.

## Thermal pads and contact map

Use **Henkel BERGQUIST GAP PAD TGP 3500ULM**, fiberglass-reinforced, 60 mil / 1.524 mm, manufacturer IDH **2193745**,
the same identity as PD15. Cut two **14.0 × 14.0 mm** patches (±0.10 mm), placed ±0.20 mm to the plate contact-face
datum.

![PD20-Cooler-A1 pad contact map](/assets/pd20-cooler/04-pad-contact-map.svg)

| Patch | Device | Centre X, Y | Bounds X / Y | Net of the thermal copper | Thermal holes | Connected same-net rear fill in patch |
| --- | --- | --- | --- | --- | ---: | ---: |
| P1 | U1 (+12 V TPS54560) and D1 GND land | 50.0, 10.0 | 43…57 / 3…17 | GND | 8 | 107.81 mm² |
| P3 | U3 (−12 V inverting TPS54560) and the M12_RAW island under D3 | 32.0, 47.5 | 25…39 / 40.5…54.5 | M12_RAW | 8 | 80.48 mm² |

The areas are intersections with the actual connected rear fill on the final native fills. Thermal-hole land coverage
after 0.20 mm registration is 3.55 mm (P1) and
3.85 mm (P3). Other-net rear conductors under each patch:
P1 — A_BOOT, A_COMP, A_EN, A_FB, M12_DG, M12_OUT, P12_PRE, PDOK, SV12; P3 — C_BOOT, C_COMP, C_CZ, C_EN, C_FB, C_RT, GND, M12_OFFX, P12_OUT, P5_OUT, PDOK, SV12N.

The pad must also insulate the other-net rear conductors under each patch, listed in the
[geometric screen](https://github.com/Takazudo/zudo-pd/blob/main/manufacturing/pd20-cooler/geometric-screen.json) and the
pad map. **M12_RAW** is the inverting stage's IC ground, about −12 V with respect to GND; the pad, not soldermask, isolates
it from the floating plate. U2's uncovered thermal-hole lands sit under through-relief R6, so the plate does not overhang them.

## Insulation paths

The plate floats. Insulation comes from solid insulators, copper voids and measured air gaps:

- **Pad**: under both compressed patches, including the other-net conductors listed above.
- **Copper void**: the Ø7 mm exclusion on F.Cu, In1.Cu, In2.Cu and B.Cu around each corner hole, so the metal screw and
  the hole wall touch no copper.
- **PEEK**: the stop between the plate and the PCB rear at every corner.
- **Insulating support**: the printed corner support carries the screw thread; a metal support would join the plate to the
  enclosure floor.
- **Air**: at least **0.75 mm** measured clearance from every uncovered conductive feature, including thermal-hole lands,
  solder, tails, screw heads, plate edges and hole walls. Project mechanical criterion, not a certified creepage rating.

**Soldermask, silkscreen and anodize get no insulation credit.** The Henkel TDS lists >5,000 VAC dielectric breakdown under
its own coupon conditions; that is material data, not an assembled rating.

## Tolerances and compression control

| Quantity | Limit or value |
| --- | --- |
| Incoming local pad free thickness | 1.45–1.60 mm |
| Installed local contact gap (measured at W1/W3) | 1.12–1.28 mm |
| Corner stop height | Nominal 1.20 ±0.02 mm (stop alone gives 1.18–1.22 mm); selectable matched sets 1.02 / 1.08 / 1.14 / 1.20 mm, spread ≤ 0.02 mm, creep allowance 0.05 mm |
| Total force to close both pads before the stops seat | ≤ 8 N (not screw preload) |
| Added PCB bow from the pads | ≤ 0.10 mm target (PD15 limit), checked in physical testing |
| Plate-to-PCB registration | ≤ 0.20 mm radial |

The PCB is carried only at H4–H7 (102 × 87 mm between supports), so pad force and self-weight bow the interior away
from the plate. A Rayleigh-Ritz plate model sweeps FR-4 18–24 GPa, 1–2 N board weight, pad modulus 0.5×–2× the 27.5 kPa
typical value (gap pads stiffen with strain), incoming pad thickness 1.45–1.60 mm, each selectable stop ±0.02 mm, a
Board P-stiffened P3 case (no deflection at P3, the worst case for a small gap) and ±0.10 mm each for initial B20
bow/twist and plate flatness ([`compression-sensitivity.json`](https://github.com/Takazudo/zudo-pd/blob/main/manufacturing/pd20-cooler/compression-sensitivity.json)):

- **Stop alone:** the nominal 1.20 mm stop gives 1.18–1.22 mm, inside the window.
- **With bending, nominal stop:** 1.180–1.426 mm;
  with flatness 0.980–1.626 mm. No single stop
  satisfies the window across the sweep.
- **Stop set:** assemble with 1.20 mm stops, measure W1/W3, and refit thinner matched stops (1.14 / 1.08 / 1.02 mm)
  until both gaps are in 1.12–1.28 mm. The installed gap is checked by that measurement during physical testing.
- **Force:** total pad force ≤ **6.56 N** (limit 8 N); 14 × 14 mm patches keep it there
  (16 × 16 mm reached 8.2 N).
- **Bow:** calculated pad-induced bow 0.021–0.277 mm; checked against the 0.10 mm target in physical testing.

All values are CALCULATED with a typical modulus, not measured.

**The stops set the corner gap; torque does not set pad strain.** No torque value is specified: tighten until the washer
and stop seat. If the measured gaps or bow fall outside the limits, change the stop height or pad arrangement; never use
extra torque to force compliance.

## Assembly and service sequence

1. Inspect the unpowered PCB, plate, stops, pads, screws and supports against the drawings. Confirm that each corner hole
   wall shows no copper. Remove burrs and swarf.
2. Mate Board P r3 to B20 with its H1–H3 hardware first; H1–H3 heads stay accessible through R1 and R3.
3. Place the two pads on the plate's marked contact face.
4. Set B20 front-down on the four printed supports. Place a stop over each corner hole on the rear.
5. Lower the plate onto the stops, aligning its holes. Fit each screw with its washer and start it into the support.
6. Tighten in a cross pattern until the washers and stops seat. Measure the local gaps at W1/W3 and the mid-span gap at
   W5, board bow and plate-to-PCB registration.
7. Check connector, wire and probe access, the rail labels, plate-floating continuity and the clearance envelope.
8. **Service:** disconnect power, loosen the four screws in a cross pattern and lift the plate without dragging it across
   the PCB. B20 is then held only by gravity on its supports; refit screws without the plate (shorter M3 screws suited to
   the bore) if the board must stay retained. Inspect or replace disturbed pads.

Repeat the covered output-rail legends on the exposed plate.

## Thermal path and sensitivity screen

```mermaid
flowchart LR
  T["U1 / U3 thermal pad (front)"] --> V["8 drilled thermal holes per device"]
  V --> F["Connected rear fill under the patch (GND for U1, M12_RAW for U3)"]
  F --> P["Insulating TGP 3500ULM patch"]
  P --> A["One floating plate"]
  A --> R["Free air above the plate"]
```

Plate-only screen: 40 °C ambient, rear up with ≥ 20 mm free air, h = 5 W/m²K, ε = 0.8, net upper plate area
9,103.2 mm², no underside or edge credit, Q = A × [h(Tplate − Tambient) + εσ(Tplate⁴ − Tambient⁴)].
Losses come from the re-derived `boards/board-b20-draft/thermal-check.json`.

| Heat entering the plate | Basis | Calculated plate temperature |
| ---: | --- | ---: |
| 1 W | generic sensitivity step | 50.1 °C |
| 2 W | generic sensitivity step | 59.8 °C |
| 3 W | generic sensitivity step | 68.9 °C |
| 4 W | generic sensitivity step | 77.7 °C |
| 4.29 W | entire calculated B20 board loss, continuous_typ_rds (upper bound; not all loss reaches the plate) | 80.1 °C |
| 2.632 W | -12 V stage loss, continuous_typ_rds | 65.6 °C |
| 4.79 W | entire calculated B20 board loss, continuous_max_rds (upper bound; not all loss reaches the plate) | 84.3 °C |
| 2.927 W | -12 V stage loss, continuous_max_rds | 68.3 °C |
| 5.42 W | entire calculated B20 board loss, transient_20ms_typ_rds (upper bound; not all loss reaches the plate) | 89.5 °C |
| 3.351 W | -12 V stage loss, transient_20ms_typ_rds | 72.0 °C |
| 6.1 W | entire calculated B20 board loss, transient_20ms_max_rds (upper bound; not all loss reaches the plate) | 94.9 °C |
| 3.765 W | -12 V stage loss, transient_20ms_max_rds | 75.7 °C |
| 5.86 W | entire calculated B20 board loss, let_through_max_typ_rds (upper bound; not all loss reaches the plate) | 93.0 °C |
| 3.608 W | -12 V stage loss, let_through_max_typ_rds | 74.3 °C |
| 6.62 W | entire calculated B20 board loss, let_through_max_max_rds (upper bound; not all loss reaches the plate) | 98.9 °C |
| 4.066 W | -12 V stage loss, let_through_max_max_rds | 78.2 °C |

Each patch adds about 1.63 K/W of calculated bulk resistance at the minimum
gap; contact resistance and 60 mil impedance are unpublished.

These are **calculated heat-rejection sensitivity cases**, not junction predictions or measurements. The existing B20 desk
screen still credits only the populated 110 × 85 mm area; this table adds no cooling credit to it and does not assume that
all board loss reaches the plate. The 20 ms transient and let-through rows are steady-state bounds at those currents, not
transient models.

## Case-coupled mode (option, NOT RUN)

A1 above is screened with the plate up in free air. A host enclosure can instead take the heat: PD20 is turned over so
the plate faces an enclosure wall, with a pad between them, and PD20 is screwed to a host board on its component side.
This mode adds no part to A1 and changes no A1 contract value. It is recorded in
`boards/board-b20-draft/mount-envelope.json` (`case_coupled_mode`). **Nothing in this section is analysed thermally,
built or measured.**

```mermaid
flowchart LR
  T["U1 / U3 thermal pad"] --> V["Thermal holes"]
  V --> F["Rear fill under the patch"]
  F --> P["TGP 3500ULM patch"]
  P --> A["Floating plate"]
  A --> C["Case pad (not selected)"]
  C --> E["Enclosure wall"]
  E --> R["Ambient outside the host"]
```

### Stack

From the host board's mounting face to the enclosure's inner face:

| Layer | Thickness (mm) | Source |
| --- | --- | --- |
| [Screw-down standoff](https://github.com/Takazudo/zudo-pd/tree/main/3dp-files/pd20-standoff-screw-down), with Board P r3 and every B20 part in this space | L | Parameter |
| B20 | 1.6 | Contract |
| Stop and inner pad gap | 1.20 nominal (1.02–1.20 by stop selection) | Contract |
| Plate | 3.00 | Contract |
| Case pad, compressed | 3.2 | **ASSUMED**: 4.0 mm free, 20 % compression |

So **L = D − 9.0 mm**, with D the host-face-to-enclosure distance. L must be at least 17.0 mm (the standoff's two bores
and web) and must clear the component face (14.2 mm terminal maximum on record) and the host's parts. No host value is
set.

### Case pad requirements

| Requirement | Figure | Basis |
| --- | --- | --- |
| Electrically insulating | — | The plate floats; the pad is the only insulation between plate and enclosure |
| Compressible gap filler | About 20 % compression | ASSUMED (owner figure for the host) |
| Compressed thickness | At least 2.90 mm against a flat wall | The corner washers and screw heads stand 2.15 mm above the plate's outer face, plus the 0.75 mm clearance criterion. A thinner pad needs relief pockets in the wall or insulated heads |
| Free thickness | 4.0 mm | ASSUMED: the smallest 0.5 mm step that meets the row above at 20 % |
| Coverage | Clear of the four corner stacks; over the six plate reliefs only if it cannot reach what stands in them | J6 / J7 tails are at least 1.1 mm below the plate's outer face and J5 tails 2.6 mm; J10 / J11 tails, the H1–H3 screw heads and U2's thermal-hole solder are not on record |
| Part | Not selected | A later host decision |

For scale only, with TGP 3500ULM's typical values (3.5 W/m·K; 27.5 kPa, which rises with strain) and not as a pad
choice: each 1,000 mm² of pad at 3.2 mm adds about 0.9 K/W of bulk resistance and needs about 5.5 N to compress by
20 %. Over the whole 9,103 mm² plate that is about 0.10 K/W and about 50 N. CALCULATED from typical data; contact
resistance, the enclosure and the air inside the host are not included.

### What turning PD20 over changes

- **The free-air screen does not apply.** Its 20 mm of free air above the plate and its plate temperatures describe the
  other mode. No calculation exists for the plate-to-enclosure path or for the enclosure as a heatsink.
- **Pad force reaches the inner gap.** The case pad presses the plate toward B20. The corner stops carry it into the
  standoffs in compression, but plate deflection between the corners reduces the 1.12–1.28 mm inner gap. The A1
  compression model treats the plate as rigid, with the component face down and no case pad. The load case below adds
  the pad; the window is calculated not to hold.
- **Corner screw heads face the enclosure.** They touch the plate. If a head reaches a metal wall the plate is no
  longer floating and takes the enclosure's potential; M12_RAW is then insulated from the enclosure by the inner patch
  alone.
- **USB plug forces go through the screwed standoffs.** Receptacle → Board P r3 → J5 and the H1–H3 hardware (spacers
  not selected) → B20 → four printed columns in bending → host board. No adhesive is in the path.
- **The component face is toward the host board.** Terminal screws, the probe row and Board P r3 are reachable only
  before PD20 is screwed down. The witness holes W1, W3 and W5 are covered once the pad is on, so the inner gaps are
  measured first. The rail legends on the plate are hidden.
- **Nothing fitted is on the rear.** All 294 fitted B20 parts are on the component face; only the items in the plate
  reliefs listed above can meet the pad.
- **Service order.** The B20-end screws are on the enclosure side and the host-end screws on the far side of the host
  board. PD20 with plate and standoffs is assembled first, then screwed to the host, then the pad and enclosure close.
- **Touch temperature moves.** The plate is enclosed; the enclosure's outer surface becomes the accessible hot surface.

### Inner gap under the case-pad load (CALCULATED, not measured)

`manufacturing/pd20-case-coupled/case-pad-load-case.json` adds one load case to the A1 compression screen and changes no
A1 file. The A1 solver is used unchanged for two plates on the same four corner points, B20 and the aluminium plate,
joined by the two inner patches. The case pad is a uniform pressure over the plate's 9,103 mm² net area. With no load
and a rigid plate the program reproduces the A1 screen exactly. The stop is selected first as A1 prescribes, measured
with the component face down and no case pad; the load is then applied.

ASSUMED: 4.0 mm pad at 20 % compression with the inner pad's typical 27.5 kPa, swept 0.5–2×; 6061-T6 handbook
stiffness, also at 0.75× for minimum thickness and the reliefs; whole-plate coverage.

| Case-pad modulus | Force on the plate (N) | Gap reduction from the pad alone (mm) | Installed gap, component face down (mm) | Installed gap, plate down (mm) | Combinations still in the window |
| --- | --- | --- | --- | --- | --- |
| No pad | 0 | 0 | 1.122–1.280 | 1.122–1.249 | 227 / 227 either way |
| 0.5× | 25.0 | 0.015–0.031 | 1.091–1.264 | 1.091–1.230 | 206 / 227 and 204 / 227 |
| Typical | 50.1 | 0.029–0.062 | 1.060–1.249 | 1.060–1.213 | 167 / 227 and 146 / 227 |
| 2× | 100.1 | 0.058–0.124 | 0.998–1.218 | 0.998–1.180 | 138 / 227 and 52 / 227 |

- **The 1.12–1.28 mm window does not hold.** The pad alone takes up to 0.062 mm of the 0.16 mm window at the typical
  modulus and 0.124 mm at 2×. The margin to the 1.12 mm minimum is −0.060 mm (typical) and −0.122 mm (2×).
- **Turning the plate downward adds to it.** The board's weight then acts toward the plate. Against the gap measured at
  assembly, the reduction is up to 0.159 mm at the typical modulus and 0.217 mm at 2×.
- **A1's procedure cannot correct it.** The stop set only goes thinner than 1.20 mm, and W1 / W3 are covered once the
  pad is on. A gap measured at assembly would have to be at least 1.182 mm (component face down in the host) or
  1.279 mm (plate down) to stay in the window at the typical modulus. No measured value suffices across the sweep.
- **The plate stays clear of B20.** Smallest calculated plate-to-board separation 0.959 mm, 0.209 mm above the 0.75 mm
  criterion. The ±0.10 mm board and plate flatness allowances are not included; both at once leave 0.009 mm.
- **The plate stays floating against a flat wall.** The corner heads stand 2.15 mm above the plate (2.20 mm with washer
  tolerance) under a 3.2 mm compressed pad: 1.05 mm clear, 0.30 mm above the criterion (0.25 mm with tolerance). The
  heads sit on the stops, where the plate does not deflect. The criterion is reached at 27.5 % compression (26.3 % with
  tolerance) and a head touches the wall at 46 %.
- **Inner pad force stays within the limit.** At most 6.80 N against 8 N.
- **Corner load.** 12.5 N per corner at the typical modulus, 25 N at 2×; 1.27 MPa on each PEEK stop at 2×.

This is the new open item **PD20-CASE-PAD-GAP**. The 61 of 288 combinations that have no suitable stop before any load
belong to the open A1 item PD20-COOLER-GAP-SPREAD and are left out of the counts.

Limits: pressure is held constant, although a real pad sheds load where the plate moves away, so the reduction is an
upper estimate for a given modulus. The plate is a solid rectangle on point supports. The enclosure wall, the host
depth tolerance, pad creep and standoff creep are not included. Replay with
`uv run scripts/pcb/pd20-case-coupled/case_pad_load.py --check`.

### Inner gap under a two-strip case pad (CALCULATED, not measured)

`manufacturing/pd20-case-coupled/case-pad-strips-load-case.json` is a second load case, for the case-coupled mode only.
It follows the working limits of OSC decision DS-252 and changes no A1 file. The free-air mode keeps the A1 procedure.

ASSUMED: two 4.0 mm strips over the inner patches, P1 strip x 41…75, y −7…24 and P3 strip x 12…52, y 36…62 in B20
coordinates, 2,094 mm² in total (limit 2,900 mm²); compression 10–20 %; modulus 27.5 kPa swept 0.5–2×. W1 / W3 are
measured with the plate downward, before the case pad is fitted, which is the installed attitude on an enclosure floor.

| Case-pad modulus, compression | Force on the plate (N) | Largest gap reduction (mm) | Limit (mm) |
| --- | --- | --- | --- |
| Typical, 10 % | 5.8 | 0.010 | |
| Typical, 20 % | 11.5 | 0.021 | 0.025 |
| 2×, 20 % | 23.0 | 0.042 | 0.050 |

| Stop selection | Combinations with a stop | Below the window at 2× and 20 % | Worst margin to 1.12 mm |
| --- | --- | --- | --- |
| Standalone selection unchanged, measured plate down | 268 / 288 | 10 | −0.030 mm |
| Case-coupled floor of 1.17 mm, contract stop set | 245 / 288 | 0 | +0.012 mm |
| **Case-coupled floor of 1.17 mm with the 1.17 mm kit stop (the pass criterion)** | 252 / 288 | 0 | +0.012 mm |

- **The reduction is inside both limits.** 0.021 mm at the typical modulus and 0.042 mm at 2×.
- **The standalone selection alone would not pass at 2×.** Ten combinations it accepts are measured within 0.042 mm
  of the 1.12 mm minimum, so the load takes them below it. A stop moves both patches together and cannot fix that.
- The plate stays 1.029 mm from B20 (criterion 0.75 mm) and the inner pad force is at most 5.90 N (limit 8 N).

#### Case-coupled acceptance (working rule, OSC DS-253)

Recorded in `boards/board-b20-draft/mount-envelope.json`, `case_coupled_mode.inner_gap_acceptance`.

| Item | Rule |
| --- | --- |
| Applies to | Case-coupled mode only. Standalone PD20 keeps the 1.12–1.28 mm window and the A1 procedure unchanged |
| Measurement | W1 and W3, plate downward, before the case pad is fitted |
| Accepted | Both gaps at least **1.17 mm** and at most 1.28 mm |
| Basis | 1.12 mm + 0.042 mm calculated reduction at 2× modulus + 0.008 mm ASSUMED rounding |
| Kit stop set | 1.02, 1.08, 1.14, **1.17** and 1.20 mm. The 1.17 mm matched set is a case-coupled kit part, `manufacturing/pd20-case-coupled/kit/PD20-CS-A1-117.step` (CAD only); the cooler contract stop set is unchanged |
| If a gap fails | Reseat once and measure again; retry the stops of the kit set; if it still fails, the board stays a standalone PD20 |
| Not allowed | Shimming, bending or re-flattening the board or the plate |

- With this rule the sweep accepts 252 of 288 combinations and none fails at 2×. Sixteen combinations that the
  standalone selection accepts are not accepted. This is a tolerance sweep, not a yield forecast.
- The kit stop's ±0.02 mm height tolerance is larger than the 0.012 mm calculated margin. Acceptance is by the
  measured gaps, not by the stop height.

PD20-CASE-PAD-GAP stays open until a gap is measured. The thermal cost of covering only part of the plate is **not
established**. Pad creep, floor flatness and stiffness are not included. Replay with
`uv run scripts/pcb/pd20-case-coupled/case_pad_strips.py --check` and
`uv run scripts/pcb/pd20-case-coupled/kit_stop.py --check`.

### Fixing to the enclosure floor

PD20 can be fixed in two ways in this mode. The [screw-down standoff](https://github.com/Takazudo/zudo-pd/tree/main/3dp-files/pd20-standoff-screw-down)
above carries it on a host board and stays the option for such hosts. The
[case-floor fixing](https://github.com/Takazudo/zudo-pd/tree/main/3dp-files/pd20-case-floor-fixing) carries it on the
enclosure floor, with no board involved; the OSC Hole Field uses it (that project's DS-251). Both are options, NOT RUN.

At each corner hole a screw enters from outside the floor and passes a **floor spacer**, the plate hole, the PEEK stop
and B20, then threads into a **retaining cap** on the component face.

| Item | Figure | Basis |
| --- | --- | --- |
| Floor spacer | Ø7.0 × 3.2 mm, Ø3.4 bore | Height equals the compressed working pad, so the spacer and the enclosure set the compression, not torque. It takes the washer's seat on the plate |
| Retaining cap | Ø7.0 × 10 mm, the exact 27-vertex aperture, 7.0 mm blind | Same bore evidence as the corner support |
| B20 component face above the floor | 9.0 mm | 3.2 + 3.0 + 1.20 + 1.6 |
| Tallest item above the floor | 23.2 mm | 9.0 + the 14.2 mm terminal maximum; the cap top is at 19.0 mm |
| Screw length under head | Floor thickness + insulating flange + 9.0 + 3.0…6.5 mm insertion | Example with a 2.0 mm floor and a 1.0 mm flange (both ASSUMED): M3 × 16 |

Requirements for the plate to stay floating over a metal floor:

- The spacer and the pad are insulators, and nothing else joins plate and floor.
- The screw must not join floor and plate: an insulating screw, or a metal screw with an insulating shoulder bushing
  through the floor hole and under its head. An M3 screw can touch the 3.4 mm plate hole, so the screw cannot be
  isolated from the plate without changing the cooler contract.
- Side walls keep 0.75 mm from the plate edge or are insulated. A wall face at the receptacle opening is 0.75 mm from
  the plate edge, nominal, with **no margin**.
- No head or washer stands between plate and floor, so the 2.15 mm head stack of the standoff mode is absent.

The pad force now loads the cap's thread in sustained tension, about 12.5 N per corner at the typical pad modulus and
25 N at 2× (calculated above). Pull-out and creep of the untapped printed bore, creep of the spacer, insulation and fit
are NOT RUN. The floor holes, the screw or bushing, the spacer material and the USB opening are host decisions.

### Host decisions

- An opening in the host wall for the USB-C receptacle. Its centre is at B20 (−0.5, 25.5) in plan; Board P r3's
  component face is 11.1 mm from B20's component face toward the host board. The receptacle's height and shell
  protrusion are not on record, so the opening needs the receptacle drawing.
- Whether the enclosure is grounded and whether the plate is deliberately bonded to it. PD20 assumes neither.
- The pad part, the enclosure material and wall flatness, and the four host fixing holes.

### NOT RUN for this mode

Thermal analysis and temperature measurement; pad selection, compression and force; measurement of the inner gap under
case-pad load (calculated only, above); insulation between plate and enclosure; printed standoff strength, creep and screw grip; plug-force test; fit in
any enclosure.

## Verification status

| Check | Result |
| --- | --- |
| Two independent fresh applies from the baseline | Byte-identical unfilled output |
| Committed B20 vs fresh replay (apply → finalizer) | Byte-identical (`03ca5a24…`) |
| `finalize_refill.py`: two fresh-process refills | Byte-identical; non-fill geometry and native item identities unchanged |
| B20 DRC with refill and schematic parity (both passes) | **0 errors, 0 unconnected, 0 parity**; only the four reviewed J6/J7/J10/J11 `lib_footprint_mismatch` warnings |
| Pre-cooler B20 through the same finalizer | Fixed point; same four warnings |
| Semantic change boundary | PASS (reviewed H6 GND_F island removal bounded: 224 removed vertices ≤ 260, no gained copper; zone polygons match the contract 128-gon, inscribed radius ≥ 3.5 mm, all five keepout flags checked): only four all-layer `PD20_COOLER_*` rule areas added and five GND vias removed (845 → 840); footprints, tracks, nets, outline, setup, stackup unchanged; fill changes local except the reviewed H6 GND_F island |
| Native cooler verifier | PASS; five mutations each rejected by its intended guard with the expected reason (H4 missing In1.Cu, H6 missing In2.Cu, via in H5, In2.Cu track in H7, filled In1.Cu pour inside H6 (`filled zone` reason), removed via restored checked by the removed-via guard alone) |
| Omitted-In2.Cu candidate | Rejected by the native verifier for `copper exclusion missing on ['In2.Cu']` and by the boundary comparator on its zone check only, as required |
| B20 mechanics (`verify-mechanics.py`) | PASS |
| Board P r3 DRC (unchanged, separate) | 0 errors, 95 warnings, 0 unconnected, 3 parity (the documented MH1–MH3 baseline); not part of the B20 zero-parity claim |
| STEP datums (`verify-step-datums.py`) | PASS, 48 pairs (run before assembly export) |
| Pair assembly preview (`assembly-preview.py --board-p board-p`, wrapper executables) | PASS, `boards/board-b20-draft/assembly-preview/verification.json` |
| Complete cooler assembly (`check-cooler-assembly.py`) | PASS: no unintended intersections among cooler, supports, 294 B20 and 44 Board P r3 parts and both substrates; required nominal clearance 1.10 mm (0.75 mm measured criterion plus thinnest-stop, stop tolerance/creep and plate-flatness allowances); nearest leaded tail (J11.1, +0.5 mm fillet) 1.60 mm from the plate; nearest uncovered thermal-hole solder envelope (U2.9) 1.73 mm (U2 sits under relief R6); nearest H1–H3 head envelope 2.00 mm; no driver column obstructed; support poles 0.275 mm (H5/Q52), 1.25 mm (H6/R68), 5.19 mm (H7), 6.45 mm (H4) from the nearest component; PD20 corner support (7.0 mm aperture bore modelled) with no shank reaching the bore floor; screw worst-case tip margin 2.25 mm and engagement 3.08 mm; 13 input-validator negative controls (including the PD15 4.5 mm leg, rejected for bottoming) each rejected for its expected reason |
| Plate geometry against the saved B20 | PASS, nominal 2D screen ([`geometric-screen.json`](https://github.com/Takazudo/zudo-pd/blob/main/manufacturing/pd20-cooler/geometric-screen.json)) |
| CAD/drawing reproduction | `generate-cooler-cad.py --check` byte-identical |
| Compression and thermal | Calculated sensitivities only |
| Physical fit, M3 passage, support retention, real tails/solder, insulation, compression, creep, temperatures | **NOT RUN** |

Receipts: [`manufacturing/verification/pd20-cooler-a1-native-20261129/`](https://github.com/Takazudo/zudo-pd/tree/main/manufacturing/verification/pd20-cooler-a1-native-20261129).
CAD, drawings and the [drawing pack](https://github.com/Takazudo/zudo-pd/blob/main/manufacturing/pd20-cooler/PD20-Cooler-A1-Drawings.pdf)
are in [`manufacturing/pd20-cooler/`](https://github.com/Takazudo/zudo-pd/tree/main/manufacturing/pd20-cooler).

## Pre-PCB-order freeze list

Confirm each item on the exact final hashes before a fabrication review:

1. H4–H7, the four all-layer `PD20_COOLER_*` exclusions and the five removed GND stitching vias. Native evidence is
   recorded for the hashes above; any later B20 edit repeats it.
2. Plate outline, holes, reliefs and contact-face datum; supplier capability for profile and flatness.
3. Supply the matched PD20-CS-A1 stop sets (1.02 / 1.08 / 1.14 / 1.20 mm) for selection at assembly.
4. Vendor evidence: merge the pending circuit-dev-resources source locks (PR #10); confirm pad construction, plate alloy
   and the purchased ISO screws/washers.
5. The PD20 corner support (`3dp-files/pd20-corner-support/`, 7.0 mm blind bore).
6. A **new** PD20 order package and receipt from the exact final B20 revision. The frozen
   `pd20-sourcing-review-20261122` package describes the superseded two-sided B20 and is not an export of this revision.
   Prepared 2026-11-30 JST: [`pd20-cooler-a1-review-20261130`](https://github.com/Takazudo/zudo-pd/blob/main/manufacturing/releases/pd20-cooler-a1-review-20261130/ORDER-SHEET.md)
   (B20 `03ca5a24…`, manifest `5b4cf516…`), with the cooler hardware packet; supplier review is still to do.

A successful fabrication review does not establish temperature, insulation durability, pad compression or retention.

## Later physical verification plan

None of this has been run. Powered tests need a separate authorization.

- **Unpowered fit.** Measure the four PCB and plate holes, M3 passage, support seating and retention, tail/solder
  envelopes, thermal-hole solder height, H1–H3 heads and connector/wire access. Confirm registration ≤ 0.20 mm and
  every unpadded clearance ≥ 0.75 mm. Status: NOT RUN.
- **Compression.** Record incoming pad and stop heights, closing force before seating, gaps at W1/W3/W5 and board bow
  before and after. Require 1.12–1.28 mm gaps after stop selection, ≤ 8 N and ≤ 0.10 mm added bow; repeat after handling and thermal cycles
  (PEEK creep, screw loosening). Status: NOT RUN.
- **Insulation.** With power disconnected and discharged, check the plate against GND and every accessible rail,
  including M12_RAW. Define a current-limited insulation-resistance test compatible with the electronics before running
  it. Status: NOT RUN.
- **Accessible-surface temperature.** The exposed plate face and the screw heads are touchable in service. Define a touch
  limit for the enclosure (for example from the applicable product-safety standard's accessible-surface values) and
  measure the exposed plate and heads at the PD20 load cases and 40 °C ambient. The calculated plate temperatures above
  reach the same range as such limits. Status: NOT RUN.
- **Temperature.** Instrument U1/U3, D1/D3, L1/L5/L6, the rear copper/pad interfaces, plate points and ambient. Compare
  bare and plate-equipped builds at the PD20 load cases and 40 °C. A case thermocouple is not a junction measurement.
  Status: NOT RUN; part of PD20 T-gate thermal work.

## Primary sources

| Source | Revision | Stored path (private circuit-dev-resources) | SHA-256 | State |
| --- | --- | --- | --- | --- |
| Henkel BERGQUIST GAP PAD TGP 3500ULM TDS | October 2018 | `henkel/gap-pad-tgp-3500ulm/bergquist-gap-pad-tgp-3500ulm-tds-2018-10.pdf` | `64a3cc91546f47ca86f79578327406af931de4370b45584eeb7a8a8d8c0cef8e` | Bytes inspected 2026-11-29 at PR #10 head `3980e09`; PR not merged |
| Henkel variant page, IDH 2193745 | capture 2026-11-29 | `henkel/gap-pad-tgp-3500ulm/bergquist-gap-pad-tgp-3500ulm-idh-2193745-variant-page-capture-2026-11-29.html` | `9c48fba1d3731072cc4f37e705f7ae8341fa14ee9cd17493fe81b3a474bdb13e` | Same |
| Hydro Alloy 6061 | Revision 2019/01 | `hydro/6061/hydro-alloy-6061-extrusion-data-sheet-rev-2019-01.pdf` | `cc3cc79ef34d7ccd2a69fe5216f726be23d23d0b07e12c2ea1091adbba7fd009` | Same |
| ISO 7380-1 / ISO 7089 dimensions | — | none | — | Standard nominal values; no retained source |

The TDS values (3.5 W/m·K, 27.5 kPa Young's modulus at 10 % strain on 1 mm material, >5,000 VAC breakdown, 0.508–3.175 mm
thickness range) are **typical values, not specifications**. No 60 mil impedance or pressure curve is published; the pad
force and bulk-resistance figures here are project estimates.
