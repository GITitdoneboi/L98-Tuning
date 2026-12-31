# Ghostcam configuration

This profile documents the **flat paired P/N idle-spark correction strategy** described in the implementation guide. It describes table roles and data format; it contains no modified calibration binary or ready-to-flash file.

## Ghostcam table pair

The ghostcam effect discussed here is associated with two one-dimensional P/N idle spark correction curves. It is separate from the 33 × 33 coast-down spark map and from B5104 base idle spark.

| Table | Role | Structure |
|---|---|---|
| B5131 | P/N underspeed correction | 33-point signed correction curve |
| B5130 | P/N overspeed correction | 33-point signed correction curve |

A flat curve has a constant correction at each non-zero RPM-error point while the zero-error cell remains 0°.

**Recorded values:** the flat-spark reference uses B5131 +14° and B5130 −12° at every non-zero point. A higher underspeed configuration is recorded at +16°/−12° with the idle RPM filter approximately 0.90; this was user-reported as flashed but has no confirming ECU readback. A further +18°/−12° candidate at the same filter setting remains offline and unflashed. These are OS-specific recorded values, not universal recommendations.

## E38 definition details

For the adopted OSID 12624402 XDF:

| Table | Role | Candidate address |
|---|---|---:|
| B5131 | P/N idle underspeed correction | `0x1F999A` |
| B5130 | P/N idle overspeed correction | `0x1F99DE` |

Each curve contains 33 signed 16-bit big-endian points scaled at 1/128 degree per stored count. The addresses and scaling identify the adopted XDF definitions for OSID 12624402.

**Other idle tables:** B5128/B5129 are the In-Gear correction pair, B5104 is base idle spark and B5132 is minimum idle spark. These are separate calibration definitions.

## Implementation

Follow the concise [Ghost-cam implementation guide](../../docs/GHOST-CAM-IMPLEMENTATION.md) for the flat-spark video reference, original read, table editing, candidate validation and ECU readback sequence.

## Activation and control limits

The calibration's physical selector/input conditions and live table selection are not established by the table names alone. A table value is not identical to final delivered spark; controller filtering, spark limits, other corrections and operating-state logic can affect delivered timing.

## Repository contents

This repository contains the definition and explanatory material only. It does not include a modified calibration binary or a ready-to-flash file.

Related documents: [ghost-cam fundamentals](../../docs/GHOST-CAM-FUNDAMENTALS.md) · [validation and evidence types](../../docs/VALIDATION-WORKFLOW.md) · [flashing tools](../../docs/FLASHING-TOOLS.md)
