# L98 configuration index

This directory keeps three calibration objectives separate for the **2008 Holden VE SS L98 6.0 L manual / GM E38 / OSID 12624402** project.

| Configuration | Current status | What belongs here |
|---|---|---|
| [Base performance](base-performance/README.md) | Not prepared | A conservative, vehicle-correct performance baseline. No compatible manual candidate has been approved. |
| [Ghostcam](ghostcam/README.md) | Stage 9 offline candidate | Stationary idle character only; preserve normal in-gear and throttle-on behaviour. |
| [Overrun / burble](burble/README.md) | Stage 6 user-reported flashed; readback pending | Separate coast-down sound behaviour. Not part of the ghostcam experiment line. |

## Separation rules

- Each configuration has its own README and machine-readable `manifest.json`.
- Do not combine ghostcam and overrun/burble changes unless a separate combined candidate is deliberately built, diffed and validated.
- Do not treat a local path or SHA-256 in a manifest as a downloadable file. The calibration binaries remain in the controlled local project workspace; they are not bundled here.
- The original master remains immutable. Every experiment must identify its exact source SHA-256 and its own candidate SHA-256.
- The E38 OS, transmission configuration, XDF identity, table definitions, checksums and actual ECU readback must be verified before any candidate can be considered for use.
- Status labels distinguish offline candidate validation from user-reported flashing and independent ECU readback.

The Base Performance directory is intentionally a placeholder until a valid manual OSID 12624402 performance calibration has been prepared. The historical A6/6L80E reference is not a substitute.
