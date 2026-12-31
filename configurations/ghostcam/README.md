# Ghostcam configuration

This profile explains the **flat paired P/N idle-spark correction strategy** for the worked example. It describes table roles and data format; it does not publish a recommended calibration or a ready-to-flash binary.

## What the ghostcam change means

The ghostcam effect discussed here is created through the two one-dimensional P/N idle spark correction curves. It is not the 33 × 33 coast-down spark map and it is not a change to the B5104 base idle spark table.

| Table | Role | Curve structure |
|---|---|---|
| B5131 | P/N underspeed correction | 33-point signed correction curve |
| B5130 | P/N overspeed correction | 33-point signed correction curve |

A flat curve has the same correction at each non-zero RPM-error point while leaving the zero-error cell at 0°. The actual correction values must be chosen for the exact calibration and validated; this repository does not prescribe target values.

## E38 definition details

For the adopted OSID 12624402 XDF:

| Table | Role | Candidate address |
|---|---|---:|
| B5131 | P/N idle underspeed correction | `0x1F999A` |
| B5130 | P/N idle overspeed correction | `0x1F99DE` |

Each curve contains 33 signed 16-bit big-endian points scaled at 1/128 degree per stored count. Confirm the definition, axes, address and scaling against the exact source binary and XDF before interpreting or editing it.

**Other idle tables are separate:** B5128/B5129 are the In-Gear correction pair, B5104 is base idle spark and B5132 is minimum idle spark. They are not part of the two-table P/N ghostcam definition.

## Activation objective and limits

The intended operating objective is stationary Neutral with the accelerator released. Normal idle behaviour should return in gear or with accelerator input. The physical selector/input conditions and actual table selection must be established from the target calibration and appropriate vehicle evidence; table names alone do not prove activation.

A table value is not proof of delivered spark, stable combustion, acceptable drivability or mechanical safety. The controller may apply filtering, limits, other spark corrections and operating-state logic.

## Distribution

This repository contains the definition and explanatory material only. It does not include a modified calibration binary, a recommended set of spark values, or a ready-to-flash candidate.

See [ghost-cam fundamentals](../../docs/GHOST-CAM-FUNDAMENTALS.md), [validation workflow](../../docs/VALIDATION-WORKFLOW.md) and [Windows setup](../../docs/WINDOWS-SETUP.md).
