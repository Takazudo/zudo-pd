# B20 −12 V route candidate (CANDIDATE, 2026-11-30, OSC DS-267)

**Status: CANDIDATE, NOT THE SAVED B20.** The saved board stays `boards/board-b20-draft/` and is not changed. This board
is an unvalidated draft; nothing here is electrical, thermal, supplier or order acceptance, and nothing is ordered.
The route was applied **by script**, not in the GUI. Every figure below is calculated or a DRC result; nothing is measured.

## The two boards in this folder

| File | What it is | SHA-256 |
| --- | --- | --- |
| `board-b20-draft.kicad_pcb` | **The candidate board.** The J6 / J7 move candidate with the −12 V feed to J6.2 routed (DS-267) | `938f48d6f7b27b18f0bcb02474743495232a497f688c5d751398c232265f1f61` |
| `cu-start-unrouted.kicad_pcb` | **The unrouted start board**, for the optional GUI reproduction only. J6.2 is unrouted; a guide drawing of the route is on User.1 (74 items, group `M12_HAND_ROUTE_GUIDE`) | `c1046e0c38dd11f9b4b8a0320b9cebbe15ba4291a4b0a647ac65c16af5b3cebf` |

- Each board has its own project: `board-b20-draft.kicad_pro` / `.kicad_sch` and `cu-start-unrouted.kicad_pro` /
  `.kicad_sch`. The two `.kicad_pro` files are identical and so are the two `.kicad_sch` files; they are copies under
  the name KiCad needs.
- The candidate board is the start board with the plan applied (`tooling/apply_plan.py`), the guide drawing removed,
  and zones refilled twice by the pinned KiCad 10.0.6 (`scripts/pcb/board-b20/finalize_refill.py`).
- The project file differs from the saved one only by its predefined sizes: track widths 0.2, 0.25, 1.5 and 4.2 mm and
  the via 0.8 / 0.3 mm. Design rules are unchanged. 3.0 mm is not listed: on In2.Cu (17.5 µm) it rises 16.5 °C at 2.0 A.

## The route

From J6 pad 2 to the existing M12_OUT via at (59.4, 48.0), one of the three trunk vias beside Q6:

| Part | Layer | Width | Length | From → to |
| --- | --- | --- | --- | --- |
| S1 | In2.Cu | 4.2 mm | 48.8 mm | J6 pad 2 → along the upper edge → (51.7, −1.8) |
| G1 | In2.Cu ↔ B.Cu | four vias 0.8 / 0.3 mm, 0.9 mm pitch | | (50.8 – 51.7, −2.7 – −1.8) |
| S2 | B.Cu | 1.5 mm | 42.2 mm | (50.8, −1.8) → down the left of the +12 V buck → (41.6, 30.6) |
| G2 | B.Cu ↔ F.Cu | four vias | | (40.7 – 41.6, 30.6 – 31.5) |
| S3 | F.Cu | 1.5 mm | 9.2 mm | (41.6, 30.6) → (42.5, 38.5) |
| G3 | F.Cu ↔ B.Cu | four vias | | (42.5 – 43.4, 38.5 – 39.4) |
| S4 | B.Cu | 1.5 mm | 22.1 mm | (42.5, 38.5) → (59.4, 48.0) |

- **The old 1.0 mm B.Cu branch is removed** (three segments, 11.1 mm, from the Q6 via group to the via group at
  (51.6, 39.6)). It closed a loop in parallel with S4. What stays: the F.Cu trunk west of G3, which feeds J10 and J11,
  and its 9 mm piece from G3 to (51.6, 39.6), now a stub to the discharge cell. J10 and J11 are now fed through S4 and G3.
- Four thin nets are re-drawn. TRK5, TRK12, EN_E, RAMP_P5, SV5, REF25, SV12, VIN and M12_DG are not touched.

| Net | Track length before → after (mm) | Added | Vias new / removed |
| --- | --- | --- | --- |
| EN_N | 310.93 → 315.25 | +4.3 mm | 3 / 1 |
| FAULT_N | 308.63 → 317.60 | +9.0 mm | 1 / 1 |
| PDOK | 109.73 → 115.99 | +6.3 mm | 2 / 0 |
| P5_SUP | 355.68 → 381.20 | +25.5 mm | 5 / 0 |

Every point is in `waypoints.json`.

## Returned-board checks on the candidate board (`checks/`)

