# Operator script: route the B20 −12 V feed in KiCad 10 (CU-PROMPT)

You operate the KiCad 10.0.6 PCB editor through its GUI. Follow this script in order. Edit nothing it does not name.

## Read this first

- The job is one new 1.5 mm track of net **M12_OUT** on **B.Cu**, from **J6 pad 2** to the −12 V trunk beside Q6.
- 15 thin nets cross its path on B.Cu. Each one has to hop to another layer under the new track **before** the new track
  is drawn.
- **The automatic search did not find a complete plan inside the limits.** Three nets (TRK12, EN_E, TRK5) have no known
  hop inside their length limit. They come first, as gates. If a gate cannot be met, you stop. **A clean stop with an
  exact report is a correct result of this script.** Never force a result.
- The reference drawing is on layer **User.1** (group `M12_HAND_ROUTE_GUIDE`). Never edit it.

## Rules that always apply

1. Work only in the folder `boards/board-b20-m12-hand-route-candidate/`. Never open or save `boards/board-b20-draft/`.
2. Do not move, rotate, delete or edit any footprint, zone, text or drawing. Do not open Board Setup. Do not change
   design rules, net classes, layers or the schematic.
3. Touch only: net M12_OUT (new track only; delete none of its existing copper) and the nets named in sections 6 and 7.
   Never touch **REF25**, **SV12**, **P5_OUT**, **P12_OUT** or **GND** copper.
4. Use only track widths 0.2, 0.25 and 1.5 mm and the via 0.8 / 0.3 mm. All are in the toolbar lists already.
5. No track or via inside a KEEP CLEAR rectangle on User.1. No new via nearer than 1.4 mm to the thick guide line. No
   new thin track on B.Cu nearer than 1.1 mm to it.
6. **Stop procedure:** File → Revert (or Ctrl+Z until nothing is left to undo), do **not** save, close, and send the
   report of section 10 with the step where you stopped. Use it whenever a step says "stop", a dialog appears that this
   script does not describe, or you are unsure what an action changed.
7. Coordinates are KiCad board coordinates in millimetres: X to the right, Y downward. The status bar shows the cursor
   X and Y. Negative Y is near the upper board edge. "(96.5, −4.0)" means X 96.5, Y −4.0.

## 1. Open the project

1. Start KiCad 10.0.6. File → Open Project → `boards/board-b20-m12-hand-route-candidate/board-b20-draft.kicad_pro`.
   Check that the path shown contains `m12-hand-route-candidate`. If not, stop.
2. Open the PCB Editor.
3. If KiCad offers to update, rescue or migrate footprints, symbols or libraries, answer No / Skip / Cancel.
4. Open the project from inside the repository checkout if you can. The footprint libraries are at `../../` relative
   to this folder. In a copied folder without the repository, KiCad cannot find them; the four footprint warnings of
   section 4 are then replaced by library warnings. In that case compare only **errors** and **unconnected items**.

## 2. Show the reference drawing (layer User.1)

1. Appearance panel (right side) → Layers → make **User.1** visible. Leave it visible. It shows:
   - a **thick polyline**: the centre line of the new track, from J6 pad 2 to the trunk;
   - a thin straight line: reference only; do not follow it;
   - three rectangles labelled **KEEP CLEAR**;
   - small circles with net names: the thin nets on the path;
   - the texts `ROUTE BEGIN: J6 pad 2` and `ROUTE END: -12 V stub (59.4, 48.0) at the via group`.
2. Do not select, move or delete anything on User.1.

## 3. Settings

1. Units: millimetres (View → Units → Millimeters).
2. Grid: right-click the canvas → Grid → **0.1000 mm**. The waypoints lie on a 0.1 mm grid; a 0.25 mm grid cannot
   reach them.
3. Route → Interactive Router Settings: Mode **Walk around**. "Free angle mode" off. Leave the rest. OK.
   Do not use Shove: nothing may be pushed.
4. Via size: toolbar via list → **0.8 / 0.3 mm**.
5. Track width: set it per step as told (1.5 mm for M12_OUT; 0.2 or 0.25 mm for a thin net). Before the first click of
   every track, read the width in the status bar. If it is not the width the step names, press Esc and set it.

## 4. DRC before any edit

Inspect → Design Rules Checker. Tick "Refill all zones before performing DRC" and "Test for parity between PCB and
schematic". Run DRC. Expected:

| Tab | Expected |
| --- | --- |
| Violations | 0 errors; 4 warnings, all "Footprint ... does not match copy in library" (J6, J7, J10, J11) |
| Unconnected Items | 1: RMA1 pad 1 – J6 pad 2, net M12_OUT |
| Schematic Parity | 0 |

