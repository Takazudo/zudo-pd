# PD15-Cooler-A1 — independent thermal and insulation review

Review date: 2026-11-29 JST. Repository base: `914cea18c6c792f3506d6a41e77a4960e44e7303`, Board B plus **P15**. This review addresses a design candidate; it is not native KiCad acceptance, fabrication release, or physical thermal qualification.

Reviewed snapshots:

- `source/design.json`: SHA-256 `0f0beae2df12ed8f1b3b82b192899e27d22e209241e310149830214cde97cfff`
- `evidence/thermal-sensitivity.json`: SHA-256 `d2e49e099398f1197eaddbe6d50b111de9fc05c42956114294080ac733497499`
- The accompanying plate-clearance screen, mount-model screen and clamp-section drawing were inspected. Their stated geometric assumptions remain assumptions; this review does not promote them to measured fit.

## Recommendation

Retain the single 94 × 83 × 3 mm ordinary 6061-T6 aluminium plate and four localized **fiberglass-reinforced 1.524 mm BERGQUIST GAP PAD TGP 3500ULM** patches, with four dedicated all-PEEK mounts and positive stops. The thicker pad is justified by local PCB/plate flatness and four-point clamping: compared with 1.016 mm material at the same 20% strain, its extra bulk resistance is approximately 0.52 K/W per full 224 mm² patch, using typical conductivity. That is a modest penalty relative to the via-path screening resistance. A split plate has no demonstrated advantage for this arrangement and would add independent fit and clamping requirements.

The aluminium must remain **electrically floating**. Neither anodizing nor PCB soldermask is part of the qualified electrical barrier. U6, U7, U8 and U4 receive explicit pad contact. U3 receives **no pad and no quantified direct cooling credit** because the baseline does not provide its own designed thermal-via array. Indirect shared-board heat spreading may occur, but it cannot establish a U3 temperature bound.

## Thermal calculation review

The heat-rejection arithmetic is correct to numerical precision. The equation must use absolute temperature in the radiation term:

`Q = A × [h × (Tp − Ta) + ε × σ × (Tp_K^4 − Ta_K^4)]`.

Assumptions are A = 0.00699054 m² (6,990.54 mm²) of upper plate face, ambient 40°C, h = 5 W/m²K, emissivity 0.8, component face down, rear face up, and at least 20 mm free air above the plate. No underside or edge convection is credited. Neither h nor emissivity has been measured; enclosure walls, obstruction, finish and nearby hot objects can change both convection and radiation. The plate is treated as isothermal, so this calculation also omits local spreading gradients.

| Heat actually entering plate | Calculated plate temperature |
|---:|---:|
| 2 W | 65.4°C |
| 4 W | 87.8°C |
| 6 W | 107.8°C |
| 11.444 W | 153.6°C |

These are sensitivity cases, **not predictions of heat partition or operating temperature**. Real heat also leaves through PCB copper, leads and air. They show that the proposed flat plate cannot be assumed to carry the entire full-load heat burden within the existing temperature targets.

The pinned `manufacturing/power-budget.json` whole-chain screen gives the following dissipation at the target external loads (+12 V/1.2 A, +5 V/0.5 A, −12 V/0.8 A):

| Device / source | Screening loss |
|---|---:|
| U6, +12 V LDO | 4.233 W |
| U7, +5 V LDO | 1.952 W |
| U8, negative LDO | 3.539 W |
| U4, negative converter switch conduction at 14 V input | 1.721 W |
| Subtotal | **11.444 W** |

The repository explicitly calls these conservative screening cases, not simultaneous guaranteed worst cases. U4 switching loss, magnetic core/hot-copper loss, diode hot leakage and other circuitry are not all included. Nominal pass-only LDO loss totals about 4.161 W before indicators, ground current and converter loss; it is not the total Board B heat load.

Each of U4/U6/U7/U8 has a baseline 12-via array. A copper-barrel-only calculation using 0.4 mm holes, 1.6 mm length, assumed 20–25 µm plating and copper conductivity 385–400 W/mK gives approximately **10.0–13.1 K/W per array**. Plating is an assumption; spreading, annular copper, other paths and actual laminate properties are unmeasured. This is not a board θJA. Do not assign the whole shared GND plane independently to both U6 and U7.

