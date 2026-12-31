# Overrun / burble configuration

<badge>Stage 6 — user-reported flashed; ECU readback pending</badge>

This is the L98/E38 **overrun sound** profile. It is separate from the ghostcam idle profile. Do not combine the two without producing and validating a distinct combined candidate.

## Current recorded configuration

Stage 6 was generated from the preferred Stage 5 flat-spark candidate and changes the coast-down spark table's two lowest XDF airflow columns (0.08 and 0.12 g/cyl labels) over the upper-RPM region. The labels' physical airflow meaning remains unverified.

The taper changes the table values progressively from −5° at 2400 RPM to 0° at 4400 RPM; 4800 RPM remains +5°. B5123/B5124 and the ghostcam B5130/B5131 curves are unchanged.

- Stage 6 candidate SHA-256: `007D0F388754ADB4948E82370C7B8AB0BFFE69FA5CEDE47E7C25B155EB2E2986`.
- All six E38 segment CS1/CS2 checksum pairs passed independent recalculation.
- You reported Stage 6 flashed on 31 December 2026.
- A post-flash ECU readback and operating validation have not yet been documented.

## Important limitations

The calibration's final delivered spark, coast-mode activation, the physical meaning of the two airflow columns and the actual acoustic effect remain unverified. The taper was intended to soften sharp upper-RPM crackle; it does not guarantee a deeper tone. Do not describe this as a validated tune until the installed image and vehicle behaviour are checked.

The candidate binary is retained in the local project workspace and is not included in this repository.

Local source report:
`E:\\L98 Tuning\\OVERRUN-BURBLE\\STAGE6\\STAGE6_OVERRUN_UPPER_RPM_TAPER_20261227.md`
Stable document ID: `ea9168d2-7921-5cff-a980-dbe2413ae942`.

See the [validation workflow](../../docs/VALIDATION-WORKFLOW.md) and [Windows setup](../../docs/WINDOWS-SETUP.md).
