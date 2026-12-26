# PD20 prototype order sheet: Board P r3 + B20 with PD20-Cooler-A1 (2026-11-30 package)

> **2026-12-26: do not upload this package as is.** Five of its exact parts are out of stock at JLC and LCSC, and the Board P bottom D8/D12/D13 rows need a 180° CPL correction. Replacements and the correction are recorded in [the 2026-12-26 stock substitution](../../verification/pd20-stock-substitution-20261226/README.md); a new package export follows. The locked files below are unchanged.

**This sheet prepares an order; it is not one.** Nothing has been uploaded, previewed at the supplier, quoted, paid for
or ordered. The owner decides the quantity and places the order. Electrical acceptance of PD20 is NOT ESTABLISHED, and
every bench test (T1–T8) and every PD20-Cooler-A1 physical check is NOT RUN. This file and `POLARITY-REFERENCE.md` sit
outside `SHA256SUMS`, so they can be corrected without touching the package. Everything they name is locked there.

This package is the **active PD20 package**. It is the first export of the accepted current pair:

| Board | Source | SHA-256 |
| --- | --- | --- |
| Board P r3 | `boards/board-p/board-p.kicad_pcb` | `3cc1affe9901063b3f6a02d5628bd18698304ada89d8e5bfffde3ff600e5782f` |
| B20 (front-only, 110 × 95 mm, PD20-Cooler-A1 exclusions) | `boards/board-b20-draft/board-b20-draft.kicad_pcb` | `03ca5a249de03a7e755951bcb5a45742dab201d00ddd0205a1d9d620ed2e7da5` |

Export source commit `a3bc8dc4fc191fef1be17b2d019fabc4900efaf6` (`manifest.json` `git_base`); manifest SHA-256
`5b4cf5168a069b82f3fcc4d7d7212decf347b413225229f8b7dda901fa7554cd`. The earlier packages
`../pd20-sourcing-review-20261122/` and `../pd20-prototype-review/` describe the superseded two-sided B20 and stay
unchanged as history. Evidence: [package evidence](../../verification/pd20-cooler-a1-review-20261130/README.md).

Native results are per board. Board P r3: DRC 0 errors and 0 unconnected, with 3 schematic-parity items, the
documented MH1–MH3 `extra_footprint` mounting holes, and 95 dispositioned warnings. B20: DRC 0 errors, 0 unconnected
and 0 parity items, with the 4 reviewed J6 / J7 / J10 / J11 `lib_footprint_mismatch` warnings. B20's clean parity does
not cover Board P.

## Files to upload

Upload one board at a time. Each board is a separate JLC PCB + PCBA order line. Upload exactly these six files:

| Board | Upload | Path in this folder | SHA-256 |
| --- | --- | --- | --- |
| Board P r3 | Gerber/drill ZIP | `board-p/board-p-gerbers.zip` | `3ee39a7e158c7c066a338f03fca7524264b6b78e3dee778708953a35a130c679` |
| Board P r3 | BOM | `board-p/bom.csv` | `5a2b0fc01f7e26fc06d1f9fcbb7aa7cf8f27b3a8f6f11e90574d7dde7b53dcb8` |
| Board P r3 | CPL | `board-p/cpl.csv` | `65ea17213125c8f6060ce3a869a86d9e2eb4ba20c02efb09c5f77647640362bf` |
| B20 | Gerber/drill ZIP | `board-b20-draft/board-b20-draft-gerbers.zip` | `20c9183d9ac819710c7c33f200e7df8670bcd4b61d167aac416d1c59160906bc` |
| B20 | BOM | `board-b20-draft/bom.csv` | `52b553966e5566bdb39f999329fc45c19b5a8d41af04ca5a8c7307676d41481e` |
| B20 | CPL | `board-b20-draft/cpl.csv` | `4ed3a8bd9cbf10e8627fe5f9d98bb0bd1fa67e440a52ae0cc61d896c591c8860` |

Board P r3's BOM and CPL and B20's BOM are byte-identical to the 2026-11-22 package (same parts and Board P PCB); B20's
CPL and both Gerber ZIPs are new. `excluded.csv` in each board folder is for review only and is not uploaded.

