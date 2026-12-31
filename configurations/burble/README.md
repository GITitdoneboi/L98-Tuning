# Overrun / burble configuration

This profile documents **coast-down / overrun spark and deceleration fuel cut-off (DFCO)** definitions for the worked example. It is separate from the stationary ghostcam idle correction curves.

## Scope

The register covers the calibration identifiers associated with coast-down spark, DFCO spark transitions, fuel-cut delays, RPM thresholds and catalytic-converter protection.

It distinguishes three kinds of mapping evidence:

- **Static code-correlated candidates:** a local lookup or branch can be associated with a candidate table or scalar.
- **Export-matched candidates:** a calibration export and binary offset have a plausible correspondence, but runtime use is not directly established.
- **Export-only definitions:** the calibration export supplies a name and values, but a reliable binary address has not been mapped.

These categories describe confidence in the mapping, not whether a calibration change is suitable.

## Key coast-down definitions

| ID | Definition | Current mapping note |
|---|---|---|
| B5122 | Coast Down Spark | 33 × 33 signed-byte XDF candidate at `0x1F9BC7`; direct runtime identity remains unresolved. |
| B5123 | Coast Down Spark High RPM Correction | 33-point signed big-endian 16-bit candidate at `0x1FA00A`, scaled by 1/128 degree; associated with a negative processed-error branch in static code. |
| B5124 | Coast Down Spark Low RPM Correction | 33-point signed big-endian 16-bit candidate at `0x1FA04E`, scaled by 1/128 degree; associated with a nonnegative processed-error branch in static code. |

The [definitions register](definitions.md) contains the wider DFCO list, formats, candidate offsets and limitations.

## Keep the calibration topics separate

Ghostcam uses the P/N idle correction pair B5131 (underspeed) and B5130 (overspeed). Those one-dimensional curves are not the 33 × 33 coast-down spark map.

B5128/B5129 are the separate In-Gear idle correction pair. B5104 is base idle spark and B5132 is minimum idle spark. Keep these idle-control definitions distinct from coast-down and DFCO definitions.

## Calibration and protection limits

The XDF labels, binary offsets and static code paths are mapping evidence, not proof that a table is active in every real-world coast-down condition or that its value becomes final delivered spark. The physical meaning of the B5122 airflow-axis labels remains unresolved.

The VE/G8 export comparison shows B0804 catalytic-converter protection as No in the VE export and Yes in the G8 export. This is a protection-related difference, not a power or sound improvement. Do not copy the G8 setting or disable additional protections as part of a burble calibration.

No values in this register are tuning recommendations. Before interpreting or changing a definition, verify the exact OS, XDF, table dimensions, axis meaning, encoding, active strategy, hardware configuration and calibration readback.

## Distribution

This repository contains the definition register only. It does not include a modified calibration binary, a ready-to-flash candidate, or the original source images and XDF payloads.

See the [validation workflow](../../docs/VALIDATION-WORKFLOW.md) and [Windows setup](../../docs/WINDOWS-SETUP.md).
