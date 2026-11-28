# Four cooler mounts: independent model envelope review

Source main: `914cea18c6c792f3506d6a41e77a4960e44e7303`.
Candidate PCB coordinates (front-view, millimetres): H8 (15,21.5), H9 (77,4),
H10 (11.5,80.5), H11 (98.9,80.5).

**Result:** all four new fastener envelopes clear the complete fitted B + P15
model set and the stated support envelopes in this supplemental screen. This is
not a fresh native KiCad assembly/DRC acceptance or physical fit qualification.

## Scope and method

`mount_model_screen.py` imports 31 unique current STEP models and places all 98
fitted component instances (75 Board B, 23 P15). It applies the saved model
rotation, offset and footprint rotation. It independently transforms every WRL
vertex and encloses the STEP and WRL bounds together. All models are front-side;
P15 D6/D7/R17/R18 are DNP and excluded. Model-less items are mounting holes,
fiducials or bare contact pads; P15 J2/J3 are explicitly pogo pads in its spec.

Coordinates use x=PCB X, y=-PCB Y, Board B front surface z=0, substrate
z=-1.6..0. P15's transform is `(-y-0.5,-x-12,11.1-z)` in world coordinates,
equivalent to PCB XY `(y-0.5,x+12)`. Thus P15 faces toward B at z=11.1 and its
substrate extends to z=12.7. Installation turns B's front downward.

The reconstructed STEP bounding boxes match the retained native bounds in
`boards/board-b/assembly-preview-p15/verification.json` within **0.0000001 mm**.
The model files and B/P15 PCB hashes match that receipt. However,
`.claude/skills/component-project-passives/facts.json` has changed and the original
local-only assembled STEP is absent. The old complete PASS is therefore **not
replayed or adopted**. This independent analysis uses current model bytes and
explicitly records the old receipt's input drift.

Conservative additional envelopes cover C5's 11.2 × 11.2 × 11.0 mm maximum,
terminal housing height 14.2 mm and tails to z=-4.7. All three P15 spacer columns
are screened at assumed diameter 6.4 mm over z=0..11.1. The selected printed
legs are screened as diameter-7 posts through z=0..18 and 14 × 14 × 2 mm bases
at z=16..18. Existing rear M3 heads are conservatively assumed diameter 6,
height 3. Those P15 spacer and M3 head bounds need hardware confirmation.

## New hardware envelopes

- Front: a **diameter-5 bounding envelope**, z=0..1.8, enclosing the actual
  diameter-5 × 0.5 mm custom front washer and diameter-3.5 × 1.3 mm screw head.
- Rear: diameter-5 envelope, z=-9.5..-1.6, including the custom stop/flange,
  nut/washer and **full M2 × 10 screw tip**.
- The plate and pad's complete shapes are **not** included; they need the
  manager's final plate/pad relief check and later native assembly verification.

With the under-head plane at z=+0.5, the 10 mm shank ends at z=-9.5. The
1.6 mm PCB + 1.2 mm stop + 3 mm plate + 0.5 mm rear washer + 1.6 mm nut puts
the nut's outer face at z=-7.9: the screw projects about 1.6 mm beyond it.
The final assembly therefore needs **7.9 mm free height above the B rear face**
for the screw tip, before tolerance/cover clearance.

## Conservative bounding-box separations

| Hole | Front closest envelope | Nominal gap | Rear closest envelope | Nominal gap |
| --- | --- | ---: | --- | ---: |
| H8 | P15 H1 spacer, assumed Ø6.4 | 5.800 mm | Same spacer | 6.017 mm |
| H9 | U6 body | 4.400 mm | U6 body | 4.696 mm |
| H10 | H5 leg post, Ø7 | 1.500 mm | H5 rear M3 head, assumed Ø6 | 2.000 mm |
| H11 | J11 model bound | **0.940 mm** | J11 model bound | **0.940 mm** |

Bounding boxes deliberately over-enclose round hardware. Expanding **each**
hardware and obstacle envelope by 0.25 mm still produces no overlap; the
tightest front screen leaves 0.440 mm at H11. This expansion is an engineering
screening allowance, not a proven manufacturing or installation tolerance stack.
The final custom front washer is Ø5, matching the maximum radial envelope used
in this screen.

Considering component models alone, the front closest gaps are H8 6.090 mm to
C32, H9 4.400 mm to U6, H10 approximately 3.263 mm to C9 and H11 0.940 mm to
J11. H10 is governed by its adjacent leg; H11 by the J11 model envelope.

Only P15 R20 overlaps the conservative H8 front-head XY footprint. Its lower
transformed envelope is z=10.609912, leaving **8.809912 mm** above the 1.8 mm
head envelope. P15 substrate clearance is 9.3 mm. Its physical presence still
blocks a straight driver from the front: **install/tighten H8 before mating
P15; remove P15 to service H8**. Do not imply assembled access from a clear head.

## Status and remaining checks

`mount-model-screen.json` records every placed component, input hash, mount
screen and limitation. The final executed output is
`mount-model-screen-final-v3.log` (final hole locations and custom front washer). No source files, models or frozen receipts changed.

The candidate still requires native 10.0.6 refill/DRC and copper/ground checks,
the final plate/pad/full hardware geometry screen, source-specific component and
fastener tolerances, and later physical fit/insulation/compression tests. This
result neither qualifies a torque nor predicts PCB bending or thermal performance.
