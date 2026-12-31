# L98 configuration index

This directory separates three calibration topics for the **2008 Holden VE SS L98 6.0 L manual / GM E38 / OSID 12624402** worked example.

| Topic | Scope | What belongs here |
|---|---|---|
| [Base performance](base-performance/README.md) | Research reference | Same-OS reference comparison and requirements for manual-specific performance work. |
| [Ghostcam](ghostcam/README.md) | Definition reference | P/N idle-spark correction curves only. |
| [Overrun / burble](burble/README.md) | Definition reference | Coast-down spark and DFCO definitions only. |

## Separation rules

- Each topic has its own README and machine-readable `manifest.json`.
- Ghostcam uses the flat P/N idle correction curves B5131/B5130. It does not include the coast-down map.
- Overrun/burble definitions are catalogued in [definitions.md](burble/definitions.md).
- The [G8 vs original read comparison](base-performance/g8-vs-original-read.md) is a reference analysis only, not a validated donor calibration.
- Do not combine ghostcam and overrun/burble changes unless a separate combined candidate is deliberately built, diffed and validated.
- Local file paths and hashes are identifiers for research inputs; they are not downloadable files. Calibration binaries remain outside this repository.
- The original master must remain immutable. Any new calibration work should identify its exact source and candidate hashes.
- Verify the E38 OS, transmission configuration, XDF identity, table definitions, checksums and actual ECU readback before considering a calibration for use.
