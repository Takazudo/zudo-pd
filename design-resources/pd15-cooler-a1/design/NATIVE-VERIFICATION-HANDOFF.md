# PD15-Cooler-A1 — native verification handoff

## Starting state and limits

Use Takazudo/zudo-pd at 914cea18c6c792f3506d6a41e77a4960e44e7303. Re-read its AGENTS.md, CLAUDE.md and circuit/WORKFLOW.md. Review SOURCE-OWNER-HANDOFF.md in this package.

Candidate SHA-256:

9185acb7fd64b32ddb2f44013cde51159e1575439771ed051ec91ab10bb8f290

Native-required version: **KiCad 10.0.6**, linux/amd64, image:

kicad/kicad@sha256:18693567392b80da435f9fa952ce3a3e534c66eb5a6033f5b9c80aa3b19dd3ec

Installed 9.0.2 could not load the source board. Docker is unavailable in the design environment. The preview attempt explicitly selected board-p15 and a fresh output directory but failed at display initialization. No native candidate pass is claimed; changing the file header to let KiCad 9 read it is not valid verification.

The supplied candidate is deliberately UNFILLED. Never make ordering Gerbers directly from it. All final receipts must bind the final natively saved bytes, model inputs, rules, tool identity and exact Board B + P15 variant.

## Isolation and source ownership

An isolated detached worktree was created for the candidate circuit audit:

/workspace/scratch/f9d19db4e08b/pd15-cooler-review-worktree

The canonical main checkout remains unchanged. For another environment, create a NEW isolated checkout/worktree at the base commit, copy the candidate into its boards/board-b/board-b.kicad_pcb, and retain the matching board-b.kicad_pro and schematic sidecars. This preserves relative model/library paths. Do not open the standalone candidate in a different directory and interpret missing relative models as an assembly result.

No merge, push, PR, order, fabrication or programming/power action is authorized by this handoff.

Before acceptance, integrate the cooler definitions into the actual owners:

- A separate H8–H11 cooler collection in board_b_layout.py; do not extend the current index-dependent H1–H7 placement loop blindly.
- Dedicated mechanical contract and explicit cooler footprint generation; keep existing P15 mounts and leg supports unchanged.
- Identical custom footprint masters/library copies at the configured master/library roots.
- Preserve the GND detour in the routing owner; do not regenerate an unrouted placement board over the routed candidate.
- Extend native mechanical verification to H8–H11 and the new plate/stop/washer/gauge data.
- Separate copper zones from keepout rule areas in verify-power-layout.py. Current code assumes all board.Zones() entries are filled copper. Retain every current copper check and explicitly validate all four cooler rule areas rather than silently omitting them.
- Select/check the actual P15 assembly. verify-board-b.py currently reads board-p/mechanical.json for the shared legacy mating contract; that alone does not establish full B + P15 fit.

The source-owner work is not represented as complete in this design session. Its final candidate may receive new UUIDs; use semantic comparison and exact final hash receipts.

## Native job sequence

Use fresh dated development output directories for baseline and candidate; preserve all historical release directories and dated receipts. Respect the selected host's native-job heavy guard and /tmp/kicad-native.lock. Run native jobs sequentially.

1. Confirm the exact oracle digest/version, repo revision and inputs. Preserve original bytes and hashes. Run pnpm circuit:check before modification and after owner/candidate integration.

2. On a matching isolated baseline and then the candidate, run native refill/save + schematic-parity DRC:

~~~sh
kicad-cli pcb drc --refill-zones --save-board --schematic-parity \
  --format json --severity-all \
  --output <NEW_BASELINE_OR_CANDIDATE_REPORT>.json \
  <ISOLATED_BOARD_B>.kicad_pcb
~~~

Use the current repository's supported headless display wrapper when required. Do not use the unrelated PD20 pipeline as an implicit PD15 source selector.

Also obtain a fresh native DRC/parity result for the unchanged current P15 in its proper project context. Preserve source bytes and use the repository's correct schematic/project sidecar association for the draft PCB filename; do not interpret a missing companion schematic as a passing parity check.

3. Reopen the saved board in a fresh native process and repeat refill. Require stable resulting geometry/connectivity and explain any serialization-only differences. Verify that no existing component, via, outline, layer-stack or net assignment changed. Require zero DRC errors and zero unrouted connections; review every warning and parity difference. Only the intentionally board-only cooler footprints may be added. Do not add broad rule exclusions to make the candidate pass. If a rule area flags its own NPTH mechanical pad, resolve that narrowly with the pinned KiCad semantics while continuing to exclude all actual copper.

4. Run the native geometry and power checks on the final filled candidate with KiCad 10.0.6's Python. After the owner/verifier adaptations above, the relevant commands are:

