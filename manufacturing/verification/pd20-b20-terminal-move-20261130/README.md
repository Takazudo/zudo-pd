# B20 J6 / J7 move to the upper edge: native candidate (2026-11-30)

**Status: CANDIDATE, NOT ADOPTED.** The saved B20 PCB, the B20 and cooler contracts, every report, the cooler package
and the component evidence are unchanged. This directory holds a reproducible bounded native edit of the saved B20 and
its native checks, so that the move can be reviewed before the board and its bound records are changed. It is a draft
layout. Nothing here is electrical, thermal, physical, supplier or order acceptance, and nothing was ordered.

Reason: the owner's case-coupled ruling (OSC DS-250) turns PD20 a quarter turn. The OSC study
`pd20-rotate-study.json` (OSC commit `8b11ebb4`) then finds the J6 / J7 wire entries 1.65 mm from the USB-side wall.
The move also serves standalone use: USB input, screw outputs and Eurorack headers each get their own edge.

This is the second candidate. It applies the four rulings of OSC decision DS-252 to the first one (commit `b19f8b8b`):
the +12 V branch at 1.0 mm, the pair shifted 2.0 mm toward −x for the H4 web, and a deliberate mechanical checker
rule for the B20 labels and the short P1 legend.

## Result

| Item | Value |
| --- | --- |
| J7 centre, rotation | (81.0, −4.0), 0°. J7.1 +5 V at (78.46, −4.0); J7.2 +12 V at (83.54, −4.0) |
| J6 centre, rotation | (94.0, −4.0), 0°. J6.1 GND at (91.46, −4.0); J6.2 −12 V at (96.54, −4.0) |
| Wire entry | Toward −y, the upper edge (y = −10), away from the USB edge (x = 0) |
| Order from the wire side, left to right | −12 V, GND, +12 V, +5 V (as before) |
| Courtyards | y −9.895…0.895, 0.105 mm inside the edge; J6 is 3.02 mm from the H4 exclusion; nothing leaves the 110 × 95 mm outline |
| Front labels (F.SilkS, 1.0 mm, not mirrored) | Horizontal at y = 1.6: +5V at x = 80.5, +12V at 84.5, GND at 91.46, −12V at 96.54 |
| Rear labels (B.SilkS, 1.5 mm bold, mirrored) | Turned 90° at (pin x, 1.0), because the 5.08 mm pin pitch is narrower than the text |
| P1 legend | `P1 L>R: NC PDOK GND NC` at (64.1, −0.75). Meaning: P1 contacts from left to right are 1 NC, 2 PDOK, 3 GND, 4 NC |

| Check | Result |
| --- | --- |
| Base | Saved B20 from Git, `03ca5a249de03a7e…` |
| Reproducibility | Two builds from the Git base give the same unfilled PCB `76b8306bf0246e01…` and identical routes |
| Finalization (`refill-finalization.json`, `.log`) | Two fresh refills byte-identical; non-fill geometry and 11,178 native identities unchanged; final PCB `2efec5f268d46a2a…` |
| DRC with refill and schematic parity, KiCad 10.0.6 pinned image | 0 errors, 0 unconnected, 0 parity; only the four reviewed J6 / J7 / J10 / J11 `lib_footprint_mismatch` warnings |
| Change boundary (`verification.json`) | PASS. Only J6 and J7 moved; pin nets unchanged; 21 tracks removed, exactly the four displaced low-current chains; 93 tracks and 16 vias added on P12_OUT, P5_OUT, M12_OUT, M12_DG, P5_SUP, EN_E and P5_PRE; no GND via removed; zone outlines, cooler exclusions and the outline unchanged |
| ERC | Not needed: the schematic and its spec are unchanged (J6.1 GND, J6.2 M12_OUT, J7.1 P5_OUT, J7.2 P12_OUT); parity is 0 |

## +12 V branch against the DS-252 targets (CALCULATED, `verification.json`)

| Target | Limit | Candidate |
| --- | --- | --- |
| Width | 1.0 mm or a pour; one neck ≤ 5 mm at 0.8 mm | 1.0 mm for all 47.2 mm; no neck used |
| Vias per layer change | ≥ 2 | 2 |
| Layer changes | ≤ 3 | 1 (B.Cu 40.2 mm, F.Cu 7.0 mm) |
| Added resistance | ≤ 25 mΩ | 23.8 mΩ |
| Drop at 1.7 A | ≤ 45 mV | 40.4 mV |
| Rise at 2.1 A | ≤ 10 °C | 7.4 °C (IPC-2221 external) |

