# Operator script: route the B20 −12 V feed in KiCad 10 (CU-PROMPT)

**OPTIONAL REPRODUCTION. NOT RUN.** The route in this script is already applied by script: `board-b20-draft.kicad_pcb` in
this folder is the candidate board (OSC DS-267). This script only reproduces the same route by hand in the GUI, starting
from `cu-start-unrouted.kicad_pcb`. Nobody has run it. Its key presses are KiCad default hotkeys written from memory
and are not tried. Nothing depends on it.

You operate the KiCad 10.0.6 PCB editor through its GUI. Follow this script in order. Edit nothing it does not name.

## Read this first

- The job is one new connection of net **M12_OUT** from **J6 pad 2** to the existing M12_OUT via at **(59.4, 48.0)** beside Q6.
- It has four sections on three layers: **S1** on In2.Cu, 4.2 mm wide; **S2** on B.Cu, **S3** on F.Cu, **S4** on B.Cu, each 1.5 mm
  wide. Between two sections there is a group of **four vias** (G1, G2, G3).
- Four thin nets are in the way and are re-drawn first: **EN_N, FAULT_N, PDOK, P5_SUP**.
- Three segments of the old 1.0 mm M12_OUT branch on B.Cu are deleted, because they would lie in parallel with S4.
- Every point is given. This plan was applied by script to a copy of this board and passed DRC. You do not design
  anything. If the board does not accept a listed step, you stop. **A clean stop with an exact report is a correct
  result.**
- The reference drawing is on layer **User.1** (group `M12_HAND_ROUTE_GUIDE`). Never edit it.

## Rules that always apply

1. Work only in the folder `boards/board-b20-m12-hand-route-candidate/`, and only on the project `cu-start-unrouted`.
   Never open or save `board-b20-draft.kicad_pro` in this folder (the candidate board) or anything in
   `boards/board-b20-draft/`.
2. Do not move, rotate, delete or edit any footprint, zone, text or drawing. Do not open Board Setup. Do not change
   design rules, net classes, layers or the schematic.
3. Touch only net M12_OUT (new copper, and the three old segments D15 to D17 of section 5.1) and the nets EN_N,
   FAULT_N, PDOK and P5_SUP, and of those only the items listed in section 5.
4. Use only the track widths 0.2, 1.5 and 4.2 mm and the via 0.8 / 0.3 mm. All are in the toolbar lists already.
5. No track or via inside a KEEP CLEAR rectangle on User.1.
6. Never draw on In1.Cu. It is the ground plane.
7. **Stop procedure:** File → Revert (or Ctrl+Z until nothing is left to undo), do **not** save, close, and send the
   report of section 9 with the step where you stopped. Use it whenever a step says "stop", a dialog appears that this
   script does not describe, or you are unsure what an action changed.
8. Coordinates are KiCad board coordinates in millimetres: X to the right, Y downward. The status bar shows the cursor
   X and Y. Negative Y is near the upper board edge. "(96.5, −4.0)" means X 96.5, Y −4.0.

## 1. Open the project

1. Start KiCad 10.0.6. File → Open Project → `boards/board-b20-m12-hand-route-candidate/cu-start-unrouted.kicad_pro`.
   Check that the title bar shows `cu-start-unrouted`. If not, stop.
2. Open the PCB Editor.
3. If KiCad offers to update, rescue or migrate footprints, symbols or libraries, answer No / Skip / Cancel.
4. Open the project from inside the repository checkout if you can. The footprint libraries are at `../../` relative
   to this folder. In a copied folder without the repository, KiCad cannot find them; the four footprint warnings of
   section 3 are then replaced by library warnings. In that case compare only **errors** and **unconnected items**.

## 2. Settings and the reference drawing

1. Units: millimetres (View → Units → Millimeters).
2. Grid: right-click the canvas → Grid → **0.1000 mm**. Every listed point lies on this grid.
3. Route → Interactive Router Settings: Mode **Walk around**. "Free angle mode" off. Leave the rest. OK.
   Do not use Shove: nothing may be pushed.
