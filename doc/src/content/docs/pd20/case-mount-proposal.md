---
title: PD20 Case-Mount Proposal (terminals, flush supports, heights)
description: Design proposal, for review, that moves the B20 screw terminals off the USB edge, adds a flush-base corner support so the USB-C receptacle is the outermost point, and states the rear height. Nothing is changed yet.
sidebar_position: 3
---

Proposal date 2026-11-30 JST, written against main `b74a62922326c434ec29b13ada5c5dcde293e55a`
(B20 `03ca5a249de03a7e…`, Board P r3 `3cc1affe9901063b…`). It answers five requirements, P1 to P5, that the OSC Hole
Field project handed to PD20. They are treated here as **PD20 product design**: every change must leave PD20 usable as
a general-purpose supply, and no OSC-only board variant is proposed.

<Note title="Status">

This page is a **design proposal for review**. No schematic spec, PCB, cooler contract, printed part or order package
is changed by it. Every figure is nominal CAD or a calculation on the saved B20 copper; nothing is routed, checked
natively, printed, fitted or measured for this proposal. The positions below are proposed nominal values for a layout
step that has not started.

</Note>

## Follow-up of the same day: P2, P3 and P4 are implemented; P1 and the cooler stay proposed

Later on 2026-11-30 the parts that do not depend on the cooling-plate decision were implemented. The rest of this
page is kept as written, except where it says otherwise.

