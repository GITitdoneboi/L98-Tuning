# Overrun / burble configuration

**Status: Stage 6 — user-reported flashed; ECU readback pending.**

This profile is for **coast-down / overrun and DFCO-related definitions**, not the stationary ghostcam idle correction curves.

## Current Stage 6 change

Stage 6 was generated from the Stage 5 flat-spark candidate. It modified the XDF object **Spark advance, coast down**:

- XDF unique ID: `0x15`.
- Start offset: `0x1F9BC7`.
- Dimensions: 33 × 33, signed 8-bit, XDF scale X/2 degrees, column-major.
- Only the two lowest XDF airflow columns (0.08 and 0.12 g/cyl labels) were changed from 2600–4400 RPM.
- The correction tapers from −5° at 2400 RPM toward 0° at 4400 RPM; 4800 RPM remains +5°.
- B5123 and B5124 coast correction candidates and the Stage 5 ghostcam curves B5130/B5131 were preserved byte-for-byte.

Stage 6 candidate SHA-256: `007D0F388754ADB4948E82370C7B8AB0BFFE69FA5CEDE47E7C25B155EB2E2986`. All six E38 segment checksum pairs independently passed. You reported Stage 6 flashed on 31 December 2026; no post-flash ECU readback or vehicle validation has been documented.

## Separate definitions register

Read [Burble definitions](definitions.md) for the separate register of B5122/B5123/B5124 coast-down candidates and the additional DFCO definitions (B5148, B5149, B5150, B2416, B2407, B2401, B2418, B2402, B2409, B2410, B2413, B2411, B2415, B2422 and B0804).

The register labels code-correlated, export-matched and unverified candidates separately. In particular, B5122's EFILive/export candidate and the coast routine's code-traced base lookup have not been fully reconciled; the physical airflow-axis labels also remain unverified. Do not assume every listed ID has a proven binary address or runtime role.

## Separation from ghostcam

Ghostcam uses the P/N idle correction pair B5131 (underspeed) and B5130 (overspeed), which were flat curves in the Stage 5 experiment (+14° / −12° at non-zero error points). Stage 6 did not modify these tables. Do not combine future ghostcam and overrun changes without creating a new candidate, documenting both source lineages and validating the combined binary separately.

## Validation boundary

The taper was intended to soften upper-RPM crackle; it does not guarantee a deeper tone. Final spark, DFCO activation, fuel-cut duration, physical airflow-axis meaning, catalyst behaviour and acoustic response remain unverified. B0804 differs between VE and G8 exports (VE No, G8 Yes); do not copy protection settings from the G8 as part of a burble experiment.

The candidate BIN is held in the local project workspace and is not distributed in this repository.

Local Stage 6 report:
`E:\\L98 Tuning\\OVERRUN-BURBLE\\STAGE6\\STAGE6_OVERRUN_UPPER_RPM_TAPER_20261227.md`
Stable document ID: `ea9168d2-7921-5cff-a980-dbe2413ae942`.

See the [validation workflow](../../docs/VALIDATION-WORKFLOW.md) and [Windows setup](../../docs/WINDOWS-SETUP.md).
