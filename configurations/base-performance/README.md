# Base performance configuration

<badge>Not prepared</badge>

This is the home for a **base performance calibration** for the 2008 VE SS L98 manual / GM E38 / OSID 12624402.

## Current position

There is no verified, vehicle-correct base-performance candidate in the current project authority. This folder is deliberately empty of tune binaries and guessed table values.

The historical EFILive comparison files named **Modified MAF Tune L98 A6 E38 (12624402)** and **MY09 SS V 60th L98 A6 E38 (12624402)** are both identified as **6L80E automatic** references (calibration ID 12624488). They are not suitable donor calibrations for this manual vehicle and must not be transplanted.

The 2009 G8 stock reference and older XDFs are also not adopted as this vehicle's current baseline.

## What must exist before a base tune is added

1. A verified original read from this exact manual vehicle, with immutable hash and confirmed OS/calibration identity.
2. A clearly defined performance objective and hardware/modification inventory.
3. Evidence-backed comparison sources that match the manual transmission and controller strategy.
4. A separate change log, exact source/candidate hashes, table-level diff and independent validation.
5. Explicit status for any vehicle test and a fresh ECU readback.

No performance gains, horsepower figures, or tune safety are claimed here.

See [vehicle profile](../vehicle-profile.json), [configuration index](../README.md), and [validation workflow](../../docs/VALIDATION-WORKFLOW.md).
