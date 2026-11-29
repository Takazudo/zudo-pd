# PD20-Cooler-A1 tools

PD20-only owners for the B20 backside cooler. The canonical contract is
[`boards/board-b20-draft/cooling/mechanical.json`](../../../boards/board-b20-draft/cooling/mechanical.json). Nothing here
reads or changes the PD15 cooler contract or helper (`scripts/pcb/board_b_cooler.py`) or the shared Board B mounting
constants (`board_b_layout.MOUNTING_HOLES`). Shared code that is reused read-only: the pinned native wrapper
`scripts/pcb/pd15-cooler/kicad-native.sh`, the B20 finalizer and its fill helpers (`scripts/pcb/board-b20/`), the
assembly exporter `scripts/pcb/export-assembly-preview.py` and `scripts/schgen/sexp.py`. The CAD generator takes the
Board P projection from the B20 contract's `pd_stack` transform, not from `board_b_layout.py`.

| File | Role | Runtime |
| --- | --- | --- |
| `b20_cooler.py` | Contract access, rule-area builder and native verification helpers | pure Python + optional pcbnew |
| `apply-pd20-cooler.py` | One-time bounded edit of the saved B20: removes the five contract GND vias, adds `PD20_COOLER_H4..H7` on F.Cu/In1.Cu/In2.Cu/B.Cu. `--omit-layer` builds a defective negative control only | KiCad 10.0.6 Python |
| `compare-b20-revisions.py` | Semantic before/after change boundary (footprints, nets, tracks, vias, zones, setup, graphics, fill locality) | host Python |
| `verify-b20-cooler.py` | Native verification of a refilled B20; `--self-test` proves rejection of five mutations | KiCad 10.0.6 Python |
| `run-native-acceptance.sh` | Replay driver: two applies, `finalize_refill.py` on candidate and baseline, comparator, verifier, omitted-layer negative control, B20 mechanics, Board P r3 DRC, `summary.json` | heavy guard + pinned Docker |
| `check-cooler-assembly.py` | Complete B20 + Board P r3 + cooler + supports CAD screen; fail-closed input validators with `--self-test-only` | uv, CadQuery 2.6.1 |
| `cad/` | Deterministic plate/stop CAD, drawings, tables, screens and drawing pack (`--check` byte-compares) | uv, pinned CAD stack |
| `test_pd20_cooler.py` | Host freshness and binding gate (in `circuit/scripts/run-python-gates.sh`): every native source hash, CAD input/generator/output hash, assembly-check binding and published drawing; no absolute paths in receipts | host Python |
| `bin/kicad-cli`, `bin/kicad-python` | Executable wrappers for tools that take `--kicad-cli` / `--kicad-python`; they call the pinned native wrapper | bash |

The saved B20 PCB is canonical. Do not replay `scripts/pcb/board-b20/run.sh`, `build-draft.py`, `route.py` or
`placement-lock.json`; they rebuild older 110 × 85 mm generations.

## Replay

```sh
git show 85684a4c:boards/board-b20-draft/board-b20-draft.kicad_pcb > tmp/b20-pre-cooler.kicad_pcb
bash $HOME/.claude/scripts/heavy-guard.sh -- bash scripts/pcb/pd20-cooler/run-native-acceptance.sh \
  tmp/b20-pre-cooler.kicad_pcb tmp/pd20-native tmp/pd20-native-receipts
uv run scripts/pcb/pd20-cooler/cad/generate-cooler-cad.py --check
```

`summary.json` parses every inner status; a zero shell exit alone is not acceptance. The assembly check needs the
local-only native assembly preview and real wrapper executables for `--kicad-cli` / `--kicad-python` (see the native
receipt README).
