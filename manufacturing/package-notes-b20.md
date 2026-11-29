# Package notes: Board P r3 (board-p) + Board B 20 V switcher-direct draft (board-b20-draft)

**Draft only. These notes accompany a review export, not an order.** The board-b20-draft PCB is a
four-layer development board with source-bound native checks, front-only since 2026-11-28 and carrying the
PD20-Cooler-A1 copper exclusions since 2026-11-29. No export of this pair has been uploaded, quoted or ordered. Electrical and physical qualification remain incomplete; the pair is a development prototype, not a
release. The frozen P15 package in `corner-support-review/` (board-p15 + Board B) is a separate package.

Links below resolve inside an export of this pair. Repository documents are named by their path in
[Takazudo/zudo-pd](https://github.com/Takazudo/zudo-pd).

## Open before any order

- **Board P r3 is the exported board-p (PD20).** The completed independent review is retained at
  `boards/board-p/r3-draft/independent-review.md`, with corrective work and source-bound native receipts beside it.
  Use the actual export revision's DRC/parity and layout dispositions; a historical clean DRC is not current
  acceptance. It is a two-sided board (Standard PCBA, double side).
- **B20 is front-only again (2026-11-28, #337).** B20 is 110 × 95 mm: its upper edge grew 10 mm (y = −10 to 85)
  and the 26 D2 discharge and sequencer parts moved from B.Cu to F.Cu. Every fitted B20 part is on the top side, so
  B20 is ordered as top-side assembly. H4 / H7 moved to (106, −6) / (4, −6). See repository
  `manufacturing/verification/pd20-b20-upper-edge-20261128/README.md`; the 2026-11-14 two-sided layout
  (`manufacturing/verification/pd20-native-d2-layout-20261114/README.md`) is superseded.
- **PD20-Cooler-A1 is in the B20 copper (2026-11-29, #336 / #345).** Four all-layer `PD20_COOLER_H4..H7` rule areas
  surround the unchanged H4–H7 corner holes, and five GND stitching vias were removed; footprints, tracks, nets and
  outline are unchanged. The canonical contract is repository `boards/board-b20-draft/cooling/mechanical.json`; native
  receipts are in `manufacturing/verification/pd20-cooler-a1-native-20261129/`. The owner's 2026-11-29 freeze-list
  disposition (#346) treats pad gap and bow as physical-test checks.
- **No pre-order design hold remains (2026-11-20).** D1–D12 in repository `manufacturing/prototype-order-readiness.md`
  each have a disposition: D1 and D3 meet OSC E21 / E23 in simulation, D2 is the sequenced fast discharge with its
  firing RC retimed on 2026-11-20, and D4–D12 are adopted corrections or prototype dispositions. Their residuals need an
  assembled board (bench T1–T8) or the supplier preview. Electrical acceptance is NOT ESTABLISHED and nothing is
  measured. Quantity, Board P's two-sided assembly settings, its bottom-side rotations and via/stencil handling on both
  boards are owner steps in the supplier preview; see `ORDER-SHEET.md` in the release folder.
- **B20 top-edge probe row.** P1/TP3–TP5 keep Board B's x positions, pitch and edge gap, 10 mm higher at y = −8.2 since
  the 2026-11-28 upper-edge extension, with B20 nets (owner decision 2026-11-04): P1 =
  NC, PDOK, GND, NC (no ATT) and TP3/TP4/TP5 = P12_PRE, P5_PRE, M12_PRE. They are bare copper, outside the BOM and CPL.
  The front and back rail labels are on the board and checked against the J6/J7 pin nets. P1 ordinals and its
  ordered NC/PDOK/GND/NC legend use 1.0 mm text with 0.15 mm strokes. Current Board P J3.4/J3.5 are explicitly
  labeled VBUS/GND; these are PD20 probe labels, not a change to the frozen P15 package.
- **Independent layout review findings** (repository `manufacturing/pd20-b20-layout-review.md`, made on the board
  before the PD20 fixes). The −12 V limiter
  Kelvin blocker is fixed (RL3C now ties to the RSH3 sense pad). The −12 V output capacitors now reach U3/D3 through
  M12_RAW pours on F.Cu and B.Cu, and the FB/COMP/RT parts return through their own trace to one point on the U3 PAD.
  Both input-capacitor returns share the D3 anode pour. D3 and U3 heat now spreads into the B.Cu pour through 17
  joining vias. C43 (100 nF) now bypasses U3 pin 2 to its PAD. Still OPEN: the hot-loop area (the owner kept the SMC diode
  for its heat spreading) and the D3 junction at the limiter maximum. The source-bound desk report regenerated on 2026-11-10 JST gives
  continuous D3 TJ 92.9–111.5 °C with typical switch RDS and 99.0–120.1 °C with maximum RDS. Thus the older rounded
  93–120 °C range spans both rows, while 99–120 °C is maximum-RDS only. Maximum delivered current held indefinitely
  gives 109.0–133.4 / 118.3–146.8 °C (typ/max RDS), close to the 150 °C limit. These are conditioned steady-state
  calculations, not a measured temperature or a 20 ms transient model; require the final report's source binding.
  Re-derived on the 110 × 95 mm board (2026-11-28), the screen still credits only the populated 110 × 85 mm area, so
  these figures are unchanged; the empty 10 mm upper strip is not counted as cooling.
- **Electrical behavior is unmeasured.**
  - Full-load, low-line, thermal and transient behavior: OPEN.
  - The inverter hot loop is 44.4 mm² between pad centres and 47.9–51.4 mm² along the copper. Its inductance is OPEN.
  - D3 copper temperature: UNKNOWN (desk island model only, `thermal-check.json` `inverter_island`).
- **Stack/enclosure limits.** The nominal 11.1 mm board-plane spacing passes the CAD screen; the separate 11.0 mm
  comparison has 1.36449 mm³ unintended intersection. Actual header seating and tolerances remain unverified.
  HC11 supports with the populated face toward a flat 11 mm enclosure floor are incompatible with the current
  P back plane and terminal height. The diameter-6 mm support-column screen is a PROJECT assumption; a taller
  support or deliberate floor clearance was needed. The selected PD20 hardware is **PD20-Cooler-A1** (repository
  `doc/src/content/docs/pd20/cooling.md`): at each of H4–H7 an ISO 7380-1 M3 × 10 screw, an ISO 7089 washer, the
  plate and a matched PD20-CS-A1 PEEK stop (1.02 / 1.08 / 1.14 / 1.20 mm, selected from the measured W1/W3 gap) clamp
  B20 to the screw-retained **PD20 corner support** (`3dp-files/pd20-corner-support/`: 18 mm seat, the adhesive-leg body
  and exact untapped 27-vertex M3 aperture with a **7.0 mm** blind bore). The PD15 adhesive leg's 4.5 mm bore and
  HC-11 snap supports are not used for PD20. The HC-11 evidence in `mechanical/historical-hc11-supports/` remains only
  because the assembly preview's diameter-6 mm collar screen reads it. Printing, fit, retention, insulation,
  compression and temperature are NOT RUN.
- **Current population.** B20 has 294 fitted components in 88 BOM lines, all on the top side; Board P r3 has 44,
  22 top and 22 bottom. The 2026-11-14 to 2026-11-22 split of 268 top / 26 bottom and the earlier 269 / 270 / 274
  counts are historical.
- **Quantity is undecided and is the owner's decision.** Preparing this package does not place an order or select a
  quantity. Earlier packages' labelled two-pair estimates are historical comparisons, not a quantity. The settled P15
  purchase is separate: exactly two assembled P15 modules from the frozen P15 package; no new Board B or Board L.
- **Sourcing adoption 2026-11-22 JST (#326).** Twelve reviewed substitutions replace earlier codes at 7 Board P r3 and
  25 B20 placements, including INA301A3QDGKTQ1 C179864 for the zero-stock INA301A3IDGKR (U11, U12) and TC0325B330JT5F
  C2989252 for the zero-stock 33 Ω R35. The repository policy is `doc/src/content/docs/decisions/sourcing.mdx` and the
  dated audit is `doc/src/content/docs/research/parts-sourcing-audit-20261122.mdx`.
- **Outstanding exact-part supply checks (no substitution).** Stock is a dated public observation, not a reservation
  or a current figure. JLC public stock on 2026-11-22 UTC / 2026-11-27 UTC (repository
  `manufacturing/verification/supply-observation-20261127/README.md`):
  - Board P D5 TVS2200DRVR C523793: 2 / 1 (`minPurchaseNum` 21, `leastPatchNumber` 5).
  - B20 R66 RT0603BRD0710K4L C861076: 11 / 11 (`leastPatchNumber` 20, `lossNumber` 6).
  - B20 RVU1 RT0603BRD07226KL C861233: 15 / 0 (`minPurchaseNum` 178, `leastPatchNumber` 20, `lossNumber` 8).
  - B20 U11 / U12 INA301A3QDGKTQ1 C179864: 13 / 10 (two per pair).

  Confirm each exact part at the chosen quantity from a new same-day observation, and re-check every adopted code
  before ordering. A route that cannot supply the exact part needs a separately evidenced engineering change.
- **Placement-preview orientation checks.** Before any order, check every polarized part against pad 1 of `cpl.csv`
  in JLC's placement preview. Start with these:
  - D1–D3 Schottky diodes. For D3 (B560C-13-F C85100, SMC), the cathode is pad 1 on C_SW.
  - The HSOP-8 and SOIC-8 converters U1–U3 and U10.
  - The VSSOP-8 amplifiers.
  - The SON-8 Q1–Q6.
  - Every SOT-23 FET.
  - The polarized D2 parts, top side since 2026-11-28: D4 / D5 (SOD-123 zeners; D4 is now BZT52C11 C14941, pad 1
    cathode), Q51 / Q52 / Q55 (VSON-8), Q8 (PowerDI3333-8) and Q7 / Q9 / Q13 (SOT-23).
  - Body models alone do not establish pin-1/cathode orientation or supplier placement.

## Contents of an export of this pair

- **Per-board folders.** `board-p/` and `board-b20-draft/` each hold:
  - Gerber and drill files, including In1.Cu and In2.Cu for B20;
  - `bom.csv`, `cpl.csv` and `excluded.csv`;
  - the schematic PDF;
  - a source snapshot;
  - check reports.
- **Power reports (desk drafts, not measurements):**
  - [`power-budget-b20.json`](power-budget-b20.json) holds the switcher path and the desk losses. The board loss is
    6.62 W at the limiter (let-through) maximum with maximum RDS(on); 4.29–4.79 W at the continuous contract load
    (1.7 / 1.6 / 0.3 A, 2026-11-08 load cases).
  - [`power-layout-b20.json`](power-layout-b20.json) holds the hot loops, high-current paths and filled copper.
- **[`mechanical/assembly/`](mechanical/assembly/):** the Board P + B20 stack preview from
  `scripts/pcb/board-b20/assembly-preview.py`, with its collision and mechanical reports. Nominal CAD only. The large
  `populated-stack.step` is a local-only file.
- **[`mechanical/`](mechanical/README.md):** the selected PD20-Cooler-A1 hardware under
  `mechanical/selected-support/` (cooler contract, drawing pack, plate and PD20-CS-A1 stop CAD and tables, generation
  and native receipts, and the PD20 corner support) and the historical HC-11 evidence under
  `mechanical/historical-hc11-supports/`, which is not the selected support.
- **[`step-datum-verification.json`](step-datum-verification.json):** a model-datum and orientation screen. It is not a
  physical fit proof.

## Refill reproducibility

The B20 generator finalizes through two fresh pinned KiCad CLI refills and requires
byte-identical outputs, unchanged non-fill geometry and item identities, and the
reviewed DRC disposition. The initial filled-plane delta is retained in repository
`boards/board-b20-draft/refill-replay-adoption.json`. The exporter still requires
exact source/staged geometry equality; this is not an electrical acceptance gate.
