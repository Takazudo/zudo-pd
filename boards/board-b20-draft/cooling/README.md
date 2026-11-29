# PD20-Cooler-A1 contract

[`mechanical.json`](mechanical.json) is the canonical machine-readable contract for the PD20 backside cooling plate on
B20. It covers the four shared corner mounts H4–H7, their Ø7 mm rule areas on all four copper layers, the five removed
GND stitching vias, the plate, the two thermal pads, the corner hardware stack, the tolerances, the installed stack and
the compression/thermal sensitivity assumptions. The PD20 CAD generator, the native verifiers and the assembly checker
consume it. Change it here first, then regenerate the outputs and receipts.

Scope: PD20 only (`board-b20-draft` + `board-p` r3). PD15 Board B keeps its own contract in
[`boards/board-b/cooling/`](../../board-b/cooling/README.md); neither product reads the other's contract.

- Design, rationale and status: [PD20 cooling page](../../../doc/src/content/docs/pd20/cooling.md)
- Helper and native tools: [`scripts/pcb/pd20-cooler/`](../../../scripts/pcb/pd20-cooler/README.md)
- CAD and drawings: [`manufacturing/pd20-cooler/`](../../../manufacturing/pd20-cooler/README.md)
- Native receipts: [`manufacturing/verification/pd20-cooler-a1-native-20261129/`](../../../manufacturing/verification/pd20-cooler-a1-native-20261129/README.md)
- Dated status: [current state](../../../doc/src/content/docs/project/current-state.md); gates:
  [release readiness](../../../doc/src/content/docs/architecture/release-readiness.md)

Nothing has been ordered or fabricated. Physical fit, insulation, compression, retention and temperature are not qualified.
