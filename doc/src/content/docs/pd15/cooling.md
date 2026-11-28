---
title: PD15 Cooling Plate (A1)
description: PD15-Cooler-A1, a floating aluminium plate on four new Board B holes with insulating thermal pads; adopted design direction for the next Board B revision.
sidebar_position: 2
---

PD15-Cooler-A1 adds a backside cooling plate to **PD15 = Board B + P15**. It is the adopted design direction for the
**next** Board B revision. Native KiCad acceptance of that PCB revision is complete. Physical fit, insulation,
compression, retention and temperature are **not qualified**, and nothing has been ordered, fabricated or energized.

<Note title="Status">

Native CAD acceptance is complete for the A1 PCB revision. It is ready for fabrication review once the
[freeze-list](#pre-pcb-order-freeze-list) items are confirmed. That is **not** physical or thermal qualification.
The PD15 rail figures (+12 V / 1.2 A, −12 V / 0.8 A, +5 V / 0.5 A) remain design targets, not measured ratings.

</Note>

## Decision summary

The owner decided three things:

1. Add **four dedicated Board B holes**, H8–H11, used only by the cooler.
2. Put **electrically insulating thermal pads** directly against the PCB rear over the regulator thermal-via fields.
3. Clamp **one aluminium plate** using only those four mounts.

| Item | A1 selection |
| --- | --- |
| Scope | PD15 only: `boards/board-b/board-b.kicad_pcb` with `boards/board-p15/board-p15-draft.kicad_pcb`. Current `boards/board-p` (PD20 r3) and B20 are out of scope |
| Plate | 6061-T6 sheet, 94 × 83 × 3 mm, electrically **floating**, black anodize with masked contacts |
| Pads | Four 14 × 16 mm patches of Henkel/Bergquist GAP PAD TGP 3500ULM, fiberglass-reinforced, 1.524 mm free thickness |
| Fasteners | Four all-PEEK M2 stacks, each with a custom PEEK compression stop and pilot |
| Cooled devices | Direct patches on U6, U7, U8 and U4. U3 gets no pad and no quantified direct-cooling credit |
| Existing holes | H1–H3 stay P15 mounts and H4–H7 stay 18 mm adhesive-leg mounts. None of them clamps the plate |

The canonical machine-readable contract is
[`boards/board-b/cooling/mechanical.json`](https://github.com/Takazudo/zudo-pd/blob/main/boards/board-b/cooling/mechanical.json).
CAD, drawings and verification consume that contract. The shared `MOUNTING_HOLES` list stays H1–H7. Consumers opt in to
the cooler through `scripts/pcb/board_b_cooler.py`, and B20 does not inherit it.

Issue [#218](https://github.com/Takazudo/zudo-pd/issues/218) recorded earlier alternatives; it did not adopt a plate or a
hole pattern and is not an earlier A1 approval. The dated
[heat-spreader concept](https://github.com/Takazudo/zudo-pd/blob/main/manufacturing/heat-spreader-concept.md) is kept
unchanged as history. Implementation tracking: [#340](https://github.com/Takazudo/zudo-pd/issues/340), implementation
PR [#339](https://github.com/Takazudo/zudo-pd/pull/339), viewer PR [#335](https://github.com/Takazudo/zudo-pd/pull/335).

## Existing stock versus the next Board B revision

| Path | Board B | Cooler |
| --- | --- | --- |
| Current first PD15 order plan | **0 new Board B.** Reuse the received S3 Board B with two new P15 | Not applicable. Received S3 boards have **no H8–H11** |
| A1 | Next Board B revision, adding H8–H11, four rule areas and one GND detour | Designed for this revision only |

Do not drill received S3 boards for the cooler; no drilling retrofit has been reviewed or recommended. The historical
order, received, programmed and measured states in [current state](../project/current-state.md) are unchanged.

## Coordinate conventions

All coordinates are **PCB front-view millimetres**: origin top-left, X right, Y down.

| Frame | Conversion | Use |
| --- | --- | --- |
| PCB front view | X, Y | PCB holes, tables and source |
| Installed rear view (from above, in service) | X_display = 110 − X | Rear overlay only. **Mirrored**; never machine from it |
| Plate CNC / DXF | Xcad = X − 8, Ycad = 84 − Y | Plate machining |
| Plate STEP | z = 0…3; the **+Z face at z = 3 is the PCB-facing contact face**; z = 0 is the exposed outer face | Part CAD |

To place the plate in the installed scene, rotate it 180° about X and then translate it. Never mirror the plate solid:
a mirror flips its contact face.

## Holes H8–H11

| Ref | PCB X | PCB Y | Rear display X | Plate CNC X | Plate CNC Y | Hole edge to nearest PCB edge |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| H8 | 15.00 | 21.50 | 95.00 | 7.00 | 62.50 | 13.40 |
| H9 | 77.00 | 4.00 | 33.00 | 69.00 | 80.00 | 2.40 |
| H10 | 11.50 | 80.50 | 98.50 | 3.50 | 3.50 | 2.90 |
| H11 | 99.20 | 80.50 | 10.80 | 91.20 | 3.50 | 2.90 |

**H11 correction.** The design input placed H11 at X = 98.90. Native KiCad 10.0.6 DRC found that its courtyard
(repository policy: rectangle around pads and Fab outline plus 0.25 mm) overlapped J11's courtyard (95.65 &lt; 95.855).
H11 moved **+0.30 mm in X**, the smallest 0.1 mm step that clears it. Moving in Y cannot help, because J11's courtyard
spans Y = 70.3…85.3.

Every new hole uses the following specification:

| Property | Value |
| --- | --- |
| PCB drill | Ø3.20 +0.10/−0.05 mm **NPTH**, no copper annulus |
| PCB true position | **Ø0.20 mm diametral** to the board-outline datums (not ±0.20 per axis) |
| Copper exclusion | **Ø7.0 mm on every copper layer**, by four dual-layer rule areas `PD15_COOLER_H8`…`PD15_COOLER_H11` (128-gon, circumradius 3.502 mm, measured minimum radius 3.5009 mm) |
| Hardware envelope | Ø6.0 mm on both PCB faces |
| Plate hole | Ø2.60 +0.10/−0 mm, true position Ø0.10 mm to the plate machining datums |
| Footprint | `Cooler_M2_PEEK_NPTH3.2_A1`, board-only, excluded from BOM and CPL; no schematic symbol, net or LCSC identity |

The footprint declares its NPTH pad on F.Mask/B.Mask only, with no copper on any layer. That way KiCad's rule area does not
flag the hole's own pad, while every copper pad, track, via and pour is still excluded. Native positive and negative
controls confirm both behaviors. A1 Board B has F.Cu and B.Cu only. A future layer-count change must extend every rule
area to the new copper layers.

M2 was chosen because its small head and Ø5 front washer fit the front-side space; a typical M3 washer would exceed the
reserved envelope at H11/J11. The Ø3.2 opening accommodates the stop pilot and pattern tolerance. It does not adopt M3
cooler hardware.

## Overlays

![PD15-Cooler-A1 front overlay: component face, PCB coordinates, not mirrored](/assets/pd15-cooler/01-front-overlay.svg)

**Front / component face, not mirrored.** This is the PCB front view (X right, Y down) on the final native fills. The
plate outline, pad patches and witness holes are on the rear and are drawn dashed for registration. The H9 GND detour is
highlighted.

![PD15-Cooler-A1 installed rear overlay, mirrored X_display = 110 − X](/assets/pd15-cooler/02-rear-overlay.svg)

**Installed rear view, MIRRORED (X_display = 110 − X).** This is what you see from above in service: B.Cu fills,
tracks, vias and B.SilkS. Use the unmirrored tables for machining.

The [interactive PD15 preview](/assets/pd-preview/pd15-3d.html) shows the plate, pads, PEEK hardware and legs in the
installed orientation. It has assembled and exploded views, can show the plate opaque, transparent or hidden, has front
and rear views with explicit mirroring, labels H8–H11 and the pad patches, and can show or hide P15 to check access. It
shows nominal CAD geometry, not physical fit.

## PCB change boundary

A native semantic comparison against the pre-A1 Board B passes with these changes only:

- H8–H11 and their four `PD15_COOLER_*` rule areas are added. All six copper-zone definitions are retained.
- Nets are unchanged and the 106 vias are unchanged.
- The two reviewed 1.0 mm F.Cu GND segments that crossed H9's exclusion are replaced by one 1.0 mm F.Cu GND detour:
  (102.240, 3.365) → (83.365, 3.365) → (79.400, 7.330) → (78.400, 7.900) → (72.944, 9.666).
- Back artwork is clipped at least 0.3 mm outside the new mask openings at H8, H9 and H11 (three artwork polygons),
  following the artwork owner's rule.
- Outline, stackup, setup and text are unchanged.

The native refill is stable: a second refill in a fresh process is byte-identical. Final Board B SHA-256
`7ac8b31084ac220e408a03cdcc2fbbcee6a427ba7adf8fe99b6d6ab37ef69e0b`. P15 is unchanged at
`97acc5f4c712f0be01dbc5d6809a5bd17ecdceb97f3e6a831bef94500117d065`.

## Stack and exploded view

Installed, from the front (down) to the rear (up), at each mount:

```mermaid
flowchart TB
  N["NBK SPE-M2-N PEEK nut, AF4 × 1.6"] --- RW["NBK SPE-2-W PEEK rear washer, Ø4 × 0.5"]
  RW --- PL["6061-T6 plate, 3.00 mm, Ø2.6 hole"]
  PL --- CS["PD15-CS-A1 PEEK stop: 1.20 flange above rear, 1.30 pilot in PCB"]
  CS --- PCB["Board B, 1.6 mm, Ø3.2 NPTH"]
  PCB --- FW["PD15-FW-A1 PEEK front washer, Ø5 × 0.5"]
  FW --- S["NBK SPE-M2-10-P PEEK pan-head screw, head Ø3.5 × 1.3"]
```

The nut is at the top (rear, up) and the screw head at the bottom (front, down). At each thermal field the pad fills the
stop-controlled gap between the PCB and the plate. Everywhere else, air separates the plate from conductors.

![PD15-Cooler-A1 exploded stack](/assets/pd15-cooler/07-stack-exploded.svg)

![PD15-Cooler-A1 clamp section through one mount](/assets/pd15-cooler/05-clamp-section.svg)

Installed heights above the supporting surface (18 mm leg seat, adhesive excluded):

| Item | Z (mm) |
| --- | --- |
| Screw head | 16.2…17.5 |
| Front washer | 17.5…18.0 |
| Board B front / rear | 18.0 / 19.6 |
| Pad and stop gap | 19.6…20.8 |
| Plate | 20.8…23.8 |
| Rear washer | 23.8…24.3 |
| Nut | 24.3…25.9 |
| Screw shaft (tip) | 17.5…27.5 |
| P15 substrate | 5.3…6.9 |

The front projection is 1.8 mm nominal. About 1.6 mm of screw protrudes beyond the nut.

## Plate

Ordinary **6061-T6 aluminium sheet**. A purchased alloy/temper certificate is required.

| Property | Value |
| --- | --- |
| Extent on PCB coordinates | X = 8…102, Y = 1…84 (94.00 × 83.00 mm), outer corners R1.5 |
| Thickness | 3.00 ±0.10 mm after finish |
| Profile tolerance | ±0.15 mm |
| Contact surfaces and stop seats | Ra ≤ 1.6 µm, combined coplanarity ≤ 0.05 mm |
| Edge break | 0.30 mm general. Within 5 mm of each mount, on the PCB-facing face (hole rims and nearby profile edges), ≤ 0.10 mm to keep the flat stop land |
| Finish | Black anodize after machining. Mask the four pad areas (plus 0.5 mm per edge) and the four stop seats on the contact face. Anodize gets **no insulation credit** |
| Electrical state | **FLOATING**; no intentional rail, GND or chassis bond. Mark the revision and FLOATING on the exposed face |
| Nominal net area / mass | 6,990.54 mm² / 56.6 g |

The 3 mm thickness was chosen for stiffness across the offset mounts and connector cutouts. For the same plan shape,
3 mm is about 3.38 times as stiff as 2 mm in bending, at 1.5 times the mass. A deflection measurement is still required.

### Reliefs and witness holes

All reliefs are **through cuts**, so they do not depend on trimming tails to a guessed height.

| Relief | Construction (PCB coordinates) | Purpose |
| --- | --- | --- |
| R1 | Rounded rectangle X 53…73.7, Y −5…7, R1, clipped by the top edge | Top pogo/probe-row access (P1, TP3–TP5) |
| R2 | Rounded rectangle X −5…10.3, Y 42…67.5, R1, clipped by the left edge | J6/J7 tails and solder |
| R3 | Rounded rectangle X 34.2…40.2, Y 15.5…34.5, R1 | J5 tails |
| R4 | Circle at (32.1, 24.8), R5, merged with R3 | Existing H3 screw and tool |
| R5 | Rounded rectangle X 29.5…53.3, Y 68.5…77.05, R1 | J10 tails and probe access |
| R6 | Rounded rectangle X 69.6…93.4, Y 68.5…77.05, R1 | J11 tails and probe access |

In the source, PTH pad edges clear the J5/J10/J11 openings by at least 2.1 mm and J6/J7 by 2.3 mm. R1 leaves a
deliberately smaller 1.52 mm nominal opening beyond TP5's pad edge; confirm that the chosen probe tip fits. J6/J7
tails can reach the manufacturer's **4.7 mm maximum** below the housing. Measure real tails, fillets and stray solder
before release. H1/H2 and the four leg screw heads are outside the plate. The drawing uses a conservative Ø6 mm
envelope for existing heads; measure the actual heads.

Plate-only Ø3 mm witness holes W6 (80.444, 16), W7 (83.444, 34), W8 (83.444, 60) and W4 (27.84, 60) support gap
inspection and temperature-instrument access. They are not PCB holes. They do not permit blind probing into a powered
assembly.

### Why a plain aluminium plate and not an aluminium-PCB blank

A bare plate has a defined alloy, thickness and machined face. A metal-core PCB blank adds dielectric, copper and coating
layers and leaves exposed core at routed edges and drilled holes. Those layers change contact resistance, electrical
contact paths, stiffness and finishing options. Its soldermask or unspecified dielectric is no substitute for A1's
reinforced pad and PEEK mounting. A1 therefore specifies ordinary sheet.

### Why one plate

One plate gives more shared spreading area and a simple four-stop clamp. Splitting it would not remove the need to
insulate screws, edges and mixed-net copper. Reconsider a split only if tests show an insulation, force-distribution or
service problem that a split specifically solves.

## Thermal pads and contact map

Use **Henkel BERGQUIST GAP PAD TGP 3500ULM**, fiberglass-reinforced, 60 mil / 1.524 mm, manufacturer IDH **2193745**
(legacy construction `GP3500ULM-G-0.060-12-0816`, not printed on the retained Henkel sources; confirm with the supplier certificate). Require the reinforced construction with natural tack on both faces,
plus a manufacturer or distributor certificate naming the exact material. Do not use an unidentified listing that claims
the same conductivity.

Cut four **14.0 × 16.0 mm** patches (±0.10 mm), placed ±0.20 mm to the plate contact-face datum. Verify plate-to-PCB
registration separately, within 0.20 mm radial across the mounts and the thermal fields.

![PD15-Cooler-A1 pad contact map](/assets/pd15-cooler/04-pad-contact-map.svg)

| Patch | Device | Centre X, Y | Bounds X / Y | Net of thermal copper | Thermal vias | Connected same-net rear fill in patch |
| --- | --- | --- | --- | --- | ---: | ---: |
| P6 | U6 (+12 V LT1963A) | 70.444, 16.000 | 63.444…77.444 / 8…24 | GND | 12 | 201.343 mm² |
| P7 | U7 (+5 V LT1963A) | 73.444, 34.000 | 66.444…80.444 / 26…42 | GND | 12 | 209.318 mm² |
| P8 | U8 (−12 V LT3015) | 73.444, 59.500 | 66.444…80.444 / 51.5…67.5 | −14.145 V PRE | 12 | 208.967 mm² |
| P4 | U4 (LM2596 inverting) | 18.340, 60.000 | 11.340…25.340 / 52…68 | −14.145 V PRE | 12 | 221.873 mm² |

The areas are intersections with the **actual connected rear fill** on the final native fills, not the patch rectangle or
the whole shared plane. P6 and P7 sit on the **same connected GND plane**; they are not independent heatsinks. The U8 and
U4 patches are offset 0.5 mm from their tab-centred starting rectangles to keep flat plate land while still covering all
thermal-via annuli.

The pads must also insulate other-net rear conductors under each patch:

| Patch | Other-net rear conductors under the patch |
| --- | --- |
| P6 | Tracks of −14.145 V PRE, +6.519 V PRE and +13.44 V PRE |
| P7 | +6.519 V PRE via and track; +12 V rail tracks |
| P8 | +12 V rail via and track; Net-(U6-OUT) track |
| P4 | +12 V rail track |

After cut (0.10), placement (0.20) and registration (0.20 mm) allowances, the tightest remaining via-annulus coverage is
**0.166 mm at P8** and 0.25 mm at P4. P4 also overlaps rear +12 V / +5 V printed labels, so the label height is part of
the measured contact gap.

The 60 mil construction gives a roughly 1.2 mm installed stand-off. A 40 mil pad at about 20 % strain would leave only
about 0.81 mm. The thicker pad adds roughly 0.52 K/W of calculated bulk resistance per patch, an accepted trade for
mechanical clearance and tolerance.

## Hardware and material BOM

These are mechanical accessories. They are not electronic inventory, and they do not appear in Board B's BOM/CPL.

| Qty | Part | Specification |
| ---: | --- | --- |
| 1 | PD15-plate-A1 | 6061-T6, 94 × 83 × 3 mm, profile and finish above |
| 4 | P6 / P7 / P8 / P4 | TGP 3500ULM reinforced, 14 × 16 × 1.524 mm |
| 4 | NBK SPE-M2-10-P | Unfilled PEEK pan-head screw, M2 × 0.4 × 10, head Ø3.5 × 1.3 mm |
| 4 | NBK SPE-M2-N | PEEK nut, AF4 × 1.6 mm |
| 4 | NBK SPE-2-W | PEEK washer, Ø4 / Ø2.1 × 0.5 mm, **rear only** |
| 4 | PD15-FW-A1 (custom) | Front washer, natural PEEK, Ø5.00 ±0.03, bore Ø2.20 ±0.03, 0.50 ±0.03 mm thick |
| 4 | PD15-CS-A1 (custom) | Compression stop and pilot, natural PEEK: flange Ø4.50 ±0.03, bore Ø2.20 ±0.03, height 1.20 ±0.02 (matched-set spread ≤ 0.02, face parallelism 0.02, Ra ≤ 1.6 µm); pilot Ø2.80 ±0.03 × 1.30 ±0.03, short of even a 1.44 mm PCB |
| 4 | PD15-AG-A1 (setup tool) | Temporary stepped PEEK alignment gauge: plate pilot Ø2.55 ±0.01 × 2.80 ±0.05, stop tip Ø2.15 ±0.01 × 2.40 ±0.05, radial axis offset ≤ 0.015. **Removed before service** |

Custom PEEK parts get edge breaks ≤ 0.05 mm and no burrs. The stop is both the insulating bushing and the compression
stop. The screw is itself insulating, so a separate sleeve is not needed. **Carbon-filled or antistatic PEEK, metal
inserts and metal substitutions invalidate the insulation review.** Do not fit a thicker head or M3 hardware.

## Insulation paths

The plate floats. Insulation comes from solid insulators and measured air gaps only:

- **Pad**: under every compressed thermal contact, including the other-net conductors listed above.
- **PEEK**: at every screw, nut, washer and stop.
- **NPTH copper void**: the Ø7 mm all-layer exclusion around each new hole.
- **Air**: at least **0.75 mm** measured clearance from every uncovered conductive feature, including tails, fillets,
  stray solder, screw heads, plate edges and plate-hole walls. Check the whole underside, not just the four witness
  holes. This is a project mechanical criterion for the low-voltage assembly, not a certified creepage/clearance rating.

**Soldermask, silkscreen and anodize get no insulation credit.** Henkel's TDS lists a dielectric strength above
5,000 VAC under its own coupon conditions. That is material reference data, not an assembled working-voltage rating.
Check the compressed assembly for punctures, contamination, conductive swarf, pad tearing, unqualified shims and any
alternative contact path. Floating does not mean electrically irrelevant; reassess EMI and capacitive coupling during
later powered tests.

## Tolerances and compression control

| Quantity | Limit |
| --- | --- |
| Incoming local pad free thickness | 1.45–1.60 mm |
| Installed local contact gap | 1.12–1.28 mm |
| Strain: least / nominal / most | 11.72 % / 21.26 % / 30.00 % |
| Total force to close all pads **before the stops seat** | ≤ 8 N (not screw preload) |
| Added PCB bow | ≤ 0.10 mm |
| Plate-to-PCB registration | ≤ 0.20 mm radial |
| Final stop-to-plate-hole eccentricity | ≤ 0.15 mm |
| Torque, development settings only | Start 0.015 N·m, ceiling 0.020 N·m (NBK reference ceiling 0.0355 N·m, unsourced until the NBK documents are retained) |

The strain limits come from 1 − 1.28/1.45, 1 − 1.20/1.524 and 1 − 1.12/1.60. The thickness and gap limits are project
acceptance limits to verify, not supplier guarantees.

**The stops set displacement; nut torque does not measure pad strain.** The torque values are a development starting
process, not validated retention or preload. A simple modulus extrapolation gives about 4.93 N at 20 % strain and
7.39 N at 30 % across the 896 mm² total pad area. A simple FR-4 beam estimate is already near 0.09 mm deflection at 8 N,
so measuring the real board and gaps is a release gate. If the gap or bow limits cannot be met, revise the stop/pad
arrangement; do not use extra torque to force compliance.

The worst case of radial clearance plus gauge axis offset is 0.080 + 0.045 + 0.015 = 0.140 mm, inside the 0.15 mm
eccentricity limit. A plain M2 pin through both holes does not enforce this centring.

## Assembly and service sequence

1. Inspect the unpowered PCB, plate, stops, pads and fasteners against the drawings. Measure actual tail, fillet and head
   envelopes. Remove burrs and swarf. Confirm part identity and all four NPTH locations.
2. Do a dry assembly without pads and confirm no metal-to-copper contact. Check front components, the P15 projection and
   leg-post clearances. Start with P15 unmated and at least the H5/H6 legs not yet fitted, because they block the front
   drivers for H8, H10 and H11.
3. On a supported fixture, place the four pads on the plate's marked contact face. Fit the four stops and the four
   PD15-AG-A1 gauges.
4. Lower Board B onto the stop pilots without forcing the pattern. Replace **one gauge at a time** with its front washer
   and screw, and start its rear washer and nut while the other gauges keep alignment.
5. Tighten gradually in a cross pattern. Measure pad-closing force, added bow, stop seating and local gaps. Confirm that
   every gauge is removed and all four nuts are fully engaged.
6. **Fit the H5/H6 legs only after H10/H11 are fastened.** In the nominal CAD screen, the 14 × 14 mm H5/H6 leg bases
   obstruct the front driver columns of H10 and H11.
7. **Fit and mate P15 only after H8 is retained.** H8 lies inside P15's projection: its head and washer fit under the
   module, but P15 (R20 and the substrate) obstructs the front driver column. Keep H1–H3 module hardware and H4–H7 leg
   hardware. Verify J5 engagement and the nominal 11.1 mm B/P15 spacing.
8. Check rail labels, connector access, probe access, plate-floating continuity and the full clearance envelope. Record
   the build's actual dimensions and materials.
9. **Service:** disconnect power, **remove P15 before touching H8** and **remove the H5/H6 legs before touching H10/H11**,
   then loosen in a cross pattern and lift the plate
   without dragging its edges across the PCB. Inspect or replace disturbed pads; do not rely on tack to restore the old
   registration.

Repeat the covered output-rail legends on the exposed plate, as the rear overlay shows. Keep the PCB labels underneath.

## Thermal path and sensitivity screen

The intended heat path, with no double counting:

```mermaid
flowchart LR
  T["Regulator tab copper (front)"] --> V["Existing 12-via array"]
  V --> F["Actual connected rear fill under the patch"]
  F --> P["Insulating TGP 3500ULM patch"]
  P --> A["One shared floating plate"]
  A --> R["Free air above the plate"]
```

Shared GND copper is counted once; P6 and P7 share one GND plane. U3 has no dedicated thermal-via array, so it gets no pad
and no quantified direct-cooling credit. **U6 is the first likely limiting device and U8 is also important.** U4 has a
direct patch. U3, U2, D3, L3 and the input module still need their own temperature checks.

Engineering estimates (not assembled values): twelve unfilled 0.4 mm plated vias through 1.6 mm FR-4 give roughly
10–13 K/W through the barrels, assuming 20–25 µm plating. Each patch is roughly 1.8–2.0 K/W, extrapolated from Henkel's
40 mil reference. No via filling or soldermask-opening change is part of A1.

The plate-only screen assumes 40 °C ambient, front down / rear up, at least 20 mm free air above the plate,
h = 5 W/m²K, ε = 0.8, the net upper plate area used once, and no underside or edge credit:
Q = A × [h(Tplate − Tambient) + εσ(Tplate⁴ − Tambient⁴)].

| Heat entering the shared plate | Calculated plate temperature |
| ---: | ---: |
| 2 W | ≈ 65.4 °C |
| 4 W | ≈ 87.8 °C |
| 6 W | ≈ 107.8 °C |
| 11.444 W | ≈ 153.6 °C |

These are **calculated heat-rejection sensitivity cases**. They are not junction-temperature predictions, not
measurements and not qualification. The 11.444 W row is a conditional subtotal (U6 4.233 W, U7 1.952 W, U8 3.539 W, U4
switch conduction 1.721 W) from the 14 V input screen. It is not the full board heat budget, and in practice not all of
it enters the plate. A1 adds a real backside spreading path, but this flat plate cannot be claimed to qualify full
target output at 40 °C. If the target load fails qualification, derate the load or change the air-side heat sink or
ventilation; claiming a larger shared GND area is not a remedy. The recomputed screen is
[`manufacturing/pd15-cooler/thermal-sensitivity.json`](https://github.com/Takazudo/zudo-pd/blob/main/manufacturing/pd15-cooler/thermal-sensitivity.json).

## Filled-copper results on the final native fills

- U6/U7 thermal copper is GND; U4/U8 thermal copper is the −14.145 V preregulator rail. Each has a 12-via array, 48 in
  total.
- All seven GND stitches are present.
- The return corridor at x = 31…65, sampled at y = 54 / 60 / 67, keeps an aggregate width of 32 / 22.5 / 20 mm and a
  largest single run of 29.5 / 10 / 17 mm, unchanged from the baseline. Aggregate and largest-run widths do not prove a
  single continuous corridor or a current rating.
- Negative-island areas are unchanged. The four Ø7 voids reduce the GND fill by about 154 mm² per layer.

## Complete-assembly CAD screen

A nominal-solid screen of Board B, P15, the legs, all 98 fitted components and the cooler gives these tightest
clearances. They are nominal CAD values, not physical fit.

| Location | Nearest item | Nominal clearance |
| --- | --- | ---: |
| H11 front, Ø6 envelope (front washer) | H6 leg pole | 0.32 mm (0.82 mm) |
| H10 front, Ø6 envelope (front washer) | H5 leg pole | 1.02 mm (1.52 mm) |
| H9 front washer | U6 | 4.56 mm |
| H8 front, Ø6 envelope | C32, nearest Board B part | 5.59 mm |
| Plate (rear) | Nearest PTH pad plus 0.5 mm fillet allowance, J10.1 | 1.6 mm |
| Plate (rear) | Assumed Ø6 × 3 mm existing screw-head envelope, H4 | 1.0 mm |
| Plate (rear) | Rear copper, nominal gap | 1.2 mm |

The H11/H6 figure is the tightest; it follows from the +0.30 mm H11 correction. The reliefs are full-depth, so any tail
length clears the plate. All rear values meet the 0.75 mm criterion nominally, but the real screw heads, printed legs,
tails and solder still have to be measured. Driver access is blocked at H8 by P15 and at H10/H11 by the H5/H6 leg bases,
which sets the [assembly order](#assembly-and-service-sequence).

## Verification status

| Check | Result | Record |
| --- | --- | --- |
| Board B native DRC, KiCad 10.0.6 linux/amd64 (`kicad/kicad@sha256:18693567392b80da435f9fa952ce3a3e534c66eb5a6033f5b9c80aa3b19dd3ec`), schematic parity, all severities | 0 errors, 0 unconnected, 0 parity issues. Warnings identical to the pre-A1 baseline: 35 silk_over_copper, 3 lib_footprint_mismatch, 2 silk_overlap | Native receipt |
| P15 native DRC | 0 errors, 0 unconnected. 3 parity items are the existing MH1–MH3 mechanical extra footprints, identical on main. Net parity clean | Native receipt |
| Semantic PCB comparison and refill stability | PASS; fresh-process second refill byte-identical | Native receipt |
| `verify-board-b` with explicit P15 mating (`--board-p board-p15`) | PASS | Native receipt |
| `verify-power-layout` | PASS, 18 negative controls including 10 cooler controls (missing, moved, undersized, wrong-layer and permissive rule areas; via, refilled-pour and pad intrusions; broken detour; pre-correction H11) | Native receipt |
| STEP datum check | PASS, 48 pairs | Native receipt |
| B + P15 + cooler nominal-solid screen (legs, P15, all 98 fitted components) | Clearances [above](#complete-assembly-cad-screen); H8 and H10/H11 driver access constrains assembly order | `scripts/pcb/pd15-cooler/check-cooler-assembly.py` |
| B + P15 assembly with the A1 board | PASS | [`assembly-preview-p15-a1/verification.json`](https://github.com/Takazudo/zudo-pd/blob/main/boards/board-b/assembly-preview-p15-a1/verification.json) |
| Plate geometry against the saved final board | PASS, nominal 2D screen of saved files | [`geometric-screen.json`](https://github.com/Takazudo/zudo-pd/blob/main/manufacturing/pd15-cooler/geometric-screen.json) |
| Thermal sensitivity | Calculated only | [`thermal-sensitivity.json`](https://github.com/Takazudo/zudo-pd/blob/main/manufacturing/pd15-cooler/thermal-sensitivity.json) |
| Physical fit, real tails and solder, existing screw/spacer envelopes, PEEK retention and creep, insulation, compression, temperatures | **OPEN** | [Later physical plan](#later-physical-verification-plan) |

The native receipt directory is
[`manufacturing/verification/pd15-cooler-a1-native-20261129/`](https://github.com/Takazudo/zudo-pd/tree/main/manufacturing/verification/pd15-cooler-a1-native-20261129).
CAD, drawings, tables and the drawing PDF are in
[`manufacturing/pd15-cooler/`](https://github.com/Takazudo/zudo-pd/tree/main/manufacturing/pd15-cooler)
([`PD15-Cooler-A1-Drawings.pdf`](https://github.com/Takazudo/zudo-pd/blob/main/manufacturing/pd15-cooler/PD15-Cooler-A1-Drawings.pdf)).
The generators are in [`scripts/pcb/pd15-cooler/`](https://github.com/Takazudo/zudo-pd/tree/main/scripts/pcb/pd15-cooler).
The original design review is retained in Git at commit `6367025`
([DESIGN-REVIEW.md](https://github.com/Takazudo/zudo-pd/blob/63670253933fb348f68d9b97633626be19a4dca4/design-resources/pd15-cooler-a1/design/DESIGN-REVIEW.md));
where it differs from this page (for example H11's X), the contract and native receipts govern.

## Pre-PCB-order freeze list

Confirm each item on the exact final hashes before a fabrication review:

1. H8–H11 IDs, coordinates, NPTH tolerances, true-position datums, both-face envelopes and all-layer keepouts. Native
   evidence is recorded; confirm them for the revision to be fabricated.
2. The single GND detour, exact component/footprint preservation, current-path rules, all seven ground stitches and all
   four 12-via arrays. Native evidence is recorded.
3. A final native-filled Board B paired with the unchanged P15, with refill stability, DRC/parity, zero unrouted, polygon
   and corridor checks, and mechanical acceptance. Native evidence is recorded for the hashes above; any later edit
   repeats them.
4. Source-owner integration, so that regeneration keeps the holes and treats keepout rule areas separately from filled
   zones.
5. Plate outline, holes and contact-face datum; pad part and offsets; stop, washer and gauge dimensions; actual
   installation clearance; and the no-substitution insulation assumptions.
6. The H11 front envelope against the H6 leg pole (0.32 mm nominal, 0.82 mm at the washer), confirmed with actual
   printed legs, and H10 against the H5 leg pole. The same +0.30 mm H11 correction leaves the H11 stop flange 0.55 mm
   from the plate profile, only 0.10 mm after the listed profile, position and edge-break allowances (about 0.40 mm at
   the original x = 98.9). Confirm the supplier can hold the profile and hole position, and that the local
   ≤0.10 mm edge break preserves a complete flat stop seat there.
7. Vendor evidence: retain the NBK SPE-M2-10-P / SPE-M2-N / SPE-2-W drawings and torque reference (currently
   SOURCE UNAVAILABLE), merge the pending circuit-dev-resources source locks, and confirm the pad's legacy construction
   number and the plate alloy/temper on supplier certificates.
8. The exact manufacturing revision and a **new** review package and receipt. Historical releases and dated evidence stay
   untouched.

The fabrication review must also confirm that the suppliers can meet the drill, profile and flatness tolerances. A
successful fabrication review does not establish temperature, insulation durability, pad compression or screw retention.

## Later physical verification plan

None of this has been run. Powered tests need a separate authorization.

- **Unpowered fit and workmanship.** Measure all four PCB and plate holes, component and P15 clearances, front-head
  height, tail/fillet envelopes, existing screw heads, 18 mm leg geometry and service access. Confirm registration
  ≤ 0.20 mm, stop centring ≤ 0.15 mm, nothing forced into alignment and all unpadded clearances ≥ 0.75 mm.
- **Compression and retention.** Record incoming pad thickness and stop-set heights. Measure closing force before seating,
  local gaps, board bow before and after, and contact imprints. Require 1.12–1.28 mm gaps, ≤ 8 N and ≤ 0.10 mm added bow.
  Then inspect washer bearing, PEEK creep, nut loosening and gap drift after handling and thermal cycles.
- **Insulation.** With power disconnected and the assembly discharged, check for unintended continuity from the plate to
  GND and every accessible rail. Inspect compressed pads. Define a current-limited insulation-resistance test (voltage,
  leakage limit, fixture) compatible with the electronics before running it; do not apply the TDS multi-kilovolt coupon
  value to a populated PCB. Repeat after reassembly and cycling.
- **Temperature and electrical behavior.** Instrument U6/U7/U8/U4, U3/U2, D3/L3, the rear copper/pad interfaces, several
  plate points and ambient. Compare bare-board and plate-equipped builds at the same loads and orientation. Increase each
  rail separately, then combine toward the targets. Cover the relevant input-voltage and ambient corners, including
  40 °C and the intended enclosure. Set stop thresholds from manufacturer limits before energizing. A case thermocouple
  is not a junction measurement.

A qualifying result must state the load, ambient and orientation envelope, the exact materials, the measured gaps,
force and temperatures, the instrument uncertainty and any derating. "No shutdown" alone does not qualify the design.

## Reuse for PD20

PD20 cooling is tracked separately in [#336](https://github.com/Takazudo/zudo-pd/issues/336). Reuse only the **method**:
a single contract owner, an opt-in mount helper, all-layer rule areas with a mask-only NPTH, insulating reinforced pads on
actual connected fills, all-insulating fasteners with positive stops, mirrored-overlay conventions and native receipts.
Do **not** carry A1 hole coordinates, pad positions or thermal numbers to B20; B20 has four copper layers, different
circuitry and its own losses. B20 work in [#337](https://github.com/Takazudo/zudo-pd/issues/337) is out of scope here.

## Primary sources

Vendor references used by the design (public URLs):

- [Henkel TGP 3500ULM technical data sheet](https://datasheets.tdx.henkel.com/BERGQUIST-GAP-PAD-TGP-3500ULM-en_GL.pdf)
  and [manufacturer IDH 2193745](https://next.henkel-adhesives.com/us/en/products/thermal-management-materials/central-pdp.html/bergquist-gap-pad-tgp-3500ulm/112224IB/variation/2193745.html).
- [NBK SPE-P PEEK screws](https://www.nbk1560.com/en-US/products/specialscrew/nedzicom/miniaturescrew/SPE-P/),
  [NBK SPE-N PEEK nuts](https://www.nbk1560.com/products/specialscrew/nedzicom/miniaturescrew/SPE-N/?SelectedLanguage=ja-JP)
  and [NBK SPE-W washers](https://www.nbk1560.com/products/specialscrew/nedzicom/heatresistance/SPE-W/?SelectedLanguage=ja-JP).
- [Hydro 6061 alloy data](https://www.hydro.com/Document/Index?id=560718&name=Alloy+6061.pdf). Its thermal conductivity
  is used as a typical alloy value; its extrusion mechanical guarantees are not a certificate for purchased sheet.

Retained source copies and their SHA-256 locks live in the private circuit-dev-resources repository, not in this public
repository.

### Retained primary-source locks

Vendor bytes live in the private `Takazudo/circuit-dev-resources` repository and are cited here by path and SHA-256 only. They were acquired on 2026-11-29 and committed there at `3980e09` in [circuit-dev-resources PR #10](https://github.com/Takazudo/circuit-dev-resources/pull/10). That PR is **not yet merged**, so these locks are pending until it is.

| Source | Revision | Stored path | SHA-256 | Availability |
| --- | --- | --- | --- | --- |
| Henkel BERGQUIST GAP PAD TGP 3500ULM TDS | October 2018 (PDF modified 2025-11-27) | `henkel/gap-pad-tgp-3500ulm/bergquist-gap-pad-tgp-3500ulm-tds-2018-10.pdf` | `64a3cc91546f47ca86f79578327406af931de4370b45584eeb7a8a8d8c0cef8e` | AVAILABLE |
| Henkel variant page, IDH 2193745 (0.060 in, fiberglass reinforced) | capture 2026-11-29 | `henkel/gap-pad-tgp-3500ulm/bergquist-gap-pad-tgp-3500ulm-idh-2193745-variant-page-capture-2026-11-29.html` | `9c48fba1d3731072cc4f37e705f7ae8341fa14ee9cd17493fe81b3a474bdb13e` | AVAILABLE |
| Hydro Alloy 6061 (extrusion data sheet) | Revision 2019/01 | `hydro/6061/hydro-alloy-6061-extrusion-data-sheet-rev-2019-01.pdf` | `cc3cc79ef34d7ccd2a69fe5216f726be23d23d0b07e12c2ea1091adbba7fd009` | AVAILABLE |
| NBK SPE-P / SPE-N / SPE-W pages and drawings | — | none | `0000000000000000000000000000000000000000000000000000000000000000` | SOURCE UNAVAILABLE: HTTP 403 Cloudflare challenge on 2026-11-29, also on one retry |

What these sources do and do not support:

- **Henkel TDS (typical values; the TDS states they are not product specifications).** It gives 3.5 W/m·K (ASTM D5470), a fiberglass-reinforced option with natural tack on both sides, 27.5 kPa Young's modulus at 10 % strain, dielectric breakdown >5,000 VAC (ASTM D149, thickness and conditions not stated), volume resistivity 1×10¹⁰ Ω·m, −60 to 200 °C and UL 94 V-0. Thermal impedance is published only for **40 mil** material (0.5/0.44/0.39 °C·in²/W at 10/20/30 % deflection). No 60 mil impedance and no pressure table are published, so the per-patch 60 mil impedance used here is a project estimate, not a vendor value.
- **Henkel IDH 2193745 page.** It confirms the 0.060 in fiberglass-reinforced, electrically insulating variant. It does **not** print the legacy construction `GP3500ULM-G-0.060-12-0816`, which therefore stays an unconfirmed cross-reference to check with the supplier's certificate.
- **Hydro 6061.** It is an extrusion data sheet: 167 W/m·K is typical for T6 extrusions, consistent with using it as a typical alloy value only. It does not cover purchased plate stock, which needs its own alloy/temper certificate.
- **NBK hardware.** Head Ø3.5 × 1.3 mm, nut AF4 × 1.6 mm, washer Ø4/Ø2.1 × 0.5 mm, the 0.0355 N·m reference ceiling, the PEEK grade and service temperature are **UNSOURCED** in this repository until the NBK pages or drawings are retained. Confirming them is on the pre-order freeze list.
