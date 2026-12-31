# Overrun / burble configuration

This profile documents **coast-down / overrun spark and deceleration fuel cut-off (DFCO)** definitions for the worked example. It is separate from the stationary ghostcam idle correction curves.

## Scope

The register covers calibration identifiers associated with coast-down spark, DFCO spark transitions, fuel-cut delays, RPM thresholds and catalytic-converter protection.

| Evidence category | Meaning |
|---|---|
| Static code-correlated candidate | A local lookup or branch is associated with a candidate table or scalar. |
| Export-matched candidate | A calibration export and binary offset have a plausible correspondence; runtime use is not directly established. |
| Export-only definition | The calibration export contains a name and values, but a reliable binary address is not mapped. |

These categories describe the strength of the mapping evidence.

## Key coast-down definitions

| ID | Definition | Mapping information |
|---|---|---|
| B5122 | Coast Down Spark | 33 × 33 signed-byte XDF candidate at `0x1F9BC7`; direct runtime identity unresolved. |
| B5123 | Coast Down Spark High RPM Correction | 33-point signed big-endian 16-bit candidate at `0x1FA00A`, scaled by 1/128 degree; associated with a negative processed-error branch in static code. |
| B5124 | Coast Down Spark Low RPM Correction | 33-point signed big-endian 16-bit candidate at `0x1FA04E`, scaled by 1/128 degree; associated with a nonnegative processed-error branch in static code. |

The [definitions register](definitions.md) contains the wider DFCO identifier list, formats, candidate offsets and unresolved mappings.

## Relationship to ghostcam tables

Ghostcam uses the P/N idle correction pair B5131 (underspeed) and B5130 (overspeed). These are 33-point one-dimensional curves. They are separate from the 33 × 33 coast-down spark map.

B5128/B5129 are the In-Gear idle correction pair. B5104 is base idle spark and B5132 is minimum idle spark. Their definitions are separate from the coast-down and DFCO register.

## Calibration and protection facts

The B5122 XDF airflow-axis labels are 0.08 and 0.12 g/cyl; their physical meaning remains unresolved. The relationship between the export-payload candidate at `0x1F9BC7` and the separate static coast-routine lookup at `0x1F992F` is also unresolved.

The VE/G8 export comparison shows B0804 catalytic-converter protection as No in the VE export and Yes in the G8 export. This is a protection-setting difference.

The register records definitions and mapping evidence. It contains no calibration values designated as targets or modified calibration binary.

## Distribution

The repository contains the definition register only. Modified calibration binaries, ready-to-flash candidates, original source images and XDF payloads are not included.

Related documents: [validation and evidence types](../../docs/VALIDATION-WORKFLOW.md) · [Windows toolchain reference](../../docs/WINDOWS-SETUP.md)
