# PD15 cooler: baseline verification receipt

Design research only. Source: `Takazudo/zudo-pd` main at
`914cea18c6c792f3506d6a41e77a4960e44e7303`, inspected 2026-11-29 JST.
This receipt does not adopt a cooler, qualify hardware, refresh a frozen package,
or authorize fabrication/programming/energization. Canonical Git-tracked source
remained unchanged (`git status --porcelain` empty after checks).

## Executed checks

| Command | Actual result | Evidence |
| --- | --- | --- |
| `pnpm circuit:check` | PASS, exit 0 | `circuit-check-before.log` |
| `python3 -m unittest discover -s .claude/skills/component-spec-audit/scripts -p 'test_*.py'` | PASS, 54 tests | `component-tests-before.log` |
| `bash scripts/schgen/run_smoke_test.sh` | PASS, including corrupted-label negative control | `schematic-smoke-before.log` |
| `python3 scripts/schgen/verify_geometry.py scripts/schgen/board_b_spec.py boards/board-b/board-b.kicad_sch` | PASS, 212 spec pins | `board-b-schematic-geometry-before.log` |
| `python3 scripts/schgen/verify_geometry.py scripts/schgen/board_p15_spec.py boards/board-p15/board-p15.kicad_sch` | PASS, 93 spec pins | `p15-schematic-geometry-before.log` |
| `uv run scripts/pcb/verify-step-datums.py --output <this directory>/step-datum-check.json` | PASS, 48 pairs, zero translations | `step-datum-check.json`, `step-datum-check.log` |
| `kicad-cli pcb drc --schematic-parity --format json --severity-all --output <this directory>/board-b-drc-unavailable.json boards/board-b/board-b.kicad_pcb` | UNAVAILABLE: installed 9.0.2 exits 3, "Failed to load board" | `board-b-drc-unavailable.log` |
| `uv run scripts/pcb/export-assembly-preview.py --board-p board-p15 --output <this directory>/p15-preview-attempt-1 --kicad-cli /usr/bin/kicad-cli --kicad-python /usr/bin/python3` | UNAVAILABLE: exits 1 at wx display initialization | `p15-preview-unavailable.log` |

The preview attempt used the correct P15 selector and a fresh directory. It
produced no passing assembly receipt. Fixing display alone would not resolve the
incompatible KiCad version. No assembled STEP derivative was uploaded.

The first attempted invocation of the shell smoke script accidentally used
`python3`; it produced a Python syntax error before executing any test. The
correct `bash` invocation above is the executed check result.

## Exact scope and tool identities

`pnpm circuit:check` ran the strict project audit and strict forward tests:

- 133 inventory lines, 24 candidates, 43 owner bundles; offline, no refresh.
- 6 integration cases and 9 negative routes.
- SCOPE: provider `led-generator-v1`, placements bound to 5 generator specs;
  133 lines, 467 placements, 17 exclusions; pin-asset check performed;
  `fit=placement`.
- Candidate SCOPE: 24 audited candidate records in 12 owners, excluded from
  placements, CAD binding, routing and publication.

Node was 24.22.3 and pnpm 11.25.0. The datum script's isolated `uv` environment
used CadQuery 2.6.1 and VTK 9.3.1; the JSON records complete actual versions and
hashes. The datum check scans the active common model inventory across Board B,
P15, P r3 and B20. It does not change the PD15 design binding to B + P15.

The datum PASS establishes sampled STEP/WRL surface correspondence only. It does
not establish exact manufacturer envelopes, physical fit, screw clearance,
PCB bending, pad compression, electrical insulation or thermal performance.

The required native oracle is:

`kicad/kicad@sha256:18693567392b80da435f9fa952ce3a3e534c66eb5a6033f5b9c80aa3b19dd3ec`

Version: **10.0.6**, platform `linux/amd64`. The current PCB file format is
`20260206`. This host has KiCad 9.0.2 and no Docker executable. No header
downgrade, substitute oracle, rule change or unavailable-as-PASS claim was used.
`baseline-identity.json` binds the checked source and verifier SHA-256 values.

## Required native candidate handoff

Use an isolated checkout/worktree at the source revision above, keep its relative
library/model paths intact, and install the candidate through its supplied
generator/patch. Do not overwrite a manufacturing release directory or historical
receipt. Run one native job at a time under the host's required heavy guard and
`/tmp/kicad-native.lock`. Preserve separate baseline and candidate logs.

1. Confirm the oracle digest/version and the exact candidate hashes. Run
   `pnpm circuit:check` before and after candidate application. If current main
   moved, reconcile the mechanical/power/source delta before applying the design.
2. On isolated baseline and candidate PCB copies with unchanged matching project
   rules and schematic sidecars, execute:

   ```sh
   kicad-cli pcb drc --refill-zones --save-board --schematic-parity \
     --format json --severity-all --output <fresh-report>.json <pcb>.kicad_pcb
   ```

   Repeat refill in a fresh native process. Review non-fill geometry preservation,
   saved copper, item identities and refill reproducibility. Require zero errors
   and zero unrouted connections. Review all warnings and parity differences;
   only the explicitly intended board-only mechanical footprints may be added.
3. Run the current Board B geometry/electrical verifiers on the final filled
   candidate with KiCad's Python interpreter (the repository Docker run scripts
   demonstrate the `broadwayd`/GTK display arrangement):

   ```sh
   python3 scripts/pcb/verify-board-b.py <pcb>.kicad_pcb \
     --project-dir <candidate-board-directory> --output <fresh-mechanics>.json
   python3 scripts/pcb/verify-power-layout.py <pcb>.kicad_pcb \
     --self-test --output <fresh-power-layout>.json
   python3 scripts/pcb/board-p15/pcb-net-parity.py \
     boards/board-p15/board-p15-draft.kicad_pcb \
     scripts/schgen/board_p15_spec.py <fresh-p15-parity>.json
   ```

   Preserve the seven ground stitches, polygon connectivity, segmented ground
   width policy, 12-via arrays for U4/U6/U7/U8 and all power-path thresholds.
   The unmodified verifier references `boards/board-p/mechanical.json` for the
   shared legacy mechanical contract; this is not permission to substitute the
   PD20 Board P into PD15. Check the actual P15 geometry as well.
4. Run the STEP datum check on the final candidate's model set, then run:

   ```sh
   uv run scripts/pcb/export-assembly-preview.py \
     --board-b <candidate-board-b>.kicad_pcb --board-p board-p15 \
     --project-dir <candidate-board-directory> --output <new-empty-destination> \
     --kicad-cli <10.0.6-cli> --kicad-python <10.0.6-python>
   ```

   This existing assembly script screens B/P15 bodies and substrates, not the new
   cooler hardware. Additionally screen every new screw, head, washer, bushing,
   stop, pad and plate on both faces, including conservative through-hole-tail
   envelopes, P15 service access and front-down installed legs. Record that
   separate cooler screen against exact CAD and PCB hashes.
5. Run schematic netlist/ERC checks as applicable and source/BOM/CPL parity.
   Preserve the existing P15 identity and interface. Generate new manufacturing
   files only to a fresh development destination after review; this design task
   does not authorize ordering or freezing a historical package.

Until these native steps complete, final refill, DRC, copper/ground-path
preservation after holes and the complete candidate assembly remain **NOT RUN**.
The independent drawing/geometry work can support design review, but cannot be
called native-verified fabrication readiness. Physical fit, insulation,
compression and temperature tests remain separate later work even after native
verification passes.
