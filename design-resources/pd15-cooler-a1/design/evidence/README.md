# A1 evidence index and status

All results apply to the explicitly named source/candidate bytes, with the scope below. A PASS in one row does not change any NOT RUN row.

| Evidence | Result and scope |
|---|---|
| source-identity.json | Pinned main revision and hashes of inspected source owners, current PCB pair and documents |
| BASELINE-VERIFICATION.md + logs | Before circuit audit PASS; 54 component tests PASS; schematic smoke/geometry PASS; exact command scopes |
| before-after-receipt.json + logs/circuit-check-candidate-after.log | After circuit audit PASS with the delivered candidate installed at its proper path in an isolated worktree; canonical checkout clean |
| candidate-edit-boundary.json | Semantic comparison PASS: only four board-only mounts/keepouts, the GND detour and removal of stale fills |
| pattern-a1.json | Actual both-face pad/track/zone/via/courtyard and corridor geometry for final coordinates |
| final-independent-review.json | Independent geometric acceptance with stated tolerance and registration conditions; source and output hashes |
| plate-clearance-screen.json | Supplemental source pad/head/patch/stop projection checks; no native claim |
| cad-validation.json | Valid individual solids, reimported STEP and DXF mount coordinates |
| mount-model-screen.json + MOUNT_MODEL_REVIEW.md | 98 fitted B+P15 models; both-face envelopes and current STEP/WRL bounds; H8 access finding |
| final-part-review.json + FINAL_PART_REVIEW.md | Independent STEP/DXF coordinate/topology and exact solid-intersection review |
| final-tolerance-review.json | Custom washer/gauge imports, registered stop lands, pilot recess and alignment-tool tolerance checks |
| step-datum-check.json | PASS, 48 current STEP/WRL pairs, zero normalization translations |
| thermal-sensitivity.json | CALCULATED heat-rejection and pad-force/strain sensitivity, not measurement |
| thermal-insulation-review.md | Independently reviewed material/thermal reasoning and scope limits |
| logs/board-b-drc-unavailable.log | UNAVAILABLE: KiCad 9.0.2 failed to load the KiCad 10-format source |
| logs/p15-preview-unavailable.log | UNAVAILABLE: explicit board-p15 fresh-output preview failed at display initialization; no passing native assembly output |
| runtime-versions.json | Actual local numerical/CAD runtime versions |
| audit-scripts/ | Exact supplemental audit source, retaining original workspace constants |
| visual-qa.json | Drawing PDF rendered and visually inspected, with page count and output identity |

## Source polygons versus final refill

board-b-geometry.json and board-p15-geometry.json are extracted from the current source. The thermal polygon contact areas and expected keepout/corridor consequences use those cached source fills. The final candidate deliberately has no stale filled polygons. Native refill, DRC, post-refill area/connectivity/current-path checks and native complete-assembly acceptance remain NOT RUN.

## Exact meaning of the circuit audit

The before/after circuit command passed the strict inventory/provider/generator-placement audit: 133 lines, 24 candidate records, 43 owner bundles; 6 integration cases and 9 negative routes; 5 generator specs, 467 placements, 17 exclusions, pin-asset check performed, fit=placement. It is not a native PCB geometric/electrical acceptance result.

## Historical evidence

No historical release or dated verification receipt was replaced or re-locked. The model screen compared current input/model identities and retained datum/instance bounds as a cross-check; it does not transplant a historical package's full PASS. The old local-only assembled STEP was unavailable, and a source passive-facts identity difference prevents claiming the whole old package is reproduced.

## Reproduction

Use the exact source commit and design parameters. The main package generator accepts --repo. Independent audit scripts preserve their original ROOT/BASE/OUT constants as executed evidence; adjust those explicitly and generate new receipts in a fresh output directory for another environment. Keep model inputs and paths intact. Their embedded local paths are not missing package outputs and are not a request to upload an assembled PCB STEP.

Physical fit, real tails and screw heads, PCB bow, pad force, compressed insulation, creep/retention, EMI and temperature have not been measured.
