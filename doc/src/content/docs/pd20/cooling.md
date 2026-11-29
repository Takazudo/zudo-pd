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
| Pads | Two 16 × 16 mm patches of Henkel/Bergquist GAP PAD TGP 3500ULM, fiberglass-reinforced, 1.524 mm free thickness |
| Corner stack | ISO 7380-1 M3 × 10 A2 button head, ISO 7089 M3 A2 washer, custom PEEK stop PD20-CS-A1 (Ø6 / Ø3.3 × 1.06 mm), 18 mm printed corner support |
| Cooled devices | P1 on U1 (+12 V stage) and the D1 GND land; P3 on U3 and the M12_RAW inverter island under D3. U2 (+5 V, ≤ 0.32 W stage loss) has no pad |
| Corner supports | Must be **screw-retained** with an M3 receiving bore (the existing [printed 18 mm leg](https://github.com/Takazudo/zudo-pd/tree/main/3dp-files/adhesive-leg) design). HC-11 snap supports cannot carry the plate |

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
| Plate | Floating 6061-T6, 3 mm, masked black anodize, through reliefs, witness holes | Full-board outline reaching the corners; five reliefs (H1/H2 + J6/J7, J5, H3, J10, J11); three witness holes |
| Pad | TGP 3500ULM IDH 2193745, fiberglass, 1.524 mm, same gap window 1.12–1.28 mm | Two 16 × 16 mm patches on B20's actual fills |
| Fasteners | Insulating positive stop at every mount | Metal M3 support screw and washer, because the support bore needs a thread-forming metal screw. The screw touches only the floating plate, the copper-free hole wall and the insulating support |
| Stop height | Positive stop sets the corner gap | 1.06 mm, calculated so the interior gap stays in the window when the corner-supported PCB bows |
| Thermal | Same plate-only sensitivity equation | B20's own losses from `thermal-check.json`; no PD15 temperatures, dissipation or copper potentials are reused |

## Coordinate conventions

| Frame | Conversion | Use |
| --- | --- | --- |
| PCB front view | X, Y (B20 outline x 0…110, y −10…85) | PCB holes, tables and source |
| Installed rear view (from above, in service) | X_display = 110 − X | Rear overlay only. **Mirrored**; never machine from it |
| Plate CNC / DXF | Xcad = X − 0.25, Ycad = 84.75 − Y | Plate machining |
| Plate STEP | z = 0…3; the **+Z face at z = 3 is the PCB-facing contact face** | Part CAD |

To place the plate in the installed scene, rotate it 180° about X, then translate by (0.25, 84.75, 23.66). Never mirror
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

**M3 in a Ø3.0 mm hole.** The existing corner holes have zero nominal diametral clearance for an M3 screw, as already
recorded for the PD15/PD20 supports. The thread-forming fit, hole tolerance and FR-4 damage are unmeasured. This design
does not widen the holes; it records the fit as a [freeze-list](#pre-pcb-order-freeze-list) item for the next B20
revision. Widening H4–H7 would change the shared support datum and is a separate decision.

The EN_N via at (105.9, 77.1) sits 0.0013 mm outside the H6 exclusion at a polygon edge midpoint; native DRC accepts it and
it is not rerouted.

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
  PL --- CS["PD20-CS-A1 PEEK stop, Ø6 / Ø3.3 × 1.06"]
  CS --- PCB["B20, 1.6 mm, existing Ø3.0 NPTH, Ø7 copper void on all four layers"]
  PCB --- L["Printed 18 mm corner support, 4.5 mm blind M3 bore"]
```

The screw head is at the top (rear, up in service) and the support below the component face. At each thermal patch the
pad fills the gap between the PCB and the plate; everywhere else air separates the plate from conductors.

![PD20-Cooler-A1 installed stack and exploded corner mount](/assets/pd20-cooler/07-stack-exploded.svg)

![PD20-Cooler-A1 corner clamp section](/assets/pd20-cooler/05-clamp-section.svg)

Installed heights above the support seating surface (18 mm seat, adhesive excluded):

| Item | Z (mm) |
| --- | --- |
| Support bore floor | 13.50 |
| Screw tip | 14.16 |
| B20 front / rear | 18.00 / 19.60 |
| Pad and stop gap | 19.60…20.66 |
| Plate | 20.66…23.66 |
| Washer | 23.66…24.16 |
| Screw head | 24.16…25.81 |
| Board P r3 substrate | 5.30…6.90 |

Nominal screw insertion into the support is 3.84 mm with 0.66 mm to the bore floor. With the screw length (±0.29), plate
(±0.10), PCB (±0.16), stop (±0.02) and washer (±0.05) tolerances stacked, 0.04 mm remains: the tip cannot bottom out on
paper, but the margin is small. Measure the actual parts.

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
| Nominal net area / mass | 9,137.85 mm² / 74.0 g |

### Reliefs and witness holes

All reliefs are **through cuts**.

| Relief | Construction (PCB coordinates) | Purpose |
| --- | --- | --- |
| R1 | Rounded rectangle X −5…10.3, Y 10.5…67.5, R1, clipped by the left edge | H1/H2 Board P r3 stack screw heads and tool access; J6/J7 tails, solder and wiring |
| R2 | Rounded rectangle X 34.2…40.2, Y 15.5…34.5, R1 | J5 tails |
| R3 | Circle at (32.1, 24.8), R5, merged with R2 | H3 Board P r3 stack screw and tool |
| R4 | Rounded rectangle X 29.5…53.3, Y 68.5…77.05, R1 | J10 tails and probe access |
| R5 | Rounded rectangle X 69.6…93.4, Y 68.5…77.05, R1 | J11 tails and probe access |

Plate-only Ø3 mm witness holes W1 (60.5, 10.0) beside P1, W3 (44.0, 47.5) beside P3 and W5 (72.0, 40.0) at mid-span
support gap inspection. They are not PCB holes. The P1 / TP3–TP5 probe pads are front-only, so the plate needs no probe
relief at the top edge.

## Thermal pads and contact map

Use **Henkel BERGQUIST GAP PAD TGP 3500ULM**, fiberglass-reinforced, 60 mil / 1.524 mm, manufacturer IDH **2193745**,
the same identity as PD15. Cut two **16.0 × 16.0 mm** patches (±0.10 mm), placed ±0.20 mm to the plate contact-face
datum.

![PD20-Cooler-A1 pad contact map](/assets/pd20-cooler/04-pad-contact-map.svg)

| Patch | Device | Centre X, Y | Bounds X / Y | Net of the thermal copper | Thermal holes | Connected same-net rear fill in patch |
| --- | --- | --- | --- | --- | ---: | ---: |
| P1 | U1 (+12 V TPS54560) and D1 GND land | 50.0, 10.0 | 42…58 / 2…18 | GND | 8 | 138.84 mm² |
| P3 | U3 (−12 V inverting TPS54560) and the M12_RAW island under D3 | 32.0, 47.5 | 24…40 / 39.5…55.5 | M12_RAW | 8 | 99.43 mm² |

The areas are intersections with the actual connected rear fill on the final native fills. Thermal-hole land coverage
after 0.20 mm registration is 4.55 mm (P1) and
4.85 mm (P3). Other-net rear conductors under each patch:
P1 — A_BOOT, A_COMP, A_EN, A_FB, M12_DG, M12_OUT, P12_PRE, PDOK, SV12; P3 — C_BOOT, C_COMP, C_CZ, C_EN, C_FB, C_RT, GND, M12_OFFX, P12_OUT, P5_OUT, PDOK, SV12N.

The pad must also insulate the other-net rear conductors under each patch, listed in the
[geometric screen](https://github.com/Takazudo/zudo-pd/blob/main/manufacturing/pd20-cooler/geometric-screen.json) and the
pad map. **M12_RAW** is the inverting stage's IC ground, about −12 V with respect to GND; the pad, not soldermask, isolates
it from the floating plate. U2's thermal-hole lands stay uncovered under the plate at the nominal 1.06 mm air gap.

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
| Corner stop height | 1.06 ±0.02 mm, matched-set spread ≤ 0.02 mm (CALCULATED choice) |
| Total force to close both pads before the stops seat | ≤ 8 N (not screw preload) |
| Added PCB bow from the pads | ≤ 0.20 mm (PD20 project limit; the PCB is carried only at the corners) |
| Plate-to-PCB registration | ≤ 0.20 mm radial |

The PCB is carried only at H4–H7 (102 × 87 mm between supports), so pad force and self-weight bow the interior away
from the plate. A Rayleigh-Ritz plate model over FR-4 18–24 GPa, 1–2 N board weight, incoming pad thickness 1.45–1.60 mm
and stop height 1.04–1.08 mm gives a local pad gap of **1.146–1.267 mm**,
total pad force ≤ **3.72 N** and pad-induced bow ≤ **0.155 mm**
([`compression-sensitivity.json`](https://github.com/Takazudo/zudo-pd/blob/main/manufacturing/pd20-cooler/compression-sensitivity.json)).
It uses Henkel's typical 27.5 kPa modulus extrapolated linearly; initial flatness is not modelled. CALCULATED, not
measured.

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
9,137.8 mm², no underside or edge credit, Q = A × [h(Tplate − Tambient) + εσ(Tplate⁴ − Tambient⁴)].
Losses come from the re-derived `boards/board-b20-draft/thermal-check.json`.

| Heat entering the plate | Basis | Calculated plate temperature |
| ---: | --- | ---: |
| 1 W | generic sensitivity step | 50.1 °C |
| 2 W | generic sensitivity step | 59.7 °C |
| 3 W | generic sensitivity step | 68.8 °C |
| 4 W | generic sensitivity step | 77.6 °C |
| 4.29 W | entire calculated B20 board loss, continuous_typ_rds (upper bound; not all loss reaches the plate) | 80.0 °C |
| 2.632 W | -12 V stage loss, continuous_typ_rds | 65.5 °C |
| 4.79 W | entire calculated B20 board loss, continuous_max_rds (upper bound; not all loss reaches the plate) | 84.2 °C |
| 2.927 W | -12 V stage loss, continuous_max_rds | 68.2 °C |
| 5.42 W | entire calculated B20 board loss, transient_20ms_typ_rds (upper bound; not all loss reaches the plate) | 89.3 °C |
| 3.351 W | -12 V stage loss, transient_20ms_typ_rds | 71.9 °C |
| 6.1 W | entire calculated B20 board loss, transient_20ms_max_rds (upper bound; not all loss reaches the plate) | 94.7 °C |
| 3.765 W | -12 V stage loss, transient_20ms_max_rds | 75.5 °C |
| 5.86 W | entire calculated B20 board loss, let_through_max_typ_rds (upper bound; not all loss reaches the plate) | 92.8 °C |
| 3.608 W | -12 V stage loss, let_through_max_typ_rds | 74.2 °C |
| 6.62 W | entire calculated B20 board loss, let_through_max_max_rds (upper bound; not all loss reaches the plate) | 98.7 °C |
| 4.066 W | -12 V stage loss, let_through_max_max_rds | 78.1 °C |

Each patch adds about 1.25 K/W of calculated bulk resistance at the minimum
gap; contact resistance and 60 mil impedance are unpublished.

These are **calculated heat-rejection sensitivity cases**, not junction predictions or measurements. The existing B20 desk
screen still credits only the populated 110 × 85 mm area; this table adds no cooling credit to it and does not assume that
all board loss reaches the plate. The 20 ms transient and let-through rows are steady-state bounds at those currents, not
transient models.

## Verification status

| Check | Result |
| --- | --- |
| Two independent fresh applies from the baseline | Byte-identical unfilled output |
| Committed B20 vs fresh replay (apply → finalizer) | Byte-identical (`03ca5a24…`) |
| `finalize_refill.py`: two fresh-process refills | Byte-identical; non-fill geometry and native item identities unchanged |
| B20 DRC with refill and schematic parity (both passes) | **0 errors, 0 unconnected, 0 parity**; only the four reviewed J6/J7/J10/J11 `lib_footprint_mismatch` warnings |
| Pre-cooler B20 through the same finalizer | Fixed point; same four warnings |
| Semantic change boundary | PASS: only four all-layer `PD20_COOLER_*` rule areas added and five GND vias removed (845 → 840); footprints, tracks, nets, outline, setup, stackup unchanged; fill changes local except the reviewed H6 GND_F island |
| Native cooler verifier | PASS; five mutations rejected (H4 missing In1.Cu, H6 missing In2.Cu, via in H5, In2.Cu track in H7, removed via restored) |
| Omitted-In2.Cu candidate | Rejected by the native verifier (FAIL) and by the boundary comparator (FAIL), as required |
| B20 mechanics (`verify-mechanics.py`) | PASS |
| Board P r3 DRC (unchanged, separate) | 0 errors, 95 warnings, 0 unconnected, 3 parity (the documented MH1–MH3 baseline); not part of the B20 zero-parity claim |
| STEP datums (`verify-step-datums.py`) | PASS, 48 pairs (run before assembly export) |
| Pair assembly preview (`assembly-preview.py --board-p board-p`, wrapper executables) | PASS, `boards/board-b20-draft/assembly-preview/verification.json` |
| Complete cooler assembly (`check-cooler-assembly.py`) | PASS: no unintended intersections among cooler, supports, 294 B20 and 44 Board P r3 parts and both substrates; nearest leaded tail (J11.1, +0.5 mm fillet) 1.6 mm from the plate; nearest uncovered thermal-hole solder envelope (U2.9, 0.25 mm assumed) 0.81 mm; nearest H1–H3 head envelope (H3) 2.0 mm; no driver column obstructed; support poles 0.275 mm (H5/Q52), 1.25 mm (H6/R68), 5.19 mm (H7/C23), 6.45 mm (H4/R64) from the nearest component; 11 input-validator negative controls rejected |
| Plate geometry against the saved B20 | PASS, nominal 2D screen ([`geometric-screen.json`](https://github.com/Takazudo/zudo-pd/blob/main/manufacturing/pd20-cooler/geometric-screen.json)) |
| CAD/drawing reproduction | `generate-cooler-cad.py --check` byte-identical |
| Compression and thermal | Calculated sensitivities only |
| Physical fit, M3 passage, support retention, real tails/solder, insulation, compression, creep, temperatures | **NOT RUN** |

Receipts: [`manufacturing/verification/pd20-cooler-a1-native-20261129/`](https://github.com/Takazudo/zudo-pd/tree/main/manufacturing/verification/pd20-cooler-a1-native-20261129).
CAD, drawings and the [drawing pack](https://github.com/Takazudo/zudo-pd/blob/main/manufacturing/pd20-cooler/PD20-Cooler-A1-Drawings.pdf)
are in [`manufacturing/pd20-cooler/`](https://github.com/Takazudo/zudo-pd/tree/main/manufacturing/pd20-cooler). The H5
support pole sits only 0.275 mm (nominal CAD) from Q52; confirm it with the real printed support.

## Pre-PCB-order freeze list

Confirm each item on the exact final hashes before a fabrication review:

1. H4–H7 positions, Ø3.0 mm NPTH, the four all-layer `PD20_COOLER_*` exclusions and the five removed GND stitching vias.
   Native evidence is recorded for the hashes above; any later B20 edit repeats it.
2. The corner support decision: screw-retained 18 mm supports with an M3 bore at H4–H7 (HC-11 is incompatible), the M3
   passage through the Ø3.0 mm holes (zero nominal clearance), and support retention with the plate load.
3. The H5 support pole clears Q52 by only 0.275 mm in nominal CAD (H6/R68 1.25 mm); confirm with the printed support.
4. Plate outline, holes and contact-face datum; the 0.25 mm washer-to-plate-edge margin at each corner after profile
   tolerance; reliefs and witness holes; supplier capability for profile, hole position and flatness.
5. Stop height 1.06 mm against measured gaps; pad identity and patch positions on the final fills.
6. Thermal-hole solder: tent, plug or control the U1–U3 drilled thermal holes so bumps stay within the 0.25 mm assumption.
7. Vendor evidence: merge the pending circuit-dev-resources source locks (PR #10) and confirm the pad construction and
   plate alloy/temper on supplier certificates. ISO screw and washer dimensions are standard nominal values, not retained
   sources; confirm them on the purchased parts.
8. A **new** PD20 order package and receipt from the exact final B20 revision. The frozen
   `pd20-sourcing-review-20261122` package describes the superseded two-sided B20 and is not an export of this revision.

A successful fabrication review does not establish temperature, insulation durability, pad compression or retention.

## Later physical verification plan

None of this has been run. Powered tests need a separate authorization.

- **Unpowered fit.** Measure the four PCB and plate holes, M3 passage, support seating and retention, tail/solder
  envelopes, thermal-hole solder height, H1–H3 heads and connector/wire access. Confirm registration ≤ 0.20 mm and
  every unpadded clearance ≥ 0.75 mm. Status: NOT RUN.
- **Compression.** Record incoming pad and stop heights, closing force before seating, gaps at W1/W3/W5 and board bow
  before and after. Require 1.12–1.28 mm gaps, ≤ 8 N and ≤ 0.20 mm added bow; repeat after handling and thermal cycles
  (PEEK creep, screw loosening). Status: NOT RUN.
- **Insulation.** With power disconnected and discharged, check the plate against GND and every accessible rail,
  including M12_RAW. Define a current-limited insulation-resistance test compatible with the electronics before running
  it. Status: NOT RUN.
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