### Check the upload files: UPLOAD FILE INTEGRITY

From the repository root:

```sh
python3 scripts/pcb/pd20-order/verify-upload-files.py
```

The default release is this folder, pinned to manifest `5b4cf516…`. Success prints
`UPLOAD FILE INTEGRITY: PASS (6/6 …; active pinned manifest 5b4cf516… matched)`. It proves only that the upload bytes
are the ones this package locked. It is not an engineering replay, native KiCad validation or electrical
qualification, and it does not need the local-only STEP files.

Do not use `sha256sum -c SHA256SUMS` as the upload check. Two of its 186 entries are local-only derivatives
intentionally absent from Git (`manufacturing/local-only-assembly-previews.json`) and are never uploaded:

- `mechanical/assembly/populated-stack.step`: `d5fe73d0253c9a7b12e8d82570999b3997c77dd0767f508514938db99bd89c3a`, 367,398,974 bytes;
- `mechanical/assembly/board-p-stacked.step`: `fe57b8b7cd50135f8069e42c5f76e20374c0b1d5358318b86719129c0394338f`, 53,766,727 bytes.

The complete `verify-jlcpcb.py` check passed at export with both files present. A later complete replay needs a tree
matching every recorded source hash and those original local files; otherwise report it as NOT RUN.

## Board settings

| Setting | Board P r3 | B20 |
| --- | --- | --- |
| Size | 27 × 40 mm | 110 × 95 mm |
| Layers | 2 | 4 (F.Cu, In1.Cu, In2.Cu, B.Cu) |
| Thickness | 1.6 mm | 1.6 mm |
| Copper (from the job file) | 1 oz outer | 1 oz outer, 0.5 oz inner |
| Assembly | Standard PCBA, **both sides** (22 top, 22 bottom) | **Top-side assembly only** (294 top, 0 bottom) |
| Fitted parts / BOM lines | 44 / 27 | 294 / 88 |
| Through-hole parts | Yes; hand-soldered by JLC | Yes; hand-soldered by JLC |

Any other fabrication option (solder-mask colour, finish) is the owner's choice in the order form. The design does not
ask for filled or capped vias. If the review flags via-in-pad on the SON / PowerDI lands, accept JLC's standard handling
or ask before paying, and record the answer.

## Checks to make in JLC's placement preview

`cpl.csv` has no pad or pin data. [`POLARITY-REFERENCE.md`](POLARITY-REFERENCE.md) lists pad 1 and its net for every
polarized fitted part from this package's locked PCBs; take the meaning of pad 1 from the exact part's owner pin map.

