# Prototype BOM availability, 2026-12-02 UTC

Source revision `b74a62922326c434ec29b13ada5c5dcde293e55a`. The [ledger](bom-availability.csv) binds every placement group to its frozen BOM comment, exact JLC code, returned model, response digest and UTC lookup time. It covers 14 P15 rows in corner-support-review, and the 27 Board P and 88 B20 rows (99 distinct codes) in pd20-cooler-a1-review-20261130. The supplier appends “100UF 50V” to the exact C970687 model. All other model strings equal the BOM comments.

Both cases use two completed P15 r1 modules. Case 1 uses one Board P and one B20; case 2 uses two of each. Placement demand in the ledger is per board type. Sum shared codes across the PD20 boards before applying the public loss allowance. JLC's quote determines whether buying minima apply to assembly from public stock and whether losses are billed per board/job. Stock is unreserved. The public checks used the existing [P15](../p15-order-refresh-20261120/scripts/fetch-parts.py) and [PD20](../pd20-order-package-20261120/scripts/fetch-parts.py) exact-code lookups. All 14 P15 rows covered two modules plus the public loss allowance and both threshold fields.

| PD20 exact part | Placements, 1 / 2 pairs | Public stock | Purchase minimum | Assembly minimum | Loss allowance | LCSC retail stock |
|---|---:|---:|---:|---:|---:|---:|
| TI TVS2200DRVR C523793, P D5 | 1 / 2 | 1 | 12 | 5 | 0 | 0 |
| YAGEO RT0603BRD0710K4L C861076, B20 R66 | 1 / 2 | 11 | 1 | 20 | 6 | 0 |
| YAGEO RT0603BRD07226KL C861233, B20 RVU1 | 1 / 2 | 0 | 178 | 20 | 8 | 0 |
| YAGEO RT0603BRD0711K5L C705719, P R15/R24–26 and B20 R22 | 5 / 10 | 71 | 264 | 20 | 8 | 60 |
| TI INA301A3QDGKTQ1 C179864, B20 U11/U12 | 2 / 4 | 10 | 1 | 0 | 0 | 10 |

JLC lookups ran 08:58–08:59 UTC. LCSC retail figures come from the exact-code product pages, independently retrieved at 09:00 UTC. C861233 lacks 1 or 2 placement units (9 or 10 including reported attrition). D5 covers one placement but both cases require a supplier decision on the 5-unit assembly minimum; two pairs are short one placement unit. R66 covers placement plus loss for both cases but falls 9 below the assembly minimum. C705719 covers both lots plus loss and the assembly minimum; confirm public-stock allocation separately from the 264-unit purchasing minimum. The other 95 PD20 codes passed the combined-pair threshold screen, including U11/U12.

## Exact-part fulfillment and quote

For D5, TI's public stock endpoint returned 113,626 TVS2200DRVR at the December 2 check; INA301A3QDGKTQ1 returned 77,578. [TI D5](https://www.ti.com/storeservices/cart/opninventory?opn=TVS2200DRVR) · [TI U11/U12](https://www.ti.com/storeservices/cart/opninventory?opn=INA301A3QDGKTQ1).

For the two YAGEO blockers, the exact DigiKey cut-tape/reel catalog listings are [R66](https://www.digikey.com/en/products/detail/yageo/RT0603BRD0710K4L/7708294) and [RVU1](https://www.digikey.com/en/products/detail/yageo/RT0603BRD07226KL/1072365). Confirm live availability when quoting. Use the [JLC Global Sourcing route](https://jlcpcb.com/help/article/how-to-use-jlcpcb-global-sourcing-parts-service) or request [consignment acceptance](https://jlcpcb.com/help/article/how-to-consign-parts-to-jlcpcb) for these exact MPNs if public allocation fails. Confirm packaging, intake quantity, leader, allowed attrition, MOQ, fees, ETA and private-library association before authorizing expenditure. C705719 needs explicit allocation or an exact-part sourcing quotation if its purchasing minimum binds. No substitution was adopted.

Owner quantity remains open. Request two scenarios on the same quote review, retaining the original board configurations. Supplier-side rotation, polarity, via treatment, stencil treatment and hardware capability still require dated evidence against the [PD20 order sheet](../../releases/pd20-cooler-a1-review-20261130/ORDER-SHEET.md) and [P15 handoff](../../p15-order-handoff.md). The public catalog supplies no configured preview, binding price or private-library allocation. No order has been placed.
