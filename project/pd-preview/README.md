# PD15 and PD20 3D previews

The two self-contained pages show the current development board pairs:

| Preview | Included source boards |
| --- | --- |
| `doc/public/assets/pd-preview/pd15-3d.html` | Shared P15 r1 and current Board B with the PD15-Cooler-A1 rear plate assembly |
| `doc/public/assets/pd-preview/pd20-3d.html` | 20 V Board P r3 and four-layer Board B20 with the PD20-Cooler-A1 rear plate assembly |

Open either HTML file directly in a browser with WebGL2. Each page bundles its own
geometry, retained WRL model text, copper artwork, Three.js, OrbitControls and
VRMLLoader; no CDN or development server is required. Drag to orbit, scroll to zoom,
or right-drag to pan. Overview, Components/Front, Back/Rear and Side are camera presets;
Assembled, Exploded and X-ray are display modes. The caption states each view's
orientation: the front view keeps the PCB front drawing orientation (X right, Y down),
and the rear/back view is mirrored in X relative to that drawing (shown x = 110 − X). Use the separation slider, board
and copper-layer visibility controls, DNP outlines and part search to inspect the
pair. Clicking a component opens its identity and source details. Focusing an
inward-facing part adds enough separation to keep the mating PCB out of the view;
Assembled restores the original stack. X-ray remains active while the separation
slider moves or a part is focused, and leaving X-ray restores each retained WRL
material's own opacity and transparency. Resizing the window updates only the
renderer and aspect ratio; it never resets an orbited camera.

## PD15-Cooler-A1 accessories (PD15 page only)

The PD15 page opens in the installed orientation: Board B's component face points
down and the rear cooling plate points up, seated on four 18 mm adhesive legs. The
PD20 page has its own PD20-Cooler-A1 group (next section); neither page reads the
other product's cooler contract or plate.

The canonical definition is `boards/board-b/cooling/mechanical.json`; every dimension
is read from it. The accessories are a separate mechanical group with their own panel
list, plate mode (Opaque, Transparent, Hidden; X-ray also shows the plate translucent), hardware/leg toggles and H8–H11 /
P6, P7, P8, P4 labels (pads map to U6, U7, U8, U4; U3 has no pad). They are not
component identities: component search, fitted counts, click cards and native model
bounds cover only the PCB footprints.

| Group | Source and nominal geometry |
| --- | --- |
| Aluminium plate | Maintained `manufacturing/pd15-cooler/cad/PD15-plate-A1.stl`, hash-bound and embedded as an indexed mesh |
| Thermal pads P6/P7/P8/P4 | 14 × 16 mm, drawn at the 1.20 mm nominal stop gap; 1.524 mm free thickness is labelled, compression is not simulated |
| Mount hardware at H8–H11 | Procedural solids: M2 PEEK screw (head Ø3.5 × 1.3, shank Ø2 × 10), PD15-FW-A1 front washer (Ø5/Ø2.2 × 0.5), PD15-CS-A1 stop (flange Ø4.5 × 1.2, pilot Ø2.8 × 1.3 into the PCB hole), rear washer (Ø4/Ø2.1 × 0.5), M2 nut (AF4 × 1.6) |
| Adhesive legs at H4–H7 | `3dp-files/adhesive-leg/spec.json`: 14 × 14 × 2 base and Ø7 pole, 18 mm seat |

Temporary PD15-AG-A1 alignment gauges are removed before installation and are never
in the scene.

Coordinates stay native inside the assembly: Board B front z=0, rear z=−1.6, X=Xpcb,
Y=−Ypcb. The plate STL (CAD frame Xcad=X−8, Ycad=84−Y, +Z face z=3 contacts the pads
and stops) is translated by (8, −84, −5.8), so its contact face is native z=−2.8; it is
never mirrored. Pads and stop flanges span −1.6..−2.8 with the stop pilot at
−1.6..−0.3, front washer 0..0.5, screw head 0.5..1.8, shank 0.5..−9.5, rear washer
−5.8..−6.3 and nut −6.3..−7.9. One outer transform, Rx(180°) then +18 mm Z, displays
the whole PD15 group installed: Board B front/rear 18/19.6, pad and stop 19.6..20.8,
plate 20.8..23.8, rear washer 23.8..24.3, nut 24.3..25.9, screw head 16.2..17.5, shank
17.5..27.5, P15 substrate 5.3..6.9 and legs 0..18. A further pure Rz(180°)
presentation rotation keeps the drawing's top edge up on screen. P15 maps to Board B
as (yP−0.5, xP+12). Exploded mode also separates pads, stops, plate, washers, nuts and
screws along Z. Hiding P15 exposes the H8 screw head from the front.

These solids are nominal and simplified. They do not prove fit, clearance,
insulation, retention, compression or thermal performance; the cooler contract and
its receipts remain the authority.

These pages are source-derived appearance previews. They are not native KiCad
renders, collision checks, electrical qualification or manufacturing acceptance.
Current Board B includes development substitutions and is not an as-built model of
the received S3 boards. Unmodelled harnesses and accessory details do not establish
free space or physical fit. The variant documentation remains the authority for
hardware status and acceptance.

## PD20-Cooler-A1 accessories (PD20 page only)

The PD20 page opens in the same installed orientation: B20's component face points down
and the rear plate points up, on four 18 mm printed corner supports at H4–H7. Every
dimension is read from `boards/board-b20-draft/cooling/mechanical.json`; the plate is the
maintained `manufacturing/pd20-cooler/cad/PD20-plate-A1.stl`, hash-bound and embedded.

