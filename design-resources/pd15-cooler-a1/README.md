# PD15-Cooler-A1 integration resources

These are the complete review inputs for the next **PD15 = Board B + P15**
cooling-plate revision. They are committed as ordinary files so an implementation
session can fetch this branch/PR without attachments or ZIP extraction.

**Status: unadopted design candidate.** This resource-only change does not alter
the active Board B, P15, libraries, production viewer or manufacturing packages.
The isolated PCB is **UNFILLED**. Native KiCad 10.0.6 acceptance and physical
qualification remain open; this resource import is not fabrication readiness.
Received S3 Board B stock does not acquire these four holes through this change.

## Read first

1. [Integration notes](INTEGRATION-NOTES.md): current source-owner corrections,
   existing viewer dependency, verification and eventual resource disposition.
2. [Design review](design/DESIGN-REVIEW.md): rationale, dimensions, material and
   hardware choices, thermal assumptions, service sequence and freeze items.
3. [Drawing pack](design/PD15-Cooler-A1-Drawings.pdf): actual-PCB front/rear
   overlays, plate drawing, pad map, mounting section and custom parts.
4. [Design parameters](design/source/design.json): editable A1 geometry and
   tolerances; the retained generators and individual-part CAD accompany it.
5. [Native handoff](design/NATIVE-VERIFICATION-HANDOFF.md) and
   [source-owner handoff](design/SOURCE-OWNER-HANDOFF.md), read together with the
   newer integration notes above.
6. [Reference 3D preview](preview/README.md) and
   [offline HTML](preview/PD15-Cooler-A1-3D-Preview.html).

The HTML can be opened locally after checkout. It is a reference for integrating
the cooler into the repository's shared PD viewer, not a second maintained
production viewer. Keep [THIRD-PARTY-NOTICES.txt](THIRD-PARTY-NOTICES.txt) with it
when redistributing the reference HTML; it contains the full Three.js MIT notice.

![A1 installed assembly reference](preview/images/assembled.png)

![A1 exploded assembly reference](preview/images/exploded-labeled.png)

## Exact inputs and boundaries

| Item | Identity / meaning |
| --- | --- |
| Design revision | PD15-Cooler-A1, 2026-11-29 JST |
| Source repository | <https://github.com/Takazudo/zudo-pd> |
| Inspected design base | `914cea18c6c792f3506d6a41e77a4960e44e7303` |
| Board B | `boards/board-b/board-b.kicad_pcb` |
| PD15 input | `boards/board-p15/board-p15-draft.kicad_pcb` |
| Current `boards/board-p` | PD20 20 V input; not part of this design |
| Candidate PCB SHA256 | `9185acb7fd64b32ddb2f44013cde51159e1575439771ed051ec91ab10bb8f290` |
| Design JSON SHA256 | `0f0beae2df12ed8f1b3b82b192899e27d22e209241e310149830214cde97cfff` |
| Reference scene SHA256 | `58bec6cff429127912de6e1059c03bff9b527f7211d863f1000817ed53db52af` |

The two input trees are retained byte-for-byte, including their original
checksum lists and dated receipts. Their statements about no repository writes
or external publication describe the original design session. This resource PR
is a later, separately requested transfer into Git. Historical receipts are not
rewritten to claim a new check or a new source revision.

The new [resource manifest](resource-manifest.json) covers the transferred files,
this wrapper, the integration notes, the licence notice, byte-preserving Git
attributes and its verifier.
From the repository root:

```sh
python3 design-resources/pd15-cooler-a1/verify_resources.py
```

This checks delivery completeness and hashes. It does not run CAD generation,
native refill/DRC, collision analysis, browser acceptance or physical tests.
The retained exports contain original whitespace (including SVG/STEP formatting,
CSV line endings and Markdown hard breaks); an unfiltered Git whitespace check
reports those inputs. Do not normalize them and invalidate their old checksums.
Check newly authored wrapper files separately.

## Candidate at a glance

One 6061-T6 aluminium plate, nominally 94 × 83 × 3 mm, is supported above four
reinforced insulating thermal-pad patches by four dedicated all-PEEK fasteners
with positive compression stops. The plate is electrically floating.