Any other count: stop. Close the dialog.

Then Inspect → Net Inspector. Note the **track length** of these nets (column "Track Length". If only a
total is shown, subtract the "Via Length" column). Expected now, and the most each may be at the end:

| Net | Track length now (mm) | Maximum at the end (mm) |
| --- | --- | --- |
| M12_OUT | 362.49 | 464.49 (expected 462.1) |
| TRK12 | 75.88 | 85.88 |
| TRK5 | 29.02 | 39.02 |
| EN_E | 191.40 | 201.40 |
| SV5 | 60.86 | 74.26 |
| REF25 | 209.73 | 209.73 (must not change) |
| SV12 | 66.74 | 66.74 (must not change) |

If a "now" value differs by more than 0.1 mm, stop.

## 5. How to make one hop

A hop takes a thin B.Cu track over the path of the new track on another layer.

1. Click the B.Cu segment to remove (single click, one segment; check net name and end points in the Properties panel).
   Press Delete. Never press U and never delete more than the listed segments.
2. Set the track width of that net. Select the start layer in the Appearance panel. Press **X**, click the start point.
3. Click each listed corner. To change layer at a listed via position, move to that point, press the layer key
   (**PgUp** = F.Cu, **PgDn** = B.Cu, **+** / **−** = next / previous copper layer; In2.Cu is two steps below F.Cu), and
   click: KiCad places the via there and continues on the new layer. Never use In1.Cu: it is the ground plane.
4. Finish with a click on the end point, then Esc. A new ratsnest line for that net must not remain.
5. If the router will not follow a listed point, you may shift a corner by up to 0.3 mm. Otherwise Ctrl+Z that hop.

Where a list says "draw again", the deleted segment is longer than the part that must go. Draw the listed parts back
on B.Cu first. Their ends near the guide line are given to 0.001 mm; stop at the last 0.1 mm grid point that is not
nearer to the guide line than the listed end.

## 6. Gates: TRK12, EN_E, TRK5 (do these first, in this order)

Nothing here is pre-solved. Use section 5, F.Cu and In2.Cu, at most three attempts per gate. Check the Net Inspector
track length after each attempt. If no attempt meets the limit: **stop** (rule 6).

### Gate 1: TRK12, segment (86.0, 48.0) – (80.0, 47.7), 0.25 mm, 6.0 mm long

- Its ends are the TRK12 vias at (86.0, 48.0) and (79.7, 47.5). The new track crosses it between X 81 and X 84. Every
  1.5 mm path that was searched crosses this segment, so the new track cannot go round it.
- Delete this one segment. Join the two vias again on F.Cu or In2.Cu (both vias already reach every layer; no new via
  is needed if a direct path exists).
- Limit: the new connection at most **16.0 mm**; TRK12 track length at most **85.88 mm** in total.
- Search result: no path with the other copper left in place; 56.6 mm with three vias when all other crossed tracks
  are lifted first. **Expect this gate to fail.** If it fails, stop.

### Gate 2: EN_E, B.Cu run X 63.8, Y 43.5 – 53.5 with its stub (60.8, 46.9) – (63.7, 46.9), 0.2 mm

- Three points must stay joined: the EN_E via at **(64.0, 42.0)**, the EN_E via at **(60.8, 46.9)**, and the lower run
  that continues from (63.8, 53.5) to (63.9, 56.1). The new track passes between the first and the other two.
- Delete the stub (60.8, 46.9) – (63.7, 46.9) and the segment (63.8, 43.5) – (63.8, 53.5).
- Join the via at (60.8, 46.9) to the lower run on B.Cu, 0.2 mm (found by the search, 7.8 mm):
  (60.8, 46.9) → (60.8, 47.7) → (62.3, 49.2) → (62.3, 50.5) → (63.8, 52.0) → (63.8, 53.5).
- Then join the via side at (64.0, 42.0) – the short B.Cu pieces from (64.0, 42.0) down to (63.8, 43.5) remain – to
  that copper across the path of the new track on F.Cu or In2.Cu. **No path was found by the search.**
- Limit: EN_E track length at most **201.40 mm** in total. If the three points cannot be joined inside it, stop.

### Gate 3: TRK5, segment (75.0, 50.0) – (75.2, 56.6), 0.25 mm, 6.6 mm long

