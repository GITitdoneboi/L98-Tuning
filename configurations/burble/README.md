# Burble / overrun calibration

## Overview

This section documents the existing burble calibration on the 2008 VE SS L98 manual with the GM E38 ECU, OSID 12624402.

The calibration has been tested on the vehicle. Its operation and exhaust sound are known and confirmed. This is an established vehicle result, not a sound prediction based only on calibration data.

A **burble tune** shapes the exhaust sound during overrun: when the driver lifts off the accelerator while the vehicle is moving. The ECU manages ignition timing and deceleration fuel cut-off during this period. Engine speed, throttle position, fuel resumption and exhaust hardware also contribute to the result.

**DFCO** means *deceleration fuel cut-off*. During deceleration, the ECU can stop fuel injection while the throttle is closed. Fuel is restored when the strategy's exit conditions are met. Spark timing around the transition is part of the overall overrun behaviour.

## The main coast-down spark items

| Calibration ID | Plain-English description | VE calibration finding |
|---|---|---|
| B5122 | Main coast-down spark map | The VE export has a clear −5° region in the two lowest airflow columns, 0.08 and 0.12 g/cyl, from 1,400 to 4,400 RPM. |
| B5123 | Coast-down correction, negative processed-error branch | A 33-point signed correction curve. The reviewed ECU code uses this lookup on the negative processed-error branch. |
| B5124 | Coast-down correction, nonnegative processed-error branch | A 33-point signed correction curve. The reviewed ECU code uses this lookup on the nonnegative processed-error branch. |

Together, these definitions describe the main coast-down spark elements identified in the VE calibration. The [full definitions register](definitions.md) contains the exported values, candidate file offsets, storage formats and supporting code references.

## How this differs from ghost-cam

Ghost-cam changes the idle spark corrections used around the target idle speed:

- **B5131** — P/N idle underspeed correction.
- **B5130** — P/N idle overspeed correction.

Burble/overrun calibration controls a different operating condition: deceleration while the vehicle is moving. The ghost-cam and burble strategies are separate parts of the E38 calibration.

## VE and G8 comparison

The original VE calibration contains a deliberate coast-down spark retard pattern. In the two lowest airflow columns of B5122, the VE export commands −5° from 1,400 to 4,400 RPM, while the G8 export retains positive timing in the same region.

The VE calibration has been run on the vehicle, and its burble behaviour and exhaust sound are confirmed. The EFILive comparison provides a useful view of how the VE coast-down settings differ from the G8 reference.

The G8 file is a same-OS comparison sample. It helps show the differences between the two calibrations; it is not being presented as a better tune or as a set of values to copy into the VE.

## Understanding the technical references

The definitions register uses three kinds of calibration evidence:

- **EFILive export:** the named calibration item and its engineering values.
- **Binary location:** the candidate file offset and stored data format associated with an item.
- **Code reference:** the ECU code path that reads or uses a calibration lookup.

These references explain how the calibration is represented in the export, image and ECU code. They are useful for understanding the implementation; the vehicle's tested burble behaviour is independently established by the on-road result.

## Scope

The worked example is the 2008 VE SS L98 manual with GM E38, OSID 12624402. The repository documents the calibration definitions and comparison findings. Original images, EFILive exports and XDF payloads are not distributed here, and no modified calibration binary is included.

Related reading: [Burble definitions register](definitions.md) · [Base-performance comparison](../base-performance/g8-vs-original-read.md) · [Ghost-cam configuration](../ghostcam/README.md) · [Validation and evidence types](../../docs/VALIDATION-WORKFLOW.md)