~~~sh
<KICAD_10_PYTHON> scripts/pcb/verify-board-b.py \
  <FILLED_BOARD_B>.kicad_pcb \
  --project-dir <ISOLATED_BOARDS_BOARD_B_DIRECTORY> \
  --output <NEW_OUTPUT>/board-b-mechanics.json

<KICAD_10_PYTHON> scripts/pcb/verify-power-layout.py \
  <FILLED_BOARD_B>.kicad_pcb \
  --self-test --output <NEW_OUTPUT>/power-layout.json

python3 scripts/pcb/board-p15/pcb-net-parity.py \
  boards/board-p15/board-p15-draft.kicad_pcb \
  scripts/schgen/board_p15_spec.py \
  <NEW_OUTPUT>/p15-parity.json
~~~

Explicitly validate:

- Four H8–H11 Ø3.2 NPTHs at the A1 coordinates; copper radius ≥3.5 mm on F.Cu and B.Cu, plus every additional copper layer if stackup changes.
- Four board-only mechanical footprints and their BOM/CPL exclusions.
- Correct 1.0 mm GND branch, net continuity, adjacent signal clearance and current path.
- All 48 thermal vias in U4/U6/U7/U8 fields and their actual connected rear polygon ownership.
- All seven ground stitches at (40,54), (48,56), (58,60), (50,64), (48,62), (52,64), (54,64).
- Return corridor x31…65 at y54,60,67; current required aggregate and largest connected-run widths (20 mm and 10 mm respectively), and actual polygon connectivity.
- No double counting of shared GND copper, and no reassignment of U4/U8 negative-rail copper to GND.
- Recomputed pad contact polygon intersections and via-annulus coverage on the final fills.
- Existing P15 interface, H1–H7 functions, board outline, connectors and copper-current rules.

5. Run current STEP datum verification and then the assembly exporter, **always selecting P15**:

~~~sh
uv run scripts/pcb/verify-step-datums.py \
  --output <NEW_OUTPUT>/step-datum-check.json

uv run scripts/pcb/export-assembly-preview.py \
  --board-b <FILLED_BOARD_B>.kicad_pcb \
  --board-p board-p15 \
  --project-dir <ISOLATED_BOARDS_BOARD_B_DIRECTORY> \
  --output <NEW_EMPTY_P15_ASSEMBLY_OUTPUT> \
  --kicad-cli <KICAD_10_CLI> \
  --kicad-python <KICAD_10_PYTHON>
~~~

The default current board-p is PD20. Do not omit --board-p board-p15.

6. Add the actual cooler solids to a **local-only** complete assembly. The existing exporter does not include A1 automatically. Inspect both faces of every fastener, full P15 bodies/substrate, every front component, all old supports/heads and all rear tails.

Coordinate conventions for supplemental exact-solid work, with Board B front z=0, rear z=−1.6, world X=Xpcb and Y=−Ypcb:

- Plate STEP: translate by (8,−84,−5.8). Its +Z/z=3 face becomes the contact plane z=−2.8; its exposed outer face is z=−5.8.
- Stop STEP: rotate 180° about its local X axis, then translate to (Xhole,−Yhole,−1.6). Local z=0 is the PCB seat, lower pilot enters the PCB, flange extends towards the rear plate.
- Front washer spans world z=0…0.5; head spans 0.5…1.8.
- The installed rear outer plate face is world z=−5.8; rear washer/nut/screw tip extend beyond it.
- P15 must use its source transform and the 11.1 mm plane spacing, not a guessed mirrored replacement.

Use nominal solids and conservative dimensional envelopes. Check installed plate registration, stop centring, shoulder clearances, no stop bottoming, nut engagement, full-depth tail reliefs, H8 service sequence, front-down adhesive legs and connector/probe access. Annotate that actual solder fillet/tail dimensions and hardware tolerances still need measurement.

Keep assembled STEP artifacts local-only, including those generated by the repository exporter. Individual cooler part STEP files in this package are not an assembled PCB export. Do not introduce Git LFS.

7. Run appropriate schematic/netlist/ERC and electronic BOM/CPL/source identity checks, then pnpm circuit:check after the final source edits. Re-run only checks affected by changes, preserve complete scope summaries, and bind results to final saved bytes.

8. Prepare a NEW development fabrication-review package only after acceptance. Do not overwrite or re-lock manufacturing/releases/corner-support-review or any dated verification receipt. Re-run exact-source freshness gates for the new package.

## Separate later qualification

A clean native result means the CAD may be ready for fabrication review. It does not prove installed fit, compressed insulation, PCB bow, PEEK retention/creep or temperatures. Follow DESIGN-REVIEW.md's unpowered fit/compression/insulation plan and the separately authorized powered temperature plan. Preserve measured versus calculated labels throughout.