4. Top toolbar: via size list → **0.8 / 0.3 mm**. Switch off the button "use existing track width" beside the track
   width list, so that the width you choose is the width that is drawn.
5. Appearance panel (right side) → Layers: make **User.1**, **F.Cu**, **In2.Cu** and **B.Cu** visible. User.1 shows:
   - four polylines labelled `S1 In2.Cu 4.2 mm`, `S2 B.Cu 1.5 mm`, `S3 F.Cu 1.5 mm`, `S4 B.Cu 1.5 mm`: the centre lines;
   - three groups of four small circles labelled `G1 4 vias`, `G2 4 vias`, `G3 4 vias`: the via positions;
   - three rectangles labelled **KEEP CLEAR**;
   - four circles with the names EN_N, FAULT_N, PDOK, P5_SUP: where those nets cross the route;
   - the texts `ROUTE BEGIN: J6 pad 2` and `ROUTE END: via (59.4, 48.0)`.
6. Do not select, move or delete anything on User.1.

## 3. DRC before any edit

Inspect → Design Rules Checker. Tick "Refill all zones before performing DRC" and "Test for parity between PCB and
schematic". Run DRC. Expected:

| Tab | Expected |
| --- | --- |
| Violations | 0 errors; 4 warnings, all "Footprint ... does not match copy in library" (J6, J7, J10, J11) |
| Unconnected Items | 1: RMA1 pad 1 – J6 pad 2, net M12_OUT |
| Schematic Parity | 0 |

Any other count: stop. Close the dialog.

Then Inspect → Net Inspector. Note the **track length** of these nets (column "Track Length"; if only a total is
shown, subtract the "Via Length" column). If a "now" value differs by more than 0.1 mm, stop.

| Net | Track length now (mm) | Expected at the end (mm) |
| --- | --- | --- |
| M12_OUT | 362.49 | 489.00 |
| EN_N | 310.93 | 315.25 |
| FAULT_N | 308.63 | 317.60 |
| PDOK | 109.73 | 115.99 |
| P5_SUP | 355.68 | 381.20 |
| TRK5 | 29.02 | 29.02 (must not change) |
| TRK12 | 75.88 | 75.88 (must not change) |
| EN_E | 191.40 | 191.40 (must not change) |
| RAMP_P5 | 57.28 | 57.28 (must not change) |
| SV5 | 60.86 | 60.86 (must not change) |
| REF25 | 209.73 | 209.73 (must not change) |
| SV12 | 66.74 | 66.74 (must not change) |
| VIN | 285.50 | 285.50 (must not change) |

## 4. The three actions you repeat

Use only these three actions. Each step below names one of them.

**Select a layer.** Click the layer name in the Appearance panel (or choose it in the layer list of the top toolbar).
Do this only while no track is being drawn. The status bar and the layer list then show that layer. Never change the
layer while a track hangs on the cursor.

**Draw a piece.** A piece is one track on one layer.

1. Select the layer of the piece. Choose its width in the track width list.
2. Press **X**. Click the first point. The status bar must show the net and the width of the step. If not: Esc, and
   correct it.
3. Click every listed point in order. Each pair of points is a straight or 45° line, so each click fixes one segment.
4. At the last point:
   - if the step says **end with a via**: press **V**, click the last point, press **Esc**. A via now sits on the last
     point and the track ends there;
   - otherwise: click the last point, then press **Esc**.
5. Look at the piece. It must lie on the listed points. If the router bent it away from them, or refuses a point:
   Ctrl+Z, and try once more. You may shift one corner by up to 0.2 mm. If it still fails: stop.

Hints: zoom in until the 0.1 mm grid is visible. The arrow keys move the cursor one grid step and Enter is a click.
Read X and Y in the status bar before every click.

**Check a via.** Click the via. The Properties panel must show the net of the step, diameter 0.8 mm, hole 0.3 mm,
F.Cu – B.Cu. If not: Ctrl+Z, and repeat the step.

