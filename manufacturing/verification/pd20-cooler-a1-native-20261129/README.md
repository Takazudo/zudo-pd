# PD20-Cooler-A1 native acceptance (2026-11-29)

Tracker [#336](https://github.com/Takazudo/zudo-pd/issues/336). Design owner
[`boards/board-b20-draft/cooling/mechanical.json`](../../../boards/board-b20-draft/cooling/mechanical.json); site page
`doc/src/content/docs/pd20/cooling.md`. **Native and nominal CAD evidence only.** Physical fit, insulation, compression,
retention and temperature are NOT RUN. Nothing was uploaded, quoted, ordered, fabricated, programmed or energized.

## Bound revisions

| Item | SHA-256 |
| --- | --- |
| Pre-cooler B20 (main `85684a4c`, from #338 merge `102d0b5`) | `239e7912c190941e1044dda1eb573bb39755a09a2ef81f972611d7b1662baa1a` |
| Final B20 | `03ca5a249de03a7e755951bcb5a45742dab201d00ddd0205a1d9d620ed2e7da5` |
| Board P r3 (unchanged) | `3cc1affe9901063b3f6a02d5628bd18698304ada89d8e5bfffde3ff600e5782f` |
| Contract | `b15e197c3a7656dd17a2177f58de28300202bf36926295ad026ccf98f256e804` |

Native oracle: KiCad 10.0.6 linux/amd64, `kicad/kicad@sha256:18693567392b80da435f9fa952ce3a3e534c66eb5a6033f5b9c80aa3b19dd3ec`,
on WSL2 through `scripts/pcb/pd15-cooler/kicad-native.sh` (holds `/tmp/kicad-native.lock`) under the machine heavy guard.

## Results (`summary.json`, statuses parsed explicitly)

| Check | Result |
| --- | --- |
| Two independent fresh applies from the baseline | Byte-identical unfilled output |
| Committed B20 vs fresh replay (apply → finalizer) | Byte-identical (`03ca5a24…`) |
| `finalize_refill.py`: two fresh-process refills | Byte-identical; non-fill geometry and native item identities unchanged |
| B20 DRC with refill and schematic parity (both passes) | **0 errors, 0 unconnected, 0 parity**; only the four reviewed J6/J7/J10/J11 `lib_footprint_mismatch` warnings |
| Pre-cooler B20 through the same finalizer | Fixed point; same four warnings |
| Semantic change boundary | PASS: only four all-layer `PD20_COOLER_*` rule areas added and five GND vias removed (845 → 840); footprints, tracks, nets, outline, setup, stackup unchanged; fill changes local except the reviewed H6 GND_F island |
| Native cooler verifier | PASS; five mutations rejected (H4 missing In1.Cu, H6 missing In2.Cu, via in H5, In2.Cu track in H7, removed via restored) |
| Omitted-In2.Cu candidate | Rejected by the native verifier (FAIL) and by the boundary comparator (FAIL), as required |
| B20 mechanics (`verify-mechanics.py`) | PASS |
| Board P r3 DRC (unchanged, separate) | 0 errors, 95 warnings, 0 unconnected, 3 parity (the documented MH1–MH3 baseline); not part of the B20 zero-parity claim |
| STEP datums (`verify-step-datums.py`) | PASS, 48 pairs (run before assembly export) |
| Pair assembly preview (`assembly-preview.py --board-p board-p`, wrapper executables) | PASS, `boards/board-b20-draft/assembly-preview/verification.json` |
| Complete cooler assembly (`check-cooler-assembly.py`) | PASS: no unintended intersections among cooler, supports, 294 B20 and 44 Board P r3 parts and both substrates; nearest leaded tail (J11.1, +0.5 mm fillet) 1.6 mm from the plate; nearest uncovered thermal-hole solder envelope (U2.9, 0.25 mm assumed) 0.81 mm; nearest H1–H3 head envelope (H3) 2.0 mm; no driver column obstructed; support poles 0.275 mm (H5/Q52), 1.25 mm (H6/R68), 5.19 mm (H7/C23), 6.45 mm (H4/R64) from the nearest component; 11 input-validator negative controls rejected |

## Files

| File | Content |
| --- | --- |
| `apply-receipt-A.json`, `apply-receipt-B.json` | Two independent fresh applies from the baseline; byte-identical unfilled output |
| `refill-finalization.json`, `-drc-1/2.json` | `scripts/pcb/board-b20/finalize_refill.py`: two fresh-process refills, DRC with schematic parity |
| `baseline-refill-finalization*.json` | The same finalizer on the pre-cooler B20 (warning baseline) |
| `change-boundary.json` | Semantic before/after comparator |
| `cooler-native.json` | Native cooler verifier with five self-test mutations |
| `negative-omit-in2-*.json` | Deliberately defective candidate (rule areas without In2.Cu) rejected by both checkers |
| `b20-mechanics.json` | `scripts/pcb/board-b20/verify-mechanics.py` on the candidate |
| `board-p-drc.json` | Board P r3 DRC, reported separately (its documented baseline findings are not part of the B20 claim) |
| `cooler-assembly-check.json` | Complete B20 + Board P r3 + cooler + supports CAD screen and its input-validator negative controls |
| `summary.json` | Parsed statuses and checks |

The complete assembly STEP is a local-only, ignored derivative
(`boards/board-b20-draft/cooling/local-only/pd20-cooler-a1-installed-assembly.step`, hash in
`manufacturing/local-only-assembly-previews.json`).

## Replay

```sh
git show 85684a4c:boards/board-b20-draft/board-b20-draft.kicad_pcb > tmp/b20-pre-cooler.kicad_pcb
bash $HOME/.claude/scripts/heavy-guard.sh -- bash scripts/pcb/pd20-cooler/run-native-acceptance.sh \
  tmp/b20-pre-cooler.kicad_pcb tmp/pd20-native <new-receipt-dir>
TMPDIR=$PWD/tmp/tmpdir uv run --python 3.12 scripts/pcb/pd20-cooler/check-cooler-assembly.py \
  --kicad-cli $PWD/scripts/pcb/pd20-cooler/bin/kicad-cli --output <new>/cooler-assembly-check.json \
  --step-output boards/board-b20-draft/cooling/local-only/pd20-cooler-a1-installed-assembly.step
```