- The route is a constrained 0.1 mm grid search (`tooling/route2.py`) with the source region, the rip-up allowance and
  the kept nets set by hand in `tooling/plan.json`. It is not an interactive hand route and it has had no layout review.
- **Four low-current nets moved to open the corridor.** Each is 0.2 mm wide and was re-routed whole between its
  existing ends: M12_DG (20.0 mm on B.Cu, no via), P5_SUP (12.4 mm, 2 vias, 3.6 mm on In2.Cu), EN_E (25.5 mm,
  2 vias, 3.3 mm on In2.Cu) and P5_PRE (22.6 mm, 1 via, 15.1 mm on In2.Cu). No part other than J6 / J7 moved.
- **REF25 and SV12 were kept in place on purpose.** Letting them move gives a 45.9 mm all-B.Cu +12 V branch with no
  via (22.5 mΩ), but it re-routes the 2.5 V reference over 65.7 mm with four vias and the +12 V sense net. The
  candidate keeps the reference and sense copper untouched and still meets every target.
- The In2.Cu sections of the displaced nets cross a plane layer; their effect on the plane and on return paths was
  not reviewed.

## Other new copper (CALCULATED)

| Rail | New branch | Width | Layer changes | Added resistance | Drop at continuous load | Rise at maximum load |
| --- | --- | --- | --- | --- | --- | --- |
| +5 V | 60.6 mm to J7.1 | 0.6 mm | 3, single vias | 53.1 mΩ | 15.9 mV at 0.3 A | 0.7 °C at 0.5 A |
| −12 V | 47.8 mm on B.Cu to J6.2 | 1.5 mm | 0 | 15.7 mΩ | 25.1 mV at 1.6 A | 3.4 °C at 2.0 A |

- DS-252 accepted these two branches on the branch figures above. **The −12 V row covers the new branch only and is
  superseded by the layout review below, which finds its feed not fit for load current.**
- The old trunks stay and still feed J10, J11 and the discharge cells. At each old rail pad two vias and short 1.5 mm
  bars replace the plated terminal hole that joined F.Cu and B.Cu.
- Figures are for the new branches only. Loop, current, thermal and D2 discharge reports were not re-derived.

## Layout review of the candidate copper (DS-253) — one finding blocks adoption

Records are in `layout-review/`. Everything is a desk screen on the candidate PCB `2efec5f2…`; nothing is measured and
no saved report is replaced.

**Blocking: the −12 V feed to J6.2 is discharge-cell copper, not a load trunk.** The new 1.5 mm branch starts at the
−12 V discharge cell in the upper strip. The only copper from Q6 to that cell is a 1.0 mm track on In2.Cu (17.5 µm
copper, 9.65 mm long) entered through a single 0.3 mm via at (58.7, 33.65), then 0.83 mm of 0.8 mm track.

| Q6.9 → J6.2, whole path (`rail-path-review.json`) | Saved board | Candidate |
| --- | --- | --- |
| Length | 59.6 mm | 121.7 mm |
| Calculated resistance, drop at 1.6 A | 30.9 mΩ, 49.4 mV | 52.5 mΩ, 84.0 mV |
| Worst segment rise, IPC-2221, at 1.6 A / 2.0 A | 4.0 / 6.7 °C (1.0 mm outer) | **60.7 / 100.9 °C (1.0 mm on In2.Cu)** |
| Weakest layer change, rise at 1.6 A / 2.0 A | 2 vias, 2.3 / 3.8 °C | **1 via, 11.1 / 18.5 °C** |

- `current-check.candidate.json` reports the single via (worst via rise 3.0 → 11.1 °C continuous) but rates the path
  by its narrowest width only (0.8 mm on B.Cu, 5.8 °C). It does not rate the inner-layer section;
  `tooling/review_rails.py` does, with the same functions and constants.
- The branch figures recorded earlier (15.7 mΩ, 25.1 mV) left this feed out. The −12 V branch needs a new route from
  the real trunk (the three-via group at (58.2, 48.0) on B.Cu) before adoption. Not done here.

