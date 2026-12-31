# Base-performance configuration

<em>Current state: no separate base-performance tune has been prepared or verified.</em>

## What this folder contains

This folder contains a comparison between the original VE E38 read and a G8 reference image. It does **not** contain a performance tune, a ready-to-flash file or a verified power increase.

The comparison is useful for understanding how two calibrations with the same OS identifier can still have different calibration data. It does not establish that the G8 settings are suitable for the VE SS manual.

## Vehicle and original tune context

The worked example is a 2008 Holden VE SS L98 manual with a GM E38 ECU and OSID 12624402.

The original base tune context recorded for this vehicle is:
- Over-the-radiator (OTR) intake.
- Headers and exhaust system.
- 98 RON petrol only.

These details describe the vehicle setup associated with the original calibration. They do not mean that this folder contains a new tune for those parts.

## What the G8 comparison found

- Both images contain OSID 12624402, so they use the same identified operating-system segment.
- The complete operating-system segment is byte-for-byte identical.
- All five calibration segments differ.
- The paired EFILive exports contain differences across 371 calibration IDs.

In plain English: the ECU software segment matches, but the calibration data does not. The G8 image is a comparison reference, not a proven manual-transmission donor tune.

See [G8 vs original VE read](g8-vs-original-read.md) for the detailed results and limitations.

## Why there is no power claim

A list of calibration differences does not tell us how much power a tune makes. Power depends on the actual calibration, engine hardware, fuel, transmission, operating conditions and measured results. No verified manual-transmission performance candidate or controlled dyno result is recorded here.

Related files: [vehicle profile](../vehicle-profile.json) · [configuration index](../README.md) · [validation and evidence types](../../docs/VALIDATION-WORKFLOW.md)