- Its ends are the TRK5 vias at (75.0, 50.0) and (75.4, 56.9). The new track crosses it at about (75.1, 51.4).
- Delete this one segment and join the two vias again on F.Cu or In2.Cu.
- Limit: the new connection at most **16.6 mm**; TRK5 track length at most **39.02 mm** in total.
- Search result: 20.5 mm at best, 3.9 mm over. Going round TRK5 with the new track needs 136 mm, which breaks the
  M12_OUT limit. If no attempt meets 16.6 mm, stop.

## 7. The other crossed nets (only after all three gates are met)

Do one net at a time, top to bottom. After each: no new ratsnest line for that net. These nets have no length limit
except SV5 (section 4) and the long TRK12 run (TRK12 total at most 85.88 mm). A net that cannot be joined again: stop.
A net that grows by more than 15 mm or gains more than two vias: finish it, and list it in the report.

Result of the hop search, with every other track left in place:

| Net | Segments in the B.Cu chain | Chain length (mm) | Hop found | Listed below |
| --- | --- | --- | --- | --- |
| TRK12 | 38 | 33.8 | +33.2 mm, 2 new vias | no |
| TRK12 | 1 | 6.0 | no hop found | no |
| TRK5 | 1 | 6.6 | +18.9 mm, 1 new via | no |
| EN_E | 14 | 32.9 | no hop found | no |
| SV5 | 27 | 53.6 | +3.3 mm, 2 new vias | yes |
| EN_N | 12 | 32.2 | +2.4 mm, 2 new vias | yes |
| FAULT_N | 4 | 23.4 | no hop found | no |
| LVL12 | 1 | 7.9 | +44.9 mm, 4 new vias | no |
| M12_G | 5 | 5.8 | +0.0 mm, 0 new vias | yes |
| MABS | 5 | 16.5 | +9.1 mm, 1 new via | yes |
| P5_DRV | 1 | 11.7 | no hop found | no |
| P5_SH | 1 | 8.6 | +1.9 mm, 2 new vias | yes |
| P5_SUP | 6 | 10.4 | +56.5 mm, 2 new vias | no |
| RAMP_P5 | 7 | 14.3 | no hop found | no |
| RAMP_P5 | 2 | 16.0 | no hop found | no |
| RAMP_RST | 3 | 15.8 | +40.2 mm, 2 new vias | no |
| VIN | 7 | 30.7 | no hop found | no |

"no hop found" and the hops that are much longer are open work: use section 5 and your own path on F.Cu / In2.Cu.
The first TRK12 row is the long run (74.3, 57.1) – (88.4, 49.9); a full re-route of 31.4 mm exists when the other
crossed tracks are lifted first, and its corners are in `waypoints.json` (`displaced_chains`).

Hops found by the search. They are **proposals: no DRC has run on them**, and they were computed before your gate work,
so a point may now be taken. Then shift it (section 5, step 5) or use your own path.

**SV5** (chain of 27, +3.3 mm, 2 new vias), width 0.2 mm:

- Delete these B.Cu segments:
  - (106.0, 14.3) – (106.0, 19.7)
- Draw again on B.Cu (the parts of them that stay):
  - (106.0, 14.3) → (106.0, 14.55)
  - (106.0, 17.3) → (106.0, 19.7)
- Draw the hop in this order:
  - via 0.8 / 0.3 at (104.9, 13.1)
  - In2.Cu: (104.9, 13.1) → (104.9, 14.0)
  - In2.Cu: (104.9, 14.0) → (104.5, 14.4)
  - In2.Cu: (104.5, 14.4) → (104.5, 17.2)
  - In2.Cu: (104.5, 17.2) → (105.1, 17.8)
  - via 0.8 / 0.3 at (105.1, 17.8)
  - B.Cu: (105.1, 17.8) → (106.0, 17.8)

**EN_N** (chain of 12, +2.4 mm, 2 new vias), width 0.2 mm:

- Delete these B.Cu segments:
  - (101.9, 28.8) – (97.9, 12.2)
- Draw again on B.Cu (the parts of them that stay):
  - (101.9, 28.8) → (100.742, 23.995)
  - (100.146, 21.519) → (97.9, 12.2)
- Draw the hop in this order:
  - via 0.8 / 0.3 at (100.8, 24.4)
  - In2.Cu: (100.8, 24.4) → (100.8, 20.9)
  - In2.Cu: (100.8, 20.9) → (99.8, 19.9)
  - via 0.8 / 0.3 at (99.8, 19.9)

**M12_G** (chain of 5, +0.0 mm, 0 new vias), width 0.25 mm:

- Delete these B.Cu segments:
  - (65.6, 49.3) – (66.1, 49.8)
  - (65.6, 45.5) – (65.6, 49.3)
