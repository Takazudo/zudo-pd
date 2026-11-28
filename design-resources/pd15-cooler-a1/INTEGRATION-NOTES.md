# A1 source integration notes

These notes accompany the original design inputs. They correct integration
details found during subsequent repository inspection; they do not change the
retained geometry or retroactively extend any historical verification result.
Read the repository's current instructions before implementation.

## One current owner and PD15 isolation

Use one canonical machine-readable cooler contract, for example
`boards/board-b/cooling/mechanical.json`, with a PD15-only helper such as
`scripts/pcb/board_b_cooler.py`. CAD, drawings, placement and verification should
consume that owner or explicit generated projections, not independent copies.
Move lasting CAD/drawings into `manufacturing/pd15-cooler/` and portable generators
into `scripts/pcb/pd15-cooler/` as appropriate.

Do **not** append H8–H11 to the shared `MOUNTING_HOLES` array. B20 imports shared
Board B constants; B20 mechanics also reads Board B's mechanical JSON and shared
assembly helpers. Keep the cooler opt-in and PD15-only, preserving H1–H7 roles
and the existing index-dependent placement loop. Do not regenerate B20/Board P
CAD or adopt concurrent #337 changes into this task.

## Required source changes

| Owner | Integration requirement |
| --- | --- |
| `boards/board-b/board-b.kicad_pcb` | Adopt the isolated four holes/keepouts and reviewed GND detour, then native-refill/save. The routed PCB remains authoritative. |
| `scripts/pcb/place-board-b.py` | Generate cooler mounts separately from H1–H7. Never run the placer over the maintained routed PCB. |
| `scripts/pcb/finish-board-b.py` | Distinguish legitimate cooler rule areas from pre-existing copper pours; its blanket area rejection otherwise rejects the new keepouts. |
| `scripts/pcb/prepare-routing.py` | Check that routing preparation retains the exclusions. |
| `scripts/pcb/verify-power-layout.py` | Separate rule areas from copper fills; keep all power/current-return checks and validate all four exclusions explicitly. |
| `scripts/pcb/verify-board-b.py` | Select the P15 mating contract explicitly rather than current PD20 Board P. |
| `boards/board-b/routing/README.md` and `provenance.json` | Record the actual routed-source change. Do not claim a fresh SES replay or byte-identical autoroute. |

The candidate footprint needs repository courtyard-policy adaptation. Generate
its rectangular F.CrtYd with `footprints/scripts/gen_courtyards.py`, then maintain
byte-identical masters at:

- `footprints/kicad/Cooler_M2_PEEK_NPTH3.2_A1.kicad_mod`
- `footprints/kicad/zudo-power.pretty/Cooler_M2_PEEK_NPTH3.2_A1.kicad_mod`

The existing `zudo-pd` library mapping is sufficient. The generated courtyard
does not replace the Ø6 both-face hardware envelope or Ø7 all-layer copper
exclusion. H8–H11 are board-only and excluded from electronic BOM/CPL. No new
schematic symbol, circuit net or invented LCSC identity is needed.

Preserve the six original copper-zone definitions, all 48 thermal vias, seven
specified GND stitches and the return corridor. The candidate's 128-sided rule
areas have circumradius 3.502 mm so their minimum radius is at least 3.5 mm.

The reviewed 1.0 mm F.Cu GND detour is:

```text
(102.240,3.365) -> (83.365,3.365) -> (79.400,7.330)
-> (78.400,7.900) -> (72.944,9.666)
```

Verify semantic endpoints, net and geometry after rebasing; do not rely solely on
the original two segment UUIDs. Additional changes require evidence and a clear
impact explanation, not an unrelated reroute.

## Portability and evidence ownership

The retained scripts describe the executed design work, not a ready-made current
repository pipeline:

- `design/source/generate_design.py` mixes reusable CAD generation with a one-time
  baseline-hash/segment-specific PCB patch. Separate those responsibilities.
- Audit scripts retain original scratch paths. Replace them with explicit inputs
  in maintained scripts and generate new receipts when rerunning.
- The reference scene builder reads the UNFILLED candidate and an old retained
  model-screen receipt. It must not become the final native freshness authority.
- The reference viewer builder assumes a sibling repository unless
  `PD15_REPOSITORY` is set; browser capture uses environment-specific paths.
- Candidate model references need the normal `boards/board-b/` project context.
- Pin supported Python/CAD dependencies and use repository-managed browser
  dependencies, `CHROME_BIN` and `CHROME_ARGS` instead of original host paths.
- Bind final receipts to the design contract, PCB, models, helpers, generators
  and relevant dependency locks. Preserve historical receipt bytes.

Vendor primary PDF/drawing acquisition and source locks belong in private
`Takazudo/circuit-dev-resources`, following that repository's instructions.
Keep public references and provenance here; do not upload vendor binaries to
this public repository or fabricate locks for bytes never inspected.

## Existing viewer integration

Extend #335's `project/pd-preview/` pipeline and retain
`/assets/pd-preview/pd15-3d.html`. Do not introduce the light reference viewer as
a competing maintained application. Keep the existing dark navy/gold interface,
offline behavior, model identity checks, licences and per-HTML 24 MB limit.

Add plate/pad/PEEK hardware/support groups; installed front-down/rear-up
orientation; assembled/exploded and front/rear views; plate visibility; useful
hole/pad labels; and P15 visibility for access inspection. Accessories remain
distinct from fitted electrical component identities. AG gauges are absent from
the installed scene. Pads show 1.20 mm nominal compression, not simulated
deformation or their 1.524 mm free thickness.

At the inspected #335 head, `extract.py` requires the Board B hash to match
`boards/board-b/assembly-preview-p15/verification.json`. A1 necessarily breaks
that binding. Create a **new** native Board B + P15 receipt and select it for the
current viewer. Do not rewrite the old receipt or suppress its mismatch check.

