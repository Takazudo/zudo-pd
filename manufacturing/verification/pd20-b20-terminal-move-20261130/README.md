# B20 J6 / J7 move to the upper edge: native candidate (2026-11-30)

**Status: CANDIDATE, NOT ADOPTED.** The saved B20 PCB, the B20 and cooler contracts, every report, the cooler package
and the component evidence are unchanged. This directory holds a reproducible bounded native edit of the saved B20 and
its native checks, so that the move can be reviewed before the board and its bound records are changed. It is a draft
layout. Nothing here is electrical, thermal, physical, supplier or order acceptance, and nothing was ordered.

Reason: the owner's case-coupled ruling (OSC DS-250) turns PD20 a quarter turn. The OSC study
`pd20-rotate-study.json` (OSC commit `8b11ebb4`) then finds the J6 / J7 wire entries 1.65 mm from the USB-side wall.
The move also serves standalone use: USB input, screw outputs and Eurorack headers each get their own edge.

## Result

| Item | Value |
| --- | --- |
| J7 centre, rotation | (83.0, −4.0), 0°. J7.1 +5 V at (80.46, −4.0); J7.2 +12 V at (85.54, −4.0) |
| J6 centre, rotation | (96.0, −4.0), 0°. J6.1 GND at (93.46, −4.0); J6.2 −12 V at (98.54, −4.0) |
| Wire entry | Toward −y, the upper edge (y = −10), away from the USB edge (x = 0) |
| Order from the wire side, left to right | −12 V, GND, +12 V, +5 V (as before) |
| Courtyards | y −9.895…0.895, 0.105 mm inside the edge; J6 is 1.02 mm from the H4 exclusion; nothing leaves the 110 × 95 mm outline |
| Front labels (F.SilkS, 1.0 mm, not mirrored) | Horizontal at y = 1.6 behind each pin; −12 V is at x = 97.7 to clear R64 |
| Rear labels (B.SilkS, 1.5 mm bold, mirrored) | Turned 90° at (pin x, 1.0), because the 5.08 mm pin pitch is narrower than the text |
| P1 legend | Shortened to `P1 L>R: NC PDOK GND NC` at (65.1, −1.5). No free 26.6 mm slot exists on the front for the old text |

The centre is at y = −4.0, not the proposed −3.5, so that the front labels fit between the block and L3 / Q44.

| Check | Result |
| --- | --- |
| Base | Saved B20 from Git, `03ca5a249de03a7e…` |
| Reproducibility | Two builds from the Git base give the same unfilled PCB `6ddbe6b3fe8a01ef…` and identical routes |
| Finalization (`refill-finalization.json`, `.log`) | Two fresh refills byte-identical; non-fill geometry and 11,171 native identities unchanged; final PCB `1864cbcddf22e69e…` |
| DRC with refill and schematic parity, KiCad 10.0.6 pinned image | 0 errors, 0 unconnected, 0 parity; only the four reviewed J6 / J7 / J10 / J11 `lib_footprint_mismatch` warnings |
| Change boundary (`verification.json`) | PASS. Only J6 and J7 moved; pin nets unchanged; no copper removed or changed; 66 tracks and 15 vias added on P12_OUT, P5_OUT and M12_OUT only; no GND via removed; zone outlines, cooler exclusions and the outline unchanged; nine texts changed |
| ERC | Not needed: the schematic and its spec are unchanged (J6.1 GND, J6.2 M12_OUT, J7.1 P5_OUT, J7.2 P12_OUT); parity is 0 |

## New copper (CALCULATED, `verification.json`)

| Rail | New branch | Width | Vias in series | Added resistance | Drop at continuous load | Rise, narrowest width |
| --- | --- | --- | --- | --- | --- | --- |
| +12 V | 64.6 mm from the Q2 trunk vias at (64.3, 29.8) to J7.2 | 1.0 mm for 36.3 mm, **0.6 mm for 28.3 mm** | 5 | 46.9 mΩ | 80 mV at 1.7 A | 10.7 °C at 1.7 A, 17.3 °C at 2.1 A |
| +5 V | 58.5 mm from the Q4 copper at (90.3, 37.4) to J7.1 | 0.6 mm | 4 | 52.6 mΩ | 16 mV at 0.3 A | under 1 °C |
| −12 V | 49.8 mm on B.Cu from the trunk end at (49.7, −6.4) to J6.2 | 1.5 mm | 0 | 16.3 mΩ | 26 mV at 1.6 A | 2.1 °C at 1.6 A |