- Draw again on B.Cu (the parts of them that stay):
  - (65.707, 49.407) → (66.1, 49.8)
  - (65.6, 45.5) → (65.6, 48.15)
- Draw the hop in this order:
  - B.Cu: (65.7, 49.4) → (65.7, 48.2)
  - B.Cu: (65.7, 48.2) → (65.6, 48.1)

**MABS** (chain of 5, +9.1 mm, 1 new via), width 0.2 mm:

- Delete these B.Cu segments:
  - (93.0, 41.2) – (93.6, 34.0)
  - (93.6, 34.0) – (93.6, 33.0)
- Draw again on B.Cu (the parts of them that stay):
  - (93.6, 33.45) → (93.6, 33.0)
  - (93.0, 41.2) → (93.371, 36.75)
- Draw the hop in this order:
  - B.Cu: (93.0, 31.3) → (93.0, 31.4)
  - via 0.8 / 0.3 at (93.0, 31.4)
  - In2.Cu: (93.0, 31.4) → (93.0, 32.6)
  - In2.Cu: (93.0, 32.6) → (93.7, 33.3)
  - In2.Cu: (93.7, 33.3) → (93.7, 36.6)
  - In2.Cu: (93.7, 36.6) → (94.9, 37.8)
  - In2.Cu: (94.9, 37.8) → (94.9, 38.9)
  - In2.Cu: (94.9, 38.9) → (92.8, 41.0)
  - In2.Cu: (92.8, 41.0) → (92.8, 41.6)
  - B.Cu: (92.8, 41.6) → (92.8, 41.4)
  - B.Cu: (92.8, 41.4) → (93.0, 41.2)

**P5_SH** (chain of 1, +1.9 mm, 2 new vias), width 0.2 mm:

- Delete these B.Cu segments:
  - (91.1, 45.1) – (87.0, 37.5)
- Draw again on B.Cu (the parts of them that stay):
  - (91.1, 45.1) → (90.105, 43.255)
  - (88.92, 41.058) → (87.0, 37.5)
- Draw the hop in this order:
  - B.Cu: (90.3, 43.7) → (90.1, 43.7)
  - B.Cu: (90.1, 43.7) → (89.9, 43.9)
  - via 0.8 / 0.3 at (89.9, 43.9)
  - F.Cu: (89.9, 43.9) → (89.9, 42.7)
  - F.Cu: (89.9, 42.7) → (88.9, 41.7)
  - F.Cu: (88.9, 41.7) → (88.9, 40.8)
  - F.Cu: (88.9, 40.8) → (88.6, 40.5)
  - via 0.8 / 0.3 at (88.6, 40.5)

## 8. Draw the new track (only after sections 6 and 7 are complete)

1. Track width **1.5 mm**. Active layer **B.Cu**. Press **X**.
2. Click **J6 pad 2**: the right-hand pin of the right-hand terminal block at the upper edge, centre (96.54, −4.00).
   The status bar must show net M12_OUT and width 1.5 mm.
3. Click each waypoint in order. Stay on B.Cu. Place no via.
4. End with a click on the end of the existing 1.0 mm M12_OUT track at **(59.4, 48.0)**, on the M12_OUT via there (three
   vias at (58.2, 48.0), (59.05, 48.85), (59.4, 48.0), just right of Q6). Press Esc.
5. The ratsnest line from J6 pad 2 points to RMA1 at (97.2, 18.3). Ignore it. **Never end on RMA1.**

