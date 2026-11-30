# B20 −12 V hand-route package (CANDIDATE, 2026-11-30, OSC DS-263)

**Status: CANDIDATE, NOT THE SAVED B20.** This folder is a working copy for routing one net. The saved board stays
`boards/board-b20-draft/` and is not changed. This board is an unvalidated draft; nothing here is electrical, thermal,
supplier or order acceptance, and nothing is ordered. **No route has been made in the GUI.** The plan below passed a
script check on a copy; that is a paper result.

## What the board is

- The J6 / J7 move candidate (`manufacturing/verification/pd20-b20-terminal-move-20261130/`): J7 at (81.0, −4.0) with its
  +12 V and +5 V routes, J6 at (94.0, −4.0).
- The candidate's −12 V strip branch from the discharge cell to J6.2 is removed (two B.Cu tracks). **J6.2 is unrouted.**
- A reference drawing of the plan on layer **User.1**, 74 items in one group named `M12_HAND_ROUTE_GUIDE`. Select the group
  and delete it to remove the drawing. User.1 is not a copper or DRC layer.
- PCB SHA-256 as delivered: `c1046e0c38dd11f9b4b8a0320b9cebbe15ba4291a4b0a647ac65c16af5b3cebf`.
- The project file differs from the saved one only by its predefined sizes: track widths 0.2, 0.25, 1.5 and **4.2 mm**,
  and the via 0.8 / 0.3 mm. No setup dialog is needed. Design rules are unchanged.
- **3.0 mm is not in the list on purpose.** DS-263 allows an In2.Cu track from 3.0 mm. The stack-up in the board file is
  35 µm outer and 17.5 µm inner copper; at 3.0 mm an In2.Cu track rises 16.5 °C at 2.0 A, which breaks the 10 °C limit.
  4.07 mm is needed; the plan uses 4.2 mm (9.5 °C).

The ratsnest line from J6.2 goes to RMA1 pad 1 at (97.2, 18.3), the nearest −12 V copper. **Do not route there:** RMA1 is
a sense resistor on a 0.2 mm track. The route ends on the trunk via at (59.4, 48.0) beside Q6; the guide marks it.

## The plan (DS-263 script re-search)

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

There is one In2.Cu section (DS-263 allows two) and no In1.Cu copper. Existing In2.Cu copper stays, ARM_GND included.

Four thin nets are in the way and are re-drawn. TRK5, TRK12, EN_E, RAMP_P5, SV5, REF25, SV12, VIN and M12_DG are **not
touched**.

| Net | Track length before → after (mm) | Added | Vias new / removed | Note |
| --- | --- | --- | --- | --- |
| EN_N | 310.93 → 315.25 | +4.3 mm | 3 / 1 | |
| FAULT_N | 308.63 → 317.60 | +9.0 mm | 1 / 1 | |
| PDOK | 109.73 → 115.99 | +6.3 mm | 2 / 0 | |
| P5_SUP | 355.68 → 381.20 | **+25.5 mm** | **5 / 0** | over the "15 mm or two vias" reporting line of the earlier rule; a 0.2 mm branch, about 80 mΩ more track resistance (calculated, vias not counted) |

Every point is in `waypoints.json` and in `CU-PROMPT.md`.

## Paper check of the plan (`paper-check/`)

The plan was applied to a copy of the package board by `tooling/apply_plan.py`, refilled twice (byte-identical) and
checked with the pinned KiCad 10.0.6. The copy is not stored (SHA-256 `56415b66…f2ba`).

| Check | Result | Limit (DS-263, ASSUMED) |
| --- | --- | --- |
| DRC, zones refilled, parity on | 0 errors, the same 4 warnings, 0 unconnected, 0 parity | no new finding |
| Whole path Q6.9 → J6.2, new copper alone | **37.3 mΩ, 59.8 mV** at 1.6 A, 122.6 mm | ceiling 40 mΩ / 64 mV: met. Target 35 mΩ: **not met** |
| Same, as the review tool walks the finished board | 40.2 mΩ, 64.4 mV | see below |
| Both branches in parallel (hand estimate) | about 34.1 mΩ, 54.6 mV | |
| Worst rise at 2.0 A | **9.5 °C** (S1, In2.Cu 4.2 mm); 1.5 mm outer 3.4 °C; via groups 0.8 °C | 10 °C: met |
| Layer changes | three, each through four 0.8 / 0.3 mm vias | four or more: met |
| Hot-loop boxes | nothing inside | met |
| In1.Cu ground plane | stays one piece, 9211.2 → 9186.1 mm²; no track on In1.Cu | no slot: met, see below |
| Parts moved | none | met |
| TRK5, TRK12, EN_E, RAMP_P5 | unchanged | met |

- **The 40.2 mΩ figure is not the resistance of the connection.** `review_rails.py` walks one widest path. On the
  finished board it takes the existing 1.0 mm trunk branch (B.Cu 11.1 mm, two vias, F.Cu 10.1 mm), which meets the new
  F.Cu section near (42.5, 38.2) and lies in parallel with S4. The 37.3 mΩ figure is the same tool with that one old
  segment left out of its input.
