# PD15-Cooler-A1 — 3D assembly preview

Visual review of the A1 backside cooling plate on the current **Board B + P15** assembly. Design date: 2026-11-29 JST. Repository baseline: `914cea18c6c792f3506d6a41e77a4960e44e7303`.

## Open the preview

Open `PD15-Cooler-A1-3D-Preview.html` in a modern desktop browser. The file includes its model geometry and rendering code; it does not require a server or network connection.

- Drag to rotate; use the wheel or pinch gesture to zoom.
- **Assembled** shows the installed arrangement with the PCB component face down and the rear plate up.
- **Exploded** separates the cooling stack to expose the four pads and insulating hardware.
- **Rear** and **Front** give opposite viewing directions. The P15 visibility control exposes the Board B components beneath the input module.
- Change the plate to transparent or hidden to inspect the four thermal-pad locations.

The four new mounts are H8 (15, 21.5), H9 (77, 4), H10 (11.5, 80.5), and H11 (98.9, 80.5), in millimetres in the PCB front-view coordinate system. The model is three-dimensional; rotating to the rear naturally reverses the apparent left/right relationship.

## Geometry provenance

The preview reuses the repository's current PD15 assembly geometry at `boards/board-b/assembly-preview-p15/` and its actual fitted component models. It uses the A1 plate and custom insulating-part CAD, current adhesive-leg shape, and the reviewed installed transforms. It does not use the generic `assembly-preview` directory, which belongs to the current PD20 input-module arrangement.

The web controls are adapted from the repository's existing `products/led-lamp/doc/enclosure-viewer/` Three.js assembly viewer. The preview is isolated from repository source files and historical verification receipts.

The retained PD15 baseline scene matches the current PCB and model geometry. One non-geometric component-facts dependency in its historical receipt has changed. Reusing that scene does not constitute a fresh run of its verification workflow.

## Scope and limitations

This is a **visual assembly preview of the A1 design candidate**. Native KiCad 10 refill and DRC, fabrication review, and physical fit, insulation, compression and temperature qualification remain separate gates. No new native KiCad verification is claimed by this preview.

The model contains four insulating thermal pads at U6, U7, U8 and U4. U3 has no dedicated pad. The 1.2 mm nominal assembled gap is represented; the geometry does not simulate pad deformation or PCB bending. Setup gauges are removed in the installed assembly.

Fastener threads, solder fillets, applied adhesive, engraving, edge breaks and manufacturing variation may be omitted or simplified. Existing support hardware is shown using the documented review envelopes. Material colours are illustrative; the model is for layout inspection, not a photorealistic finish specification. See the scene-generation report for the exact representations and omissions.

The J6/J7 catalogue STEP models can have shorter tails than the manufacturer's maximum. This preview therefore does not establish maximum tail-and-solder clearance. The A1 design drawings and later physical clearance checks remain authoritative. Copper fills are omitted because the isolated A1 PCB candidate has not been refilled by the required native KiCad version. Exploded pads retain the nominal 1.2 mm compressed shape; their specified free thickness is 1.524 mm.

No assembled PCB STEP is included. Individual editable A1 part CAD and the authoritative drawings remain in the separate `PD15-Cooler-A1` design package.

## Reproduce

The `source/` directory contains the isolated scene generator, viewer and build code. The generation report identifies source hashes and mesh settings. The image and browser-review receipts document the rendered result; they do not replace native PCB or physical verification.