- **B20 (top only):** D1–D3 (D3 B560C-13-F, SMC: cathode is pad 1 on `C_SW`), D4 BZT52C11 (pad 1 `M12_DG`) and D5
  BZT52C3V9, DZ1–DZ3, U1–U3 and U10, the VSSOP-8 amplifiers including U11 / U12 INA301A3QDGKTQ1, Q1–Q6 and
  Q51 / Q52 / Q55 (VSON-8), the PowerDI3333-8 FETs, every SOT-23 FET, and the electrolytics C1 and CAF1 / CBF1 /
  CCF1 / CSO3 (on −12 V, CCF1's positive pin 1 goes to GND). The 26 D2 parts are on the top side since 2026-11-28.
- **Board P r3:** top D5 TVS2200DRVR (WSON-6), D9 / D11 BZT52C18 and D10 BZT52C20, U1 STUSB4500QTR, U2 TPS16630PWPR,
  U3 LM74700, Q1, Q3, Q5 / Q6, C3, J1 and JOUT1. Bottom: D8 / D13 BZT52C11 and D12 BZT52C18. **The bottom preview is
  mirrored**; check Board P bottom-side rotations there.
- **Stencil and paste:** Board P needs both sides; B20 needs the top stencil. The shared Q1 / Q3 land and paste on
  Board P keep the `dec-pd20-land-paste-prototype` disposition.

## PD20-Cooler-A1 hardware (not part of the PCB order lines)

The package carries the selected hardware under `mechanical/selected-support/` (see `mechanical/README.md`): the
6061-T6 plate (109.5 × 94.5 × 3 mm), two 14 × 14 × 1.524 mm thermal-pad patches, four ISO 7380-1 M3 × 10 screws and ISO
7089 washers, the matched PD20-CS-A1 PEEK stop set (1.02 / 1.08 / 1.14 / 1.20 mm; assemble 1.20 mm, refit thinner from
the measured W1/W3 gap) and four printed PD20 corner supports (18 mm seat, 7.0 mm blind M3 bore). HC-11 evidence under
`mechanical/historical-hc11-supports/` is not the selected support. Before fabricating the cooler, confirm:

1. Plate supplier capability for the profile and flatness (contact surfaces and stop seats ≤ 0.05 mm, overall ≤ 0.10 mm).
2. Supply of the complete matched PD20-CS-A1 stop sets.
3. Pad construction, plate alloy certificate and the purchased ISO screws and washers. The Henkel / Hydro source
   records are pending in circuit-dev-resources PR #10 (open, not merged on 2026-11-29).
4. Print and fit the corner supports. Fit, insulation, compression, retention and temperature are NOT RUN.

## Supply to confirm first

Supply figures are dated public observations, not current values or reservations. JLC public stock for the four lines
that need an exact-part check (evidence: [2026-11-22](../../verification/pd20-order-day-20261122/README.md),
[2026-11-27](../../verification/supply-observation-20261127/README.md)):

| LCSC | Part, placements per pair | Stock 2026-11-22 UTC | Stock 2026-11-27 UTC | `minPurchaseNum` | `leastPatchNumber` | `lossNumber` |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| C523793 | TVS2200DRVR, Board P D5 (1) | 2 | 1 | 21 | 5 | 0 |
| C861076 | RT0603BRD0710K4L, B20 R66 (1) | 11 | 11 | 1 | 20 | 6 |
| C861233 | RT0603BRD07226KL, B20 RVU1 (1) | 15 | **0** | 178 | 20 | 8 |
| C179864 | INA301A3QDGKTQ1, B20 U11 / U12 (2) | 13 | 10 | 1 | 0 | 0 |

No substitution is made. Re-read every adopted code on the order day at the chosen quantity. If no route (JLC Global
Sourcing, consignment or parts pre-order into the account's private library) supplies an exact part, the fallback is a
separately evidenced engineering change outside this package.

## Quantity: undecided

The PD20 quantity is the owner's decision. This package selects no quantity and computes no price; earlier labelled
two-pair estimates are historical comparisons only. No supplier preview or quote exists. The settled P15 order is
separate: exactly two assembled P15 modules (black solder mask, top-side assembly) and no new Board B or Board L.

## Owner steps before ordering

1. Decide the PD20 assembled quantity.
2. Confirm exact-part supply for the four lines above at that quantity, from a new same-day observation.
3. Run the upload-file integrity check, then upload both boards.
4. Set Standard PCBA **both sides** for Board P r3 and **top side** for B20.
5. Make the placement-preview checks above, including Board P bottom-side rotations in the mirrored view and via and
   stencil handling on both boards.
6. Obtain the supplier quote, review it, and record it with its date.
7. Confirm the PD20-Cooler-A1 supplier items above if the cooler is built with the first boards.
8. Record order status only after a real order is placed.

## After arrival (all NOT RUN)

Incoming inspection, then the PD20 bench plan T1–T8 (`doc/src/content/docs/verification/pd20-verification.md`) and the
PD20-Cooler-A1 physical plan (`doc/src/content/docs/pd20/cooling.md`). The 20 V NVM image is provisioned only after a
reviewed, program-ready image and its procedure exist (T4); no such binary exists yet. That gates programming, not this
package.

## 2026-12-02 procurement update for one and two pairs

The [current all-row observation and exact-part sourcing routes](../../verification/supply-observation-20261202/README.md) cover both quantity scenarios. C705719 adds a purchasing-minimum flag to the D5, R66 and RVU1 review. U11/U12 cover either placement demand. Enter the selected quantity in each board's Standard-PCBA quote and record allocations, accepted rotations, via/stencil treatment and cooler quote as described above. Quantity, supplier previews and quotes remain pending.
