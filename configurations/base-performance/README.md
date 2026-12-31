# Base performance configuration

**Current state: no separate base-performance candidate is included.**

This directory contains reference-comparison material for the 2008 Holden VE SS L98 manual / GM E38 / OSID 12624402.

## Original base tune context

The existing base tune was configured for the vehicle's:
- Over-the-radiator (OTR) intake.
- Headers and exhaust system.
- 98 RON petrol only.

This describes the hardware and fuel calibration context of the original base tune. It is distinct from the repository's separate base-performance candidate status: this directory contains no new base-performance tune binary.

## G8 reference comparison

The file identified as `2009_G8_Stock_Eng_NoVIN.bin` was compared with the immutable original VE ECU read.

- Both images are 2 MiB and contain OSID 12624402.
- Their complete Operating System partition is byte-identical.
- All five calibration partitions differ, including their segment identifiers.
- The full image differs at 63,606 byte positions; 58,758 differences are inside the five calibration partitions.
- The paired EFILive exports contain differences across 371 calibration IDs.

This is a same-OS calibration comparison. The G8 image's provenance and transmission/application equivalence are not independently authenticated.

The [G8 vs original VE read report](g8-vs-original-read.md) contains per-partition byte counts, segment IDs, idle-spark differences and comparison limitations.

## Reference application differences

The historical EFILive files named **Modified MAF Tune L98 A6 E38 (12624402)** and **MY09 SS V 60th L98 A6 E38 (12624402)** are A6 / 6L80E automatic references with calibration ID 12624488. The worked-example vehicle is a manual transmission.

## Current contents

This directory contains comparison evidence only. It has no base-performance tune binary, no copied G8 calibration values and no claimed power gain. No separate verified manual-transmission base-performance candidate is recorded.

Related files: [vehicle profile](../vehicle-profile.json), [configuration index](../README.md), [evidence types](../../docs/VALIDATION-WORKFLOW.md).
