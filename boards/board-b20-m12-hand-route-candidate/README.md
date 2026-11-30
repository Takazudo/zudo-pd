# B20 −12 V hand-route package (CANDIDATE, 2026-11-30)

**Status: CANDIDATE, NOT THE SAVED B20.** This folder is a working copy for routing one net. The saved board stays
`boards/board-b20-draft/` and is not changed. This board is an unvalidated draft; nothing here is electrical, thermal,
supplier or order acceptance, and nothing is ordered.

## What the board is

- The J6 / J7 move candidate (`manufacturing/verification/pd20-b20-terminal-move-20261130/`): J7 at (81.0, −4.0) with its
  +12 V and +5 V routes, J6 at (94.0, −4.0).
- The candidate's −12 V strip branch from the discharge cell to J6.2 is removed (two B.Cu tracks). **J6.2 is unrouted.**
- A reference drawing on layer **User.1**, all in one group named `M12_HAND_ROUTE_GUIDE`. Select the group and delete it to
  remove the drawing. User.1 is not a copper or DRC layer.
- PCB SHA-256 as delivered: `cc9574df5d45d7ccd55a1b9a6396afd06cf21af6eb3129331713f8b7582961dc`.
- The project file differs from the saved one only by three predefined track widths (0.2, 0.25 and 1.5 mm) and one
  predefined via (0.8 / 0.3 mm), so that no setup dialog is needed. Design rules are unchanged.

The ratsnest line from J6.2 goes to RMA1 pad 1 at (97.2, 18.3), the nearest −12 V copper. **Do not route there:** RMA1 is
a sense resistor on a 0.2 mm track. The load route must reach the trunk via group at (58.2, 48.0); the guide marks it.

## The job

Route net `M12_OUT` from J6 pad 2 at (96.54, −4.0) to the −12 V trunk: the existing 1.0 mm B.Cu stub that ends at
(59.4, 48.0) and joins the three-via group at (58.2, 48.0) beside Q6.

| Target | Limit |
| --- | --- |
| Width | 1.5 mm or more on outer copper preferred |
| Whole path Q6.9 → J6.2 | at most 35 mΩ / 56 mV at 1.6 A. At 1.5 mm on B.Cu that is about 102 mm of new track |
| Rise | at most 10 °C at 2.0 A (1.5 mm outer copper: 3.4 °C) |
| Layer changes | none preferred; any change through at least two vias |
| Hot loops | no track or via inside the three KEEP CLEAR boxes drawn on User.1 |
| Inner plane | no new slot in the In1.Cu ground plane; In2.Cu carries no plane |
| SV5, TRK5, TRK12, EN_E, REF25, SV12 | kept, or grown by at most 25 % or 10 mm, whichever is larger |
| Discharge cell | nothing removed or disconnected; no load current through its feed |
| Parts | no part moves |

## What the search found (`waypoints.json`)

- **A 1.5 mm B.Cu path of 99.6 mm** round the right-hand side: estimated 34.1 mΩ / 54.5 mV for the whole path, 3.4 °C at
  2.0 A, no layer change, clear of the three boxes. Its centre line is drawn on User.1 and its 36 corners are in
  `waypoints.json` and `CU-PROMPT.md`. It clears every via and pad. The straight line (67 mm) is drawn too; no 1.5 mm
  path follows it.
- **No complete plan inside the limits.** The path crosses the B.Cu tracks of 15 thin nets (17 chains). Each has to hop
  to another layer under it. Two searches were run: whole chains re-routed with all crossed chains lifted
  (`displaced_chains`), and local hops with every other track left in place (`hop_search`).

| Limit | Best plan | Short by |
| --- | --- | --- |
| TRK12 segment (86.0, 48.0) – (80.0, 47.7): at most 16.0 mm | no hop with other copper in place; 56.6 mm, 3 vias, with the crossed chains lifted | 40.6 mm |
| EN_E run at X 63.8 and its stub: connected, at most +10 mm | stub and lower run join on B.Cu (7.8 mm); no route across the path to the via at (64.0, 42.0) | not connected |
| TRK5 segment (75.0, 50.0) – (75.2, 56.6): at most 16.6 mm | 20.5 mm (25.5 mm with one via as a local hop) | 3.9 mm |
| TRK12 run (74.3, 57.1) – (88.4, 49.9): at most 41.2 mm | 31.4 mm with the crossed chains lifted; 67.1 mm as a local hop | met only in the first search |
| SV5: at most 67.0 mm | 56.9 mm as a local hop, 2 vias | met |

- The path cannot avoid these nets (`trunk_probes`): with the TRK12 segment or the EN_E run kept in place there is no
  1.5 mm route at all; going round TRK5 needs 136.3 mm, about 46 mΩ.
- Local hops inside 15 mm of growth were found for SV5, EN_N, M12_G, MABS and P5_SH. None for FAULT_N, P5_DRV,
  RAMP_P5 (two chains) and VIN; LVL12, P5_SUP and RAMP_RST only with 40 to 57 mm more track.
- All of this is CALCULATED on a 0.1 mm grid without zones. No hop has been through DRC. "Not found" is a search
  result, not a proof.

## How the route is meant to be done

`CU-PROMPT.md` is the step-by-step script for a computer-use agent in the KiCad GUI: the three limited nets first as
gates, then the other hops, then the 1.5 mm track, then refill and DRC. With the limits as they stand, the expected
outcome is a stop at the first gate (TRK12) with a report. The script uses a 0.1 mm grid, because the corners lie on
one, and "Walk around" mode, because nothing may be pushed.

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

A second refill leaves the board byte-identical.

## Handing back

Save the board in place (same file name, this folder) and tell us. Do not rename, do not export. If the folder was
downloaded, send back `board-b20-draft.kicad_pcb` only.

Agents then run, on the returned board: two byte-identical refills with DRC and schematic parity through the pinned
KiCad image (`scripts/pcb/board-b20/finalize_refill.py`); a change-boundary comparison against this delivered board
(only M12_OUT and the listed thin nets may differ; no part moves); the loop, current and thermal checks and the
whole-path rail review; and the layout review of planes, hot loops and the control nets. Until those pass the board
stays a candidate.

## Files

| File | Use |
| --- | --- |
| `board-b20-draft.kicad_pro`, `.kicad_pcb`, `.kicad_sch`, `fp-lib-table`, `sym-lib-table` | Open the `.kicad_pro` in KiCad 10.0.6. Library paths are relative to the repository (`../../`); in a copy outside the repository the footprint-library check reports missing libraries instead of the four warnings |
| `CU-PROMPT.md` | Step-by-step operator script for a computer-use agent |
| `waypoints.json` | Path corners, both searches per chain, the path probes and the limits the best plan breaks |
| `drc-as-delivered.json` | DRC report of the delivered board |
| `tooling/` | How the package was made: `make_package.py`, `guide.json`, the chain search and its plan, `hops.py` with the board geometry it read |