All coordinates below are millimetres in the PCB **front-view** datum: top-left
origin, X right, Y down. The rear drawing deliberately mirrors X. Installed
Board B has its component face down and rear face up.

| New reference | X | Y | PCB finished drill | Plate hole |
| --- | ---: | ---: | --- | --- |
| H8 | 15.00 | 21.50 | Ø3.2 NPTH | Ø2.6 |
| H9 | 77.00 | 4.00 | Ø3.2 NPTH | Ø2.6 |
| H10 | 11.50 | 80.50 | Ø3.2 NPTH | Ø2.6 |
| H11 | 98.90 | 80.50 | Ø3.2 NPTH | Ø2.6 |

H1–H3 remain input-module mounts; H4–H7 remain leg mounts. Neither set clamps the
cooler. Preserve the 18 mm adhesive leg, its 4.5 mm blind bore and the initial
M3 × 5 screw candidate; M3 × 8 is unsuitable. Existing Ø3.0 leg holes are not
qualified M3 clearance.

Pads cover U6, U7, U8 and U4. U3 has no dedicated pad or quantified direct-cooling
credit. U6/U7 rear thermal copper is GND; U8/U4 is the negative preregulator rail.
The complete pad/edge/hole/fastener arrangement must maintain insulation across
all conductors, including the unrelated +12 V via beneath the U8 patch.
Soldermask, silkscreen and anodize are not qualified compressed-contact barriers.

## What the retained evidence establishes

- The design contains supplemental geometric, CAD, model and tolerance reviews.
  Read each report's precise inputs, scope, assumptions and remaining limits.
- Native KiCad 10.0.6 refill, DRC and fresh complete assembly verification were
  **NOT RUN** in the design environment; available KiCad 9.0.2 could not load the
  current file format. Do not change a format header to bypass that limitation.
- The reference scene contains 98 fitted electrical component models, plus
  separate mechanical accessories. Its 1,084 mesh parts are not component count.
- The [reference browser receipt](preview/evidence/browser-render-review.json)
  records **eight observations using Chromium 143.0.7499.0 / SwiftShader**.
  It does not record 143 checks, and is not the repository browser acceptance
  gate. This corrects a wording error in an earlier conversational handoff.
- The 2/4/6 W plate sensitivity cases and all temperature values are calculated,
  not measured. Full-load thermal capability remains unqualified.
- Actual tails/solder, existing hardware dimensions, pad compression, PCB bow,
  PEEK retention/creep, electrical insulation and temperatures need later
  physical verification. The 8 N limit is pad-closing force **before** stops
  seat, not screw preload. Torque settings remain provisional.

Primary material/hardware URLs and reviewed facts are in the design evidence.
Vendor PDF bytes and durable private-repository source locks were not acquired
by this resource transfer; complete that evidence task during implementation.

## Existing work and next owner

- [PR #335](https://github.com/Takazudo/zudo-pd/pull/335) owns the existing shared
  PD15/PD20 viewer. Inspected head:
  `a8bc40435c07e617ac23746f51b273d35fd92fe5`. Refresh it before integration and
  preserve its copper-depth regression. Its results do not validate A1.
- [Issue #218](https://github.com/Takazudo/zudo-pd/issues/218) is historical; the
  earlier cooling concept did not adopt a plate or mounting pattern.
- [Issue #336](https://github.com/Takazudo/zudo-pd/issues/336) is future PD20
  cooling. Publish PD15 reuse links there after integration, but keep it open.
- [Issue #337](https://github.com/Takazudo/zudo-pd/issues/337) is concurrent B20
  work and is outside this resource and PD15 implementation scope.

The implementing session should adopt and extend this draft PR, move lasting
files into their maintained owners, and remove the temporary resource tree
before the implementation merge. Git history retains these original inputs.
Do not merge this resource-only state as if it were the cooler implementation.

No assembled PCB STEP, vendor-document binary, ZIP or Git LFS object is included.
The four STEP files are individual original plate/stop/washer/gauge parts.
Frozen manufacturing packages and historical verification receipts elsewhere in
the repository remain unchanged.