| Check | Result | Limit (DS-263 / DS-267, ASSUMED) |
| --- | --- | --- |
| Two refills, DRC, parity (`drc-candidate.json`, `checks/finalize-receipt.json`) | byte-identical second refill; 0 errors, 4 warnings (`lib_footprint_mismatch` J6, J7, J10, J11, as on the saved board), 0 unconnected, 0 parity | no new finding: met |
| Change boundary (`checks/change-boundary.json`) | only M12_OUT, EN_N, FAULT_N, PDOK, P5_SUP differ from the start board; no part moved; 12 zones | met |
| Whole path Q6.9 → J6.2 (`checks/rail-path-review.json`) | **37.8 mΩ, 60.6 mV** at 1.6 A, 124.4 mm, one path | ceiling 40 mΩ / 64 mV: met. **Target 35 mΩ: missed** (recorded in DS-267) |
| Whole path Q6.9 → J10.1 | 57.0 mΩ, 91.2 mV (59.4 mΩ, 95.0 mV before) | none set |
| Worst rise at 2.0 A | 9.5 °C (S1, In2.Cu 4.2 mm); 6.7 °C on 2.1 mm of existing 1.0 mm F.Cu at Q6; 1.5 mm sections 3.4 °C; via groups 0.8 – 1.5 °C | 10 °C: met |
| Loop check (`checks/loop-check.json`) | exit 0; stages and sense pairs equal to the J6 / J7 candidate | |
| Current check (`checks/current-check.json`) | exit 0; the Q6.9 → J6.2 row goes from 0.8 mm narrowest, 9.6 °C and 18.5 °C at its vias, to 1.0 mm, 6.7 °C and 1.5 °C (2.0 A) | |
| Thermal check (`checks/thermal-check.json`) | exit 0; cases equal to the J6 / J7 candidate (its model has no track loss) | |
| Layout review (`checks/layout-review.json`) | no finding; In1.Cu GND one piece, 9211.2 → 9186.1 mm², longest lost region 2.4 mm; no track on In1.Cu; In1.Cu cover of the three hot loops unchanged (95 %, 96 %, 81 %); nothing new inside a hot-loop box | no slot: met |

- **The path figure is 37.8 mΩ / 60.6 mV, not the 37.3 mΩ / 59.8 mV that DS-267 names.** The earlier figure was the review
  tool walking the new copper with one old segment left out. That walk entered S4 through the 1.8 mm stub of the old
  branch at (58.1, 46.2). The stub is part of the loop and is removed with it. The walk now enters S4 at the via
  (59.4, 48.0), 1.8 mm further.
- The layout review places 5.7 mm of S4 on B.Cu inside the hull of the −12 V inverter stage (the part under L5). It is
  outside the hot-loop box.

## DS-267 items

**1. G3 stays where it is; no other opening under the trunk is near a switch pad.**

- One try to move G3 (`tooling/g3_scan.py`, `checks/g3-scan.json`): with the first via kept at (42.5, 38.5) there is one
  free cluster for a second via and no set of three; the whole group moved back along S3 has no position (67 places
  tested). Moved 0.9 mm up, the group shorts to REF25 (R29 pad 1), EN_E on In2.Cu and P12_OUT on B.Cu.
- G3's four openings are 2.13, 2.26, 1.23 and 1.42 mm from the C_SW pad of L5 (0.6 mm opening radius). By the saved fill
  the joined opening is 1.18 mm from the pad.
- Under the trunk there are six In1.Cu openings (`checks/trunk-plane-cover.json`). Only G3's is within 2.0 mm of a
  switch pad. The next nearest is 6.6 mm (G1 to D1 pad 1, A_SW). There is none under S2 beside L7.
- Recorded compromise, unchanged: S4 on B.Cu passes under L5; S2 on B.Cu passes 0.2 mm in plan from the SUP_SW pad of
  L7; the In1.Cu plane lies between.

**2. P5_SUP: added drop 0.46 mV at the stated load; L2 pad 1 is the filtered side; the via beside J5 stays.**

- The re-drawn 0.2 mm segment feeds the supply pins of U4, U5, U6, U7, U8, U15, U16 (OPA2187), U10 (REF5025), U11, U12
  (INA301A3-Q1), the sources of Q24 and Q34, R73 and C35 (`tooling/branch_pads.py`, pinned pcbnew connectivity).