For the selected pad, the manufacturer publishes contact-inclusive impedance for 1.016 mm material, not the selected 1.524 mm thickness. Adding the extra compressed bulk to the 20%-strain reference yields a **calculated**, unvalidated 1.524 mm area impedance of about 400 mm²K/W. Dividing by the recorded connected rear-fill intersections gives approximately 1.99/1.91/1.91/1.80 K/W for U6/U7/U8/U4 respectively. This does not include unknown soldermask resistance or prove that all copper within each patch is isothermal.

**Expected limiting concerns:** U6 has the largest LDO screening loss, and its via path and junction-to-tab rise leave little margin above a hot common plate. U8 also has substantial loss and a smaller, electrically separate negative-rail copper region. U4 benefits from its own patch, but neighbouring D3/L3 and uncovered U3/U2 still need individual temperature measurements. At 6 W into the plate the calculated plate temperature is already 107.8°C; junctions are hotter. At 11.444 W it exceeds the 125°C junction design limit underlying the repository's LDO θJA screen before adding any junction-to-plate rise. This is a reason to withhold full-load qualification, not evidence that the assembled board will attain those exact temperatures.

## Compression and fastening

Incoming pad thickness 1.45–1.60 mm and measured installed local gaps 1.12–1.28 mm give **11.72–30.00% strain**, including the worst pairing. These are project acceptance windows, not manufacturer-guaranteed production bounds. The nominal 1.20 mm matched stops alone do not guarantee midspan gap or prevent PCB bending.

The 27.5 kPa modulus measured by Henkel at 10% strain after five minutes gives a linear extrapolation of 4.93 N total force at 20%, or 7.39 N at 30%, over all 896 mm². These are not peak-force or maximum-force guarantees. The proposed ≤8 N acceptance is the **total external force required to compress the pads and bring the stops into contact**; it is not screw preload. Tightening generates additional local clamp load through the stops. Measure added PCB bow (≤0.10 mm) and each local gap independently.

The 0.015 N·m initial seating setting and 0.020 N·m provisional ceiling are below NBK's 0.0355 N·m M2 reference recommendation. They still require physical verification for stop seating, washer indentation, PEEK thread retention and creep. Torque is not a compression measurement.

The final selection uses a **custom Ø5 × 0.5 mm PEEK front washer**, with a 2.2 mm bore, and the standard Ø4 mm NBK washer only on the plate/nut side. The front washer gives 0.9 mm nominal radial bearing beyond the Ø3.2 mm PCB hole, resolving the earlier narrow-bearing concern. Actual bearing and creep remain physical gates. The stop has a Ø4.5 mm flange and Ø2.8 mm PCB pilot. Its 1.30 ±0.03 mm pilot length is shorter than the specified 1.44 mm minimum board thickness, leaving at least 0.11 mm axial separation from the front washer at these limits. Four temporary stepped PEEK alignment gauges establish stop-to-plate-hole eccentricity ≤0.15 mm; replace them one at a time with permanent screws. The gauges are assembly tools, not retained hardware.

## Complete insulation path and resolved drawing details

The reinforced pad separates both GND patches and both negative-preregulator patches from the common plate. All four screws, nuts, washers and stops are natural unfilled insulating PEEK; no metallic, carbon-filled or antistatic substitutions are covered. The short PEEK pilot locates the stop in the NPTH hole; the specified temporary gauges control its centring relative to the plate hole. With this fully insulating screw, a separate metal-screw insulating sleeve is unnecessary. NPTH holes and all-layer copper keepouts must survive native refill/DRC.

Plate edges and hole walls remain conductive even after finishing. Clearance around existing metal leg/module screws, PTH tails, headers and probe notches is therefore part of the electrical design. The 2D screen uses actual PCB pads but assumed existing screw-head dimensions; solder blobs, bent tails and actual hardware still require measurement.

The final specification resolves the earlier drawing issues:

1. It explicitly requires **at least 0.75 mm measured clearance to uncovered rear conductors and protrusions outside pad contacts**, including assembled bow and protrusions. The through-reliefs provide larger clearance around PTH solder/tails.
2. P8 moves to (73.444, 59.5) mm and P4 to (18.34, 60) mm, increasing nominal support margin near the relief/profile edges to 1.00 mm for both patches in the refreshed geometry screen. Their nominal connected rear-fill intersections are now 208.9674 and 221.8729 mm². Pads are positioned to the plate contact-face datum; plate-to-PCB registration must separately remain ≤0.20 mm radial. Retain full-support, wetout and pad-edge inspection as ordinary physical acceptance, rather than an unresolved nominal-geometry objection.
3. R1 ends at X = 73.7 mm, and mounting-hole rims/profile edges within 5 mm of mounts have a reduced contact-face edge break of ≤0.10 mm. Those details preserve the stop seating land. All dimensions are after finish; pad contact masking extends 0.5 mm beyond each pad footprint and is clipped to the profile. Stop-seat contact and eccentricity are inspected during assembly.

