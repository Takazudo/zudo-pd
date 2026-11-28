# B20 upper-edge extension and front-only population (2026-11-28, #337)

Owner direction: [#337](https://github.com/Takazudo/zudo-pd/issues/337). Decision record:
`dec-b20-upper-edge-front-only` in `scripts/schgen/decisions.json`. It supersedes `dec-b20-d2-back-side-layout` and
the 110 × 85 mm outline for B20 only. PD15 Board B (`boards/board-b/`, `scripts/pcb/board_b_layout.py`,
`boards/board-b/mechanical.json`) and Board P r3 are unchanged.

**What this establishes:** a reproducible bounded native edit of the saved B20 PCB, native DRC/parity, re-derived
desk reports, recomputed D2 parasitic corners with re-run post-hoc decks, mechanical contract checks, STEP datums,
a pair assembly preview and a verified development export, all from the same PCB bytes. **What it does not
establish:** electrical, thermal or physical acceptance, supplier acceptance or an order package. Nothing was
uploaded, quoted, ordered, fabricated, programmed or energized.

## Inputs and outputs

| Item | SHA-256 |
| --- | --- |
| Base main `914cea18`, B20 PCB | `b4de1f6bae5221cd898990edcac0e2899062aa2fcbdc9eed8d0faa80687b53be` |
| Edited, unfilled PCB (two independent builds) | `4520df7442631266073bf803daccce78c04a36175e58ac187c2c36404cdb8899` |
| Final B20 PCB after two-refill finalization | `239e7912c190941e1044dda1eb573bb39755a09a2ef81f972611d7b1662baa1a` |
| Board P r3 PCB (unchanged, byte-identical) | `3cc1affe9901063b3f6a02d5628bd18698304ada89d8e5bfffde3ff600e5782f` |
| B20 schematic (regenerated, unchanged) | `6e6c550b932d60b52af37e9247aea2393d8e239f7db21e45e4ca7101c35cf9f5` |
| B20 contract `boards/board-b20-draft/mechanical.json` | `8714cec5a76be7bbafb56cf4fa058aa4b549aff18fdc7a64a5bfdf241aa48711` |

Native tooling: KiCad 10.0.6, image
`kicad/kicad@sha256:18693567392b80da435f9fa952ce3a3e534c66eb5a6033f5b9c80aa3b19dd3ec`, through the recorded
wrappers of `manufacturing/verification/pd20-native-d2-layout-20261114/execution.json` (same SHA-256 values).
Host router: `scripts/pcb/board-b20/astar.c` compiled by `tooling/d2route.py`.

## Geometry

| Feature | Before | After |
| --- | --- | --- |
| Outline (x, y) | 0..110, 0..85 (110 × 85 mm) | 0..110, −10..85 (110 × 95 mm) |
| H7 / H4 (Ø3.0 mm) | (4, 4) / (106, 4) | (4, −6) / (106, −6) |
| H5 / H6 (Ø3.0 mm) | (4, 81) / (106, 81) | unchanged |
| H1–H3, J5, J6, J7, J10, J11 | Board B positions | unchanged (bottom edge and J10/J11 mating face at y = 85) |
| P1 / TP3–TP5 | y = 1.8, x = 56.19–71.43 | y = −8.2, same x, pitch, order and 1.8 mm edge gap |
| P1 legend | y = 1.2 | y = −8.8 |

The Ø3.0 mm holes stay Ø3.0 mm. They are not qualified M3 clearance. Board P r3 mates through the unchanged
transform P(x, y) → B(y − 0.5, x + 12) at 11.1 mm board-plane spacing. The four-layer stackup is unchanged.

## Placement and copper (`layout-diff.json`)

- **Flipped B.Cu → F.Cu (26, exactly the D2 set):** C44, C45, CDG12, CDG5, D4, D5, Q13, Q51, Q52, Q55, Q7, Q8, Q9,
  R76, R81, R82, RDG12, RDG5, RSQ1–RSQ4, RX12, RX5, RXN2, RXN3. Their UUIDs, fields and paths are kept.
- **+12 / +5 V cluster** beside J6 / J7 at x = 3–18, y = 71–83 (RX5, RX12, Q51, Q52, RDG12, CDG12, RDG5, CDG5).
  **−12 V switch and sequencer** in the new strip at y = −8 to 1 (R76, RXN2, RXN3, Q55, D4, C44, C45, Q7–Q9, Q13,
  RSQ1–RSQ4, D5, R81, R82).
- **Other F.Cu moves (bounded):** CSO3, C19 and C23 moved up into the strip so the +12 V / +5 V cluster has room.
  H4, H7, P1, TP3–TP5 shifted −10 mm in y. No other footprint moved.
- **After:** zero footprints on the rear; 294 BOM placements, all top. P1/TP3–TP5 stay bare pads outside BOM/CPL.
- **Copper:** 120 tracks and 29 vias removed, 136 tracks and 62 vias added, only on the D2 nets, their rails
  (P12_OUT, P5_OUT, M12_OUT, P5_SUP, DIS_P), GND stitching and the four probe nets. No D12 net copper changed.
  Pulse paths are 1.5 mm F.Cu (P12_DX 2, P5_DX 2, each M12_DX* 1 segment, no vias). P12_DX also keeps a 0.25 mm,
  0.22 mm stub that lies almost entirely on RX12 pad 1 copper (its round end passes the pad edge by about 0.09 mm);
  it is not in the current path and DRC accepts it.
- Rear copper and pours stay. The GND pours extend into the new strip.

## Native results

| Check | Result |
| --- | --- |
| Reproducibility | Two independent builds (`tooling/logs/build-b20x.log`, `build-b20y.log`) and a third replay from the preserved `tooling/` with the base PCB taken from Git (`replay-preserved-tooling.log`) give the same unfilled PCB `4520df74…` |
| Finalization (`refill-finalization.log`, `boards/board-b20-draft/refill-finalization.json`) | Two fresh refills byte-identical; non-fill geometry and 11,091 native identities unchanged |
| DRC with refill and schematic parity | 0 errors, 0 unconnected, 0 parity; only the four reviewed J6/J7/J10/J11 `lib_footprint_mismatch` warnings |
| Schematic | `gen_b20_components.py --check` PASS; `gen_schematic.py` regenerates byte-identical output |
| Board P r3 baseline | Byte-identical; DRC 95 warnings, 0 unconnected, 3 parity (MH1–MH3), as documented |
| Reports | `report-input-receipt`, loop, current, thermal and power reports re-derived from the saved copper (3,582 tracks, 845 vias) |
| Mechanics (`boards/board-b20-draft/mechanical-check.json`) | PASS against the B20 contract, including the new front-only check |
| STEP datums (`footprints/kicad/step-datum-verification.json`) | 48 model pairs PASS |
| Pair assembly preview (`boards/board-b20-draft/assembly-preview/`) | PASS; populated cross-board, C5 envelope and support-collar screens PASS |

The desk thermal screen keeps crediting only the populated 110 × 85 mm area (0.0187 m², both faces), so the empty
10 mm strip is not counted as cooling and the thermal figures are unchanged (continuous D3 TJ 99.0–120.1 °C at maximum
RDS).

## D2 recalculation from the saved copper (`d2/`)

All values are CALCULATED or SIM, never measured.

**Loop resistance** (`d2/loop-resistance.txt`, unchanged `loop-resistance.py`, 1 oz, 20 °C):

| Rail | Part | To J7 / J6 | To J10 | To J11 | Earlier layout (J7/J6, J10, J11) |
| --- | --- | --- | --- | --- | --- |
| +12 V | RX12 | 3.8 mΩ | 22.6 mΩ | 43.2 mΩ | 3.4 / 22 / 43 mΩ |
| +5 V | RX5 | 1.1 mΩ | 26.1 mΩ | 60.3 mΩ | 0.6 / 26 / 60 mΩ |
| −12 V | Q55 | 47.1 mΩ | 74.3 mΩ | 95.1 mΩ | 34 / 61 / 82 mΩ |

**Resistance corners** (`d2/d2-resistance-corners.json`; the review-20261120 method and assumptions unchanged: 85 °C
board, copper TCR, hot RDS(on) ×2, In1 spreading ×3, 18 µm via plating):

| Rail | Worst switch path | Worst bank copper (J11, hot) | Worst total | Worst increase over nominal (previous) |
| --- | --- | --- | --- | --- |
| +12 V | 0.540 Ω | 0.061 Ω | 0.601 Ω | 20.2 % (20.1 %) |
| +5 V | 0.540 Ω | 0.083 Ω | 0.623 Ω | 24.6 % (24.2 %) |
| −12 V | 1.554 Ω | 0.127 Ω | 1.681 Ω | 12.0 % (11.0 %) |

**Timing.** The firing RC values are unchanged. The eight worst set-G decks of the adopted threshold band (selected on
the review-20261120 corners and not re-selected; the corners moved by at most 1.1 percentage points), re-run
with these corners (`d2/d2-posthoc.json`, unchanged `d2_threshold_posthoc.py` decks, base deck hashes equal to the
recorded run), all **PASS (SIM)**: smallest |−12 V| while +12 V is present 0.706 V (previous 0.707 V, limit 0.6 V),
largest once +12 V is absent 5.574 V (previous 5.575 V, limit 6 V), earliest onset 0.0289 ms, slowest level 1.05 ms.
Models were rebuilt locally from the hash-recorded vendor archives (stored in circuit-dev-resources) into ignored
`tmp/d2-models/`.

**Pulse heating** (`d2/d2-heating.json`, adiabatic, largest set-G resistor energy ÷ 0.5 Ω, 85 °C copper): narrowest
discharge copper is 0.6 mm on the rail paths and 1.5 mm on the pulse nets; ΔT ≤ 0.37 K on the rail paths, 0.04 K on
1.5 mm pulse copper, ≤ 0.57 K for one 0.3 mm via barrel. Counting the in-pad 0.25 mm fragment as if it carried the full
pulse gives 1.76 K.

## D12

No copper on a D12 net changed (`layout-diff.json` lists every net with changes), the U6/U7 region is untouched, and
`read-routed-copper.py` confirms the quiet-return outlines and named path nets still match.

## Rear clearance input for #336 (`rear-clearance.json`)

No fitted part is on the rear. Drilled features reaching the rear: H1–H7, J5 (6 pins), J6/J7 (2 each), J10/J11
(16 each) and the U1–U3 HSOP thermal lands. Tented vias and B.Cu routing/pours remain. Lead protrusion height and any
cooling plate, pad, hole pattern or fastener stack are not established here.

## Views

`views/b20-old-top.png`, `b20-old-bottom.png` (base `b4de1f6b…`) and `b20-new-top.png`, `b20-new-bottom.png`
(`239e7912…`), rendered by pinned `kicad-cli pcb render`. The pair stack views are
`boards/board-b20-draft/assembly-preview/top.png` and `bottom.png`.

## Interactive PD20 3D preview (PR #335, merged to main meanwhile)

`project/pd-preview/view-data.json` and `doc/public/assets/pd-preview/pd{15,20}-3d.html` were regenerated from this PCB
(`pnpm previews:3d:check` PASS). Its tests now expect 0 rear B20 parts (pd20: 338 models, 22 underside from Board P
r3); the headless browser run (`pd-preview-browser.log`, 182 checks) passes.

## Development export

`export.json`, `export.log` and `export-verify.log`: the development export of `board-p` + `board-b20-draft` from
these exact bytes, then the independent `verify-jlcpcb.py --write` check, both PASS. B20: 294 CPL placements, **all
Top**, 88 BOM lines, Gerber outline 110.05 × 95.05 mm (edge-cut line width included). Board P: 44 placements, 22 Top /
22 Bottom, 27 BOM lines; its BOM and CPL are byte-identical to the frozen 2026-11-22 package and its Gerbers differ only
in creation-date stamps. The verifier now takes the B20 outline from the staged contract
(`source/mechanical.json`) when a package carries one; older packages keep the Board B size. The export stays local
under `tmp/` and is not an order package. The frozen
`manufacturing/releases/pd20-sourcing-review-20261122/` package is unchanged and describes the superseded two-sided B20.

## Tooling audit

- `verify-mechanics.py`, `assembly-preview.py` and `export-jlcpcb.py` read the B20 contract; `verify-jlcpcb.py` reads
  the contract staged in the package and checks it against the Gerber outline. `thermal-check.py` deliberately keeps
  the populated 110 × 85 mm area (independent review, 2026-11-28).
- `build-draft.py` reads only the rail labels from the Board B contract; the B20 contract keeps them byte-equal, and
  `verify-mechanics.py` checks that. `route.py`, `build-draft.py`, `run.sh` and `placement-lock.json` reconstruct the
  earlier 110 × 85 mm generations and are not used for the current board (see `scripts/pcb/board-b20/README.md`).
- `B20_GROW_X` is unrelated to this change.

## Replay

```sh
mkdir -p tmp/b20x && cp manufacturing/verification/pd20-b20-upper-edge-20261128/tooling/*.{py,sh,json} tmp/b20x/
git show 914cea18:boards/board-b20-draft/board-b20-draft.kicad_pcb > tmp/b20x/base.kicad_pcb
tmp/b20x/build.sh 10          # expect sha256 4520df74… for tmp/b20x/work.kicad_pcb
python3 scripts/pcb/board-b20/finalize_refill.py tmp/b20x/work.kicad_pcb boards/board-b20-draft/board-b20-draft.kicad_pcb \
  --project boards/board-b20-draft/board-b20-draft.kicad_pro --receipt boards/board-b20-draft/refill-finalization.json
```

`plan_place.py` and `rmvias.py` produced `placed-10.json` and `rmvias-10.json` from a dump of the base PCB
(`tmp/b20x/base.json`); the build consumes the saved JSON. Then follow the report chain of
`.github/workflows/b20-field-sync.yml` and the scripts in `d2/`.
