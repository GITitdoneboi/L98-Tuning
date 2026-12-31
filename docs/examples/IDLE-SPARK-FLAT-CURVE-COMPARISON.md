# Example: comparing a default idle-spark curve with a flat correction

> **Sanitized worked example.** This example is based on one completed calibration experiment. Vehicle identifiers, controller OS identifiers, memory addresses, file paths, image hashes and other machine-specific identifiers have been removed. The numeric table values are retained to demonstrate how to document a before/after change. They are not a tune recommendation and must not be copied into another controller.

## Objective

Demonstrate how a progressive idle-spark correction curve can be changed to a flat correction curve while retaining the zero-error cell.

The example uses two paired correction tables:

- **Underspeed correction:** adds spark when engine speed is below the idle target.
- **Overspeed correction:** removes spark when engine speed is above the idle target.

The exact table names, axes, sign conventions, scaling and operating-state selection must be confirmed from the definition file for the controller software being calibrated.

## Before and after

The original calibration progressively applied the correction as RPM error increased. The example revision applied the final correction value from the first non-zero cell.

| Table index | Default underspeed | Revised underspeed | Default overspeed | Revised overspeed |
|---:|---:|---:|---:|---:|
| 0 (zero error) | 0° | 0° | 0° | 0° |
| 1 | +1.40° | **+14°** | −1.50° | **−12°** |
| 2 | +5.25° | **+14°** | −5.00° | **−12°** |
| 3 | +9.00° | **+14°** | −7.00° | **−12°** |
| 4 | +10.50° | **+14°** | −9.00° | **−12°** |
| 5 | +12.00° | **+14°** | −9.89° | **−12°** |
| 6 | +13.00° | **+14°** | −10.66° | **−12°** |
| 7 | +14.00° | **+14°** | −11.09° | **−12°** |
| 8 | +14.00° | **+14°** | −11.58° | **−12°** |
| 9 onward | +14.00° | +14° | −12.00° | −12° |

The zero-error cell remains 0° in both tables. The revised curves therefore have a zero centre point followed by a constant correction at every non-zero point.

## What changed

### Underspeed curve

The default curve ramped from approximately +1.4° to +14°. The revised curve applied +14° from the first non-zero cell.

### Overspeed curve

The default curve ramped from −1.5° to −12°. The revised curve applied −12° from the first non-zero cell.

### What did not change

The maximum corrections were not increased: the default curves already reached +14° and −12° at larger errors. The change was the **shape and onset of the correction**, not the maximum value.

In the original experiment, the edit was confined to the paired Park/Neutral-labelled correction tables and their required checksum fields. The separate In-Gear correction tables, base idle spark and minimum idle spark tables were retained. The table labels are definition-file labels; they do not by themselves prove which physical input state selects the tables.

## How to document and validate a similar change

1. Save an immutable read of the original controller image.
2. Confirm the controller software identifier and use a matching definition file.
3. Record the original decoded values, axes, units, scaling and zero-error cell before editing.
4. Change only the intended tables in a working copy.
5. Compare the decoded before/after tables and the binary diff. Explain every changed byte, including checksum fields.
6. Independently validate the controller's checksum and calibration integrity requirements.
7. Write using a supported procedure, read the controller back, and compare the written calibration region with the candidate.
8. Log actual RPM, desired RPM, delivered spark, coolant temperature, knock and misfire information during controlled testing.

A checksum pass proves data integrity, not safe engine operation. A table correction is not necessarily the final delivered spark because other control logic, limits and arbitration can modify it. Validate table selection and runtime behaviour rather than assuming them from table labels.

## Interpretation

This example illustrates a **progressive-to-flat paired correction strategy**:

- default: correction ramps progressively with RPM error;
- revised: full selected correction is present at the first non-zero error point;
- zero error: no correction;
- unrelated tables: left unchanged.

It is a documentation example, not a transferable calibration. Do not use these values, axes or table definitions without independently confirming their suitability for the exact controller software, engine combination and operating conditions.
