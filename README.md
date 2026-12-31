# L98 / GM E38 tuning reference

A focused, evidence-led reference for three separate calibration topics on the **2008 Holden VE SS L98 6.0 L manual / GM E38 / OSID 12624402** worked example.

> **This repository is not a collection of ready-to-flash tunes.** It contains documentation, calibration-definition research and comparison notes. Calibration binaries and third-party definition payloads are not included. A checksum pass does not establish engine safety, compatibility or permission to program an ECU.

## Choose a topic

| Topic | Scope |
|---|---|
| [Base performance](configurations/base-performance/README.md) | Same-OS reference comparison and requirements for a vehicle-correct manual calibration. |
| [Ghostcam](configurations/ghostcam/README.md) | Flat paired P/N idle-spark correction curves and the relevant E38 definitions. |
| [Overrun / burble](configurations/burble/README.md) | Coast-down spark and deceleration fuel cut-off (DFCO) definitions. |

Open the [configuration index](configurations/README.md) for the shared vehicle profile and machine-readable reference manifests.

## Shared platform

| Item | Value |
|---|---|
| Vehicle | 2008 Holden VE SS |
| Engine | L98 6.0 L V8, fixed cam timing |
| Transmission | Manual |
| Controller | GM E38 |
| OSID | 12624402 |

These details apply only to the worked example. Do not assume another VE, L98, E38 or OSID has identical hardware, calibration layout, scaling or transmission-state behaviour.

## Learning and reference material

1. [Start here](docs/START-HERE.md) — project orientation and terminology.
2. [Fresh Windows setup](docs/WINDOWS-SETUP.md) — OpenPort 2.0, USB/J2534, PCM Hammer, PCM Logger, TunerPro and optional legacy runtimes.
3. [Ghost-cam fundamentals](docs/GHOST-CAM-FUNDAMENTALS.md) — idle spark feedback and the relevant E38 tables.
4. [Validation workflow](docs/VALIDATION-WORKFLOW.md) — source preservation, controlled changes and evidence requirements.
5. [Flashing tools](docs/FLASHING-TOOLS.md) — PCM Hammer diagnostics and PowerPCM_Flasher limitations.
6. [E38 spark / coast code-trace research](docs/research/E38-Spark-Cross-OS-Code-Trace-v2.md) — static code-path evidence and interpretation limits.

## Configuration separation

- Base performance, ghostcam and overrun/burble are independent topics.
- The [G8 reference comparison](configurations/base-performance/g8-vs-original-read.md) is a same-OS calibration comparison, not a validated donor tune.
- Ghostcam refers to the flat P/N idle correction curves B5131/B5130. It is not the coast-down spark map.
- The [burble definitions register](configurations/burble/definitions.md) documents the separate coast-down and DFCO definitions.
- Do not combine ghostcam and overrun/burble changes without building and independently validating a separate combined calibration.

## Evidence and limitations

- **Verified:** directly checked against a source file, binary, readback, test or reproducible calculation.
- **Candidate:** a possible calibration change that has not been established as installed or suitable for a vehicle.
- **Interpretation:** an explanation consistent with available evidence, but not directly proven.
- **Unresolved:** available evidence is insufficient for a reliable conclusion.

A candidate file hash or checksum does not establish what is installed in an ECU. A fresh ECU readback is required to identify the installed calibration.

## Repository contents and data policy

This repository is intentionally focused on user-facing documentation, configuration references and a small set of relevant research notes. It does not distribute PCM Hammer or PCM Logger executables, J2534 DLLs, firmware images, calibration BIN/PHZ files or third-party XDF payloads.

The repository remains private. Its previous commit history is retained; removing files from the current branch does not rewrite or erase prior commits.

## Safety and use

- Keep the original ECU read immutable and backed up.
- Confirm controller, OSID, transmission and definition before interpreting a calibration.
- Keep one change per candidate and record its source hash.
- Validate changed bytes and checksums independently.
- Do not infer correct activation, delivered spark or safe combustion from a table edit alone.
- Stop testing for knock, misfire, abnormal temperatures, oil pressure, warning lamps, DTCs or unacceptable drivability.
- Respect all third-party copyright and licence notices.

Nothing in this repository should be interpreted as an approved flash procedure or as evidence that any candidate is safe for another vehicle.
