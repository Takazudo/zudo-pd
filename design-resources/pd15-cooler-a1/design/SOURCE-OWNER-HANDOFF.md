# PD15 Cooler A1 source-owner integration handoff

This is a read-only integration review against main `914cea18c6c792f3506d6a41e77a4960e44e7303`. No canonical source was edited. The isolated candidate and geometric review do not establish native KiCad acceptance.

## Source ownership

1. Add an explicit dedicated cooler-hole collection to `scripts/pcb/board_b_layout.py`, preserving the existing H1–H7 collection and `SUPPORT_REFS`. H8=(15,21.5), H9=(77,4), H10=(11.5,80.5), H11=(98.9,80.5), all NPTH3.2. The existing loop in `scripts/pcb/place-board-b.py` chooses support or M3-module footprints by index; extending its positional list alone would silently assign the wrong footprint policy. Emit four explicit board-only, BOM/position-file excluded cooler footprints and four dual-F.Cu/B.Cu keepout rule areas from reviewed owner data. Keep the minimum geometric radius at least3.5 mm; the candidate uses128vertices and3.502 mm circumradius.
2. Add a dedicated cooler contract to `boards/board-b/mechanical.json` including drill, true position, both-face hardware envelope, all-copper exclusion, plate/pad reference, final coordinates and revision. Leave `pd_stack.mounting_holes` and `corner_supports` unchanged: those preserve separate H1–H3 and H4–H7 roles. Add explicit mechanical checks for H8–H11; existing compact-mechanics support checks cover H4–H7 only and cannot attest the cooler.
3. Integrate the reviewed width1.0 F.Cu GND branch into the routing source/owner pipeline so regeneration preserves the path. The approved two removed UUIDs and four replacement segments are in `pattern-a1.json` / `h9-reroute-final.json`; native regeneration may use new UUIDs, so compare endpoints/net/layer/width and resulting clearances. Preserve all48 thermal vias, all7 specified ground stitches, power-tab connection policy and return corridor. Do not replace the branch with an implicit reliance on a pour.

## Verifier changes required before native acceptance

- `scripts/pcb/verify-power-layout.py` currently treats every `board.Zones()` item as filled copper: it requires `IsFilled()` for every zone, then calls `GetFilledPolysList(zone.GetLayer())`. A dual-layer rule area is not a filled copper zone. Separate copper zones from rule areas using the pinned KiCad API, retain all current copper connectivity/area/return-path checks, and separately require exactly the four reviewed cooler rule areas with correct layer set, track/via/pad/copper-pour restrictions and radius. Do not merely filter new scope out of verification.
- Recompute actual filled polygon connectivity, thermal-via containment, negative-island areas and ground-return corridor after native refill. The candidate intentionally contains no cached filled polygons. Baseline polygon intersections in this package are geometry expectations, not candidate-native results.
- `scripts/pcb/verify-board-b.py` currently reads `boards/board-p/mechanical.json` inside `verify_pd_mating`. That checks the historical shared interface and does not by itself identify the complete PD15 assembly. Add/select an explicit P15 input or run the correct PD15-specific assembly verification alongside it; do not treat the shared interface contract as a complete Board B+P15 collision result.
- `scripts/pcb/export-assembly-preview.py` must explicitly receive `--board-p board-p15` and a fresh output directory. Complete both-face hardware and tail checks with the new cooler/stop/washer solids in the local-only assembly. Preserve the model-proven mating exception only for the intended connector pair.

## Native and physical gates

Run before/after circuit checks, native KiCad10.0.6 refill and DRC, source-owner and mechanical checks, and fresh assembly export in an isolated review worktree, with fresh receipts and exact revisions/hashes. Installed KiCad9 cannot read this format; no version-header conversion is valid evidence. No historical manufacturing package or receipt is to be overwritten or re-locked.

After CAD acceptance, physical registration, actual solder-tail clearance, PEEK hardware fit, stop contact, pad compression/force/flatness, insulation and thermal qualification remain separate gates. No physical tests were performed in this design task.