**A new −12 V route was searched and the targets are NOT met (`layout-review/m12-route-search.json`).** Request:
from the trunk at the three-via group (58.2, 48.0) to J6.2, outer copper at least 1.5 mm, two vias per layer change,
whole path no worse than 30.9 mΩ / 49.4 mV at 1.6 A, at most 10 °C at 2.0 A, clear of the three hot loops. The
candidate PCB was not changed.

| Search (best of each kind) | New copper | Layer changes | Chains displaced | Whole path Q6.9 → J6.2 | Target |
| --- | --- | --- | --- | --- | --- |
| **Best: 1.5 mm, B.Cu, from beside the via group** | 99.6 mm | 0 | 18 | **34.1 mΩ, 54.5 mV**, 3.4 °C at 2.0 A | 30.9 mΩ, 49.4 mV: missed by 10 % |
| 1.2 mm to the upper strip, then 3.0 mm strip (assumed) | 72.7 + 36.6 mm | 1 | 3 | 44.1 mΩ, 70.5 mV | missed |
| 1.0 mm to the upper strip, then 3.0 mm strip (assumed) | 71.5 + 36.6 mm | 1 | 4 | 49.4 mΩ, 79.1 mV | missed |
| 1.0 mm to J6.2 | 98.1 mm | 3 | 4 | 57.7 mΩ, 92.3 mV | missed |

- The straight distance from the via group to J6.2 is 67 mm, which would give about 23.5 mΩ. No 1.5 mm corridor
  runs that way: every 1.5 mm route found goes round the right-hand side of the board. Removing the hot-loop
  keep-clear boxes, routing before the +12 V branch, or a cheaper rip-up did not shorten it.
- The best route meets the rise, via and hot-loop targets but not the resistance, and it displaces 18 low-current
  chains (among them SV5, TRK12, TRK5, VIN, EN_N, EN_E, RAMP_P5, FAULT_N, M12_G). Their re-routes were not completed
  or checked.
- Whole-path figures are estimates from the search lengths. A grid search is not a proof that no route exists. An
  interactive hand route, a part move near Q6 or a terminal position nearer the −12 V stage were not tried.

**Building that best route with all 18 chains re-routed (OSC DS-255) was attempted and stopped
(`layout-review/m12-ds255-attempt.json`).** Nothing was built and no DRC was run. The trunk itself is within the
35 mΩ limit (34.1 mΩ estimated), but three displaced chains fail the condition:

| Chain | Before | Best after | Limit |
| --- | --- | --- | --- |
| TRK5, one segment | 6.6 mm | 20.5 mm | 16.6 mm |
| TRK12, one segment | 6.0 mm | 126.9 mm | 16.0 mm |
| EN_E, one segment | | no route: its end lies inside the trunk's clearance | |

SV5 (53.6 → 50.3 mm) and the long TRK12 chain (31.2 → 31.4 mm) are within their limits. Chains without a limit grew
strongly: VIN 30.7 → 91.7 mm, FAULT_N 23.4 → 86.1 mm, P5_SUP 10.4 → 69.7 mm. Seven chains were not reached. Keeping
TRK5 in place makes the trunk 136 mm; keeping TRK5, SV5 and TRK12 leaves no trunk route.

**Moving J6 alone toward the −12 V stage (OSC DS-258) has no site (`layout-review/j6-site-scan.json`).** DS-255 was
withdrawn. Every J6 centre from x = 14 to 72 on y = −4 was screened against the saved placement. No position can be
cleared by moving at most four discharge-cell passives or SOT-23 parts by at most 3 mm: from x = 14 to 49 the strip
holds the −12 V discharge resistors (2512), Q55, CSO3 and the sequencing parts, and from x = 50 the courtyard
reaches the P1 / TP3–TP5 pogo pads. Nothing was moved, routed or built.