- **In1.Cu openings.** Each via group opens about 2.1 × 2.1 mm. One P5_SUP via at (38.5, 19.9) stands beside existing
  through-hole pads of J5; with them the opening is 3.0 × 4.6 mm. The openings are rebuilt from pad and via sizes,
  because the saved fill has no hole list.

## Open for review: the route passes two inductors (`paper-check/switch-node-distance.json`)

DS-263 limits the trunk by the three hot-loop boxes only, and it keeps to them. Outside the boxes:

- **S4 on B.Cu passes under L5**, the inductor of the −12 V inverter (on F.Cu), 1.15 mm in plan from its C_SW pad.
  Via group G3 is 1.08 mm from that pad on F.Cu.
- **S2 on B.Cu passes 0.2 mm in plan from the SUP_SW pad of L7** (on F.Cu).
- The In1.Cu ground plane lies between B.Cu and both inductors.
- P5_SUP runs 1.0 mm from the P12_RAW pad of L2 on F.Cu.
- The search kept 1.0 mm from switch-node copper on the same layer; at 1.5 mm it found no route.

Coupling into the −12 V output is not established by geometry. It needs a decision or a bench measurement. NOT RUN.

## What else the search tried

| Case | Result |
| --- | --- |
| In2.Cu 3.0 mm through the centre | 86 mm, crosses no limited net; 16.5 °C at 2.0 A: fails |
| In2.Cu 4.2 mm through the centre, two sections | passes DRC, but runs over the discharge-cell feed (1.0 mm In2.Cu behind one via at (58.7, 33.65)) and puts load current through it: rejected |
| Same, feed kept apart | no route |
| B.Cu / F.Cu only, 1.5 mm | crosses TRK12, TRK5, EN_E and RAMP_P5, as in the DS-261 search |
| West of the +12 V buck, one In2.Cu section along the upper edge | **this plan** |

All of it is CALCULATED on a 0.1 mm grid. "No route" is a search result, not a proof.

## How the route is meant to be done

`CU-PROMPT.md` is the step-by-step script for a computer-use agent in the KiCad GUI: delete 12 thin-net segments and two
vias, re-draw the four thin nets, draw the four sections and three via groups, refill, DRC. A layer is selected only
while no track is being drawn; a via is placed with the V key at the end of a piece. The script uses a 0.1 mm grid and
"Walk around" mode, because nothing may be pushed. **The script has not been run in a GUI** (NOT RUN: no GUI
session exists here). Its key presses are KiCad default hotkeys written from memory and are not tried.

## Design rules in use

The rules are in `board-b20-draft.kicad_pro` (there is no `.kicad_dru` file): clearance 0.20 mm, copper to edge 0.30 mm,
hole clearance 0.25 mm, hole to hole 0.25 mm, minimum track 0.20 mm, via 0.80 / 0.30 mm. Do not change them.

## DRC as delivered (`drc-as-delivered.json`, pinned KiCad 10.0.6, zones refilled, schematic parity on)

| Item | Count | Detail |
| --- | --- | --- |
| Errors | 0 | |
| Warnings | 4 | `lib_footprint_mismatch` on J6, J7, J10, J11 (reviewed, silk only; present on the saved board too) |
| Unconnected | 1 | RMA1 pad 1 ↔ J6 pad 2, net M12_OUT: the route to be made |
| Schematic parity | 0 | |

A second refill leaves the board byte-identical. The copper equals the J6 / J7 candidate less the two strip tracks.

## Handing back

Save the board in place (same file name, this folder) and tell us. Do not rename, do not export. If the folder was
downloaded, send back `board-b20-draft.kicad_pcb` only.

Agents then run, on the returned board: two byte-identical refills with DRC and schematic parity through the pinned
KiCad image (`scripts/pcb/board-b20/finalize_refill.py`); a change-boundary comparison against this delivered board
(only M12_OUT, EN_N, FAULT_N, PDOK and P5_SUP may differ; no part moves); the loop, current and thermal checks and the
whole-path rail review; and the layout review of planes, hot loops and the control nets. Until those pass the board
stays a candidate.

## Files

| File | Use |
| --- | --- |
| `board-b20-draft.kicad_pro`, `.kicad_pcb`, `.kicad_sch`, `fp-lib-table`, `sym-lib-table` | Open the `.kicad_pro` in KiCad 10.0.6. Library paths are relative to the repository (`../../`); in a copy outside the repository the footprint-library check reports missing libraries instead of the four warnings |
| `CU-PROMPT.md` | Step-by-step operator script for a computer-use agent |
| `waypoints.json` | The plan (sections, via groups, per-net deletions and paths), the paper-check figures and the search record |
| `drc-as-delivered.json` | DRC report of the delivered board |
| `paper-check/` | DRC of the copy with the plan applied, the two rail reviews, the In1.Cu check, the switch-node distances |
| `tooling/` | `make_package.py` + `guide.json` (this board), `build_plan.py` → `operator-plan.json` and `plan.json`, `apply_plan.py`, `drc-check.sh`, `plane_check.py`, `near_sw.py`, `dump_geometry.py`; `search/` holds the trunk and hop searches with their configuration and raw results. `review_rails.py` and `dump_fill.py` are in `manufacturing/verification/pd20-b20-terminal-move-20261130/tooling/` |