## 5. Re-draw the four thin nets

First delete everything listed. Then draw. The four thin nets are 0.2 mm wide. D15 to D17 are the old 1.0 mm M12_OUT
branch; nothing is drawn for it.

### 5.1 Delete

Select the layer named in the row, click the segment at the "click at" point (one click, one segment), check net and
end points in the Properties panel, press Delete. Never press U. If a list of items appears at a click, choose the
item of the row. Delete nothing else.

| # | Net | Item | Layer | From | To | Click at |
| --- | --- | --- | --- | --- | --- | --- |
| D1 | EN_N | track | F.Cu | (36.7, 33.6) | (41.0, 29.3) | (38.85, 31.45) |
| D2 | EN_N | track | F.Cu | (41.0, 29.3) | (41.0, 29.2) | (41.0, 29.25) |
| D3 | EN_N | track | B.Cu | (41.0, 29.2) | (45.1, 29.1) | (43.05, 29.15) |
| D4 | EN_N | track | B.Cu | (45.1, 29.1) | (45.5, 28.7) | (45.3, 28.9) |
| D5 | EN_N | track | B.Cu | (45.5, 28.7) | (45.5, 28.5) | (45.5, 28.6) |
| D6 | EN_N | track | B.Cu | (45.5, 28.5) | (45.8, 28.2) | (45.65, 28.35) |
| D7 | EN_N | **via** | – | (41.0, 29.2) | – | (41.0, 29.2) (choose the via, not a track) |
| D8 | FAULT_N | track | B.Cu | (44.7, 28.2) | (38.2, 27.8) | (41.45, 28.0) |
| D9 | FAULT_N | track | B.Cu | (38.2, 27.8) | (38.0, 27.6) | (38.1, 27.7) |
| D10 | FAULT_N | track | B.Cu | (38.0, 27.6) | (37.8, 27.5) | (37.9, 27.55) |
| D11 | FAULT_N | track | B.Cu | (37.8, 27.5) | (33.1, 27.5) | (35.45, 27.5) |
| D12 | FAULT_N | **via** | – | (44.7, 28.2) | – | (44.7, 28.2) (choose the via, not a track) |
| D13 | PDOK | track | B.Cu | (48.6, 14.8) | (37.8, 25.6) | (43.2, 20.2) |
| D14 | P5_SUP | track | B.Cu | (46.3, 30.1) | (37.6, 30.0) | (41.95, 30.05) |
| D15 | M12_OUT (1.0 mm) | track | B.Cu | (58.2, 48.0) | (58.1, 46.2) | (58.15, 47.1) |
| D16 | M12_OUT (1.0 mm) | track | B.Cu | (58.1, 46.2) | (58.0, 46.0) | (58.05, 46.1) |
| D17 | M12_OUT (1.0 mm) | track | B.Cu | (58.0, 46.0) | (51.6, 39.6) | (54.8, 42.8) |

After this, new ratsnest lines appear for the four nets. That is expected.

### 5.2 Draw

Draw the pieces in the order given. Each piece starts where the one before ended. After each net its ratsnest line
must be gone.

**EN_N** (0.2 mm). Starts at the EN_N via at (36.7, 33.6). Ends at the end of the B.Cu track (45.8, 28.2) - (49.7, 28.1).

| Piece | Layer | Points, in order | End |
| --- | --- | --- | --- |
| N1.1 | **F.Cu** | (36.7, 33.6) → (39.6, 30.7) → (39.6, 30.1) → (40.4, 29.3) → (40.4, 26.4) | **end with a via** at (40.4, 26.4) |
| N1.2 | **B.Cu** | (40.4, 26.4) → (41.5, 25.3) → (41.7, 25.3) | **end with a via** at (41.7, 25.3) |
| N1.3 | **In2.Cu** | (41.7, 25.3) → (43.4, 27.0) → (44.6, 27.0) | **end with a via** at (44.6, 27.0) |
| N1.4 | **B.Cu** | (44.6, 27.0) → (45.8, 28.2) | click, Esc |

