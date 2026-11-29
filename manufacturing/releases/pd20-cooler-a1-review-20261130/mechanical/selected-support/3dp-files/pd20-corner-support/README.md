# PD20 corner support

Printed 18 mm corner support for **PD20-Cooler-A1** at B20 H4–H7. It is the PD15
[adhesive leg](../adhesive-leg/README.md) body with the **same untapped 27-vertex M3 aperture**
(`../adhesive-leg/reference-bore.json`, hash-bound), extruded straight with no threads, chamfer or circular substitute.
Only the blind depth changes, from 4.5 mm to **7.0 mm**, because the PD20 corner screw also passes the PEEK stop, the
plate and a washer (`boards/board-b20-draft/cooling/mechanical.json`). The PD15 leg is unchanged.

```sh
uv run 3dp-files/pd20-corner-support/generate.py          # write generated/
uv run 3dp-files/pd20-corner-support/generate.py --check  # byte-compare, write nothing
```

`generated/mesh-check.json` records CAD validity, watertightness and the bore floor at z = 11.0 mm (open above, solid
below). The 7.0 mm depth extends a profile the user tested at 4.5 mm; printing, M3 grip, retention and fit are
**NOT RUN**.
