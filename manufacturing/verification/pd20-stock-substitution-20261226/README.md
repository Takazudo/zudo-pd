# PD20 stock substitution, 2026-12-26

**Design-evidence change only. Nothing was uploaded, quoted, reserved, bought or ordered.** The trigger is the owner's
2026-12-26 JLC reference quote of `manufacturing/releases/pd20-cooler-a1-review-20261130/` (report kept with the project
files, not in Git). It found five exact SKUs short. This page records the read-only re-check and the replacements.

## Stock re-check (JLC parts API and LCSC product API, read only)

JLC: `selectSmtComponentList`, 2026-12-26 07:10 UTC. LCSC: `wmsc.lcsc.com/ftps/wm/product/detail`, 2026-12-26 07:0x UTC.
Raw JLC responses and `SHA256SUMS`: `Takazudo/circuit-dev-resources`
`distributor-captures/jlcpcb-lcsc/zudo-pd-pd20-stock-20261226/`.

| LCSC | MPN | Placements per pair | JLC stock | `minPurchaseNum` | `leastPatchNumber` | `lossNumber` | LCSC stock |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| C46616054 | TC0325B4021T5F 4.02k | P R23, R26; B20 R6, R16, R17, R21, R23, RDG5, RDG12 (9) | 15 | 885 | 20 | 6 | 0 |
| C705719 | RT0603BRD0711K5L 11.5k | P R22; B20 R15, R24, R25, R26 (5) | 11 | 242 | 20 | 8 | 0 |
| C861304 | RT0603BRD072K74L 2.74k | B20 R30 (1) | 3 | 361 | 20 | 8 | 0 |
| C861233 | RT0603BRD07226KL 226k | B20 RVU1 (1) | 0 | 178 | 20 | 8 | 0 |
| C2071044 | AP63201WU-7 | B20 U14 (1) | 0 | 13 | 2 | 0 | 0 |

## Adopted replacements

Every replacement keeps the role-specific specification of the 2026-11-22 audit: value, ±0.1 %, ±25 ppm/°C, 0.1 W at
70 °C, 75 V, −55…155 °C and the R0603 land.

| Replaced | Replacement | JLC stock | `minPurchaseNum` / `leastPatchNumber` / `lossNumber` | Basis |
| --- | --- | ---: | --- | --- |
| C46616054 | YAGEO RT0603BRD074K02L **C705781** | 645 | 250 / 20 / 8 | The 4.02k part in use before the 11-22 cost substitution; reviewed fallback in `component-renewal-feedback-resistors` |
| C705719 | Viking Tech AR03BTCX1152 **C2984319** | 815 | 1 / 5 / 8 | AR REV.F5 (sha256 `75535b2c…`, same bytes as the 11-22 survey): code X selects the AR03 high-power row, 0.1 W / 75 V; bare AR03 is 1/16 W / 50 V and is not equivalent. Endurance ±0.1 % / 1000 h |
| C861304 | Viking Tech AR03BTCX2741 **C2984343** | 4,220 | 1 / 20 / 8 | Same AR REV.F5 row; the 11-22 audit already named this exact code the qualified backup for R30 |
| C861233 | RESI PTFR0603B226KN9 **C2692844** | 289 | 1 / 5 / 2 | Owner decision 2026-12-26. RESI PTFR datasheet (RESI-authored, LCSC-hosted only, no printed revision, sha256 `ce6a100a…`): PTFR0603 0.1 W at 70 °C, 100 V, −55…+155 °C; code N = ±10 ppm/°C. The JLC listing's −55…+125 °C text conflicts with the datasheet |

Placements per pair after the change: C705781 9, C2984319 5, C2984343 1, C2692844 1. Each board is its own JLC order line, so each
line pays its own `leastPatchNumber` and loss from the same public pool. At five pairs the largest combined need
(C705781: 2 × 20 minimum lines or 45 placements plus loss, under the 250 purchase minimum) is within stock. Stock is an
observation, not a reservation; the order quote must confirm allocation.

## Not substituted

- **B20 U14 AP63201WU-7 C2071044.** The owner chose to buy the exact part elsewhere (JLC Global Sourcing or
  consignment from an authorized distributor). AP63200 (PFM at light load) and AP63205 (fixed 5 V, 1.1 MHz, PFM) change
  the forced-PWM 500 kHz behaviour the audit requires and are not field-only substitutes.

## Board P bottom zener rotation

The quote's bottom preview shows D8, D12 and D13 with the JLC SOD-123 model band on the opposite end from the KiCad
silkscreen cathode bar and pad 1 at native rotation 0; top D9–D11 agree. `scripts/pcb/jlc-cpl-rotation-corrections.json`
now adds 180° to exactly those three placements at export. The committed 2026-11-30 package is unchanged; its CPL is not
order-ready for those three parts.

## Native PCB sync

- B20: `b20-field-sync.yml` run 51914103576 (pinned KiCad 10.0.6) PASS; only Value/LCSC on R6, R15–R17, R21, R23–R26,
  R30, RDG5, RDG12 changed; filled copper unchanged; reports re-derived. B20 PCB `03ca5a24…` → `b37dd44a…`.
  Receipts in `b20-field-sync/`.
- B20 RVU1 (after the owner's RESI decision): `b20-field-sync.yml` run 51920191972 PASS; only RVU1 LCSC changed
  (C861233 → C2692844, Value unchanged); filled copper and non-field content identical. B20 PCB `b37dd44a…` →
  `c07c4110…`. Receipts in `b20-field-sync-rvu1/`.
- Board P r3: `board-p-r3-rebuild.yml` run 51914105365 PASS; twin rebuild identical, `verify-corrections.py` PASS; the
  saved PCB diff is the LCSC field of R22, R23 and R26 only. Receipts in `board-p-rebuild/`.

## Remaining

The assembly preview (`boards/board-b20-draft/assembly-preview/verification.json`, which binds both PCB hashes) and a new
package export with the rotation-correction table need the local-only assembled STEP files, then a JLC placement preview
of the new upload. Until then `pnpm previews:3d:check` reports the stale receipt. None of this is an order.