Check every new via of EN_N (3, section 4).

**FAULT_N** (0.2 mm). Starts at the end of the B.Cu track (33.1, 27.5) - (31.6, 29.0). Ends at the end of the In2.Cu track (46.8, 28.2) - (44.7, 28.2).

| Piece | Layer | Points, in order | End |
| --- | --- | --- | --- |
| N2.1 | **B.Cu** | (33.1, 27.5) → (36.1, 27.5) → (36.1, 22.6) → (36.2, 22.5) → (39.0, 22.5) | **end with a via** at (39.0, 22.5) |
| N2.2 | **In2.Cu** | (39.0, 22.5) → (41.1, 24.6) → (43.3, 24.6) → (45.3, 26.6) → (45.3, 27.6) → (44.7, 28.2) | click, Esc |

Check every new via of FAULT_N (1, section 4).

**PDOK** (0.2 mm). Starts at the end of the B.Cu track (50.0, 14.8) - (48.6, 14.8). Ends at J5 pad 4: the last point (37.8, 25.6) lies on the pad. If the cursor snaps to the pad centre (37.2, 26.17) instead, accept that.

| Piece | Layer | Points, in order | End |
| --- | --- | --- | --- |
| N3.1 | **B.Cu** | (48.6, 14.8) → (44.0, 19.4) → (45.3, 20.7) → (45.3, 23.7) → (44.6, 24.4) | **end with a via** at (44.6, 24.4) |
| N3.2 | **In2.Cu** | (44.6, 24.4) → (43.8, 24.4) → (41.5, 22.1) → (41.3, 22.1) | **end with a via** at (41.3, 22.1) |
| N3.3 | **B.Cu** | (41.3, 22.1) → (37.8, 25.6) | click, Esc |

Check every new via of PDOK (2, section 4).

**P5_SUP** (0.2 mm). Starts at the P5_SUP via at (46.3, 30.1). Ends at the end of the B.Cu track (37.6, 30.0) - (30.4, 30.0).

| Piece | Layer | Points, in order | End |
| --- | --- | --- | --- |
| N4.1 | **F.Cu** | (46.3, 30.1) → (47.4, 29.0) → (47.4, 25.0) | **end with a via** at (47.4, 25.0) |
| N4.2 | **In2.Cu** | (47.4, 25.0) → (43.9, 21.5) → (43.9, 20.4) → (42.2, 18.7) | **end with a via** at (42.2, 18.7) |
| N4.3 | **F.Cu** | (42.2, 18.7) → (41.7, 18.7) → (39.5, 16.5) → (38.5, 16.5) | **end with a via** at (38.5, 16.5) |
| N4.4 | **B.Cu** | (38.5, 16.5) → (38.5, 19.9) | **end with a via** at (38.5, 19.9) |
| N4.5 | **F.Cu** | (38.5, 19.9) → (38.5, 21.9) → (38.3, 22.1) → (38.3, 25.3) → (39.6, 26.6) → (39.6, 29.1) → (38.7, 30.0) | **end with a via** at (38.7, 30.0) |
| N4.6 | **B.Cu** | (38.7, 30.0) → (37.6, 30.0) | click, Esc |

Check every new via of P5_SUP (5, section 4).

## 6. Draw the new M12_OUT connection

Do the steps in this order. Net M12_OUT in every step. The ratsnest line from J6 pad 2 points to RMA1 at (97.2, 18.3).
Ignore it. **Never end on RMA1.**

