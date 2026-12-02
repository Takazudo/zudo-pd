# PD20 screw-down standoff

An **added** printed part that screws PD20 (Board P r3 + B20) to a host board instead of standing it on adhesive
supports. It is a plain Ø7 mm insulating column with the **same untapped 27-vertex M3 aperture** at both ends
(`../adhesive-leg/reference-bore.json`, hash-bound through `../pd20-corner-support/spec.json`):

- **B20 end:** 7.0 mm blind bore, the PD20 corner support's. The screw is the PD20-Cooler-A1 corner stack, an
  ISO 7380-1 M3 × 10 through washer, plate, PEEK stop and the B20 corner hole.
- **Host end:** 7.0 mm blind bore. An ISO 7380-1 M3 screw with an ISO 7089 washer passes through the host board.
  Length under head = host thickness + 0.5 mm + 3.0…4.4 mm insertion; M3 × 6 for a 1.6 mm host board (ASSUMED).
- A solid web of at least 3.0 mm separates the bores, so the two screws never meet. A metal standoff is **not** an
  equivalent: it would join the cooling plate, through its corner screws, to the host hardware.

The standard PD20 corner supports (centred and flush base) are unchanged and stay the standalone mounts.

## Length is a parameter

Length is the distance from the host board's mounting face to B20's component face.

| Instance | Length | State |
| --- | --- | --- |
| Reference (committed in `generated/`) | 18.0 mm | The seat height of the standard supports; not a host value |
| OSC Hole Field | **not set** | PLACEHOLDER in `spec.json` until that project's depth stack is known |

Limits on any length: at least 17.0 mm (two bores plus the web), and enough to clear B20's component face (the C8465
terminal reaches 14.2 mm; Board P r3's tails are not on record) plus the host's own parts. For the case-coupled cooling
mode the length follows `L = D − 9.0 mm` (`boards/board-b20-draft/mount-envelope.json`, `case_coupled_mode`), where D is
the distance from the host mounting face to the enclosure's inner face and 9.0 mm contains an ASSUMED pad.

```sh
uv run 3dp-files/pd20-standoff-screw-down/generate.py                                   # reference outputs
uv run 3dp-files/pd20-standoff-screw-down/generate.py --check                           # byte-compare
uv run 3dp-files/pd20-standoff-screw-down/generate.py --length 24.5 --out tmp/standoff  # a host length, elsewhere
```

A host length is written to its own directory and never replaces the reference outputs. Record an adopted host length
in `spec.json` (`length.host_values`); the mount envelope check then refuses a value that is too short.

## Limits

- The column is 0.5 mm inside the board outline at each corner hole, so it adds nothing to the mounted envelope. The
  host seat is not widened for the same reason.
- Proposed host hole: Ø3.2 mm non-plated, no copper inside the Ø7 mm seat. The host owns that decision.
- Print upright with the host end on the bed. The aperture was tested opening upward; the bed-side bore is new.
- Printing, M3 grip at either end, strength and stiffness under USB plug forces, creep and fit are **NOT RUN**.
