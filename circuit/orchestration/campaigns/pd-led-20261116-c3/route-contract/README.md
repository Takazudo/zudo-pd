# C3e pinned route and integration-anchor contract check

This read-only check follows the independently accepted C3d in-memory feasibility head `f008ad037681bca977005b4353affa9928f0d146`. It runs on isolated branch `codex/c3e-route-contract-20261116-01` and owns only this new directory. The accepted [PD/LED plan](../../../pd-led-unification.md) requires one generated component catalog, while identity, CAD, placement, publication and old-link choices remain held.

`check.mjs` first verifies the proposal's source-set digest, hashes all 393 locked JSON inputs and requires the discovered set of 41 PD manifests to equal the locked set. It parses only verified manifest/rule bytes. It then imports `recordSlug`, `anchor`, `assertUnique`, `recordRoute` and `integrationRoute` from the **installed, patched `@takazudo/zudo-circuit-doc` 0.3.0** package. It checks every proposed C3c ID as an anchor, route candidates for 145 PD record IDs (including candidates) and 35 proposed LED record IDs, and 57 PD/LED integration anchors. The result includes the exact 35 legacy-to-proposed LED record route pairs and hashes of the package route/provider code, project lockfile/patch, proposal and rule inputs. Focused tests cover the package's invalid, reserved and duplicate guards, deterministic result, and changed/added/removed manifest rejection.

**Result:** Proposed ID and record-route syntax passes the installed 0.3.0 functions. No proposed anchor ID is invalid; no record route or integration anchor collision appears in this inspected corpus. All 35 legacy LED record routes would change, so C5 must review old paths and fragments before cutover. A route-syntax pass does not prove the generated site or redirects work.

**Integration calculation gap:** C3c translates the nine LED calculations' structured `fact_ids`, but does not translate their `calculation_id` values or embedded fact aliases in `expression`. None of the nine current calculation IDs collides with PD, so this is not a present anchor collision. The installed Python rule validator derives expression variable names from `fact_ids` (`fact-id` to `fact_id`); applying the structured translation alone would leave all nine calculation expressions referring to old symbols. A later serialized canonical implementation must review each calculation ID, structured fact list and expression together, with validator/scenario tests. `result.json` lists every affected calculation and old symbol. No historical rule or proposal byte was changed here.

Seven focused Node tests, C3c deterministic regeneration and `pnpm circuit:check` pass under two-CPU affinity and a 4 GiB inherited per-process address-space limit. Maximum child RSS was 55,160 KiB for focused tests, 30,956 KiB for regeneration and 112,220 KiB for the project check. Aggregate memory peak across simultaneous children was not measured. Native CAD, full build/generated pages, CI, PR, merge, deployment and physical validation are NOT RUN. The 463 textual ID locations, exact identity/SMAJ CAD, DNP, publication, private-resource and #307 holds remain. Independent review of this corrected exact head is required before Moya uses the findings for a canonical implementation brief.

**2026-11-22 current-evidence regeneration (#326).** The PD20 sourcing adoption added two PD owner bundles and changed
PD evidence, rules, the inventory, the selection, the reviewed package patch and the lockfile. `translation/propose.py`
then regenerated `proposal.json`: only the source locks and PD counts changed (2,870 → 3,085 PD definitions); every LED
mapping, shared-ID count and reference translation is unchanged. The accepted `result.json` is kept unchanged as the baseline. The current `check.mjs`
output reports 157 PD record routes and 43 locked PD manifests, no route or anchor collision, and the same 35 legacy LED
route pairs. `../../pd-led-20261117-integration/c3-input-rebind.json` names that exact count/hash delta and the current
PD bytes; `c3_c5_decisions.py` accepts only that delta and checks that the reconciled overlaps still hold. The C3
reconciliation is not rewritten.

## Installed 0.5.0 replay

The dated result above remains the original 0.3.0 receipt. The current check
imports the pinned 0.5.0 route functions. The integration dossier's
[`c3-input-rebind.json`](../../pd-led-20261117-integration/c3-input-rebind.json)
records the reviewed implementation and patch hashes. All 35 historical route
pairs, the collision checks and the nine calculation review records replay
unchanged. The LED host's raw document paths moved under `/docs/claude/`.
These routes remain held on PD.