| Step | Action | Layer | Width | Points, in order | End |
| --- | --- | --- | --- | --- | --- |
| T1 (S1) | draw a piece | **In2.Cu** | **4.2 mm** | (96.54, −4.0) → (96.5, −4.4) → (93.5, −7.4) → (76.4, −7.4) → (70.8, −1.8) → (51.7, −1.8) | **end with a via** at (51.7, −1.8) |
| T2 (G1) | draw a piece | **B.Cu** | **1.5 mm** | (51.7, −1.8) → (50.8, −1.8) | **end with a via** at (50.8, −1.8) |
| T3 (G1) | draw a piece | **B.Cu** | **1.5 mm** | (50.8, −1.8) → (50.8, −2.7) | **end with a via** at (50.8, −2.7) |
| T4 (G1) | draw a piece | **B.Cu** | **1.5 mm** | (50.8, −1.8) → (51.7, −2.7) | **end with a via** at (51.7, −2.7) |
| T5 (S2) | draw a piece | **B.Cu** | **1.5 mm** | (50.8, −1.8) → (44.7, −1.8) → (42.1, 0.8) → (42.1, 8.0) → (40.7, 9.4) → (40.7, 14.3) → (40.4, 14.6) → (40.4, 15.9) → (40.8, 16.3) → (40.8, 19.3) → (43.2, 21.7) → (43.2, 26.3) → (42.4, 27.1) → (42.4, 29.9) → (41.7, 30.6) → (41.6, 30.6) | **end with a via** at (41.6, 30.6) |
| T6 (G2) | draw a piece | **B.Cu** | **1.5 mm** | (41.6, 30.6) → (40.7, 30.6) | **end with a via** at (40.7, 30.6) |
| T7 (G2) | draw a piece | **B.Cu** | **1.5 mm** | (41.6, 30.6) → (41.6, 31.5) | **end with a via** at (41.6, 31.5) |
| T8 (G2) | draw a piece | **B.Cu** | **1.5 mm** | (41.6, 30.6) → (40.7, 31.5) | **end with a via** at (40.7, 31.5) |
| T9 (G2) | draw a piece | **F.Cu** | **1.5 mm** | (41.6, 30.6) → (40.7, 30.6) | click the via, Esc |
| T10 (G2) | draw a piece | **F.Cu** | **1.5 mm** | (41.6, 30.6) → (41.6, 31.5) | click the via, Esc |
| T11 (G2) | draw a piece | **F.Cu** | **1.5 mm** | (41.6, 30.6) → (40.7, 31.5) | click the via, Esc |
| T12 (S3) | draw a piece | **F.Cu** | **1.5 mm** | (41.6, 30.6) → (40.5, 31.7) → (40.5, 35.8) → (42.5, 37.8) → (42.5, 38.5) | **end with a via** at (42.5, 38.5) |
| T13 (G3) | draw a piece | **F.Cu** | **1.5 mm** | (42.5, 38.5) → (43.4, 38.5) | **end with a via** at (43.4, 38.5) |
| T14 (G3) | draw a piece | **F.Cu** | **1.5 mm** | (42.5, 38.5) → (42.5, 39.4) | **end with a via** at (42.5, 39.4) |
| T15 (G3) | draw a piece | **F.Cu** | **1.5 mm** | (42.5, 38.5) → (43.4, 39.4) | **end with a via** at (43.4, 39.4) |
| T16 (G3) | draw a piece | **B.Cu** | **1.5 mm** | (42.5, 38.5) → (43.4, 38.5) | click the via, Esc |
| T17 (G3) | draw a piece | **B.Cu** | **1.5 mm** | (42.5, 38.5) → (42.5, 39.4) | click the via, Esc |
| T18 (G3) | draw a piece | **B.Cu** | **1.5 mm** | (42.5, 38.5) → (43.4, 39.4) | click the via, Esc |
| T19 (S4) | draw a piece | **B.Cu** | **1.5 mm** | (42.5, 38.5) → (48.4, 44.4) → (49.8, 44.4) → (50.8, 43.4) → (55.6, 43.4) → (59.4, 47.2) → (59.4, 48.0) | click the existing via at (59.4, 48.0), Esc |

Notes for these steps:

