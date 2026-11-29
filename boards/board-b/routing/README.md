# Corner-support routing

The active PCB is 110 × 85 mm. J5 is on the front at (37.2,24.9), 270 degrees.
Board P faces Board B with P(x,y) mapping to B(y−0.5,x+12); its nominal CAD face plane is
11.1 mm above B. In the installed orientation B faces down on legs and its back
silkscreen is visible from above. Nominal CAD spacing is not a qualified spacer.

P projects to x=−0.5–39.5 mm, y=12–39 mm, freeing the independent top-left support.
Its three Ø3.2 mm holes are H1(3.5,16), H2(3.5,35) and H3(32.1,24.8).
The four independent HC-11 Ø3.0 mm corner holes are H4(106,4), H5(4,81),
H6(106,81) and H7(4,4). Keep those interfaces separate.
The next PD15 revision adds four cooler NPTH mounts H8(15,21.5), H9(77,4),
H10(11.5,80.5) and H11(99.2,80.5), each with a Ø7 mm all-copper rule area
`PD15_COOLER_H8`…`H11`. They come from `../cooling/mechanical.json` through the
opt-in `scripts/pcb/board_b_cooler.py`, not from the shared H1–H7 list.

C5 moves to (18,6), 0°; C46 to (28,6.5), 180°; C32 to (26,22), 0°;
R3 to (26,29), 180°; R4 to (26,26), 90°; and D2 to (33.75,35), 90°.
The complete seven-contact pogo row moves 20 mm right: P1 center (60,1.8),
TP3/TP4/TP5 at (66.35,1.8)/(68.89,1.8)/(71.43,1.8). Its voltage legend is
centered at (88,2). Preserve all electrical assignments and both-side terminal labels.

The active `../board-b.kicad_pcb` is the layout source. Current placement rules
are in `scripts/pcb/board_b_layout.py`; do not reconstruct the PCB from a
superseded migration input or route session.
Input paths use 1.5 mm traces; measurement and status branches use 0.25 mm.
Load outputs retain the 1 mm screen. Measurement branches are excluded from
current-path proofs. Existing ground pours remain; affected old ground branches
are removed so the filled planes reconnect their pads. All existing ground,
thermal, connectivity and current-path checks still apply.

Copy the active `.kicad_pro` beside a temporary PCB after generation, because a
native pcbnew save can reset project defaults. Refill and check the candidate,
then promote only after native DRC and mechanical/power checks pass. Run parity
against the actual matching schematic and project. Use `configure-board-b.py`
after native project changes to restore the reviewed routing/manufacturing rules.

Ordering matters: a KiCad 10.0.6 `SaveBoard` of `board-b.kicad_pcb` rewrites the sibling
`board-b.kicad_pro` and collapses the three `{slash}DC-DC Conversion{slash}…PRE`
patterns into one invalid `slash` entry (#341). Every in-place native save of
`boards/board-b/` therefore needs `configure-board-b.py` rerun **after** it, never before.
The `{slash}` form is the only one tried that KiCad resolves: with it all 31 spec nets
take their policy class natively, while `/` or `\/` patterns survive a save but leave
the three rails Default. `configure-board-b.py --check` (in the project Python gates)
and `prepare-routing.py` reject any drift from the complete generated policy: 14 exact
assignments over the 31 spec nets, Default 0.25 mm, Power 1.0 mm, PD feed 1.5 mm.

The `assembly-preview*/preview.kicad_pro` copies and the frozen
`corner-support-review` package still carry `slash`. That predates #341 and their
receipts bind those bytes, so they are deliberately not regenerated.

For a fresh route: run `place-board-b.py` to a new path; copy the checked
`board-b.kicad_pro` over the default project it writes beside the placement; run
`prepare-routing.py`, which refuses a drifted repository or sibling project, asserts
KiCad's effective class for every spec net and writes the policy's width/clearance
classes into the DSN; then `finish-board-b.py` imports the new session and adds pours.
If the result is saved into `boards/board-b/`, rerun `configure-board-b.py` and
`configure-board-b.py --check` last. Do not apply a prior session's special
completion paths. Every new route requires native and geometry checks.

Only the latest PCB and its current workflow are maintained. The PCB is implemented and native layout
and power-path checks pass. Package reports determine CAD and export status; the
destination is `manufacturing/releases/corner-support-review/`. This is a prototype
review package, not a released product or submitted order.

HC-11's 11 mm height does not clear the front-down assembly over a flat floor.
P's back substrate reaches 12.7 mm and the terminal drawing maximum is 14.2 mm.
The [support evidence](../supports/README.md) records that earlier option's height
and head/base envelope limits. The separately developed
[18 mm printed leg](../../../3dp-files/adhesive-leg/README.md) addresses the nominal
height conflict without changing the PCB or routing. Its own CAD verification and
physical fit checks are separate from the HC-11 support-option evidence.

## PD15-Cooler-A1 routed-source change

The A1 change was applied to the maintained routed PCB, not by a new autoroute or
SES replay. It adds H8–H11 and their four rule areas, and replaces the two 1.0 mm
F.Cu GND segments that crossed H9's exclusion with one 1.0 mm F.Cu GND detour
(102.240,3.365)→(83.365,3.365)→(79.400,7.330)→(78.400,7.900)→(72.944,9.666).
Back artwork is clipped at least 0.3 mm outside the new mask openings at H8, H9 and
H11. Nets, the 106 vias, six copper-zone definitions, outline, stackup, setup and
text are unchanged. The native refill and checks are recorded in
`manufacturing/verification/pd15-cooler-a1-native-20261129/`. Contract and
rationale: [`../cooling/README.md`](../cooling/README.md).
