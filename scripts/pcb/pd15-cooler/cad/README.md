# PD15-Cooler-A1 CAD and drawing generator

Maintained owner for the PD15 Board B backside-cooler CAD, drawings, tables,
geometric screens and drawing pack. It replaces the one-off design-resource
generators (`generate_design.py`, `build_drawing_pack.py`) without their
baseline-specific PCB patch; the PCB edit is owned by
[`../apply-a1-board-b.py`](../apply-a1-board-b.py).

## Run

```sh
# Regenerate manufacturing/pd15-cooler/ (removes the files the previous receipt listed first)
uv run scripts/pcb/pd15-cooler/cad/generate-cooler-cad.py

# Reproduction gate: regenerate into a temporary directory, byte-compare, write nothing
uv run scripts/pcb/pd15-cooler/cad/generate-cooler-cad.py --check

# Fast unit checks (Shapely only)
uv run scripts/pcb/pd15-cooler/cad/test_cooler_cad.py
```

`--check` exits 1 on content drift, a missing output or a stale file in the
output tree that the generator no longer produces. `README.md` files are hand
written and excluded. Options `--contract`, `--board-b`, `--board-p15`,
`--leg-spec` and `--output` override the repository-relative defaults.

Dependencies are pinned in the PEP 723 header of `generate-cooler-cad.py`
(CadQuery 2.6.1 with cadquery-ocp 7.8.1.1.post1, Shapely 2.1.2, NumPy, Matplotlib,
Pillow, ezdxf, ReportLab). Python 3.11 to 3.13.

## Inputs

| Input | Use |
|---|---|
| `boards/board-b/cooling/mechanical.json` | Canonical contract: every hole, plate, relief, witness, patch, hardware, stack and thermal value |
| `boards/board-b/board-b.kicad_pcb` | Final routed A1 Board B: pads with nets, tracks, vias, native filled polygons, PD15_COOLER_* rule areas, B.SilkS, Edge.Cuts |
| `boards/board-p15/board-p15-draft.kicad_pcb` | P15 outline, mapped with `board_b_layout.pd_to_board_b` |
| `3dp-files/adhesive-leg/spec.json` | Leg base and pole size for the stack drawing only |

## Modules

| File | Role |
|---|---|
| `generate-cooler-cad.py` | Entry point, receipt, `--check` |
| `cooler_common.py` | Contract access, plate/patch geometry, CNC and mirror transforms |
| `pcb_geometry.py` | KiCad S-expression geometry extraction (via `scripts/schgen/sexp.py`) |
| `parts.py` | Plate, stop, front washer and gauge solids; STEP, STL and DXF export |
| `screens.py` | Geometric screen and thermal sensitivity |
| `drawings.py` | SVG/PNG sheets 01-07 and CSV tables |
| `pack.py` | A3 drawing-pack PDF |

## Conventions

- PCB front view: origin top-left, X right, Y down (mm).
- Installed rear overlay: `X_display = 110 - X_pcb`, labelled MIRRORED.
- CNC/DXF: `Xcad = X - 8`, `Ycad = 84 - Y`, +Ycad up. Plate STEP z = 0..3; the +Z face
  at z = 3 is the PCB-facing pad/stop contact face.
- Stop, washer and gauge STEP files use their own local datums on the Z axis.

## Determinism

STEP `FILE_NAME` name and timestamp are fixed to the generation date; ezdxf writes
fixed metadata; the process re-executes with `PYTHONHASHSEED=0` because ezdxf orders
some DXF objects by set iteration; SVGs use a fixed hash salt and no date; PNGs omit
the software tag; the PDF uses ReportLab invariant mode with Matplotlib's bundled
DejaVu fonts. Byte reproducibility assumes the pinned runtime recorded in the receipt.

## What this does not prove

The generator parses saved files only. It does not run KiCad and does not establish
native refill, DRC, parity or connectivity. Its screens are nominal 2D checks of
saved geometry; they do not qualify physical fit, solder-fillet envelopes, insulation,
pad compression, registration, retention or thermal performance. The thermal table
is a calculated sensitivity, not a prediction or measurement.
