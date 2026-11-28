# PD15-Cooler-A1 native acceptance receipts (2026-11-29 JST)

Native KiCad receipts for the A1 Board B revision paired with the unchanged P15 draft. They are bound to
Board B `7ac8b31084ac220e408a03cdcc2fbbcee6a427ba7adf8fe99b6d6ab37ef69e0b`, P15
`97acc5f4c712f0be01dbc5d6809a5bd17ecdceb97f3e6a831bef94500117d065` and the contract hash recorded in
`summary.json`. Oracle: KiCad 10.0.6 linux/amd64,
`kicad/kicad@sha256:18693567392b80da435f9fa952ce3a3e534c66eb5a6033f5b9c80aa3b19dd3ec`, serialized by
`/tmp/kicad-native.lock` under the machine heavy guard on WSL2.

## Reproduce

```sh
git show 914cea18:boards/board-b/board-b.kicad_pcb > tmp/a1-baseline.kicad_pcb
bash scripts/pcb/pd15-cooler/run-native-acceptance.sh tmp/a1-baseline.kicad_pcb tmp/a1n <new-receipt-dir>
uv run --python 3.12 scripts/pcb/verify-step-datums.py --output <new>/step-datum-check.json
uv run --python 3.12 scripts/pcb/export-assembly-preview.py --board-b boards/board-b/board-b.kicad_pcb \
  --board-p board-p15 --project-dir boards/board-b --output <new-empty-dir> --kicad-cli <kicad-cli> --kicad-python <kicad-python>
uv run --python 3.12 scripts/pcb/pd15-cooler/check-cooler-assembly.py --receipt <new-empty-dir>/verification.json \
  --kicad-cli <kicad-cli> --output <new>/cooler-assembly-check.json --step-output <ignored-path>.step
```

`kicad-cli`/`kicad-python` are thin wrappers that call `scripts/pcb/pd15-cooler/kicad-native.sh`. Use `--python 3.12`;
`vtk==9.3.1` has no CPython 3.13 wheel.

## Contents

| File | Result |
| --- | --- |
| `drc-baseline-pass{1,2}.json`, `drc-current-pass{1,2}.json` | Refill/save + DRC, schematic parity, all severities: 0 errors, 0 unconnected, 0 parity; warnings identical (35 silk_over_copper, 3 lib_footprint_mismatch, 2 silk_overlap) |
| `drc-apply-replay.json`, `apply-receipt.json` | The retained one-time patch replayed from the baseline; after refill it equals the committed PCB apart from item UUIDs |
| `refill-stability.txt` | Fresh-process second refill byte-identical for both boards; committed bytes equal a fresh refill |
| `board-b-mechanics.json`, `baseline-board-b-mechanics.json` | `verify-board-b --board-p board-p15` with and without A1 |
| `power-layout.json`, `power-layout-self-test.json`, `baseline-power-layout.json` | Copper/return/thermal checks on native fills, pad-contact map, 18 negative controls |
| `change-boundary.json` | Semantic baseline→A1 comparison PASS |
| `p15-net-parity.json`, `p15-drc.json` | P15 unchanged: clean net parity; DRC 0 errors, 3 existing MH1–MH3 parity items |
| `native-owners.json` | Fresh placement keeps H1–H7 roles and emits H8–H11; finish precheck negative controls |
| `step-datum-check.json` | STEP/WRL datum verification PASS before the assembly export |
| `cooler-assembly-check.json` | Complete B + P15 + cooler + legs nominal-solid screen PASS (0 failures) |
| `summary.json` | Aggregated counts, statuses and helper/contract hashes |

The native B + P15 assembly receipt is `boards/board-b/assembly-preview-p15-a1/verification.json`. Assembled STEP
files are ignored local-only derivatives listed in `manufacturing/local-only-assembly-previews.json`.

These receipts establish native CAD acceptance of the A1 PCB revision. They do not establish physical fit, real tails
and solder, hardware tolerances, pad compression, insulation, retention or temperatures, and they are not an order or
a release. The fixed `manufacturing/releases/corner-support-review/` package is unchanged.
