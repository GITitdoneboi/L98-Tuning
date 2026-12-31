# L98 configuration index

Three distinct calibration topics for the **2008 Holden VE SS L98 6.0 L manual / GM E38 / OSID 12624402** worked example.

| Topic | Scope | Contents |
|---|---|---|
| [Base performance](base-performance/README.md) | Research reference | Same-OS G8 comparison and manual-specific calibration research status. |
| [Ghostcam](ghostcam/README.md) | Definition reference | P/N idle-spark correction curves. |
| [Overrun / burble](burble/README.md) | Definition reference | Coast-down spark and DFCO definitions. |

## Configuration boundaries

- Each topic has a separate README and machine-readable `manifest.json`.
- Ghostcam definitions B5131/B5130 are the P/N idle correction pair.
- Overrun/burble definitions are listed in [definitions.md](burble/definitions.md).
- The [G8 vs original read comparison](base-performance/g8-vs-original-read.md) is a same-OS reference analysis.
- No combined ghostcam and overrun/burble calibration is represented in the current repository.
- Local calibration binaries and the original master image are outside this repository; local file hashes identify research inputs rather than downloadable content.
- The vehicle profile identifies the worked-example controller, OS and transmission. The calibration layout, table addresses, axes and scaling are specific to that definition set.