| Best three J6 centres | Parts in the way | Not movable under the rule | Largest clearing move | Route estimate if it were cleared |
| --- | --- | --- | --- | --- |
| x = 23.0 | CSO3, R76, R82 | CSO3 (5.5 mm), R76 (2512, 6.0 mm) | 6.0 mm | none: the J6.2 pad position is blocked on B.Cu |
| x = 14.0 | C19, C23, CSO3 | all three (4.3–4.4 mm; not discharge-cell parts) | 4.4 mm | 1.2 mm, 69.7 mm, one two-via layer change: 36.8 mΩ, 58.9 mV at 1.6 A, 4.9 °C at 2.0 A; four chains displaced |
| x = 45.5 | nine parts | Q13, Q9, Q55, RXN3 (4.6–7.1 mm) | 7.1 mm | none: the J6.2 pad position is blocked on B.Cu |

The clearing moves are optimistic: they are not checked against the neighbouring parts. The x = 14.0 estimate is
above the 35 mΩ target and under the 40 mΩ ceiling; its four displaced chains (P12_OUT, P5_OUT, EN_N, ARM_GND) were
not re-routed. The J6 → PE-J67 wire length is not recorded because J6 has no position.

**The −12 V feed is to be routed in the KiCad GUI (OSC DS-261, re-searched under DS-263).** The package is
[`boards/board-b20-m12-hand-route-candidate/`](../../../boards/board-b20-m12-hand-route-candidate/README.md): this
candidate with J6.2 unrouted, a guide drawing on User.1, a brief and an operator script. No route has been made in the
GUI. The DS-263 re-search has a plan that passes on paper (37.3 mΩ on the new copper, 9.5 °C at 2.0 A, DRC clean on a
copy); its README lists the figures and the open review point at L5 and L7.

**The one bounded attempt with J6 at (14.0, −4.0) stopped at the part screen (OSC DS-259,
`layout-review/j6-x14-part-screen.json`).** Nothing was moved or routed.

| Part | Role (B20 spec) | Result |
| --- | --- | --- |
| CSO3 | 47 µF polymer output capacitor of the P5_SUP supervisory buck U14; not a stage input capacitor, not in a hot-loop box | **No clear position within 5.0 mm** (R76, C1 and the new J6 courtyard surround it) |
| C19 (C4D) | 100 nF supply bypass of U4 | **No clear position within 5.0 mm.** Its rail pad is already 94.9 mm from U4.8, so the 3.0 mm bypass rule cannot hold |
| C23 (C11D) | 100 nF supply bypass of U11 | Four clear positions, nearest 4.67 mm away. Its rail pad is already 47.8 mm from U11.1, so the 3.0 mm bypass rule cannot hold |

The two distances are a property of the saved board, not of this candidate: C19 and C23 stand in the upper strip, far
from the ICs their spec names give them. On pad distances alone, the nearest P5_SUP capacitor to U4.8 is 33.9 mm away
and to U11.1 26.7 mm. This was not reviewed further here.

**+12 V and +5 V whole paths are better than the saved board.** Q2.9 → J7.2: 68.4 mm, 34.0 mΩ, 57.8 mV becomes
50.4 mm, 25.4 mΩ, 43.1 mV at 1.7 A; narrowest width 1.0 mm on outer layers (4.6 °C at 1.7 A, 7.4 °C at 2.1 A); its
two-via group rates 2.6 / 4.3 °C against 1.1 / 1.7 °C for the saved three-via group. Q4.9 → J7.1: 80.1 mΩ becomes
52.5 mΩ, through four single-via layer changes at 0.3 A. The J10 / J11 feeds change by under 3 mΩ.

**No inner plane is cut (`layout-review.json`).**

- In2.Cu carries no zone on B20. It is a routing layer (88 nets already use it), so the In2.Cu sections of P5_SUP,
  EN_E and P5_PRE cut no plane.
- The In1.Cu GND plane stays one piece. It loses 29 mm² in 12 places: the antipads of the moved terminal pins and of
  the new vias. None is inside a switching cell; the longest is 2.5 mm. No new track is on In1.Cu. In1.Cu cover under
  the three hot loops is unchanged (95 %, 96 %, 81 %).
- No new via is inside a switching cell.

**Two new runs pass under the +5 V buck (stage B), below the unbroken In1.Cu plane.** For review, not blocking:

- P5_PRE runs 9.2 mm on In2.Cu under the stage B hot loop (U2, C7, D2), 5.0 mm in plan from the nearest switch-node
  copper.