| # | X | Y | Thin nets that crossed the leg ending here (now hopped) |
| --- | --- | --- | --- |
| 0 | 96.5 | -4.0 | J6 pad 2: click the pad (its centre is 96.54, -4.00) |
| 1 | 96.5 | -3.4 |  |
| 2 | 102.8 | 2.9 |  |
| 3 | 104.0 | 2.9 |  |
| 4 | 104.9 | 3.8 |  |
| 5 | 104.9 | 8.0 |  |
| 6 | 107.1 | 10.2 |  |
| 7 | 107.1 | 15.0 |  |
| 8 | 105.9 | 16.2 | SV5 |
| 9 | 104.7 | 16.2 | SV5 |
| 10 | 102.0 | 18.9 |  |
| 11 | 102.0 | 21.2 |  |
| 12 | 96.4 | 26.8 | EN_N, LVL12 |
| 13 | 96.4 | 32.2 | LVL12 |
| 14 | 92.2 | 36.4 | MABS |
| 15 | 92.2 | 37.3 |  |
| 16 | 90.0 | 39.5 |  |
| 17 | 90.0 | 41.8 | P5_SH |
| 18 | 84.8 | 47.0 | P5_SH, P5_SUP, RAMP_P5, FAULT_N, TRK12 |
| 19 | 83.1 | 47.0 | TRK12 |
| 20 | 81.2 | 48.9 | TRK12 |
| 21 | 79.9 | 48.9 | VIN |
| 22 | 78.9 | 49.9 | VIN |
| 23 | 78.2 | 49.9 | VIN |
| 24 | 76.7 | 51.4 | P5_DRV |
| 25 | 74.0 | 51.4 | P5_DRV, TRK5 |
| 26 | 73.3 | 52.1 | TRK5, TRK12 |
| 27 | 66.3 | 52.1 | TRK12, RAMP_P5, RAMP_RST |
| 28 | 64.6 | 50.4 | EN_E |
| 29 | 64.6 | 48.6 | EN_E (M12_G alongside) |
| 30 | 61.4 | 45.4 | EN_E (M12_G alongside) |
| 31 | 60.2 | 45.4 |  |
| 32 | 59.3 | 46.3 |  |
| 33 | 59.3 | 47.0 |  |
| 34 | 59.4 | 47.1 |  |
| 35 | 59.4 | 48.0 |  |

- The track must lie on the thick guide line. If the router bends away from it by more than 0.3 mm, something is still
  in the way: press Esc, Ctrl+Z, find the track that blocks, and go back to section 7 for that net. If it is a net not
  named in this script, stop.
- Keep-clear check: the +5 V buck rectangle (X 72.1 – 84.3, Y 4.5 – 13.5) is the nearest; the path stays about
  14 mm from it.
- P5_OUT (0.6 mm, corner at (97.3, 23.9)) and REF25 (near (105, 14.6)) stay just left of the path. They must not move.

## 9. Check, refill, DRC

1. Net Inspector: M12_OUT track length about **462.1 mm** (362.49 + 99.59). More than 464.49 mm: stop.
2. Click one new 1.5 mm segment; the Properties panel shows layer B.Cu, width 1.5 mm, net M12_OUT. Check three
   segments along the path.
3. Net Inspector: every net of the section 4 table is at or below its maximum. REF25 and SV12 are unchanged.
4. Press **B** (fill all zones). Wait for it to finish.
5. Inspect → Design Rules Checker, same two tick boxes, Run DRC. Expected:

| Tab | Before | After |
| --- | --- | --- |
| Violations: errors | 0 | **0** |
| Violations: warnings | 4 (J6, J7, J10, J11 footprints) | the same **4**, none new |
| Unconnected Items | 1 | **0** |
| Schematic Parity | 0 | **0** |

6. Any new error, new warning or unconnected item: do not exclude it, do not change its severity, do not delete
   copper to hide it. Ctrl+Z the last net you worked on and try once more. If it is still there: **stop** (rule 6).

## 10. Save and report

1. Only if section 9 matches: File → Save (Ctrl+S). Not Save As. Export nothing. Close KiCad. If KiCad asks to save
   the schematic or project, answer No.
2. Report, whether you saved or stopped:
   - saved or not, and the section and step where you stopped;
   - DRC counts before and after (errors, warnings, unconnected, parity);
   - M12_OUT track length before and after;
   - for each gate: met or not, the new connection length, vias added, the corner list you used;
   - every other net you changed: track length before and after, vias added;
   - every listed point you shifted, and by how much;
   - any dialog or behaviour this script did not describe.

## Checklist

- [ ] Project opened from the `m12-hand-route-candidate` folder
- [ ] User.1 visible and untouched
- [ ] Grid 0.1 mm, router mode Walk around, via 0.8 / 0.3 mm
- [ ] DRC before: 0 errors, 4 warnings, 1 unconnected, 0 parity
- [ ] Gate 1 TRK12 ≤ 16.0 mm, gate 2 EN_E joined and ≤ 201.40 mm, gate 3 TRK5 ≤ 16.6 mm (else stopped, not saved)
- [ ] Every other crossed net joined again
- [ ] New track: B.Cu, 1.5 mm, J6 pad 2 to (59.4, 48.0), no via, on the guide line, not on RMA1
- [ ] M12_OUT track length ≤ 464.49 mm
- [ ] Nothing inside a KEEP CLEAR rectangle; REF25, SV12, P5_OUT, P12_OUT, GND copper untouched
- [ ] Zones refilled; DRC after: 0 errors, the same 4 warnings, 0 unconnected, 0 parity
- [ ] No footprint moved, no rule or setup changed
- [ ] Saved in place, or reverted and not saved; report sent
