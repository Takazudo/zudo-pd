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

TODO-NATIVE-MOUNT-TABLE

## Overlays

![PD20-Cooler-A1 front overlay: component face, PCB coordinates, not mirrored](/assets/pd20-cooler/01-front-overlay.png)

**Front / component face, not mirrored.** PCB front view on the final native fills. The plate, patches and witness holes
are on the rear and drawn dashed for registration. Green circles mark the Ø7 mm support-pole envelope at H4–H7.

![PD20-Cooler-A1 installed rear overlay, mirrored X_display = 110 − X](/assets/pd20-cooler/02-rear-overlay.png)

**Installed rear view, MIRRORED (X_display = 110 − X).** B.Cu fills, tracks, vias and B.SilkS as seen from above in
service. Use the unmirrored tables for machining.

TODO-NATIVE-REST
