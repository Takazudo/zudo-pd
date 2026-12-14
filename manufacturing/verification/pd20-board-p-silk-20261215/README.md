# PD20 Board P · silkscreen review, 15 December 2026

This Board P supplement uses the [November PD20 Cooler-A1 package](../../releases/pd20-cooler-a1-review-20261130/ORDER-SHEET.md)
as the comparison baseline. The original package and B20 stay unchanged. This
directory is for review. No supplier upload, order or physical qualification
has been performed.

[Compare both sides before and after the cleanup](silk-comparison.png). The
KiCad plots show the original and revised silk in white over the mask
openings in gold, clipped to the board edges. The back is viewed from outside.

| Front | Back |
| --- | --- |
| [![Front rendering](top.png)](top.png) | [![Back rendering](bottom.png)](bottom.png) |

## Review files

- [Board P KiCad source](../../../boards/board-p/board-p.kicad_pcb) at revision `2e905f5c`. Open it within the checkout for relative model paths.
- [Gerbers and drill files](board-p-gerbers.zip), [BOM](bom.csv), [placement CSV](cpl.csv) and [checksums](SHA256SUMS). Use these together when evaluating the new Board P silk.
- [Native DRC](../../../boards/board-p/r3-draft/native-drc.json) and [artwork checks](../../../boards/board-p/r3-draft/probe-silk-check.json).

## What changed

Each side retains 19 references in the original 1.00 mm type with 0.15 mm strokes.
Thirteen move to same-side fabrication layers. These are three mounting holes,
four unpopulated parts, and C2, C30, D10, R11, R26 and R31. Q3 and D13 were
already on Fab. A 0.06 mm J1 circle over a shield pad moves to comments.
Pin numbers, connector maps and polarity cues are preserved. C3 is unchanged.

The board keeps front and back via tenting. KiCad's model shows some vias near
letter strokes. Printed coverage over tented vias depends on the supplier.

## Verification

| Check | Result |
| --- | --- |
| KiCad 10.0.6 DRC with schematic parity | 87 silk warnings → 0. No errors or open connections. Only MH1–MH3 appear in parity. |
| Other DRC warnings | Two existing dangling-via warnings, three global library warnings and four local footprint differences. Moving the shield dot adds J1 to the previous D5/J2/J3 differences. |
| Schematic and layout | ERC has no errors. Two artwork passes are byte-identical. Reloaded text clears pad openings, fixed art, reserved bodies, board edges and other printed references. |
| Plot comparison | Only the front and back silk differ. Both copper, mask and paste layers, the outline, both drill files and the job description match after ignoring timestamps. |
| Assembly files | The raw placement export, BOM and CPL are byte-identical to the locked baseline, with 44 populated components. |
| Board stack | [The current assembly](../../../boards/board-b20-draft/assembly-preview/verification.json) has no unintended cross-board intersections at 11.1 mm. The separate 11.0 mm header case still fails. |
| Installed cooler | [The new check](cooler-assembly-check.json) uses the revised Board P and unchanged B20, with the plate, pads, stops, fasteners and corner supports installed. |

The November cooler drawings and B20 native summary retain the Board P hash
used when they were produced. The verifier reconstructs that precise PCB from
the locked release, checks its hash and compares it with the current source.
Only reference placement, reference layers and the J1 dot layer may differ.
The new installed assembly check binds the two current PCB hashes and the
current stack preview. Future PD20 exports include that check.

The final artwork stage runs in the Board P generator. To verify the checked-in
files from the repository root, run

```sh
python3 scripts/pcb/pd20-order/verify-p-silkscreen.py
```

The optional `--native DIR` compares a fresh KiCad 10.0.6 export containing
`gerbers/` and `positions.csv` against these results. The export uses the same
layers, drill origin, mask subtraction and DNP handling as the November package.

## Reuse

[The standalone reference placer](https://github.com/Takazudo/zudo-pcb-silk-fixer/tree/4e3addcc345f29e1932bded2a59abd9a92f34899)
can replay [this layout](reference-policy.json) on the original release. Run
from the zudo-pd root with the two repositories side by side.

```sh
../zudo-pcb-silk-fixer/silk-fix \
  manufacturing/releases/pd20-cooler-a1-review-20261130/board-p/source/board-p.kicad_pcb \
  tmp/board-p-labels --body-gap 0.07 \
  --policy manufacturing/verification/pd20-board-p-silk-20261215/reference-policy.json
```

The generic tool preserves the non-reference J1 circle and returns 2 for that
remaining warning. The Board P generator handles its exact UUID separately.