Preserve #335's outer-copper rendering invariants: identical substrate cap
triangles/order/transform, opaque `THREE.EqualDepth`, invariant `gl_Position` in
both shaders and the intended ordinary depth behavior in X-ray. Do not restore
lifted copper, polygon-offset workarounds or separate cap triangulation.

Keep the 0.012 mm native component-bound tolerance and rendered-depth thresholds:
RGB difference 6; mismatch allowance `8 + ceil(samples * 0.005)`; minimum samples
64 for surface/opposite probes and 24 for component probes. Prior #335 results
(184 browser checks / 78 depth probes) belong to its old exact hashes. Rerun and
extend them for A1; do not treat old counts as new test results.

Coordinate checks:

- Native B front z=0, rear z=-1.6; X=Xpcb, Y=-Ypcb.
- Individual plate STEP local +Z/z=3 is the PCB-facing contact face.
- Native plate translation `(8,-84,-5.8)` gives contact z=-2.8.
- Installed frame: Rx(180°), then +18 mm Z; B front/rear 18/19.6,
  pad/stop 19.6..20.8, plate 20.8..23.8, rear washer 23.8..24.3,
  nut 24.3..25.9, screw head 16.2..17.5, shaft 17.5..27.5.
- The individual plate's installed transform is Rx(180°), then `(8,84,23.8)`.
  Do not use a reflection that flips its contact face.
- P15-to-B XY is `(yP-0.5,xP+12)`; installed P15 substrate is z=5.3..6.9,
  with its component face toward Board B.

Prefer a single outer installed-display transform while retaining native model
coordinates. Common runtime changes may regenerate PD20 HTML, but PD20 hardware
changes remain outside scope. Reconcile legitimate concurrent main changes.

## Native acceptance corrections

Required oracle: KiCad 10.0.6, linux/amd64:

```text
kicad/kicad@sha256:18693567392b80da435f9fa952ce3a3e534c66eb5a6033f5b9c80aa3b19dd3ec
```

Use fresh baseline/candidate outputs, repository display and heavy-operation
guards, and `/tmp/kicad-native.lock`. Never falsify the PCB version header.
Run before/after circuit checks and native refill/save/DRC with schematic parity,
then reopen and repeat in a fresh process. Require zero errors/unrouted items,
review warnings individually, and check actual filled copper/thermal-via and
return connectivity rather than only outlines or screenshots.

Two corrections to the original native handoff:

1. `scripts/pcb/board-p15/pcb-net-parity.py` imports `pcbnew`: run it with the
   verified **KiCad 10 Python**, not arbitrary `python3`.
2. For P15 schematic-parity DRC, stage the draft PCB as `board-p15.kicad_pcb`
   beside `board-p15.kicad_sch` and `board-p15.kicad_pro`, using the model-path
   staging pattern in `export-jlcpcb.py`. The draft basename alone has no
   matching schematic.

Before assembly export, run `verify-step-datums.py` to a fresh output. Every
`export-assembly-preview.py` invocation must explicitly pass
`--board-p board-p15` and a new empty output directory. Add the cooler through a
PD15-only wrapper; inspect both faces of every fastener and the full P15 assembly,
including maximum tail/solder envelopes and assumed existing screw/spacer sizes.

Combined assembled STEP remains local-only and ignored. Preserve needed original
local files and hashes through worktree cleanup; never upload or commit them.

Refresh development power-layout data from the final refilled board, then select
`--board-p board-p15` for `calculate-power-budget.py`, writing the PD15 report.
If producing development fabrication-review exports, explicitly select
`--boards board-p15 board-b` and a new destination. Never overwrite/re-lock frozen
packages or dated records. No order/release/VERSION action is included.

Final source freshness is the last technical gate: finish consumed inputs,
generate fresh native receipts, build the viewer from those final bytes, and run
generation/browser/current-head checks. Subsequent input changes require affected
verification to be repeated. Native unavailability holds the cooler merge, while
independent source/docs work can continue.

## Documentation and lifecycle

Add the maintained PD15 cooling page and update the PD15 landing/architecture,
board contract, current-state, release-readiness, repository map,
`circuit/DOCUMENTATION_MAP.md` and manufacturing entry links. Distinguish the
existing-stock S3/P15 path from the next Board B revision with H8–H11. Historical
orders, received hardware and measured/programmed states remain unchanged.

Keep all drawing/overlay datums, rear mirroring, material/fastener decisions,
complete insulation paths, compression tolerances, assembly/service order,
pre-PCB-order freeze items and later physical verification accessible in the
maintained documentation. U4 is covered; U3 has no dedicated cooling credit.

Preserve the thermal screen's stated assumptions and calculated-versus-measured
limits. The 8 N limit is force before stop seating, not screw preload. Torque is
provisional, real hardware/tail dimensions remain to be confirmed, and physical
fit/insulation/compression/creep/temperature qualification remains open.

Keep publication allowlists explicit. Any change to current semantic-rebind
metadata must follow its reviewed procedure; never re-lock historical
reconciliation or manufacturing receipts. Do not hand-edit generated component
pages or add fictitious electronic inventory entries for mechanical hardware.

The implementation session should reuse this draft resource PR, establish/reuse
proper implementation tracking, integrate the #335 dependency, then extend this
branch with the actual cooler implementation. Move lasting files into their
owners and remove this temporary resource tree before the final merge. Preserve
the original resource commit as the provenance reference in Git history.

The user's implementation request includes a merge after required verification,
review and current-head gates, including the existing automatic docs deployment.
It does not include a standalone resource-only merge, manual deployment, order,
fabrication, programming, energization or physical thermal tests.