| Group | Source and nominal geometry |
| --- | --- |
| Aluminium plate | `PD20-plate-A1.stl` (CAD frame Xcad = X − 0.25, Ycad = 84.75 − Y, +Z face z = 3 contacts the pads and stops), translated by (0.25, −84.75, −5.8); contact face at native z = −2.8 (nominal 1.20 mm stop) |
| Thermal pads P1/P3 | 14 × 14 mm on U1 and U3, drawn at the nominal 1.20 mm corner stop gap; the calculated interior gap and PCB bow are not simulated |
| Corner hardware at H4–H7 | Procedural solids: PD20-CS-A1 PEEK stop (Ø6/Ø3.3 × 1.20 nominal; 1.02–1.20 set) on the rear, ISO 7089 M3 washer (Ø7/Ø3.2 × 0.5) on the plate, ISO 7380 M3 × 10 button head (Ø5.7 × 1.65) with a Ø3 shank threading into the support |
| Corner supports at H4–H7 | `3dp-files/adhesive-leg/spec.json` geometry placed at the B20 corner datums (14 × 14 × 2 base, Ø7 pole, 18 mm seat) |

Installed heights (nominal stop): B20 front/rear 18/19.6, stop and pad 19.6..20.8, plate 20.8..23.8,
washer 23.8..24.3, screw head 24.3..25.95, shank 14.3..24.3, Board P r3 substrate
5.3..6.9. The products share only the viewer code; their accessory data, contracts and
plates stay separate, and each page embeds only its own inputs.

## Source and generation

`extract.py` reads the four canonical `.kicad_pcb` files, mechanical contracts
(including the PD15-Cooler-A1 contract, the adhesive-leg spec and the maintained plate
STL), retained native reports and referenced WRL assets without modifying them.
PD15 is bound to `boards/board-b/assembly-preview-p15-a1/verification.json`, the native
receipt for the A1 Board B; the earlier `assembly-preview-p15` receipt stays untouched
and no longer matches the current Board B. PD20 keeps
`boards/board-b20-draft/assembly-preview/verification.json`. It writes
`view-data.json`, including the per-input SHA-256 manifest, board outlines, thickness,
footprint identities and transforms, pads and holes, copper SVGs and model sources.
`kicad_pcb.py` is the read-only parser adapted from the OSC reference below.

`viewer.js` and `shell.html` are the authored viewer. `build.mjs` bundles the viewer
using the repository's existing esbuild and pinned Three.js 0.185.1 dependencies.
The JavaScript bundle is stored as base64 and loaded through a short-lived in-memory
blob URL, preserving library strings without allowing HTML delimiters into the
page's inline script. It selects only the requested variant's boards and models,
inlines all runtime assets and emits one page per variant. Each page must stay below 24 MB. The build
fails if an input is missing, changes SHA-256, or disagrees with its model receipt.
Source paths must remain within the repository, including resolved symlinks.

From the repository root:

```sh
pnpm install --frozen-lockfile
pnpm previews:3d:generate
pnpm previews:3d:check
pnpm test:pd-preview:browser
```

`previews:3d:generate` runs extraction followed by the offline HTML build. Commit
the regenerated JSON and both HTML files together with any source changes.
`previews:3d:check` verifies deterministic extraction, runs geometry regressions
against retained native receipts and mating datums, verifies source hashes, and
compares both committed HTML files byte-for-byte with a fresh in-memory build.
It never rewrites the generated data or pages. It is also part of `pnpm check`.
A later PCB change requires regeneration before those checks pass. The separate
browser suite exercises both offline pages and requires an available Chromium
runtime; report an unavailable browser as NOT RUN, not a pass. The suite accepts
`CHROME_BIN` and optional JSON-array `CHROME_ARGS` for an existing Chromium runtime.
Use `--out <directory> --publish` to refresh the assembled and exploded screenshots.
Use `--depth-only` to run the rendered-depth regression on its own. A flat-colour
pass on the actual copper geometry compares fragment coverage with a depth-free
reference on both faces of every board, including oblique, grazing and distant
views. An independent substrate ID pass excludes hole walls and mixed antialias
edges; the pixel thresholds and minimum sample counts stay fixed. Separate probes
retain the production materials to check that the PCB and fitted component bodies
hide copper behind them. On PD15 every probe runs through the installed transform;
like all other non-probed meshes, the cooler accessories are hidden while a probe
samples one board, so they cannot mask or fake copper coverage. Separate browser checks
read back X-ray body translucency, plate modes and the installed accessory Z ranges. Review images also retain the normal copper artwork.
These test-only probes run in the full browser suite and never ship in the viewer.

Outer copper reuses the substrate's exact cap triangles and transform. In opaque
modes it passes an equal-depth test, so it stays continuous on the PCB while
nearer component bodies still hide it. Both shaders declare invariant clip-space
positions; no lifted sheet or polygon offset competes with the board surface.
X-ray switches to normal depth testing and shows both sides. Camera clipping is
fitted conservatively to the assembly, retaining a close-view fallback.

For documentation integration, the two public HTML files are deliberately listed
in `circuit/publication/assets.json` and linked from the PD15/PD20 landing pages.
Screenshots, when regenerated, must match these pages and be listed in the same
publication allowlist. Local generation and the documentation build do not deploy
the site.

## Reference and licenses

The visual controls, offline delivery and read-only parser follow
[`Takazudo/zudo-osc-hole-field` at `d999b9294e7f78d4cff384ba3511597bba7894d7`](https://github.com/Takazudo/zudo-osc-hole-field/tree/d999b9294e7f78d4cff384ba3511597bba7894d7/project/osc-hole-field/instrument-preview).
The OSC-specific panel coordinates, parts and stack dimensions are not used.
Three.js, OrbitControls and VRMLLoader are MIT-licensed; the complete installed
Three.js license and reference attribution are embedded in each generated page.
Individual retained model provenance stays with the source assets and component
evidence. No new vendor models or manufacturing packages are downloaded or emitted
by this workflow.