- **No 1.0 mm corridor exists for +12 V.** The grid search found none on F.Cu / B.Cu across the whole board with every
  other net left in place; a 0.8 mm route is 127 mm long. The candidate uses 0.6 mm where 1.0 mm does not fit and single
  0.3 mm vias, which is below the existing trunk practice (1.0 mm, via groups). This is a search result, not a proof.
  It needs a layout review or a hand route before adoption.
- The −12 V path to J6.2 runs through the existing trunk to the −12 V discharge cell and then the new branch.
- The old trunks stay and still feed J10, J11 and the discharge cells. At each old rail pad two vias and short 1.5 mm
  bars replace the plated terminal hole that joined F.Cu and B.Cu.
- Figures are for the new branch only. Loop, current, thermal and D2 discharge reports were not re-derived.

## Cooling plate

The PD20-Cooler-A1 plate does **not** fit this candidate: none of the four tails is inside an A1 relief. With the A1
screen's 2.0 mm connector clearance the plate needs a relief over x 77.46…101.54, y −7.0…−1.0. That leaves 2.75 mm of
plate to its upper edge and 0.96 mm to the H4 washer, which is a thin web beside a clamp point. R1 then only needs to
cover H1 / H2. The cooler contract was not changed.

## NOT RUN, and why

Adoption was not done in this step because the saved PCB hash is bound by about twenty records and a fixed package,
and several of them cannot be regenerated without owner decisions:

| Step | State |
| --- | --- |
| Replace the saved B20 PCB and `refill-finalization.json` | NOT RUN: blocked by the rows below |
| B20 contract `mechanical.json` and `verify-mechanics.py` | NOT RUN: the checker requires B20's rail labels to equal Board B's and the long P1 legend at angle 0; both rules must change |
| Cooler contract relief, CAD, drawings, receipts, assembly check, review package | NOT RUN: the relief leaves a 0.96 mm web at H4, an owner decision; the review package is a fixed export |
| Loop, current, thermal, power and routing reports; D2 corners and decks | NOT RUN: they bind the saved PCB |
| Assembly preview, STEP datums, 3D preview data | NOT RUN: they bind the saved PCB; the local-only STEP derivatives were not checked for presence |
| C8465 owner bundle routing evidence, component validation for the new routing | NOT RUN: it describes the saved board |
| Layout review of the +12 V branch | NOT RUN |
| Physical fit, wiring, screwdriver access, insulation, any measurement | NOT RUN |

## Replay

```sh
mkdir -p tmp/b20t && cp manufacturing/verification/pd20-b20-terminal-move-20261130/tooling/* tmp/b20t/
git show 630d30f1:boards/board-b20-draft/board-b20-draft.kicad_pcb > tmp/b20t/base-git.kicad_pcb
bash tmp/b20t/build.sh tmp/b20t/base-git.kicad_pcb tmp/b20t/a          # unfilled 6ddbe6b3…
bash $HOME/.claude/scripts/heavy-guard.sh -- python3 scripts/pcb/board-b20/finalize_refill.py tmp/b20t/a.kicad_pcb \
  tmp/b20t/final/board-b20-draft.kicad_pcb --project boards/board-b20-draft/board-b20-draft.kicad_pro \
  --receipt tmp/b20t/final/refill-finalization.json                    # final 1864cbcd…
```

`tooling/route_t.py` is a 0.1 mm grid search on F.Cu and B.Cu with the 0.20 mm clearance, a 0.05 mm margin and
deterministic tie-breaking; `edit_t.py` applies the plan with pinned pcbnew and stable identities; `dump_t.py` and
`verify_t.py` produce `verification.json`. In the stored receipt and log the repository path is written `<repo>`.
