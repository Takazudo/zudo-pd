# PD20 Cooler-A1 review package evidence (2026-11-29 UTC / 2026-11-30 JST)

Tracker [#347](https://github.com/Takazudo/zudo-pd/issues/347) (parent [#228](https://github.com/Takazudo/zudo-pd/issues/228)).
Package: [`manufacturing/releases/pd20-cooler-a1-review-20261130/`](../../releases/pd20-cooler-a1-review-20261130/ORDER-SHEET.md).
Completion claim: **current manufacturing package prepared and verified.** Nothing was uploaded, previewed at the
supplier, quoted, ordered, fabricated, programmed, energized or measured. Electrical acceptance is NOT ESTABLISHED;
T1–T8 and PD20-Cooler-A1 physical qualification are NOT RUN. No `VERSION` or order-count change.

## Bound revisions

| Item | Value |
| --- | --- |
| Board P r3 PCB | `3cc1affe9901063b3f6a02d5628bd18698304ada89d8e5bfffde3ff600e5782f` (unchanged) |
| B20 PCB (front-only, PD20-Cooler-A1 exclusions) | `03ca5a249de03a7e755951bcb5a45742dab201d00ddd0205a1d9d620ed2e7da5` (unchanged) |
| Cooler contract `boards/board-b20-draft/cooling/mechanical.json` | `ed7cce777e321f345576228281c30c965b9839efe3fe70d344e964cc2934d481` (unchanged) |
| Base main | `03bde773bdaf8589f013c3db60ef9148eb26db09` (#346 merge) |
| Export source commit (`manifest.json` `git_base`) | `a3bc8dc4fc191fef1be17b2d019fabc4900efaf6` |
| Package `manifest.json` | `5b4cf5168a069b82f3fcc4d7d7212decf347b413225229f8b7dda901fa7554cd` |

## Host and tools

Claude Code Cloud container, linux x86_64, Docker 29.9.3 (daemon started in the session),
`kicad/kicad@sha256:18693567392b80da435f9fa952ce3a3e534c66eb5a6033f5b9c80aa3b19dd3ec` (KiCad 10.0.6, linux/amd64)
through `scripts/pcb/pd20-cooler/bin/kicad-cli` and `kicad-python` (`/tmp/kicad-native.lock`), each heavy step under
`~/.claude/scripts/heavy-guard.sh`, one at a time. Host CAD: `uv run --python 3.12`, CadQuery 2.6.1. Gerber parsing:
`uv run --no-project --python 3.12 --with gerbonara==1.6.3 --with resvg-py`. Temporary files under the ignored
`tmp/` in the checkout. Logs below replace the checkout root with `${REPO}`.

## Steps and results

| Step | Command (repository root) | Result |
| --- | --- | --- |
| Baseline | `pnpm circuit:check` | PASS |
| Package inputs | Commits `6a87246`, `af586c3` (exporter PD20 mechanical packet; package notes) | Independent pre-export review: no blocking finding; its one low finding fixed in `af586c3` |
| STEP datums | `uv run --python 3.12 scripts/pcb/verify-step-datums.py --output tmp/step-datum-check.json` ([log](step-datum.log)) | PASS, 48 pairs, 0 translations; output identical to `footprints/kicad/step-datum-verification.json` |
| Pair preview, fresh directory | `assembly-preview.py --board-p board-p --output tmp/b20-assembly-preview-fresh` with both wrappers | PASS; every screen identical to the committed `verification.json`; only `model-paths.json` (output path), the renders and both STEP hashes differ |
| Pair preview, canonical path | Same command into `boards/board-b20-draft/assembly-preview/` after moving the committed folder aside ([log](assembly-preview.log)) | PASS; versus the committed folder only `top.png`, `bottom.png`, the stacked Board P STEP hash in `model-paths.json` and the two STEP / render hashes in `verification.json` changed. OpenCASCADE STEP output is not byte-reproducible (header timestamp and colour-style entity order), so the 2026-11-29 STEP bytes were not recovered and are not claimed |
| Complete cooler assembly | `check-cooler-assembly.py --output manufacturing/verification/pd20-cooler-a1-review-20261130/cooler-assembly-check.json --step-output boards/board-b20-draft/cooling/local-only/pd20-cooler-a1-installed-assembly-20261130.step` ([log](cooler-assembly.log)) | PASS; identical to the 2026-11-29 receipt except `native_receipt_sha256` (the regenerated preview) and the new local-only STEP. The 2026-11-29 receipt is unchanged |
| Export | `python3 scripts/pcb/export-jlcpcb.py manufacturing/releases/pd20-cooler-a1-review-20261130 --boards board-p board-b20-draft --kicad-cli …/bin/kicad-cli --kicad-python …/bin/kicad-python` ([log](export.log)) | PASS (below) |
| Full independent validation | `verify-jlcpcb.py --write` immediately after export ([log](verify-write.log)) | PASS; 186 `SHA256SUMS` entries |
| Read-only re-validation | `verify-jlcpcb.py <release> --out tmp/verify-readonly` after the package commit | PASS; `independent-validation.json` byte-identical; release unchanged |
| Upload-file integrity | `python3 scripts/pcb/pd20-order/verify-upload-files.py` | PASS 6/6, active pin `5b4cf516…` |

## Per-board export results

| Check | Board P r3 | B20 |
| --- | --- | --- |
| Copper layers | F.Cu, B.Cu | F.Cu, In1.Cu, In2.Cu, B.Cu |
| Outline (Gerber) | 27.05 × 40.05 mm (27 × 40 nominal) | 110.05 × 95.05 mm (110 × 95 nominal, staged contract) |
| Fitted / BOM lines | 44 / 27 | 294 / 88 |
| Sides | 22 Top, 22 Bottom | 294 Top |
| DRC (refill, schematic parity) | 0 errors, 0 unconnected; 95 warnings (57 silk_overlap, 30 silk_over_copper, 3 lib_footprint_issues, 3 lib_footprint_mismatch, 2 via_dangling); 3 parity items, the documented MH1–MH3 `extra_footprint` | 0 errors, 0 unconnected, 0 parity; 4 warnings, the reviewed J6 / J7 / J10 / J11 `lib_footprint_mismatch` |
| ERC | 0 errors; 27 `pin_to_pin` warnings (the dispositioned imported-symbol typing set) | 0 |
| Staged vs source geometry | `manufacturing_geometry_equal: true` | `manufacturing_geometry_equal: true` |
| Netlist vs spec, model paths, model bodies | PASS | PASS |

Board P r3's warning set and parity items equal `boards/board-p/r3-draft/native-drc.json` and the 2026-11-22 package
type for type. B20's zero-parity result does not remove Board P's MH1–MH3 parity items. No new error was suppressed and
no disposition broadened.

## Upload files

| File | SHA-256 |
| --- | --- |
| `board-p/board-p-gerbers.zip` | `3ee39a7e158c7c066a338f03fca7524264b6b78e3dee778708953a35a130c679` |
| `board-p/bom.csv` | `5a2b0fc01f7e26fc06d1f9fcbb7aa7cf8f27b3a8f6f11e90574d7dde7b53dcb8` |
| `board-p/cpl.csv` | `65ea17213125c8f6060ce3a869a86d9e2eb4ba20c02efb09c5f77647640362bf` |
| `board-b20-draft/board-b20-draft-gerbers.zip` | `20c9183d9ac819710c7c33f200e7df8670bcd4b61d167aac416d1c59160906bc` |
| `board-b20-draft/bom.csv` | `52b553966e5566bdb39f999329fc45c19b5a8d41af04ca5a8c7307676d41481e` |
| `board-b20-draft/cpl.csv` | `4ed3a8bd9cbf10e8627fe5f9d98bb0bd1fa67e440a52ae0cc61d896c591c8860` |

## Mechanical packet

`mechanical/selected-support/` carries the selected PD20-Cooler-A1 hardware under its repository paths, each locked in
both boards' `source_hashes`: the cooler contract and README, the drawing pack, plate STEP/DXF, pad-contact DXF and
tables, PD20-CS-A1 stop STEP/STL, the CAD generation receipt and geometric screen, the 2026-11-29 native acceptance
README and `summary.json`, this run's cooler assembly check, and the PD20 corner support (spec, README, STEP, STL,
mesh check). `mechanical/historical-hc11-supports/` keeps the HC-11 evidence that the preview's collar screen reads; it
is not the selected support. PD15 exports keep `mechanical/supports/` unchanged. No vendor PDF is included.

## Local-only files

Ignored and never committed, uploaded or put in Git LFS; listed in `manufacturing/local-only-assembly-previews.json`:

| Path | SHA-256 | Bytes |
| --- | --- | ---: |
| `manufacturing/releases/pd20-cooler-a1-review-20261130/mechanical/assembly/populated-stack.step` | `d5fe73d0253c9a7b12e8d82570999b3997c77dd0767f508514938db99bd89c3a` | 367,398,974 |
| `manufacturing/releases/pd20-cooler-a1-review-20261130/mechanical/assembly/board-p-stacked.step` | `fe57b8b7cd50135f8069e42c5f76e20374c0b1d5358318b86719129c0394338f` | 53,766,727 |
| `boards/board-b20-draft/assembly-preview/populated-stack.step` (same bytes) | `d5fe73d0…` | 367,398,974 |
| `boards/board-b20-draft/assembly-preview/board-p-stacked.step` (same bytes) | `fe57b8b7…` | 53,766,727 |
| `boards/board-b20-draft/cooling/local-only/pd20-cooler-a1-installed-assembly-20261130.step` | `0efc967bd415b6c550664d97ef2e00899202d230833075a7eaf98262fbf1c6ad` | 368,127,849 |

## Verification scope

- **Complete local verification** (`verify-jlcpcb.py`, with or without `--write`) checks every `SHA256SUMS` entry and so
  needs both package STEP files above plus a working tree matching every recorded source hash. It passed in this
  session. In a fresh clone it cannot pass and must be reported as NOT RUN, not as failed or passed.
- **Remotely repeatable** is only the upload-file integrity check (`verify-upload-files.py`, the Python gates and CI),
  which binds the six upload files to the pinned manifest. It is not an engineering replay.

## Not done here

Supplier upload, placement preview and quotation; quantity choice; exact-part supply confirmation for Board P D5
C523793, B20 R66 C861076, B20 RVU1 C861233 and B20 U11 / U12 C179864; plate profile/flatness capability, matched stop
supply, pad/alloy/hardware confirmation; merging circuit-dev-resources PR #10 (open at `3980e09`); NVM image (T4);
T1–T8 and cooler physical tests.