- The +12 V output branch runs 9.9 mm on B.Cu under the same loop. Along its corridor the B.Cu GND pour is opened
  (146 mm² in one region; B.Cu pour pieces 41 → 43). The B.Cu pour is not the loop's reference plane; In1.Cu is.
- M12_DG, EN_E and P5_SUP stay clear of every hot loop (nearest 1.9 mm in plan, EN_E to stage B).
- Coupling of stage B switching noise into the +12 V output and into P5_PRE is not established by geometry. It needs
  a bench measurement.

**Re-derived reports (candidate outputs).** `report-input-receipt.candidate.json` (3,654 tracks, 856 vias),
`loop-check.candidate.json` (results identical to the saved report: hot loops and sense pairs untouched),
`current-check.candidate.json` (differences only on the three output rails, as above) and
`thermal-check.candidate.json` (results identical; its model has no track loss). The same pipeline run on the saved
PCB reproduces the committed receipt byte-for-byte. In the candidate current check the rows "J7.x → J10" and
"J6.2 → J10.1" describe a path through the terminal that load current no longer takes: J10 / J11 are fed from the
old trunks. `rail-path-review.json` gives the FET-to-header paths instead.

## Cooling plate

The PD20-Cooler-A1 plate does **not** fit this candidate: none of the four tails is inside an A1 relief. With the A1
screen's 2.0 mm connector clearance on every side the plate needs a relief over x 75.46…99.54, y −7.0…−1.0. That
leaves a 2.96 mm web to the H4 washer (DS-252 asks for at least 2.0 mm and prefers 3.0 mm) and 2.75 mm of plate to
its upper edge. The 2.0 mm shift alone reaches this; the H4-side relief clearance was not trimmed. R1 then only needs
to cover H1 / H2. The cooler contract, CAD and drawings were not changed.

## Mechanical checker rule (`tooling/verify-mechanics.patch`)

The saved `scripts/pcb/board-b20/verify-mechanics.py` is bound by hash in receipts and in the fixed review package,
so it is not edited here. The patch is the deliberate rule change to apply at adoption:

- a `--contract` option;
- terminal rotation and wire-entry direction read from the contract instead of the fixed Board B values;
- a `rail_labels.owner == "b20"` branch: B20 owns its front and back label positions, each label must be nearest
  its own pin and back text must be mirrored;
- the P1 legend text read from the contract and limited to the two approved strings.

| Run | Result |
| --- | --- |
| Patched checker, candidate contract (`mechanical.candidate.json`), candidate PCB | PASS (`mechanical-check.candidate.json`) |
| Patched checker, saved contract, saved PCB | PASS, byte-identical to the committed `boards/board-b20-draft/mechanical-check.json` |
| Unpatched checker, candidate PCB (negative control) | FAIL on terminal rotation, the P1 legend and the −12 V front label (`mechanical-check.unpatched-on-candidate.json`) |

The candidate contract records the full legend meaning; the PD20 documentation keeps it as well.

## NOT RUN, and why

Adoption is a later bounded task. The saved PCB hash is bound by about twenty records and a fixed package.

| Step | State |
| --- | --- |
| Replace the saved B20 PCB, `refill-finalization.json`, `mechanical.json` and `verify-mechanics.py` | NOT RUN: adoption |
| Cooler contract relief, CAD, drawings, receipts, assembly check, review package | NOT RUN: adoption; the review package is a fixed export |
| Loop, current, thermal, power and routing reports; D2 corners and decks | NOT RUN: they bind the saved PCB |
| Assembly preview, STEP datums, 3D preview data | NOT RUN: they bind the saved PCB; the local-only STEP derivatives were not checked for presence |
| C8465 owner bundle routing evidence, component validation for the new routing | NOT RUN: it describes the saved board |
| New −12 V route from the load trunk to J6.2 | SEARCHED, targets NOT met (best 34.1 mΩ against 30.9 mΩ, 18 chains displaced); no route was applied. Still blocks adoption |
| Power-layout and power-budget reports (`power-report.py`: polygon connectivity, ground stitches) | NOT RUN: the program reads and writes the saved board's files only |
| Noise coupled from the +5 V stage into the +12 V branch and P5_PRE; any field solve | NOT RUN; needs a bench measurement |
| Physical fit, wiring, screwdriver access, insulation, any measurement | NOT RUN |

