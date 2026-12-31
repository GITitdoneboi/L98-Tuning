# L98 / GM E38 tuning reference

Technical reference material for three calibration topics on the **2008 Holden VE SS L98 6.0 L manual / GM E38 / OSID 12624402** worked example.

This repository contains documentation, calibration-definition research and binary-comparison results. It does not contain a ready-to-flash calibration binary or third-party XDF payloads.

## Topics

| Topic | Contents |
|---|---|
| [Base performance](configurations/base-performance/README.md) | Same-OS G8 comparison and manual-transmission calibration research status. |
| [Ghostcam](configurations/ghostcam/README.md) | P/N idle-spark correction table roles, structure and encoding. |
| [Overrun / burble](configurations/burble/README.md) | Coast-down spark and deceleration fuel cut-off (DFCO) definitions. |

[Configuration index](configurations/README.md) · [Vehicle profile](configurations/vehicle-profile.json)

## Worked-example platform

| Item | Value |
|---|---|
| Vehicle | 2008 Holden VE SS |
| Engine | L98 6.0 L V8, fixed cam timing |
| Transmission | Manual |
| Controller | GM E38 |
| OSID | 12624402 |

These identifiers describe the worked example. Other VE, L98 and E38 applications can have different hardware, calibration segments, scaling and transmission-state logic.

## Reference documents

- [Start here](docs/START-HERE.md) — controller, calibration and table terminology.
- [Windows toolchain reference](docs/WINDOWS-SETUP.md) — recorded Windows, J2534 and tuning-software environment.
- [Ghost-cam fundamentals](docs/GHOST-CAM-FUNDAMENTALS.md) — idle spark feedback and E38 table definitions.
- [Validation and evidence types](docs/VALIDATION-WORKFLOW.md) — distinctions between file integrity, ECU readback and vehicle observations.
- [Flashing tools](docs/FLASHING-TOOLS.md) — PowerPCM_Flasher, PCM Hammer and PCMflash capabilities.
- [Step-by-step PowerPCM flashing guide](docs/POWERPCM-FLASHING-GUIDE.md) — E38 full-image read, calibration-only write and post-write readback.
- [E38 spark / coast code-trace research](docs/research/E38-Spark-Cross-OS-Code-Trace-v2.md) — static code-path observations and unresolved interpretation.

## Configuration boundaries

Base performance, ghostcam and overrun/burble are represented as separate topics. The G8 comparison is a same-OS calibration comparison, not a validated manual-transmission donor calibration. Ghostcam refers to B5131/B5130 P/N idle correction curves. The burble register covers separate coast-down and DFCO definitions.

The current repository has no combined ghostcam-plus-burble candidate. The original master image and modified calibration binaries are not included.

## Evidence terminology

- **Verified:** directly checked against a source file, binary, readback, test or reproducible calculation.
- **Candidate:** a possible table, address or calibration association that is not fully established.
- **Interpretation:** an explanation consistent with the available evidence.
- **Unresolved:** evidence is insufficient to establish a reliable conclusion.

A file hash identifies file contents. A checksum result establishes the integrity calculation represented by that checksum method. An ECU readback identifies data returned by the controller. These are distinct evidence types.

## Repository contents

The current tree contains Markdown documentation and JSON manifests. PCM Hammer and PCM Logger executables, J2534 DLLs, firmware images, calibration BIN/PHZ files and third-party XDF payloads are not distributed.

The repository remains private. Its commit history is retained; removing files from the current branch does not remove copies from earlier commits.

## Project scope

The material documents a specific E38 OSID 12624402 calibration and research dataset. It is not an approved flash procedure or a certification of compatibility, engine safety, emissions compliance or drivability for another vehicle.
