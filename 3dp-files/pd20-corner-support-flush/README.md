# PD20 corner support, flush base

An **added** printed part for mounting PD20 (Board P r3 + B20) against a case wall. It is the
[PD20 corner support](../pd20-corner-support/README.md) with one change: the 14 × 14 mm base is offset 3 mm on both
axes, so two adjacent base edges are 4 mm from the pole axis. At a B20 corner hole (H4–H7, 4 mm from both edges) the
base then ends at the board outline and lies under the board.

Seat height (18 mm), base size and thickness, the Ø7 mm pole, the exact untapped 27-vertex M3 aperture and its 7.0 mm
blind depth are read from `../pd20-corner-support/spec.json` (hash-bound). The centred support and the PD15 adhesive
leg are not changed and stay valid; a bench build may use either support, and the two may be mixed.

```sh
uv run 3dp-files/pd20-corner-support-flush/generate.py          # write generated/
uv run 3dp-files/pd20-corner-support-flush/generate.py --check  # byte-compare, write nothing
```

| With four supports | Centred | Flush base |
| --- | --- | --- |
| Plan envelope, receptacle included | 116 × 101 mm | 110.5 × 95 mm |
| USB-C receptacle opening against the outermost other item on the USB edge | 2.5 mm behind the bases | 0.5 mm proud of the board edge (nominal) |

These figures come from [`boards/board-b20-draft/mount-envelope.json`](../../boards/board-b20-draft/mount-envelope.json),
which also lists the base rectangle at each hole. Print four. Turn each part in 90° steps so that its flush corner lies
under the board corner; a square base needs no mirrored version.

`generated/mesh-check.json` records CAD validity, watertightness, the flush footprint (x and y −4…10 mm about the pole
axis) and the bore floor at z = 11.0 mm. Limits:

- The R2 root fillet is clipped at the two flush edges, where the pole stands 0.5 mm inside the base edge.
- The base lies under low parts of B20 (0603 / 0805 chips, SOT-23, VSON and 2512 resistors near H4–H7), 16 mm below
  the component face. No complete CAD interference check has been run with this part.
- Printing, adhesion, strength under USB plug forces, M3 grip, retention and fit are **NOT RUN**.
