---
title: Current State — P15, PD15 and PD20
sidebar_position: 2
---

Status on **2026-12-02 UTC** (readiness closeout [#331](https://github.com/Takazudo/zudo-pd/issues/331);
D-register dispositions from campaign [#318](https://github.com/Takazudo/zudo-pd/issues/318), 2026-11-20; tracker
[#228](https://github.com/Takazudo/zudo-pd/issues/228); B20 front-only revision 2026-11-28 UTC,
[#337](https://github.com/Takazudo/zudo-pd/issues/337)). This page owns current status.
[Variant architecture](../architecture/index.mdx) owns design responsibilities;
[release readiness](../architecture/release-readiness.md) owns acceptance gates. A software check, CAD result,
export receipt, order plan, received unit and bench measurement establish different things.

| Stream | Current source | Order files | Ordered / received | Programmed / measured |
| --- | --- | --- | --- | --- |
| Shared P15 r1 | `boards/board-p15/`, `board_p15_spec.py` | Fixed package `manufacturing/releases/corner-support-review/board-p15/` ([handoff](https://github.com/Takazudo/zudo-pd/blob/main/manufacturing/p15-order-handoff.md)); 2 assembled sets | Not ordered | NOT RUN |
| PD15 | P15 + `boards/board-b/`; next Board B revision adds the [A1 cooling plate](../pd15/cooling.md) | P15 only; 0 new Board B (A1 not ordered) | Renewal Board B (S3) received 2026-09; identity, usable count and D1 inspection incomplete | NOT RUN |
| PD20 | Board P r3 + `boards/board-b20-draft/` (front-only B20 since 2026-11-28, PD20-Cooler-A1 exclusions since 2026-11-29) | **Current package prepared and verified:** `manufacturing/releases/pd20-cooler-a1-review-20261130/` ([order sheet](https://github.com/Takazudo/zudo-pd/blob/main/manufacturing/releases/pd20-cooler-a1-review-20261130/ORDER-SHEET.md), manifest `5b4cf516…`, B20 `03ca5a24…`, Board P r3 `3cc1affe…`). `pd20-sourcing-review-20261122/` (superseded two-sided B20 `b4de1f6b…`) and `pd20-prototype-review/` stay intact as history; quantity undecided | Not ordered; no supplier preview or quote | No 20 V binary; T1–T8 NOT RUN |
| LED Lamp | P15 r1 + received Board L (LED Lamp section) | P15 from the shared order; 0 new Board L | Two Board L units received 2026-09-19 | Unflashed firmware candidate only; NOT RUN |

### First prototype order: readiness by state

The three states are independent. Passing state 1 does not establish state 2, and neither establishes state 3.

| Stream | 1. Design/export and file integrity | 2. Procurement, quantity, supplier preview and quotation | 3. Ordered, received, programmed, measured |
| --- | --- | --- | --- |
| P15 r1 | **Ready.** Fixed `corner-support-review/board-p15/` upload files; Gerber/BOM/CPL hashes match the [handoff](https://github.com/Takazudo/zudo-pd/blob/main/manufacturing/p15-order-handoff.md) and all seven `shared-reference.json` artifacts match. Byte-integrity checks, not a fresh native KiCad run; full historical replay NOT RUN (original local-only STEP absent) | **Owner steps open.** Quantity settled: **two assembled P15**, black solder mask, top-side-only assembly; 0 new Board L, 0 new Board B. The [2026-12-02 BOM ledger](https://github.com/Takazudo/zudo-pd/blob/main/manufacturing/verification/supply-observation-20261202/bom-availability.csv) shows all 14 codes cover two boards, public loss allowances and minimums. Upload, D5/D9 placement preview and a current quotation are not done | Not ordered. P15-NVM-1–7 NOT RUN |
| PD20 (Board P r3 + B20) | **Current manufacturing package prepared and verified (2026-11-30 JST, [#347](https://github.com/Takazudo/zudo-pd/issues/347)).** `manufacturing/releases/pd20-cooler-a1-review-20261130/` is a fresh pinned-KiCad export of Board P r3 `3cc1affe…` and the front-only Cooler-A1 B20 `03ca5a24…` from source commit `a3bc8dc`: `verify-jlcpcb.py --write` and a read-only re-run PASS, upload-file integrity PASS 6/6 (manifest `5b4cf516…`), with the PD20-Cooler-A1 hardware packet in `mechanical/selected-support/` ([evidence](https://github.com/Takazudo/zudo-pd/blob/main/manufacturing/verification/pd20-cooler-a1-review-20261130/README.md)). The 2026-11-22 package (`940e805f…`) and the 2026-11-28 development export describe earlier B20 revisions and stay as history | **Owner decisions open.** Quantity undecided (historical one/two-pair calculations do not select it). Board P needs Standard PCBA on both sides; B20 needs top-side assembly only. The December 2 check flags D5, R66, RVU1 and the shared C705719 resistor. U11/U12 cover both quantity scenarios. Supplier preview (Board P bottom rotations, via/stencil on both boards) and quotation not done. Cooler supplier items (plate profile/flatness, matched stop sets, pad/alloy/hardware) unconfirmed | Not ordered. No reviewed program-ready 20 V NVM binary (a prerequisite to programming/T4, not to ordering). T1–T8 NOT RUN |

Prototype residual dispositions are not measured product ratings. Electrical acceptance of PD20 is NOT ESTABLISHED.

**PD20 order readiness.** No D-register item holds the PD20 order
([ledger](https://github.com/Takazudo/zudo-pd/blob/main/manufacturing/prototype-order-readiness.md)): D10–D12 left the
hold list on 2026-11-20 because only an assembled board can close their verification, and D2 left it after the
2026-11-20 review retimed its firing RC (`dec-b20-d2-firing-threshold-band`; RDG12 / RDG5 4.02k 0.1 %, CDG12 / CDG5
27 nF C0G, a value-only field sync). Since 2026-11-28 ([#337](https://github.com/Takazudo/zudo-pd/issues/337)) B20 is
110 × 95 mm and **all 294 fitted parts in 88 BOM lines are on the top side**. Electrical acceptance is NOT ESTABLISHED.
The current package from this revision is prepared and verified (2026-11-30 JST,
`pd20-cooler-a1-review-20261130`, [#347](https://github.com/Takazudo/zudo-pd/issues/347)); the remaining pre-order items
are supplier checks and the owner's quantity decision. On 2026-11-22 JST the [parts sourcing audit](../research/parts-sourcing-audit-20261122.mdx)
reviewed all 101 active codes and 12 substitutions were adopted (#326), so U11/U12, R35, RVX1 and R22/R31 no longer
need a pre-order; B20 R66 and Board P D5 keep their exact parts with a supply check. The December 2 check covers all 99 active PD20 codes for one and two pairs. Public JLC stock for B20 RVU1 is zero. Board P D5 has one unit against one or two placements, a purchasing minimum of 12 and an assembly minimum of five. R66 has 11 against an assembly minimum of 20. The common C705719 resistor has 71 against five or ten placements plus eight allowance units, and its purchasing minimum is 264. U11/U12 have ten against two or four placements. The quote must confirm allocation across both boards and the treatment of purchasing minimums and attrition. [Dated exact-part ledger and supplier routes](https://github.com/Takazudo/zudo-pd/blob/main/manufacturing/verification/supply-observation-20261202/README.md).

**2026-12-26 stock substitution (design evidence only).** The owner's JLC reference quote of the 2026-11-30 package found five SKUs short; LCSC also has none. 4.02k C46616054 returns to YAGEO RT0603BRD074K02L C705781, 11.5k C705719 becomes Viking AR03BTCX1152 C2984319 and 2.74k C861304 becomes Viking AR03BTCX2741 C2984343, with the same 0.1 % / 25 ppm/°C / 0.1 W / 75 V specification. B20 U14 keeps AP63201WU-7 C2071044 through an exact-part route outside JLC stock (owner decision); B20 RVU1 226k C861233 becomes RESI PTFR0603B226KN9 C2692844 by owner decision (±0.1 %, ±10 ppm/°C, 0.1 W, 100 V; its datasheet rates −55…+155 °C). The quote preview also showed Board P bottom D8/D12/D13 reversed; the exporter now applies a reviewed 180° CPL correction to those three. The 2026-11-30 package is therefore not order-ready as is; PCB field sync, a new export and a new supplier preview are required. [Evidence](https://github.com/Takazudo/zudo-pd/blob/main/manufacturing/verification/pd20-stock-substitution-20261226/README.md).

The current order files use Cooler-A1. The OSC DS-268 decision retains the relocated-terminal B20 as a candidate. Its −12 V route measures 37.8 mΩ in the design, below the 40 mΩ ceiling and above the 35 mΩ target. Adoption still requires the cooler relief and board-specific validation, with J6 ripple awaiting bench measurement. [DS-268 decision](https://github.com/Takazudo/zudo-osc-hole-field/blob/5efa19c6becb586a7735166f89c631108fd50ac0/circuit/orchestration/campaigns/osc-stack-20261114/decisions.md).

## P15 r1 shared input module

| Dimension | Recorded state and next gate |
| --- | --- |
| Adopted design/source | Common STUSB4500 15 V / 3 A input for LED first, then PD15; 27 × 40 mm. `boards/board-p15/board-p15-draft.kicad_pcb`, `scripts/schgen/board_p15_spec.py` at the reviewed revision. Same hardware, population and NVM image for both uses |
| Implementation/artifacts | RESET strapped to GND, J2.4 NC; jig owns I2C pull-ups; board pull-downs and local VDD feed/clamp/decoupling implemented. Desk binary `boards/board-p15/nvm/stusb4500-15v.bin`, SHA-256 `76622e14862e53cf318b24eb662f7dc9f34d48134867cf954b30c195c26e8eeb` |
| Recorded checks | [2026-11-03 packet](https://github.com/Takazudo/zudo-pd/blob/dda9ccc/manufacturing/p15-order-decision-packet.md): net parity/CAD screens and fixed-package full verifier PASS, 151/151 checksums with original STEP; manifest base `3b9821b`, source matches at `5a21ab9`. LED enclosure interference PASS is a CAD result, not physical fit |
| Replay limits | Fixed package does not verify later HEAD. Verifier checks the working tree and requires matching historical sources plus the original local-only STEP. Regenerated NVM file is not a physical write/readback |
| Source identity (2026-11-08) | [`boards/board-p15/shared-reference.json`](https://github.com/Takazudo/zudo-pd/blob/main/boards/board-p15/shared-reference.json) records PCB `97acc5f4…`, NVM `76622e14…`, spec, schematic and package BOM/CPL hashes; reviewed commit `6b08236`, LED adoption commit `4a0741f`, frozen package base `3b9821b` as separate fields. `scripts/pcb/board-p15/verify-shared-reference.py --rev <commit>` checks it (in the Python gates). At `6b08236` the frozen source lock is 482/498 unchanged: fabrication files match; the P15 schematic differs only through the `9af3635` passive pin typing. Byte identity only. LED consumer reference: zudo-led-lamp `boards/p15-r1-reference.json` |
| Order/physical state | Plan is **two assembled P15**, reuse two existing Board Ls, then existing Board B. Order-day checklist: [`manufacturing/p15-order-handoff.md`](https://github.com/Takazudo/zudo-pd/blob/main/manufacturing/p15-order-handoff.md). No later executed-order receipt found. No P15 physical programming, acceptance or measurements recorded |
| Remaining gate | All [P15-NVM-1–7](../architecture/board-p15-programming.md) NOT RUN. Current-limited 5 V-only provisioning with both downstream boards disconnected, factory dump/write/readback/full power cycle/configuration check, then NVM-6 on a 20 V-capable test source, still disconnected. Only accepted modules proceed to L or B |

P15 has no hardware voltage window/eFuse after its sink switch. The accepted prototype residual depends on
per-unit NVM acceptance; it is not a measured protection claim. The packet retains cold-knee, communication-current,
hot resistor-derating and other unknowns. Referenced manager `led-p15-compatibility.md` is absent here; the
accessible packet and programming contract support the summary above, not a recovered manager report.

## PD15 P15 plus Board B

| Dimension | Recorded state and next gate |
| --- | --- |
| Adopted design/source | Valid pair **`board-p15 + board-b`**. Board B source: `boards/board-b/board-b.kicad_pcb` and `scripts/schgen/board_b_spec.py` at the reviewed revision. AP63201/LM2596 intermediate rails with LT1963A/adjustable LT3015 outputs |
| Targets | +12 V / 1.2 A, −12 V / 0.8 A, +5 V / 0.5 A; design targets, not measured ratings |
| Implementation/artifacts | Current development B includes later C11/R21/R27 substitutions. It is not identical to received S3 hardware. On 2026-11-29 it adopted the [PD15-Cooler-A1](../pd15/cooling.md) PCB change for the next Board B revision: H8–H11 NPTH mounts, four `PD15_COOLER_*` all-copper rule areas and one H9 GND detour (Board B SHA-256 `7ac8b310…`; P15 unchanged `97acc5f4…`). Plate, pad and PEEK CAD and drawings are in `manufacturing/pd15-cooler/` |
| Recorded checks | A1 native KiCad 10.0.6 acceptance (2026-11-29): Board B DRC with parity 0 errors / 0 unconnected / 0 parity, warnings identical to the pre-A1 baseline; P15 DRC 0 errors (3 existing MH1–MH3 parity items); stable refill; `verify-board-b --board-p board-p15`, `verify-power-layout` (18 negative controls) and STEP datums PASS; new B + P15 assembly receipt PASS ([receipts](https://github.com/Takazudo/zudo-pd/tree/main/manufacturing/verification/pd15-cooler-a1-native-20261129)). Fixed P15+B package and conditioned power/layout screens are revision-specific; [order packet](https://github.com/Takazudo/zudo-pd/blob/dda9ccc/manufacturing/p15-order-decision-packet.md), [identity record](https://github.com/Takazudo/zudo-pd/blob/dda9ccc/manufacturing/as-built-and-controller.md) and `manufacturing/power-budget-p15.json` retain their conditions |
| Replay limits | Historical r2+B assembly/leg reports still bind r2. P15 stack requalification needs the original local-only STEP; no new replay is claimed |
| Order/received state | Renewal Board B ordered 2026-09-20 and received; received S3 boards have no H8–H11 and no drilling retrofit is reviewed. No A1 Board B, plate, pad or PEEK hardware is ordered or fabricated. Factory BOM matches S3 `f25194f`; full copper/mask/paste/silk identity, LED2 rotation, usable quantity and D1 inspection are not fully established. PD-specific retired input P was never ordered |
| Programming/measurements | P15 acceptance NOT RUN. A1 cooler fit, insulation, compression, retention and temperature NOT RUN; its plate-temperature table is a calculated sensitivity screen. LED Board P measurements belong only to those earlier LED units. No PD15 whole-stack measured rating is established |
| Remaining gate | [D1 unpowered inspection](https://github.com/Takazudo/zudo-pd/blob/main/manufacturing/board-b-unpowered-check.md), then [PD15 staged bring-up](../verification/renewal-bring-up.md): startup, low-line, load, ripple, thermal, surge and installed mechanical qualification |

## PD20 Board P r3 plus B20

| Dimension | Recorded state and next gate |
| --- | --- |
| Adopted design/source | Valid pair **`board-p + board-b20-draft`**. Current `boards/board-p/board-p.kicad_pcb` is **20 V r3**, bound to `scripts/schgen/board_p_spec.py`. B20: `boards/board-b20-draft/board-b20-draft.kicad_pcb`; inventory input `scripts/schgen/board_b20_components.py` |
| Input intent | 20 V / 5 A, 5 A e-marked cable, no degraded mode; independent of P15's image and voltage policy |
| Implementation/artifacts | Routed r3; four-layer B20 is a **front-only assembly** on a 110 × 95 mm board (`dec-b20-upper-edge-front-only`, 2026-11-28): the upper edge grew 10 mm (y = −10 to 85), H4 / H7 moved to (106, −6) / (4, −6), and the P1 / TP3–TP5 probe row moved up 10 mm. All 294 fitted parts in 88 BOM lines are on the top side. The 26 D2 sequenced fast-discharge parts (PR 307) moved from B.Cu to F.Cu, with RDG12 / RDG5 4.02k 0.1 % and CDG12 / CDG5 27 nF C0G after the 2026-11-20 firing-threshold retiming. Board P r3 is unchanged with 44 fitted. P1 contacts are NC, PDOK, GND, NC; PD15 retains ATT. Since 2026-11-29 the B20 source carries the proposed [PD20-Cooler-A1](../pd20/cooling.md) all-layer corner exclusions (B20 `03ca5a24…`); no cooler hardware or B20 is ordered |
| Recorded checks | **2026-11-29 PD20-Cooler-A1 (current B20 `03ca5a24…`, Board P r3 `3cc1affe…` unchanged; [receipts](https://github.com/Takazudo/zudo-pd/tree/main/manufacturing/verification/pd20-cooler-a1-native-20261129))**: two fresh applies and the committed board byte-identical to a fresh replay, two fresh refills byte-identical, pinned KiCad 10.0.6 DRC with schematic parity 0 errors / 0 unconnected / 0 parity with only the four reviewed warnings, semantic change boundary, cooler verifier and negative controls with expected reasons, B20 mechanics, desk reports re-derived (values unchanged), 48-pair STEP-datum proof, pair assembly preview and complete cooler-assembly CAD screen PASS. Before it, the 2026-11-28 front-only revision (B20 `239e7912…`, Board P r3 `3cc1affe…` unchanged; [evidence](https://github.com/Takazudo/zudo-pd/blob/main/manufacturing/verification/pd20-b20-upper-edge-20261128/README.md)): two independent rebuilds byte-identical, two fresh refills byte-identical, pinned KiCad 10.0.6 DRC with schematic parity 0 errors / 0 unconnected / 0 parity with only the four reviewed warnings, reports re-derived from saved copper, D2 resistance corners, pulse heating and the eight worst set-G decks recomputed (PASS (SIM)), B20 mechanics PASS with the new contract, 48-pair STEP-datum proof, pair assembly preview, development export and `verify-jlcpcb.py` PASS. Before it, the 2026-11-22 sourcing adoption (B20 `b4de1f6b…`, Board P r3 `3cc1affe…`; [evidence](https://github.com/Takazudo/zudo-pd/blob/main/manufacturing/verification/pd20-sourcing-review-20261122/README.md)): geometry-identical SOD-123 rebind, value-only field sync and refill, DRC 0 errors / 0 unconnected on both boards, B20 ERC 0, Board P r3 correction verifier PASS, 48-pair STEP-datum proof, pair assembly preview, export and `verify-jlcpcb.py` PASS. Before it, on the 2026-11-20 B20 PCB: pinned KiCad 10.0.6 DRC with refill and schematic parity (0 errors, 0 unconnected, four reviewed `lib_footprint_mismatch` warnings), byte-identical double refill, field-sync verifier, 47-pair STEP-datum proof, pair assembly preview and `verify-jlcpcb.py`. The D2 layout has an [independent review](https://github.com/Takazudo/zudo-pd/blob/main/manufacturing/verification/pd20-native-d2-layout-20261114/review-20261120/README.md). Earlier receipts (269 / 270 / 274 fitted) stay historical in Git |
| Replay limits | Source-locked reports apply to their exact inputs. The 2026-11-22 package (`pd20-sourcing-review-20261122`, B20 `b4de1f6b…`) and the 2026-11-28 development export (B20 `239e7912…`) both predate the current B20 `03ca5a24…`; neither is an export of it. The current package `pd20-cooler-a1-review-20261130` (manifest `5b4cf516…`) is; its complete `verify-jlcpcb.py` check passed in the export session with its two local-only STEPs (`d5fe73d0…`, `fe57b8b7…`) and a matching tree, and elsewhere only its upload-file integrity check is repeatable. The cloud runs used the same pinned image instead of the selected Mac. Frozen P15 historical replay remains NOT RUN because the required original STEP is absent. On 2026-11-22 JST the then-current package's six upload files passed `scripts/pcb/pd20-order/verify-upload-files.py` (manifest `940e805f…`); its `populated-stack.step` (`f90177a1…`) is local-only. That check now defaults to the 2026-11-30 package and still checks older packages with `--release` against their own pins; it is not a replay. The superseded 2026-11-20 package's full replay stays NOT RUN for its recorded reasons. No physical check is claimed |
| NVM | `boards/board-p/nvm/stusb4500-20v-intent.json` is intent only, **no program-ready binary**. TDISPAR0V = 15 at 0xCA[7:4] (`dec-pd20-tdispar0v-15`); its reset interaction stays bench T8. DS12499 Rev 8 answers initial lower-current source matching. POWER_ONLY_ABOVE_5V at 0xE6 bit 3 is confirmed by an official-GUI export pair (`dec-pd20-nvm-power-only-gui`, 2026-11-14), not by readback; established-contract downgrade behavior remains open (T8) |
| Order/physical state | Development hardware; no order/received PD20 units, programming/readback acceptance or measurements recorded |
| Mounting (2026-11-30) | Added printed part `3dp-files/pd20-corner-support-flush/` (flush base; CAD reproduces byte-for-byte) and the record `boards/board-b20-draft/mount-envelope.json`: flush-mounted envelope 110.5 × 95 mm inside a 112 × 97 mm bound, receptacle opening 0.5 mm proud (nominal), stated rear maximum 6.6 mm. Nominal arithmetic only; no PCB, schematic, BOM or cooler change. The centred support and the current package are unaffected. Also added: `3dp-files/pd20-standoff-screw-down/` (screw at the B20 corner hole and at the host end; length is a parameter, 18 mm reference instance only, no host length set) and the [case-coupled cooling mode](../pd20/cooling.md#case-coupled-mode-option-not-run) as an option with an ASSUMED pad; its thermal path is NOT RUN. A calculated load case (`manufacturing/pd20-case-coupled/case-pad-load-case.json`, not a measurement) finds that the case pad takes the inner pad gap below its 1.12–1.28 mm window (to 1.060 mm at the typical pad modulus), while the plate stays clear of B20 and of a flat wall: open item PD20-CASE-PAD-GAP. A case-floor fixing (`3dp-files/pd20-case-floor-fixing/`: 3.2 mm floor spacer and retaining cap, CAD only) is added beside the host-board standoff; insulation of the screw from a metal floor is a stated requirement and the cap thread carries the pad force in tension, NOT RUN. J6 / J7 stay on the USB edge in the saved B20. Moving them to the upper edge is a native candidate (`manufacturing/verification/pd20-b20-terminal-move-20261130/`: J7 (81.0, −4.0), J6 (94.0, −4.0) after OSC DS-252, +12 V branch 1.0 mm at 23.8 mΩ calculated, DRC with refill and parity 0 / 0 / 0 on the candidate), NOT adopted. Its layout review finds the −12 V feed to J6.2 unfit for load current (1.0 mm on In2.Cu behind a single via; a search for a new 1.5 mm route missed its resistance target, 34.1 mΩ against 30.9 mΩ; building it failed on three displaced chains; a J6-only move toward the −12 V stage has no free site, and the bounded attempt at x = 14 stopped because CSO3 and C19 have no clear position within 5 mm; nothing was applied; a package for routing that feed in the KiCad GUI, `boards/board-b20-m12-hand-route-candidate/`, now holds a script-applied candidate route under OSC DS-267: one 4.2 mm In2.Cu section and 1.5 mm outer sections through three four-via groups, the old 1.0 mm parallel branch removed, 37.8 mΩ / 60.6 mV at 1.6 A against a 40 mΩ ceiling with the 35 mΩ target missed, 9.5 °C at 2.0 A, DRC and parity clean after two identical refills, EN_N, FAULT_N, PDOK and P5_SUP re-drawn, and the route passing L5 and L7 outside the hot-loop boxes as a recorded compromise; bench ripple at J6 is open and nothing is adopted) and no inner plane cut; the cooler relief (2.96 mm web at H4), the checker rule patch and all bound records are also open. A two-strip case-pad load case (`manufacturing/pd20-case-coupled/case-pad-strips-load-case.json`) keeps the gap reduction within 0.025 / 0.050 mm. The case-coupled working rule is a measured-gap floor of 1.17 mm with an added 1.17 mm kit stop (CAD only, `manufacturing/pd20-case-coupled/kit/`); a board that fails it stays standalone; see the [proposal](../pd20/case-mount-proposal.md). Print, adhesion, retention and fit NOT RUN |
| Desk load cases (2026-11-08) | `scripts/pcb/board-b20/load_cases.py` binds the current, thermal, loop and power reports to the PD20 contract: continuous 1.7 / 1.6 / 0.3 A, 20 ms transient 2.0 / 1.9 / 0.4 A, let-through maximum 2.1 / 2.0 / 0.5 A (+12 / −12 / +5). The former "rated" 1.2 / 0.8 / 0.5 A case is kept only as the legacy PD15 comparison. At continuous load the desk model gives 4.29–4.79 W board loss and D3 TJ 99.0–120.1 °C at maximum RDS (92.9–111.5 °C at typical RDS). Re-derived on 2026-11-28 for the 110 × 95 mm board, the screen still credits only the populated 110 × 85 mm area, so the figures are unchanged. At maximum RDS, the transient held steady gives 113.2–139.7 °C; this is not a 20 ms thermal model. Steady-state desk figures, not transient or measured results ([#230](https://github.com/Takazudo/zudo-pd/issues/230)) |
| Remaining gate | **No pre-order design hold** (readiness ledger, 2026-11-20): D1–D12 each have a disposition, and every open item needs an assembled board or a supplier preview. Before ordering, the owner decides quantity, confirms supply at that quantity for B20 R66 (C861076), B20 RVU1 (C861233), Board P D5 (TVS2200DRVR C523793) and the adopted INA301A3QDGKTQ1 C179864 (JLC public stock 11 / 0 / 1 / 10 on 2026-11-27 UTC; 11 / 15 / 2 / 13 on 2026-11-22), re-checks every adopted code, uploads the [current package](https://github.com/Takazudo/zudo-pd/blob/main/manufacturing/releases/pd20-cooler-a1-review-20261130/ORDER-SHEET.md) after its upload-file integrity check, and checks Board P bottom-side rotations and via/stencil handling on both boards in the supplier preview. The [2026-11-22 order sheet](https://github.com/Takazudo/zudo-pd/blob/main/manufacturing/releases/pd20-sourcing-review-20261122/ORDER-SHEET.md) describes the superseded two-sided B20. D2 switch-threshold residuals (cold PA corner, onset floor), D10 Q1 slew, D11 RDY timing, D12 back-feed, installed thermal margin, header seating and HC11 flat-floor interference, and the NVM reset/downgrade questions move to bench T1–T8, all NOT RUN. Electrical acceptance is NOT ESTABLISHED |

## Owner actions, in order

Each step needs the evidence named; record results here with the unit identity. Software checks do not replace them.

| # | Action | Procedure | Evidence to record |
| --- | --- | --- | --- |
| 1 | Order 2 × P15 r1 from the fixed package with black solder mask (owner preference); check D5/D9 in the JLC placement preview; re-check stock and cost | [Order handoff](https://github.com/Takazudo/zudo-pd/blob/main/manufacturing/p15-order-handoff.md) | Order date and number, preview screenshots for D5/D9, quoted total |
| 2 | Decide the PD20 quantity and confirm supply at that quantity for B20 R66, B20 RVU1, Board P D5 and the adopted INA301A3QDGKTQ1 (U11 / U12), re-checking every adopted code ([sourcing policy](../decisions/sourcing.mdx)); run the upload-file integrity check, upload the six files and quote the PD20 pair (Board P both sides, B20 top side only); check Board P bottom-side rotations and via/stencil details in the preview; confirm the PD20-Cooler-A1 supplier items | [2026-11-30 order sheet](https://github.com/Takazudo/zudo-pd/blob/main/manufacturing/releases/pd20-cooler-a1-review-20261130/ORDER-SHEET.md) | Quantity, quote total, preview screenshots |
| 3 | P15 incoming inspection, then per-unit NVM provisioning on a current-limited 5 V-only source with L and B disconnected, then no-load PD acceptance on a source also offering 20 V | [P15-NVM-1–7](../architecture/board-p15-programming.md) | Factory dump, power-cycle readback hash `76622e14…`, contract voltage, VBUS_OUT off at 5 V, per unit |
| 4 | Hand the first accepted P15 to the LED lamp stack | [LED prototype preparation](../led-lamp/prototype-preparation.md) | Board L identity, RS1, firmware identity, startup/current/thermal |
| 5 | Received S3 Board B: D1 unpowered inspection, count and condition | [Board B unpowered check](https://github.com/Takazudo/zudo-pd/blob/main/manufacturing/board-b-unpowered-check.md) | Usable count, LED2 rotation, copper/silk identity |
| 6 | PD15 staged qualification with an accepted P15 | [PD15 staged bring-up](../verification/renewal-bring-up.md) | Startup, low-line, load, ripple, thermal, surge, installed mechanics |
| 7 | PD20 after arrival: review and produce the 20 V image (T4), then T1–T8, including the D2 firing-time and DIS_C measurement in T5 | [PD20 verification](../verification/pd20-verification.md) | Image hash and readback, each T-gate result |

Existing Board B units are not yet inspected or cleared to mate.

## Dated record

These dated entries are kept as written; each describes the state at its date. Where one says a hold remains, the
status table above and the readiness ledger supersede it.

**PD20 current manufacturing package 2026-11-30 JST**, task [#347](https://github.com/Takazudo/zudo-pd/issues/347).
`manufacturing/releases/pd20-cooler-a1-review-20261130/` is the first export of Board P r3 `3cc1affe…` with the
front-only PD20-Cooler-A1 B20 `03ca5a24…` (source commit `a3bc8dc`, manifest `5b4cf516…`), made in a Linux cloud
container with the pinned KiCad 10.0.6 image. STEP datums (48 pairs), the regenerated pair preview and a re-run complete
cooler-assembly screen PASS; DRC 0 errors / 0 unconnected on both boards (Board P r3 keeps its 95 warnings and MH1–MH3
parity items; B20 0 parity, four reviewed warnings), ERC 0 errors, and `verify-jlcpcb.py --write` plus a read-only re-run
PASS. The package carries the selected cooler, matched PD20-CS-A1 stops and 7.0 mm-bore PD20 corner support under
`mechanical/selected-support/`, with HC-11 evidence labelled historical. `verify-upload-files.py` and
`polarity-reference.py` now default to it. Quantity, supplier preview, quote, supply confirmation and every physical
test remain open; nothing was ordered ([evidence](https://github.com/Takazudo/zudo-pd/blob/main/manufacturing/verification/pd20-cooler-a1-review-20261130/README.md)).

**PD20-Cooler-A1 proposed design 2026-11-29 JST**, tracker [#336](https://github.com/Takazudo/zudo-pd/issues/336).
The [PD20 cooling plate](../pd20/cooling.md) shares the four existing B20 corner supports H4–H7: no new hole, because the
front-only B20 has no interior site whose front face and all-layer copper allow a fastener. The B20 change adds four
Ø7 mm `PD20_COOLER_*` exclusions on F.Cu/In1.Cu/In2.Cu/B.Cu and removes five GND stitching vias inside them (B20
`239e7912…` → `03ca5a24…`; Board P r3 unchanged `3cc1affe…`). Native KiCad 10.0.6 acceptance, the change-boundary
comparison, the cooler verifier with negative controls, re-derived desk reports, the 48-pair STEP-datum proof, the pair
assembly preview and the complete-assembly CAD screen are recorded in
[`manufacturing/verification/pd20-cooler-a1-native-20261129/`](https://github.com/Takazudo/zudo-pd/tree/main/manufacturing/verification/pd20-cooler-a1-native-20261129).
The design requires screw-retained 18 mm corner supports. This is native/CAD evidence for fabrication review, not
physical or thermal qualification; no order package, order, fabrication, energization, programming or `VERSION` change
was made.

**PD15-Cooler-A1 adoption 2026-11-29 JST**, tracker [#340](https://github.com/Takazudo/zudo-pd/issues/340),
implementation PR [#339](https://github.com/Takazudo/zudo-pd/pull/339). The owner adopted four dedicated Board B
holes, insulating thermal pads against the PCB rear and one aluminium plate clamped only by those mounts, for PD15
(`board-b` + `board-p15`) only. The adopted Board B adds H8–H11 (H11 at X = 99.20 after native DRC, from the 98.90
design input), four all-copper rule areas and one 1.0 mm F.Cu GND detour; nets and the 106 vias are unchanged. Native
KiCad 10.0.6 acceptance passed as recorded in
[`manufacturing/verification/pd15-cooler-a1-native-20261129/`](https://github.com/Takazudo/zudo-pd/tree/main/manufacturing/verification/pd15-cooler-a1-native-20261129)
and [`boards/board-b/assembly-preview-p15-a1/verification.json`](https://github.com/Takazudo/zudo-pd/blob/main/boards/board-b/assembly-preview-p15-a1/verification.json).
This is ready for fabrication review once the freeze-list items are confirmed; it is not physical or thermal
qualification. The first-order plan (two P15, 0 new Board B, reuse received S3) is unchanged and does not include
the cooler. No order, fabrication, energization, programming or `VERSION` change was made.

**Readiness closeout 2026-11-27 UTC (2026-11-28 JST)**, [#331](https://github.com/Takazudo/zudo-pd/issues/331) under
#228, from main `3a55b4c`. The component workflow now runs on PD20 order-package-only changes on PR and main push.
A read-only catalog re-read
([evidence](https://github.com/Takazudo/zudo-pd/blob/main/manufacturing/verification/supply-observation-20261127/README.md))
found all 99 PD20 and 14 P15 codes. P15 is covered for two boards. Three PD20 exact lines are not covered by JLC
public stock for one pair: B20 RVU1 C861233 (0), Board P D5 C523793 (1, below `minPurchaseNum` 21 and
`leastPatchNumber` 5) and B20 R66 C861076 (11, below `leastPatchNumber` 20); C179864 has 10 (five pairs). Other
distributors and JLC private-library routes were NOT CHECKED. No part was substituted, and nothing was uploaded, quoted,
reserved or ordered.

**Order-day procurement re-read 2026-11-22 JST**, tracker [#329](https://github.com/Takazudo/zudo-pd/issues/329)
under #228 ([evidence](https://github.com/Takazudo/zudo-pd/blob/main/manufacturing/verification/pd20-order-day-20261122/README.md)).
Both packages' upload files still match their locks, and the P15 source identity matches at `edfd690`. All 99 PD20
and 14 P15 codes were re-read on the JLC catalog. Four PD20 lines need an owner supply decision: Board P D5 C523793,
B20 R66 C861076, B20 RVU1 C861233 (new: stock 15, `minPurchaseNum` 178) and B20 U11/U12 C179864 (13, covers six
pairs). JLC's Global Sourcing, consignment and pre-order routes are documented but not confirmed for this order. No
part was substituted. Nothing was uploaded, quoted, reserved or ordered.

**Sourcing adoption 2026-11-22 JST**, tracker [#324](https://github.com/Takazudo/zudo-pd/issues/324) under #228. The
[sourcing policy](../decisions/sourcing.mdx) and the [101-code audit](../research/parts-sourcing-audit-20261122.mdx)
were added, and 12 substitutions were adopted at 7 Board P r3 and 25 B20 placements. The new package
`manufacturing/releases/pd20-sourcing-review-20261122/` passed export and `verify-jlcpcb.py`; placements and rotations
are unchanged. Nothing was uploaded, quoted, ordered, programmed, energized or measured.

**Addendum 2026-11-08** (integration branch `claude/project-thread-bgdr5q` from main `6b08236`, tracker
[#228](https://github.com/Takazudo/zudo-pd/issues/228)): adds the shared P15 source identity record and order handoff
below, binds the B20 desk reports to the PD20 contract load cases, and lists the owner actions in order. Nothing was
ordered, programmed, energized or measured.

**Execution update 2026-11-10 JST (Mac):** [#234](https://github.com/Takazudo/zudo-pd/pull/234)
and [#239](https://github.com/Takazudo/zudo-pd/pull/239) are merged; current main is
`76f807f11d3b97a9625e8cc9dd6835e235bb99df`. Follow-up native layout, simulation
and manufacturing work is tracked separately in the
[revision and blocker ledger](https://github.com/Takazudo/zudo-pd/blob/main/manufacturing/prototype-order-readiness.md).
The two-P15 local packet is ready; supplier placement preview and current
quotation are pending. PD20 remains on a pre-order hold: fresh adjacent-sample
analysis finds modeled no-load slope/current excursions beyond the adopted
exceptions. Native layout corrections and all 14 actual tracking/re-entry cases
are complete. Final pair assembly passed with source-bound native checks;
a fresh DEVELOPMENT REVIEW export and independent manufacturing verification passed at `3f24a3a` after correcting the first export's strict B20 refill-geometry rejection. No source merge or software check constitutes hardware qualification.

**Cloud update 2026-11-11 UTC (2026-11-12 JST):** four campaign PRs under [#228](https://github.com/Takazudo/zudo-pd/issues/228)
are merged; main after them is `db49cfea495e86ceddb280c675fb1f7dafa1b791`. All are digital tooling, record or
documentation changes; none orders, programs, energizes or measures hardware.

| PR (merge) | What it changed | What it does not establish |
| --- | --- | --- |
| [#244](https://github.com/Takazudo/zudo-pd/pull/244) (`caca8f4`), [#241](https://github.com/Takazudo/zudo-pd/issues/241) | Component-spec CI path filters now include the PD20 and P15 gate inputs (Board P 20 V NVM intent, B20 tests/reports, phase33 regressions, fixed P15 package checks), with an event-aware workflow contract test | Any new circuit result |
| [#245](https://github.com/Takazudo/zudo-pd/pull/245) (`a7f6435`), [#242](https://github.com/Takazudo/zudo-pd/issues/242) | The phase33 refinement analyzer also audits the per-attempt model library and `.spiceinit` copies the solver actually executed; receipt schema and numerical limits unchanged | Electrical acceptance of the recorded cases |
| [#246](https://github.com/Takazudo/zudo-pd/pull/246) (`9b68162`), [#202](https://github.com/Takazudo/zudo-pd/issues/202) | Obsolete `l-bump-version-*` skills removed (retired paths asserted absent); stale P r3 layout wording replaced by the PR #240 R1–R4/artwork dispositions | Closure of R5/R7, process or D1–D9 holds |
| [#247](https://github.com/Takazudo/zudo-pd/pull/247) (`db49cfe`), [#243](https://github.com/Takazudo/zudo-pd/issues/243) | Source-bound [D1–D3 interface diagnostics](https://github.com/Takazudo/zudo-pd/blob/main/manufacturing/sim/board-b20-phase33/interface-diagnostics.md): arithmetic hypotheses bound to the generated B20 schematic and phase33 deck, with the missing inputs named | Simulation, physical qualification or any contract/exception/component change; electrical acceptance stays NOT ESTABLISHED |

Unchanged: PD20 D1–D9 interface/evidence holds, NVM and manufacturing-process holds, every physical gate
(P15-NVM, PD15 bring-up, T1–T8), and the records [#97](https://github.com/Takazudo/zudo-pd/issues/97) (no-auto,
needs-human-verify), [#164](https://github.com/Takazudo/zudo-pd/issues/164), [#185](https://github.com/Takazudo/zudo-pd/issues/185),
[#210](https://github.com/Takazudo/zudo-pd/issues/210), [#218](https://github.com/Takazudo/zudo-pd/issues/218),
[#228](https://github.com/Takazudo/zudo-pd/issues/228), [#231](https://github.com/Takazudo/zudo-pd/issues/231) and
[#235](https://github.com/Takazudo/zudo-pd/issues/235). Issue states have since changed; see the 2026-11-13 reconciliation below.

**Cloud reconciliation 2026-11-13 UTC (2026-11-14 JST)**, [#289](https://github.com/Takazudo/zudo-pd/issues/289),
against main `e868593fd46844982db3e9b730170e56ba00ae77`. It records already-integrated work. Nothing was ordered,
programmed, energized, measured or re-run natively.

| PR (merge) | Integrated | Native receipt, bound to its own execution head |
| --- | --- | --- |
| [#262](https://github.com/Takazudo/zudo-pd/pull/262) (`084580b`) | D11 RRDY 2 × 150k C22807 and its field sync | `manufacturing/verification/pd20-native-d11-20261113/`, head `1a4a954`: STEP datum 45 pairs, assembly preview, development export (270 fitted B20) and independent verification PASS |
| [#264](https://github.com/Takazudo/zudo-pd/pull/264) (`d63467b`) | D10 C36 CL31B105KBHNNNE C1848 and the native Board P rebuild | `pd20-native-d10-merged-20261113/`, head `0dbf462`: the same four steps PASS (270 fitted B20) |
| [#282](https://github.com/Takazudo/zudo-pd/pull/282) (`59ef3b6`) | REF5025 load-regulation budget on the full-range row; interface diagnostics regenerated | Calculation only |
| [#283](https://github.com/Takazudo/zudo-pd/pull/283) (`e868593`) | D12 R77–R80 100k 0402 C25741 inserted natively; input RC recomputed on the routed stray | `pd20-native-d12-insert-20261113/` (insertion; open fill-screen exception accepted by Takazudo) and `pd20-native-d12-merged-20261114/`, head `9435b2f`: the four steps PASS with **274 fitted B20** |

These are nominal CAD and package checks, not electrical qualification. The D12 mitigation is implemented, but
electrical acceptance is not established. The D10 and D12 pre-order holds, D11's open verification and the
D1–D9 holds stay.

- **D12 input capacitance.** The D12 decision assumed a 3 pF stray. The insertion receipt calculated a routed UV5_IN
  upper bound of 3.43 pF, and #283 recomputed the input RC with it: UV+5 is 1.435 µs, and the maximum stays 1.802 µs.
  The method and applicability are in the readiness ledger's reconciliation.
- **D1 artifacts.** The completed OSC-bank and ceiling-corners D1 diagnostic artifacts (runs 43221578569 and
  43232694170) were downloaded and verified against their recorded digests. Their result JSON and audit receipts are
  [retained](https://github.com/Takazudo/zudo-pd/blob/main/manufacturing/sim/board-b20-phase33/d1-diagnostic-audit-20261113.md).
  They judge nothing, most rows are matched-variant, and the pre-registered pinned cross-check was not formed.
  A separate cross-check run on 2026-11-13 (43484213339) closed that gap on the identity pair: the abstol variant is
  COMPARABLE (within 0.001 %) and the rshunt step is NOT COMPARABLE (0.1–0.4 %), which is as large as the D1 exceedances
  ([record](https://github.com/Takazudo/zudo-pd/blob/main/manufacturing/sim/board-b20-phase33/d1-variant-cross-check-20261113.md)).
  A follow-up run (43486530273) shows the −12 V failure is not an rshunt artefact: `adv` at rshunt 1e10 under abstol
  gives 1.474663 V/ms and 265.238 mA, 0.008 % below the recorded values. On 2026-11-14 JST the owner chose the OSC
  contract route for D1 and accepted OSC's conditional exception; no ceiling changes until OSC records it as E21.
  The [OSC reply record](https://github.com/Takazudo/zudo-pd/blob/main/manufacturing/sim/board-b20-phase33/osc-reply-20261114.md)
  also shows condition 3 failing as worded (a monotonic lead of up to 208 mV), passive D2 discharge failing 10 of 18
  per-rail load corners (calculated), and D3 needing a let-through envelope.
  OSC recorded E21 at zudo-osc-hole-field `512e1ec` (PR #337, merged as `39f20ef`): ≤ 350 mA on −12 V and ≤ 180 mA on +5 V inside the
  regions, no load only. The simulated peaks are within it; condition 3 holds only if its "ramp start" is the rail's own
  start ([E21 binding record](https://github.com/Takazudo/zudo-pd/blob/main/manufacturing/sim/board-b20-phase33/e21-binding-20261114.md)).
  Electrical acceptance stays NOT ESTABLISHED, and the proposed 350 / 160 mA exception is not adopted.
  OSC recorded the D3 let-through allowance as E23 at zudo-osc-hole-field `ac48836` (PR #351, merged as `38bcb4a`):
  ≤ 0.25 ms above the maximum, ≤ 130 A peak and ≤ 0.1 A²s per fault event, one event per power cycle. The simulated
  envelope (worst 0.226 ms, 123 A, 0.092 A²s) fits it, so D3 is no longer a pre-order hold; a bench detection-to-off
  measurement and a cable re-run stay open
  ([E23 record](https://github.com/Takazudo/zudo-pd/blob/main/manufacturing/sim/board-b20-phase33/e23-binding-20261114.md)).
  On 2026-11-14 JST the owner adopted the D2 discharge into the B20 schematic (`dec-b20-d2-sequenced-fast-discharge`):
  CSD18543Q3A switches into WSL2512R5000FEA C511023 0.5 Ω loads (three in series on −12 V) and the discrete −12 V
  sequencer with BZT52C3V9-7-F C154917, as simulated PASS (SIM) in 972 corner decks
  ([record](https://github.com/Takazudo/zudo-pd/blob/main/manufacturing/sim/board-b20-phase33/d2-sequencer-circuit-20261114.md)).
  KiCad 10.0.6 ERC reports 0 violations and the exported netlist matches the spec.
  Later on 2026-11-14 JST, under Takazudo's delegation, Claude recorded three desk calls: TDISPAR0V = 15 in the
  Board P r3 20 V NVM intent (`dec-pd20-tdispar0v-15`; 0xCA = 0xFC, desk byte only; the POWER_ONLY_ABOVE_5V map was
  then confirmed at 0xE6 bit 3 by Takazudo's official-GUI export pair, `dec-pd20-nvm-power-only-gui`), typical-curve capacitor evidence accepted as the prototype basis
  (`dec-pd20-installed-capacitor-bounds`, D5) and the Q1/Q3 land/paste kept unchanged for the prototype
  (`dec-pd20-land-paste-prototype`, D8). None of these is a measurement, a programmed part or an order.
  D7 followed the same day (`dec-b20-d7-wsl-pulse-margin`): owner-supplied captures of Vishay's WSL2512 0.5 Ω pulse
  calculator give 0.831 J single-pulse energy at 125 °C, about 59× the largest D2 per-part energy; repetitive
  endurance is not given and stays a residual for bench T5.
  D9 then took the PD15 installation (`dec-pd20-stack-support-prototype`): front face down on the 18 mm printed
  adhesive legs at H4–H7, which nominally clears the HC-11 flat-floor conflict; J5 / JOUT1 seating and the leg fit are
  measured on the first assembled pair.
  The D2 PCB layout followed on 2026-11-14 JST (`dec-b20-d2-back-side-layout`, Claude's call under Takazudo's
  delegation). The six swapped lands and 20 new discharge and sequencer parts are on B.Cu, which faces up when
  installed. B20 is therefore a two-sided assembly. At the published JLC Standard price this adds $33.77 in setup and
  stencil per order. Pulse paths are 1.2 mm B.Cu. Pinned KiCad 10.0.6 DRC with schematic parity gives 0 errors and
  0 unconnected items, with only the four reviewed warnings. Two refills are byte-identical, and the extended insert
  verifier bounds the edit. The reports, STEP datums (47 pairs), pair assembly preview and development export were
  re-derived. See the
  [D2 layout record](https://github.com/Takazudo/zudo-pd/blob/main/manufacturing/verification/pd20-native-d2-layout-20261114/README.md).
  D2 is no longer a pre-order hold, and no D-register item now holds the PD20 order. Bottom-side CPL rotations
  in JLC's placement preview, the WSL repetitive-pulse residual and bench T1–T8 stay open, and nothing is measured.
  On 2026-11-28 the owner superseded that layout ([#337](https://github.com/Takazudo/zudo-pd/issues/337),
  `dec-b20-upper-edge-front-only`): B20 grew 10 mm at its upper edge and the 26 parts moved to F.Cu with 1.5 mm
  F.Cu pulse paths, so B20 no longer needs bottom-side assembly. See the
  [front-only record](https://github.com/Takazudo/zudo-pd/blob/main/manufacturing/verification/pd20-b20-upper-edge-20261128/README.md).
- **Issues.** #97 and #164 were retired as not planned on 2026-11-14 JST (2026-11-13 UTC); their human acceptance maps to #228 and the
  readiness procedures. #218 was already closed. #185 (cross-context Back sidebar restoration) and #210 (0.3.0 checker
  and Mac bridges) stay open, as do #228, #231, #235 and #279.

**Pre-order closeout 2026-11-20 UTC (2026-11-21 JST)**, [#322](https://github.com/Takazudo/zudo-pd/issues/322), from main `e974d710`. Documentation and read-only tooling only; nothing was uploaded, quoted, ordered, programmed, energized or measured.

- **Upload integrity.** `scripts/pcb/pd20-order/verify-upload-files.py` checks the six PD20 upload files against `SHA256SUMS` and the checksum-verified manifest, pinned to the exported manifest `f430a76a…`: PASS 6/6. `sha256sum -c` gives 158 of 159 because the local-only STEP is absent; full replay is NOT RUN.
- **Polarity source.** `cpl.csv` has no pad data. The order sheet now takes pad 1 from the package PCBs (`scripts/pcb/pd20-order/polarity-reference.py`) and its meaning from the owner pin maps; the frozen `ORDER-NOTES.md` wording is clarified outside its locked bytes.
- **Procedures.** The live PD20 verification page and the `pd20-status.md` T4/T5 sheets now carry the adopted TDISPAR0V = 15 and POWER_ONLY_ABOVE_5V bit 3, and T5 binds the fitted WSL2512R5000FEA C511023 loads and the retimed D2 firing network.
- **Stock.** A JLC re-read of all 99 exact codes at 18:16–18:18 UTC gives the same six flagged lines as the 12:14 UTC snapshot, with identical values (other lines' stock moved). Two lines are at zero stock, and four more fall below the two-pair need, minimum-purchase or least-patch fields ([evidence](https://github.com/Takazudo/zudo-pd/blob/main/manufacturing/verification/pd20-order-closeout-20261121/README.md)). No substitution was made.

**Original 2026-11-05 baseline.** Evidence reviewed on **2026-11-05 JST**, against main `dda9ccc9bfdead8884c354c478280baca641cec1` (PRs [219](https://github.com/Takazudo/zudo-pd/pull/219)–[226](https://github.com/Takazudo/zudo-pd/pull/226) merged).
This page owns current status. [Variant architecture](../architecture/index.mdx) owns design responsibilities;
[release readiness](../architecture/release-readiness.md) owns acceptance gates. A software check, CAD result,
export receipt, order plan, received unit and bench measurement establish different things.

## Historical identity boundaries

Root combined-board v0.4.0, Board A and retired 15 V Board P r2 remain history.
The old `board-p` PCB is retained at [revision 6cb02c8](https://github.com/Takazudo/zudo-pd/blob/6cb02c8/boards/board-p/board-p.kicad_pcb).
The PD-specific input was never physically “as-built.” Earlier physical LED Board P units are distinct from P15
and PD20; their measurements cannot qualify either product. [Board P lineage](../architecture/board-p.md)
provides compatible entry points to the earlier record.