- Stated DC load **5.2 mA**: maximum quiescent currents over temperature (14 amplifiers × 150 µA, 1.2 mA, 2 × 700 µA)
  plus 0.5 mA in R73. Not summed: currents through Q24 and Q34, op-amp output currents and the REF25 load.
- Added resistance 89.3 mΩ (83.5 mΩ track, 5.8 mΩ for five vias). **Added drop 0.46 mV.** It reaches 5 mV at 56 mA.
- The quiescent currents were read from the three TI datasheets already registered in the owner bundles (hashes
  match; now stored in `circuit-dev-resources`). They are not added as facts to the bundles.
- **L2 pad 1 (P12_RAW) is not the switch node.** In `scripts/schgen/board_b20_spec.py`, `buck()` puts the buck inductor
  between `A_SW` and `P12_RAW`, the two 10 µF output capacitors on `P12_RAW`, and the filter inductor between `P12_RAW`
  and `P12_PRE`. On the board L1 is A_SW – P12_RAW and L2 is P12_RAW – P12_PRE (`build-draft.py` names L2 as the filter
  inductor). The 3.0 mm rule does not apply to P5_SUP.
- One try to move the via at (38.5, 19.9) (`tooling/via_scan.py`, `checks/p5sup-via-scan.json`): 94 via positions near
  J5 are clear of copper with an opening separate from the J5 holes; none can be reached from both sides. The via
  stays. Its opening joins that of J5 pads 1 and 2 (3.0 × 4.6 mm with the pads). Accepted and recorded.

**3. Old branch removed**: see "The route" and the path figure above.

**4. Candidate board stored and checked**: see the two tables above.

**5. `CU-PROMPT.md` is an optional reproduction, NOT RUN.** It starts from `cu-start-unrouted.kicad_pro` and lists the same
edits (17 deletions, the four thin nets, 19 trunk steps). No GUI session exists here. Its key presses are KiCad
default hotkeys written from memory and are not tried.

## Open

- **Bench ripple at J6** (DS-267): NOT RUN. Coupling from L5 and L7 into the −12 V output is not established by geometry.
- The 35 mΩ target is missed.
- Every limit above is ASSUMED. Nothing is adopted; `boards/board-b20-draft/`, its contracts and bound records are unchanged.

## Design rules in use

The rules are in the `.kicad_pro` (there is no `.kicad_dru` file): clearance 0.20 mm, copper to edge 0.30 mm, hole
clearance 0.25 mm, hole to hole 0.25 mm, minimum track 0.20 mm, via 0.80 / 0.30 mm.

## DRC of the start board (`drc-cu-start.json`)

0 errors, the same 4 warnings, 1 unconnected (RMA1 pad 1 ↔ J6 pad 2, M12_OUT: the route), 0 parity. Its copper equals the
J6 / J7 candidate less the two strip tracks.

## Files

| File | Use |
| --- | --- |
| `board-b20-draft.kicad_pro`, `.kicad_pcb`, `.kicad_sch` | The candidate board. Open the `.kicad_pro` in KiCad 10.0.6 |
| `cu-start-unrouted.kicad_pro`, `.kicad_pcb`, `.kicad_sch` | The unrouted start board for the optional GUI reproduction |
| `fp-lib-table`, `sym-lib-table` | Library paths, relative to the repository (`../../`). In a copy outside the repository the footprint-library check reports missing libraries instead of the four warnings |
| `drc-candidate.json`, `drc-cu-start.json` | DRC reports of the two boards |
| `waypoints.json` | The route (sections, via groups, per-net deletions and paths), the check figures and the search record |
| `checks/` | Finalize receipt, change boundary, rail-path review, loop / current / thermal reports with their input receipt, layout review, In1.Cu checks, switch-node distances, the G3 and P5_SUP tries, the P5_SUP branch load |
| `CU-PROMPT.md` | Optional GUI reproduction, NOT RUN |
| `tooling/` | `make_package.py` + `guide.json` (start board), `build_plan.py` → `operator-plan.json` and `plan.json`, `apply_plan.py`, `change_boundary.py`, `plane_check.py`, `trunk_plane_cover.py`, `near_sw.py`, `g3_scan.py`, `via_scan.py`, `branch_pads.py`, `drc-check.sh`, `dump_geometry.py`; `search/` holds the trunk and hop searches with their configuration and raw results. `review_rails.py`, `review_planes.py`, `dump_t.py` and `dump_fill.py` are in `manufacturing/verification/pd20-b20-terminal-move-20261130/tooling/` |