| Item | State after the follow-up |
| --- | --- |
| P2, flush-base support | **Implemented as CAD**: `3dp-files/pd20-corner-support-flush/`, an added part. Generator output reproduces byte-for-byte; print and fit NOT RUN |
| P3, envelope | **Met.** The OSC corrected its bound to 112 × 97 mm (`pd20-requirements-run2.json` in `zudo-osc-hole-field`, SHA-256 `6fe60edb…f990`, read in the OSC working tree). The flush-mounted envelope is 110.5 × 95 mm. The bound is now checked by `scripts/pcb/pd20-mount/mount_envelope.py` |
| P4, rear height | **Recorded**: stated maximum 6.6 mm in `boards/board-b20-draft/mount-envelope.json`. `mechanical.json` was left unchanged because the current package and receipts bind its hash |
| P1, J6 / J7 move | **Native candidate, not adopted.** After OSC DS-250 the quarter turn leaves the wire entries 1.65 mm from a wall, so the move is needed. `manufacturing/verification/pd20-b20-terminal-move-20261130/` holds a reproducible edit of the saved B20 that applies OSC DS-252: J7 (81.0, −4.0) and J6 (94.0, −4.0), wire entries toward the upper edge; DRC with refill and parity 0 / 0 / 0. The +12 V branch is 1.0 mm throughout (47.2 mm, one layer change on two vias, 23.8 mΩ, 40.4 mV at 1.7 A, 7.4 °C at 2.1 A, calculated), which needed four 0.2 mm nets re-routed (M12_DG, P5_SUP, EN_E, P5_PRE). The plate relief it needs leaves a 2.96 mm web at H4. The silk legend is shortened to `P1 L>R: NC PDOK GND NC`; its meaning is unchanged: P1 contacts from left to right are 1 NC, 2 PDOK, 3 GND, 4 NC. A patch for the mechanical checker rule is stored with the candidate. **The layout review (OSC DS-253) blocks adoption on the −12 V branch:** its only feed is the discharge cell's copper, a 1.0 mm track on In2.Cu behind a single via, calculated at 60.7 °C rise at 1.6 A; it needs a new route from the load trunk. A search for that route did not meet its targets: the best 1.5 mm route is 99.6 mm long, 34.1 mΩ for the whole path against 30.9 mΩ on the saved board, and displaces 18 low-current chains; nothing was applied. Building that route with the chains re-routed failed (OSC DS-255, withdrawn), and moving J6 alone toward the −12 V stage (OSC DS-258) has no site: no J6 centre from x = 14 to 72 on y = −4 can be cleared by moving at most four small discharge-cell parts by 3 mm. No inner plane is cut (In2.Cu carries no zone; the In1.Cu ground plane stays whole), and the +12 V whole path improves from 34.0 to 25.4 mΩ. The saved PCB, the contracts, the checker and the cooler are unchanged and the bound records are not re-derived. J6 / J7 remain on the USB edge in the saved board |
| Screw-down mount and case-coupled cooling | Added after the owner ruled (OSC DS-250) that PD20 is turned over, with the plate toward the enclosure and screwed to the host board: `3dp-files/pd20-standoff-screw-down/` and the [case-coupled mode](./cooling.md#case-coupled-mode-option-not-run). The standoff length for the OSC is a placeholder; the thermal path is NOT RUN. The [calculated case-pad load case](./cooling.md#case-coupled-mode-option-not-run-inner-gap-under-the-case-pad-load-calculated-not-measured) finds the inner pad gap leaving its window (open item PD20-CASE-PAD-GAP). Questions 2 and 6 below are answered by that ruling |
| Cooling plate | Unchanged, a separate option that is not adopted here. The rear record covers the board with and without it |
| Electrical design | Unchanged: no PCB, schematic, BOM or contract edit |

[PD20 architecture](../architecture/pd20.md#mounting-envelope-and-rear-height) owns the implemented figures.

## Inputs

| Input | Identity |
| --- | --- |
| OSC requirements P1–P5 | `scripts/stack/studies/mc04_k_replace/pd20-requirements.json` in `zudo-osc-hole-field`, SHA-256 `ffda1894…7ca2`, read at OSC head `4bd84676` |
| OSC brief, section "PD20 changes" | `mc04-k-replace-brief-20261129.md`, Revision 3, SHA-256 `bccec07a…1a1b` |
| Owner rulings | OSC decision rows DS-238 to DS-241 (PD20 mounts inside the OSC case at the left side wall; PD20 may be changed and must stay a general-purpose supply) |
| B20 mechanical contract | `boards/board-b20-draft/mechanical.json` (`d0dacd19…`) |
| Cooler contract | `boards/board-b20-draft/cooling/mechanical.json` (`ed7cce77…`), [PD20 cooling plate](./cooling.md) |
| Corner support | `3dp-files/pd20-corner-support/spec.json` (`afb19978…`) |
| Terminal evidence | `.claude/skills/component-kangnex-wj500v-5-08-2p-c8465/` |

OSC figures quoted below (cut-out, depth under JL, panel frame) are that project's figures. They are not PD20 records.

## The requirements describe an older B20: two of them no longer hold as written

The requirements were pinned to zudo-pd `3a55b4c5`. Since then main gained the front-only B20
(`dec-b20-upper-edge-front-only`, [#337](https://github.com/Takazudo/zudo-pd/issues/337)) and PD20-Cooler-A1
([#336](https://github.com/Takazudo/zudo-pd/issues/336)).

| Item | At `3a55b4c5` (assumed by P1–P5) | At `b74a6292` (this proposal) |
| --- | --- | --- |
| B20 outline | 110 × 85 mm, y 0…85 | **110 × 95 mm**, y −10…85; the upper edge moved 10 mm |
| Upper corner holes | H7 (4, 4), H4 (106, 4) | H7 (4, −6), H4 (106, −6) |
| "The y = 0 edge" of P1 | Probe row, L1, L3, L7 | The edge is now **y = −10**; the probe row is at y = −8.2 |
| Fitted parts on the rear | 26 | 0 |
| Envelope with support bases | 116 × 91 mm | **116 × 101 mm** |
| Rear of B20 | Bare | Floating plate, 109.5 × 94.5 × 3 mm, clamped at H4–H7 by M3 × 10 button-head screws |

In this page "upper edge" means y = −10, which is the edge P1 calls "the y = 0 edge".

## Answers to P1–P5

| # | Requirement | Proposal | State |
| --- | --- | --- | --- |
| P1 | J6 / J7 leave the USB edge for the y or the x = 110 edge | **Upper edge (y = −10)**, in the free right-hand part of the extension strip, wire entries toward −y | Proposed; routing NOT RUN |
| P2 | Nothing stands further out than the receptacle opening | **Flush-base corner support**, a variant of the PD20 corner support. Board and holes unchanged. Opening is 0.5 mm proud (nominal) | Implemented as CAD in the follow-up; print and fit NOT RUN |
| P3 | Envelope ≤ 118 × 93 mm as first written; corrected to ≤ 112 × 97 mm | The first bound cannot be met: the board alone is 110 × 95 mm. The flush support gives 110.5 × 95 mm, inside the corrected bound | Met after the correction |
| P4 | Stated maximum rear height | **6.35 mm nominal** above the B20 rear surface at the four corner screw heads with the cooler; the plate top is at 4.20 mm. Stated maximum 6.6 mm | Recorded in the follow-up; unmeasured |
| P5 | J10 / J11 may stay | **Both stay**, unchanged | No change |

## P1: the upper edge is chosen because the site is empty

### The site

The front-only revision left the right-hand part of the 10 mm strip unused. Proposed nominal placement, both blocks on
F.Cu at rotation 0 (wire entry toward −y, the upper edge):

| Ref | Centre (x, y) | Pins | Body | Courtyard |
| --- | --- | --- | --- | --- |
| J7 | 83.0, −3.5 | J7.1 +5 V at (80.46, −3.5); J7.2 +12 V at (85.54, −3.5) | x 77.92…88.08 | x 76.97…88.43 |
| J6 | 96.0, −3.5 | J6.1 GND at (93.46, −3.5); J6.2 −12 V at (98.54, −3.5) | x 90.92…101.08 | x 89.97…101.43 |

Both bodies span y −9.0…1.0 (entry face 1.0 mm inside the edge) and both courtyards y −9.35…1.35. The 13 mm pitch
between the blocks and the pin assignment are kept. Seen from the wire side, left to right, the order stays
**−12 V, GND, +12 V, +5 V**, as today and as on Board B.

Surveyed on the saved PCB (`03ca5a24…`), inside the union of the two courtyards:

- **0 footprints, 0 track segments on all four copper layers, 0 vias.** Only the GND pours (F.Cu, In1.Cu, B.Cu) and
  the silk legend `P1 LEFT>RIGHT: NC PDOK GND NC` at (92.2, −8.8) are there. The legend has to move.
- Seven GND stitching vias at y = 1.5 (x 79.5…97.5) lie along the rear face of the bodies and can stay.
- Nearest parts: RJ5 (SV5 to B_FB, pads at y 1.67…2.53, 0.32 mm from the courtyard), R65, R64 and Q44. RJ5 sits on
  the +5 V converter's feedback node; it may need a shift of under 1 mm, or the pin row moves to y = −4.0.
- The H4 support pole (Ø7 mm at (106, −6)) starts at x = 102.5, 1.42 mm from the J6 body.
- The nearest switch-node copper is the +5 V stage's B_SW (D2 and L3 pads), about 6.7 mm from the J7.2 pad.

### Why not the x = 110 edge

The least populated window on the x = 110 edge is y 50…74 (J7 at (103, 56), J6 at (103, 69), entries toward +x).

| Criterion | Upper edge, x 77…101 | x = 110 edge, y 50…74 |
| --- | --- | --- |
| Fitted parts inside the courtyards | **0** | 9: U5 (−12 V servo integrator and VIN undervoltage comparator), Q54, C42, Q63, Q40, R60, R61, R69, RCP2 |
| Existing copper inside the courtyards | **0 tracks, 0 vias** | 199 track segments on 21 nets, 28 vias |
| Kind of PCB change | Bounded edit: two footprints, three new trunks, one legend | Re-placement and re-route of the right-hand supervision block. The last scripted insertion there (D12, four 0402 parts near U7) found no route for one net |
| Straight-line FET-to-terminal distance, +12 / +5 / −12 V | 38.6 / 41.1 / 64.0 mm | 45.4 / 21.1 / 51.3 mm |
| Neighbours | +5 V buck stage (U2, D2, L3), B_FB | Precision dividers and the −12 V servo |
| Probe row | Shares the edge; 4.8 mm between the TP5 pad and the J7 courtyard | Untouched |
| Rear cooling plate | New through relief near H4; R1 shrinks | New edge relief; R1 shrinks |

The x = 110 edge has the quieter neighbourhood and the shortest +5 V path. It is not chosen because the board has no
free site there: nine parts and 21 nets must be re-placed in the most congested block of B20, which reopens the
placement lock and every routed report for that block. The upper edge needs no part to move.

**Fallback.** If the layout step cannot route the three trunks to the upper edge within the current and loop checks,
the x = 110 window above is the fallback, as a separate re-placement task.

## Effect on B20 layout and routing

### What moves and what does not

- **Moves:** J6, J7, their four rail labels on F.SilkS and the four mirrored labels on B.SilkS, and the P1 legend text.
- **Does not move:** the outline, H1–H7, J5, J10, J11, the probe row, every converter stage, every other fitted part,
  Board P r3 and the mating transform. The schematic is unchanged: J6.1 GND, J6.2 M12_OUT, J7.1 P5_OUT, J7.2 P12_OUT.
- The vacated left-edge area (x 1…13, y 42…67) holds only the old trunks and 18 GND vias. It stays free; no part is
  moved into it by this proposal.

### Current paths

Today each rail runs FET pair → terminal → J10 → J11 as a chain
(`boards/board-b20-draft/current-check.json`):

| Rail | Today, FET to terminal (routed) | Width | Calculated copper drop at the continuous current | Proposed straight-line distance |
| --- | --- | --- | --- | --- |
| +12 V (Q2 → J7.2) | 68.4 mm | 1.0 mm | 33.6 mΩ, 57 mV at 1.7 A | 38.6 mm |
| +5 V (Q4 → J7.1) | 96.3 mm | 0.6 mm | 78.9 mΩ, 24 mV at 0.3 A | 41.1 mm |
| −12 V (Q6 → J6.2) | 59.6 mm | 1.0 mm | 29.3 mΩ, 47 mV at 1.6 A | 64.0 mm |

The drops are CALCULATED (ρ = 1.72 × 10⁻⁸ Ω·m at 20 °C, 35 µm copper, vias excluded). They lie outside the servo
loop, which senses before the switch pair, so the new trunks should not be longer than today's. Straight-line
distances are not routed lengths.

- **Keep the existing trunks.** The copper from each FET pair to the old terminal position also feeds J10, J11 and the
  +12 / +5 V discharge cell (RX12, RX5, Q51, Q52 at x 3…14, y 71…80). The proposal keeps that copper, joins it where
  the old pads were, and adds one new trunk per rail from the FET pair to the new terminal.
- **New trunk corridors, not yet routed.** M12_OUT already reaches the strip at (49.7, −6.4) on B.Cu at 1.5 mm for
  the −12 V discharge cell; from there to J6.2 the strip carries only F.Cu probe tracks. P12_OUT and P5_OUT must
  cross the converter row, either between the +12 V and +5 V stages (x 66…74, where 16 vias and tracks of 13 nets
  already sit) or down the right margin. In2.Cu is 17.5 µm copper and should not carry a trunk.
- **Ground.** J6.1 lands in the GND pours on three layers. The DC return of the −12 V rail then crosses the plane from
  the upper right to the inverter at the lower left. The IR drop between the terminal and the sense-divider grounds
  is to be calculated in the layout step.
- **Discharge (D2).** The +12 / +5 V discharge loads were placed beside J6 / J7 on purpose: routed copper from the
  terminals adds 3.4 / 0.6 mΩ. From the new terminals that path is longer and each discharge slows by the added
  fraction. The D2 resistance corners and the set-G decks must be re-run. Moving the cell with the terminals is a
  larger change and is an open question below.

### Thermal

- The terminals are not heat sources. Their nearest stage is the +5 V buck (stage loss at most 0.32 W in the desk
  screen). No part with a calculated hot spot (U1, U3, D1, D3, the shunts) is nearer than about 25 mm.
- `thermal-check.json` credits only the populated 110 × 85 mm area, so the strip is not credited copper today.
- New 1.0 mm trunks past the +5 V stage must be checked for rise with `current-check.py`.
- Cooler pads P1 (U1 / D1) and P3 (U3 / D3) and their rear fills are not touched.

### Probe row

The seven contacts P1 and TP3–TP5 keep their positions, order and nets (x 56.19…71.43, y −8.2). The J7 body is a
14 mm tall block whose courtyard starts 4.8 mm to the right of the TP5 pad. A probe fixture must clear it; no fixture
geometry is on record to check against.

### Cooling plate

The terminal tails stand 2.9 mm nominal (3.1 mm maximum) above the rear surface, more than the 1.02–1.20 mm plate
gap. PD20-Cooler-A1 therefore needs a contract revision:

- a new through relief over the four J6 / J7 tails, about x 78…101, y −6…−1, which leaves about 2 mm of plate
  to the H4 stop seat and 3.75 mm to the plate's upper edge;
- relief R1 (x −5…10.3, y 10.5…67.5) reduced to the H1 / H2 screw access.

The plate stiffness near H4, the stop seat and the net plate area all change, so the geometric screen, the
compression model, the assembly checker and the thermal sensitivity table have to be re-run.

## P2: a flush-base corner support makes the receptacle the outermost point

The receptacle opening is at Board P's edge, B20 x = −0.5. Today the 14 × 14 mm support bases reach x = −3, so the
opening is 2.5 mm behind them.

**Proposed part:** a second variant of `3dp-files/pd20-corner-support/`, identical except for the base position.

| Feature | Today's support | Flush-base variant |
| --- | --- | --- |
| Seat height, pole, bore | 18 mm, Ø7 mm, exact 27-vertex aperture, 7.0 mm blind | Unchanged |
| Base | 14 × 14 × 2 mm, centred on the pole | 14 × 14 × 2 mm, **offset 3 mm inboard on both axes**: the pole axis is 4 mm from two adjacent base edges |
| Base against the board | 3 mm beyond both edges | Flush with the board corner |
| Use | Four per board | Four per board, turned in 90° steps; one printed shape serves all four corners |
| Envelope with bases | 116 × 101 mm | 110 × 95 mm (the board outline) |

- Nothing but the receptacle then crosses x = 0: the board edge is at 0, the plate edge at +0.25, the base at 0. The
  opening is **0.5 mm proud, nominal**. Whether the receptacle shell itself stands beyond Board P's edge is not in
  `boards/board-p/mechanical.json`.
- The board, the holes H4–H7, the copper exclusions, the plate holes and the stops do not change. Moving H5 / H7
  inboard or growing Board P's overhang, the two routes named in P2, would reopen the cooler contract or the Board P
  r3 outline and its mating map, and are not proposed.
- **Clearances to check in CAD:** the base top is 16 mm below the component face. The tallest part under any base is
  the J6 terminal (14.2 mm drawing maximum) under the H4 base, 1.8 mm nominal. The pole clearances are unchanged
  (0.275 mm at H5 / Q52).
- **Weak points:** the pole stands 0.5 mm from two base edges, so the R2 root fillet is clipped there. A USB plug
  pushes the board along +x; the supports resist that in adhesive shear, and Board P takes the load through J5 and
  its H1–H3 hardware, whose spacers are not selected. None of this is analysed or tested.

## Standalone use is kept

- Same C8465 terminals, same four rails, same order from the wire side, labels on both faces.
- J10 and J11 stay, with the same pin contract.
- The outline, the holes and Board P r3 are unchanged, so the centred corner support still fits. The flush variant
  is an added printed part; a bench user may use either.
- USB input on the left edge, screw outputs on the upper edge, Eurorack headers on the lower edge: no two cable
  groups share an edge.
- As today, B20 stands component face down, so the terminal screws face the mounting surface. Wires are fitted before
  the board is seated on its supports. This is unchanged and applies in a case as well.

## P4: heights

Above the support's adhesive face, adhesive excluded, nominal 1.20 mm stop (cooler contract, `installed_stack_mm`):

| Level | Height (mm) | Source |
| --- | --- | --- |
| Support base top | 2.0 | Support spec |
| Lowest point of the terminal envelope | 3.8 | 18 − 14.2 (C8465 drawing, 14 ± 0.2 mm body) |
| Board P r3 substrate | 5.3…6.9 | Cooler contract |
| B20 component face / rear surface | 18.0 / 19.6 | Cooler contract |
| Plate | 20.8…23.8 | Cooler contract |
| Washer | 23.8…24.3 | Cooler contract |
| Screw head (four corners) | 24.3…**25.95** | Cooler contract; ISO 7380-1 head height is a standard value with no retained source |

Rear-face heights above the B20 rear surface:

| Case | Maximum | Where |
| --- | --- | --- |
| With PD20-Cooler-A1 | **6.35 mm nominal**; 6.52 mm with the recorded stop, plate and washer tolerances | The four Ø5.7 mm screw heads on Ø7 mm washers at H4–H7 |
| With PD20-Cooler-A1, away from the corners | 4.20 mm | Plate top, over x 0.25…109.75, y −9.75…84.75 |
| Bare board, no plate | 2.9 mm nominal, 3.1 mm maximum for the J6 / J7 tails (drawing tail 4.50 ± 0.20 mm, 1.6 mm board); J5 tails 1.6 mm (3.2 mm tail) | J10 / J11 tail length and the screw head for a plate-less build are **not on record** |

**Proposed recorded maximum: 6.6 mm above the rear surface, 26.2 mm above the adhesive face**, to be written into
`boards/board-b20-draft/mechanical.json` on adoption. No part changes for it.

For the OSC, by its own figures: 28.4 mm is available under JL, so 2.45 mm remains over the screw heads and 4.6 mm
over the plate, not the 8.8 mm its brief assumed for a bare rear. The cooler's thermal screen assumes at least 20 mm of
free air above the plate (`installation_assumptions.upper_free_air_clearance`); that does not hold under JL.

## P3: the first envelope limit could not be met; the corrected one is

| Envelope | Size (mm) | Against 118 × 93 |
| --- | --- | --- |
| Board alone | 110 × 95 | 2 mm over in y |
| Board and receptacle, flush supports (proposed) | 110.5 × 95 | 2 mm over in y |
| Board with today's centred bases | 116 × 101 | 8 mm over in y |

In the OSC panel frame of the requirements file (panel x = B20 x + 1, panel y = 93 − B20 y), the upper edge is at
panel y = 103 and today's base at 106. The stated limit at the wall is y ≤ 96.2 and the cut-out ends at y = 98. The
10 mm strip therefore lies in the area the OSC kept for K and its link L03, and the proposed terminals put their wire
entries on that edge. Flush supports give back 3 mm on each side but cannot remove the strip.

Within PD20 the only way back to 85 mm is to undo the front-only decision of 2026-11-28, which is not proposed.

**Resolved on the OSC side.** The requirement was corrected to an envelope of at most 112 × 97 mm, set in a cut-out
that reaches panel y = 105. The flush-mounted envelope of 110.5 × 95 mm keeps that bound with 1.5 mm and 2.0 mm to
spare. The centred support (116 × 101 mm) does not, so a wall mount inside that bound needs the flush-base part.

## What each change triggers in zudo-pd

| Change | Workflow steps, in order |
| --- | --- |
| Any step | `python3 .claude/skills/component-spec-audit/scripts/validate.py --strict` first; `pnpm circuit:check` before and after |
| J6 / J7 identity | **No new part and no substitution**: the same two C8465. The new-component workflow is not triggered. Route C8465 through `references/inventory.json` and read `component-kangnex-wj500v-5-08-2p-c8465` |
| C8465 owner bundle | `fact-c8465-orientation`, `references/project-contract.json` and `SKILL.md` state "front rotation 90°, entries left" for both Board B and B20. Split that per board (Board B unchanged; B20 rotation 0, entries toward −y), refresh the manifest, then `pnpm circuit:generate`. Never hand-edit the generated record |
| Integration | `circuit-spec-integration`: `int-c8465-output-wiring` stays NEEDS BENCH. Review the rules that depend on terminal position (D2 discharge path, shared rail budget with J10 / J11, ground return); `check_forward_tests.py --strict` |
| Schematic spec | `scripts/schgen/board_b20_spec.py`, `board_b20_components.py` and the generated `.kicad_sch` are **unchanged**: no net or identity changes. The regeneration gate must show no drift |
| Decision record | New entry in `scripts/schgen/decisions.json`. It supersedes the J6 / J7 clause of `dec-b20-upper-edge-front-only` ("J6, J7 … do not move"; "the +12 / +5 V cluster stays beside J6 / J7") |
| B20 mechanical contract | `boards/board-b20-draft/mechanical.json` first: `terminal_blocks` (orientation, entry direction, placements, rail labels), the legend position, the rear envelope of P4. `verify-mechanics.py` today requires B20's rail labels to equal Board B's contract; that check becomes B20's own |
| B20 PCB | Bounded native edit on the pinned KiCad 10.0.6, as for #337: `build-draft.py` (fixed hardware), `finish_details.py` (label coordinates), `route.py` (trunks), `placement-lock.json` (J6 / J7 only). Then two byte-identical refills (`finalize_refill.py`), DRC with schematic parity, a semantic change-boundary comparison against `03ca5a24…`, and `verify-mechanics.py` |
| Desk reports | Re-derive from the saved copper: report-input receipt, `loop-check`, `current-check`, `thermal-check`, the power reports and `power-layout-b20.json` with the polygon-connectivity and ground-stitch checks, routing-report, legend review. Re-run the D2 resistance corners and the set-G decks |
| Cooler | Contract `boards/board-b20-draft/cooling/mechanical.json` first (a new revision after A1: reliefs, net area). Then `scripts/pcb/pd20-cooler/`: `generate-cooler-cad.py --check`, geometric screen, compression sensitivity, `check-cooler-assembly.py`, drawings and `run-native-acceptance.sh`; update [PD20 cooling plate](./cooling.md) |
| Flush corner support | `3dp-files/pd20-corner-support/`: spec and generator variant, `generate.py --check`, mesh check; add it to the cooler assembly checker's support inputs. It is a printed part with no inventory line, so no component record |
| Assembly evidence | `uv run scripts/pcb/verify-step-datums.py` before native STEP review; pair assembly preview (`assembly-preview.py --board-p board-p`); rebind the PD preview data |
| Order package | A new package from the exact final revision. `pd20-cooler-a1-review-20261130` stays as history and no longer describes the current B20 |
| Documentation on adoption | `architecture/pd20.md`, `architecture/board-contract.md` (PD20 boundary), `pd20/index.mdx`, `pd20/cooling.md`, `project/current-state.md`, `architecture/release-readiness.md` if a gate changes, `manufacturing/prototype-order-readiness.md`, `circuit/DOCUMENTATION_MAP.md`; then `pnpm check`, `pnpm build`, `pnpm check:site`, `pnpm b4push` |

Board P r3, PD15 Board B, P15 and the PD15 cooler are not touched by any step.

## What stays NOT RUN

| Item | State |
| --- | --- |
| Any edit to the B20 PCB, spec, contracts, cooler CAD or printed parts | NOT RUN: this page is the design step |
| Routing of the three new trunks and their GND return | NOT RUN; feasibility is not established |
| Native DRC, parity, refill and change-boundary checks for the moved terminals | NOT RUN |
| Loop, current, thermal, power-layout and ground reports for the new copper | NOT RUN |
| D2 discharge corners and decks with the new terminal position | NOT RUN |
| Noise coupled from the +5 V stage or B_FB to the terminals and their wiring | NOT RUN; needs a bench measurement |
| Cooler revision: reliefs, stiffness, compression, assembly clearance, plate temperature | NOT RUN |
| Flush support: CAD, mesh check, print, adhesion, strength under plug forces | NOT RUN |
| Receptacle shell position against Board P's edge; H1–H3 spacer selection | NOT ON RECORD |
| Rear height table for J10 / J11 tails and for a plate-less screw | NOT ON RECORD |
| Probe-fixture clearance to J7 | NOT RUN; no fixture geometry on record |
| Fit, wiring access and temperature inside the OSC case | NOT RUN; OSC-side, and the envelope of P3 is open |
| PD20 NVM binary, T1–T8, order, fabrication | Unchanged: NOT RUN, nothing ordered |

## Open questions for the owner

1. **P3.** Answered in the follow-up: the OSC cut-out grew and the bound is now 112 × 97 mm. Wire room beyond the
   upper edge still depends on question 3.
2. **Cooler in the OSC.** The plate and its screw heads take 6.35 mm of the 8.8 mm the OSC counted on, and the plate
   was screened for 20 mm of free air. Is the plate fitted in the OSC, left out there, or coupled to the case instead?
3. **Edge.** Is the upper-edge site accepted, with the terminals beside the +5 V stage until noise is measured, and
   the x = 110 window as fallback?
4. **Pin order.** Keep −12 V, GND, +12 V, +5 V from the wire side, or let the layout step swap J6 and J7 if that
   removes a trunk crossing?
5. **Discharge cell.** Leave the +12 / +5 V discharge loads at the lower left (slower discharge by the added copper)
   or move them with the terminals?
6. **Support.** Does the flush-base variant replace the centred support for PD20, or are both kept? Is an
   adhesive-only mount acceptable inside a case, or is a screw-down foot wanted?
7. **Order timing.** `pd20-cooler-a1-review-20261130` is prepared and not ordered. Is it ordered first as a bench
   prototype, or held for this revision?

## Prototype order disposition, 2026-12-02

The OSC decision ledger records the script-applied DS-267 board at PD commit
`4d341f0f` in DS-268. It retains candidate status. Its −12 V path is 37.8 mΩ
(60.6 mV at 1.6 A), below the 40 mΩ ceiling and above the 35 mΩ target.
Bench ripple at J6 remains open. The cooler relief and its narrow web, checker
rule, and the board-bound electrical and mechanical records still require
review before adopting the relocated terminals. The case-floor fixing and
kit stop are CAD options. Fit, clamp loading and the thermal path await
physical work. [OSC decision ledger, DS-268](https://github.com/Takazudo/zudo-osc-hole-field/blob/5efa19c6becb586a7735166f89c631108fd50ac0/circuit/orchestration/campaigns/osc-stack-20261114/decisions.md)

For the current prototype use the Cooler-A1 package
`manufacturing/releases/pd20-cooler-a1-review-20261130/` with Board P r3
`3cc1affe…` and B20 `03ca5a24…`. Changing to the case layout requires an
adoption decision and a newly verified manufacturing package for that revision.
