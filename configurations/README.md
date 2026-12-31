# L98 configuration index

This directory keeps three calibration objectives separate for the **2008 Holden VE SS L98 6.0 L manual / GM E38 / OSID 12624402** project.

| Configuration | Current status | What belongs here |
|---|---|---|
| [Base performance](base-performance/README.md) | Not prepared; G8 reference compared | Same-OS reference comparison and future manual-specific performance work. |
| [Ghostcam](ghostcam/README.md) | Stage 9 flat-spark offline candidate | P/N idle spark correction curves only. |
| [Overrun / burble](burble/README.md) | Stage 6 user-reported flashed; readback pending | Coast-down and DFCO definitions, kept separate from idle changes. |

## Separation rules

- Each configuration has its own README and machine-readable `manifest.json`.
- Ghostcam uses the flat P/N idle correction curves B5131/B5130. It does not include the coast-down map.
- Overrun/burble definitions are catalogued in [definitions.md](burble/definitions.md).
- The [G8 vs original read comparison](base-performance/g8-vs-original-read.md) is a reference analysis only, not a validated donor calibration.
- Do not combine ghostcam and overrun/burble changes unless a separate combined candidate is deliberately built, diffed and validated.
- Do not treat a local path or SHA-256 in a manifest as a downloadable file. The calibration binaries remain in the controlled local project workspace; they are not bundled here.
- The original master remains immutable. Every experiment must identify its exact source SHA-256 and its own candidate SHA-256.
- The E38 OS, transmission configuration, XDF identity, table definitions, checksums and actual ECU readback must be verified before any candidate can be considered for use.

The Base Performance directory remains unprepared until a valid manual OSID 12624402 calibration objective and candidate have been established. The same-OS G8 reference is not a substitute.
