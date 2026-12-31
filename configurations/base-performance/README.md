# Base performance configuration

**Status: Not prepared.**

This is the home for a **base performance calibration** for the 2008 VE SS L98 manual / GM E38 / OSID 12624402.

## G8 reference comparison completed

The G8 reference image `2009_G8_Stock_Eng_NoVIN.bin` was compared directly with the immutable original VE ECU read.

- Both are 2 MiB and contain OSID 12624402.
- Their complete Operating System partition is byte-identical.
- All five calibration partitions differ, including their segment IDs.
- The full image differs at 63,606 byte positions; 58,758 differences are inside the five calibration partitions.
- The paired EFILive exports show differences across 371 calibration IDs.

This makes the G8 file useful as a **same-OS calibration reference**, not a proven donor tune for this VE SS manual. Its provenance and transmission/application equivalence are not independently established.

Read the [G8 vs original VE read comparison](g8-vs-original-read.md) for the per-partition byte counts, segment IDs, idle-spark differences, and reference limitations.

## Current position

There is still no verified, vehicle-correct base-performance candidate. This folder contains comparison evidence only; it does not contain a tune binary or copied G8 values.

The historical EFILive files named **Modified MAF Tune L98 A6 E38 (12624402)** and **MY09 SS V 60th L98 A6 E38 (12624402)** are separate A6 / 6L80E automatic references (calibration ID 12624488). They are not suitable donor calibrations for this manual vehicle.

## What must exist before a base tune is added

1. A verified original read from this exact manual vehicle, with immutable hash and confirmed OS/calibration identity.
2. A clearly defined performance objective and hardware/modification inventory.
3. Evidence-backed comparison sources that match the manual transmission and controller strategy.
4. A separate change log, exact source/candidate hashes, table-level diff and independent validation.
5. Explicit status for any vehicle test and a fresh ECU readback.

No performance gains, horsepower figures, or tune safety are claimed here.

See [vehicle profile](../vehicle-profile.json), [configuration index](../README.md), and [validation workflow](../../docs/VALIDATION-WORKFLOW.md).