- **T1** starts with a click on **J6 pad 2**: the right-hand pin of the right-hand terminal block at the upper edge. The
  cursor snaps to the pad centre (96.54, −4.00). The status bar must show net M12_OUT and width 4.2 mm.
  The first leg, from the pad centre to (96.5, −4.4), is the only one that is not straight or 45°; the router adds a
  very short extra bend there. Accept it.
- In T1 the 4.2 mm track covers all four G1 via positions on In2.Cu. No In2.Cu stubs are needed there.
- **Before T2, and before every step whose layer differs from the step before: select the layer** (section 4). The
  layer changes are: In2.Cu → B.Cu before T2; B.Cu → F.Cu inside G2; F.Cu → B.Cu inside G3. Follow the Layer column.
- A via group is finished when its four circles on User.1 each hold a via, and the first via of the group is joined
  to the other three by a short 1.5 mm track (on B.Cu at G1; on B.Cu and on F.Cu at G2 and G3).
- The last step ends on the existing M12_OUT via at **(59.4, 48.0)**, the right-hand one of the three vias beside Q6
  (the others are at (58.2, 48.0) and (59.05, 48.85)).
- Check all 12 new vias (section 4). Click one segment of S1: layer In2.Cu, width 4.2 mm, net M12_OUT. Click one
  segment each of S2, S3, S4: width 1.5 mm, layers B.Cu, F.Cu, B.Cu.
- No M12_OUT ratsnest line may remain.

## 7. Check, refill, DRC

1. Net Inspector: compare with the table of section 3. M12_OUT, EN_N, FAULT_N, PDOK and P5_SUP within **1.0 mm** of the
   expected value; the nets marked "must not change" unchanged. Otherwise stop.
2. Press **B** (fill all zones). Wait for it to finish.
3. Inspect → Design Rules Checker, same two tick boxes, Run DRC. Expected:

| Tab | Before | After |
| --- | --- | --- |
| Violations: errors | 0 | **0** |
| Violations: warnings | 4 (J6, J7, J10, J11 footprints) | the same **4**, none new |
| Unconnected Items | 1 | **0** |
| Schematic Parity | 0 | **0** |

4. Any new error, new warning or unconnected item: do not exclude it, do not change its severity, do not delete
   copper to hide it. Read which item it names, Ctrl+Z back to the step that made it, and repeat that step exactly.
   If it is still there: **stop** (rule 7).

## 8. Save

Only if section 7 matches: File → Save (Ctrl+S). Not Save As. Export nothing. Close KiCad. If KiCad asks to save the
schematic or project, answer No.

## 9. Report

Report, whether you saved or stopped:

- saved or not, and the section and step where you stopped;
- DRC counts before and after (errors, warnings, unconnected, parity);
- the Net Inspector track length, before and after, of M12_OUT, EN_N, FAULT_N, PDOK and P5_SUP;
- every listed point you shifted, and by how much;
- any via whose check failed;
- any dialog or behaviour this script did not describe.

## Checklist

- [ ] Project `cu-start-unrouted` opened from the `m12-hand-route-candidate` folder
- [ ] Grid 0.1 mm, router mode Walk around, via 0.8 / 0.3 mm, "use existing track width" off
- [ ] User.1 visible and untouched
- [ ] DRC before: 0 errors, 4 warnings, 1 unconnected, 0 parity
- [ ] Section 5.1: exactly the listed tracks and vias deleted (D1 to D17)
- [ ] Section 5.2: EN_N, FAULT_N, PDOK, P5_SUP joined again, new vias checked
- [ ] S1 on In2.Cu at 4.2 mm; S2, S3, S4 at 1.5 mm on B.Cu, F.Cu, B.Cu
- [ ] G1, G2, G3: four vias each, joined, checked
- [ ] Route ends on the via at (59.4, 48.0), not on RMA1
- [ ] Nothing inside a KEEP CLEAR rectangle; nothing on In1.Cu
- [ ] Zones refilled; DRC after: 0 errors, the same 4 warnings, 0 unconnected, 0 parity
- [ ] No footprint moved, no rule or setup changed
- [ ] Saved in place, or reverted and not saved; report sent
