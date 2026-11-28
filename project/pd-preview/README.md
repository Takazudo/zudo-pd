# PD15 and PD20 3D previews

The two self-contained pages show the current development board pairs:

| Preview | Included source boards |
| --- | --- |
| `doc/public/assets/pd-preview/pd15-3d.html` | Shared P15 r1 and current Board B |
| `doc/public/assets/pd-preview/pd20-3d.html` | 20 V Board P r3 and four-layer Board B20 |

Open either HTML file directly in a browser with WebGL2. Each page bundles its own
geometry, retained WRL model text, copper artwork, Three.js, OrbitControls and
VRMLLoader; no CDN or development server is required. Drag to orbit, scroll to zoom,
or right-drag to pan. Overview, Components, Back and Side are camera presets;
Assembled, Exploded and X-ray are display modes. Use the separation slider, board
and copper-layer visibility controls, DNP outlines and part search to inspect the
pair. Clicking a component opens its identity and source details. Focusing an
inward-facing part adds enough separation to keep the mating PCB out of the view;
Assembled restores the original stack.

These pages are source-derived appearance previews. They are not native KiCad
renders, collision checks, electrical qualification or manufacturing acceptance.
Current Board B includes development substitutions and is not an as-built model of
the received S3 boards. Unmodelled harnesses and accessory details do not establish
free space or physical fit. The variant documentation remains the authority for
hardware status and acceptance.

## Source and generation

`extract.py` reads the four canonical `.kicad_pcb` files, mechanical contracts,
retained native reports and referenced WRL assets without modifying them. It writes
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
hide copper behind them. Review images also retain the normal copper artwork.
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