## Replay

```sh
mkdir -p tmp/b20t && cp manufacturing/verification/pd20-b20-terminal-move-20261130/tooling/* tmp/b20t/
git show 630d30f1:boards/board-b20-draft/board-b20-draft.kicad_pcb > tmp/b20t/base-git.kicad_pcb
bash tmp/b20t/build.sh tmp/b20t/base-git.kicad_pcb tmp/b20t/a          # unfilled 76b8306b…
bash $HOME/.claude/scripts/heavy-guard.sh -- python3 scripts/pcb/board-b20/finalize_refill.py tmp/b20t/a.kicad_pcb \
  tmp/b20t/final/board-b20-draft.kicad_pcb --project boards/board-b20-draft/board-b20-draft.kicad_pro \
  --receipt tmp/b20t/final/refill-finalization.json                    # final 2efec5f2…
bash tmp/b20t/k.sh py tmp/b20t/dump_t.py tmp/b20t/base-git.kicad_pcb tmp/b20t/base-git.dump.json
bash tmp/b20t/k.sh py tmp/b20t/dump_t.py tmp/b20t/final/board-b20-draft.kicad_pcb tmp/b20t/board-b20-draft.dump.json
python3 tmp/b20t/verify_t.py tmp/b20t/base-git.dump.json tmp/b20t/board-b20-draft.dump.json tmp/b20t/plan.json \
  tmp/b20t/a.routes.json tmp/b20t/verification.json

# Mechanical checker with the rule change. The copy must sit beside the saved checker; delete it afterwards.
cp scripts/pcb/board-b20/verify-mechanics.py scripts/pcb/board-b20/verify-mechanics-candidate.py
patch scripts/pcb/board-b20/verify-mechanics-candidate.py tmp/b20t/verify-mechanics.patch
bash scripts/pcb/pd15-cooler/kicad-native.sh python3 scripts/pcb/board-b20/verify-mechanics-candidate.py \
  tmp/b20t/final/board-b20-draft.kicad_pcb \
  --contract manufacturing/verification/pd20-b20-terminal-move-20261130/mechanical.candidate.json \
  --output tmp/b20t/mechanical-check.candidate.json
rm scripts/pcb/board-b20/verify-mechanics-candidate.py
```

Layout review (candidate reports go to `tmp/b20t/reports/`):

```sh
D=scripts/pcb/board-b20; C=tmp/b20t/final/board-b20-draft.kicad_pcb; O=tmp/b20t/reports; mkdir -p $O
bash scripts/pcb/pd15-cooler/kicad-native.sh python3 $D/dump-geom.py $C > $O/geom.json
bash scripts/pcb/pd15-cooler/kicad-native.sh python3 $D/read-routed-copper.py $C \
  boards/board-b20-draft/report-input-receipt.json $O/geom.json $O/routes.json $O/report-input-receipt.json
python3 $D/loop-check.py $O/geom.json $O/routes.json $O/loop-check.json
python3 $D/current-check.py $O/geom.json $O/routes.json $O/current-check.json
python3 $D/thermal-check.py $O/thermal-check.json $C
python3 tmp/b20t/review_rails.py $O/geom.json $O/routes.json $O/rail-path-review.json
bash tmp/b20t/k.sh py tmp/b20t/dump_fill.py tmp/b20t/base-git.kicad_pcb $O/fill-base-git.json
bash tmp/b20t/k.sh py tmp/b20t/dump_fill.py $C $O/fill-board-b20-draft.json
uv run tmp/b20t/review_planes.py tmp/b20t/base-git.dump.json tmp/b20t/board-b20-draft.dump.json \
  $O/fill-base-git.json $O/fill-board-b20-draft.json $O/geom.json $O/layout-review.json
```

`tooling/route2.py` is a 0.1 mm grid search on F.Cu, In2.Cu and B.Cu with the 0.20 mm clearance, a 0.05 mm margin,
deterministic tie-breaking and whole-chain rip-up of nets no wider than 0.25 mm; `edit_t.py` applies the plan with
pinned pcbnew and stable identities; `dump_t.py` and `verify_t.py` produce `verification.json`. In the stored receipt
and log the repository path is written `<repo>`.