Use the selected pad's natural tack; an added adhesive film is a changed thermal and compression stack. Pad damage, foreign debris, exposed conductive edges, retention after thermal cycling and repeated service must be inspected before any powered qualification. The plate must remain isolated from every rail and GND after assembly and after cycling. A component-pad ASTM D149 breakdown figure is not a permissible high-voltage test setting for the populated electronics.

## Ordinary sheet versus aluminium-PCB blank

The chosen part is machined ordinary 6061-T6 aluminium sheet, with finish applied after machining and contact/stop seats masked. A metal-core PCB blank is a different stack: it can include copper, dielectric, soldermask and exposed core at cut edges or holes. Its precise layer thicknesses, thermal resistance, dielectric capability, flatness and edge treatment would need a new specification. It is not an interchangeable plate or an excuse to omit the reinforced pad/PEEK/clearance arrangement. Hydro's 167 W/mK figure is useful typical thermal input; its extrusion-specific mechanical guarantees must not be transferred to purchased sheet.

## Required later gates

- Native KiCad 10.0.6 candidate refill, DRC, current-path/stitching and complete Board B + P15 mechanical checks; unavailable here and **not passed**.
- Non-powered fit: actual hardware and rear-tail envelopes; complete tool/service access; four stop seats; pad local thickness, support/wetout and gap; closure force, PCB bow, washer bearing and screw retention.
- Insulation and cycling: controlled tests appropriate to the populated board, plus separate material/coupon testing where needed; repeat after thermal cycling and service disassembly. Replace damaged pads.
- Separately authorized powered qualification: actual orientation/enclosure/40°C ambient, simultaneous rail loads, input extremes, per-device and plate temperatures, and repository P15 first-power/NVM rules. Validate regulator junction estimates using applicable device data; do not substitute plate temperature or an uncalibrated IR image. Record stable temperatures, input/output power and any current limiting/PTC behaviour.

## Primary material sources

- [Henkel TGP 3500ULM TDS](https://datasheets.tdx.henkel.com/BERGQUIST-GAP-PAD-TGP-3500ULM-en_GL.pdf): 3.5 W/mK typical conductivity, 27.5 kPa modulus test conditions, electrical reference data and 40 mil impedance. Values are reference data, not assembled qualification.
- [Henkel IDH 2193745](https://next.henkel-adhesives.com/us/en/products/thermal-management-materials/central-pdp.html/bergquist-gap-pad-tgp-3500ulm/112224IB/variation/2193745.html) and [manufacturer selection guide, printed p25](https://dm.henkel-dam.com/is/content/henkel/Henkel_TIM_Guide_082917_US_LRpdf): selected 60 mil product identity and reinforced/natural-tack construction.
- [NBK SPE-P screws](https://www.nbk1560.com/en-US/products/specialscrew/nedzicom/miniaturescrew/SPE-P/), [SPE-N nuts](https://www.nbk1560.com/products/specialscrew/nedzicom/miniaturescrew/SPE-N/?SelectedLanguage=ja-JP), [SPE-W washers](https://www.nbk1560.com/products/specialscrew/nedzicom/heatresistance/SPE-W/?SelectedLanguage=ja-JP): dimensions and reference torque.
- [Kureha natural PEEK](https://www.kureha-extron.co.jp/english/products/resin/peek_n.html): insulating natural PEEK material data; conductive filled grades differ.
- [Hydro 6061 data](https://www.hydro.com/Document/Index?id=560718&name=Alloy+6061.pdf) and [Boyd heat-sink catalog, printed p106](https://info.boydcorp.com/hubfs/Thermal/Air-Cooling/Boyd-Board-Level-Heatsinks-Catalog.pdf): typical alloy thermal data and the limitation of treating anodize as electrical insulation.

Only primary-source text was retrieved for the material review; no vendor PDF binary was retained or represented as a locally archived verification receipt.
