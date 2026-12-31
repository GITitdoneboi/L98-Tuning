# L98 / GM E38 tuning configurations

A focused, evidence-led repository for three separate calibration objectives on the **2008 Holden VE SS L98 6.0 L manual / GM E38 / OSID 12624402** worked example.

> **This repository is not a collection of ready-to-flash tunes.** Configuration manifests identify local source/candidate files by path and SHA-256; the binary payloads are not included. A checksum pass does not establish engine safety, compatibility or permission to program an ECU.

## Choose a configuration

| Configuration | Status | Purpose |
|---|---|---|
| [Base performance](configurations/base-performance/README.md) | Not prepared; G8 same-OS comparison completed | Vehicle-correct performance baseline research. |
| [Ghostcam](configurations/ghostcam/README.md) | Stage 9 offline flat-spark candidate; not flashed | Flat P/N idle-spark correction curves for stationary idle character. |
| [Overrun / burble](configurations/burble/README.md) | Stage 6 user-reported flashed; readback pending | Coast-down / DFCO definitions kept separate from idle ghostcam changes. |

Open the [configuration index](configurations/README.md) for the shared vehicle profile and machine-readable manifests.

## Shared platform

| Item | Value |
|---|---|
| Vehicle | 2008 Holden VE SS |
| Engine | L98 6.0 L V8, fixed cam timing |
| Transmission | Manual |
| Controller | GM E38 |
| OSID | 12624402 |

These details apply only to the worked example. Do not assume another VE, L98, E38 or OSID has identical hardware, calibration layout, scaling or transmission-state behaviour.

## Shared setup and learning material

1. [Start here](docs/START-HERE.md) — project orientation and terminology.
2. [Fresh Windows setup](docs/WINDOWS-SETUP.md) — OpenPort 2.0, USB/J2534, PCM Hammer, PCM Logger, TunerPro and optional legacy runtimes.
3. [Ghost-cam fundamentals](docs/GHOST-CAM-FUNDAMENTALS.md) — idle spark feedback and the relevant E38 tables.
4. [Experiment history](docs/EXPERIMENT-HISTORY.md) — what changed and which claims are user-reported or verified.
5. [Validation workflow](docs/VALIDATION-WORKFLOW.md) — source preservation, controlled changes and evidence requirements.
6. [Flashing tools](docs/FLASHING-TOOLS.md) — PCM Hammer diagnostics and PowerPCM_Flasher limitations.
7. [E38 spark / coast code-trace research](docs/research/E38-Spark-Cross-OS-Code-Trace-v2.md) — offline code-path evidence and explicit interpretation limits.

## Configuration separation

- Base performance, ghostcam and overrun/burble are independent profiles.
- The [G8 reference comparison](configurations/base-performance/g8-vs-original-read.md) is a same-OS calibration comparison, not a validated donor tune.
- Ghostcam means flat P/N idle correction curves B5131/B5130. It does not mean the coast-down spark table.
- The [burble definitions register](configurations/burble/definitions.md) contains the separate coast-down and DFCO candidate definitions.
- Stage 6 overrun preserved the Stage 5 flat-spark ghostcam pair. The current Stage 9 ghostcam candidate does not include the Stage 6 taper.
- The Stage 6 report records a user-reported flash, but not a post-flash ECU readback.

## Evidence labels

- **Verified:** directly checked against a source file, binary, readback, test or reproducible calculation.
- **User-reported:** an action or observation reported by the owner without independent readback.
- **Offline candidate:** a file built and checked without programming the ECU.
- **Interpretation:** an explanation consistent with available evidence, but not directly proven.
- **Unresolved:** available evidence is insufficient for a reliable conclusion.

## Repository contents and data policy

This repository is intentionally kept focused on user-facing documentation, configuration manifests and a small set of relevant research notes. Redundant build trees, historic engineering dumps, duplicated executable packages, SSH setup notes, and stale XDFs have been removed from the current branch.

No PCM Hammer or PCM Logger executables, J2534 DLLs, firmware images, calibration BIN/PHZ files or third-party XDF payloads are distributed here. The repository remains private. Its previous commit history is retained; removing files from the current tree does not rewrite or erase prior commits.

## Safety and use

- Keep the original ECU read immutable and backed up.
- Confirm controller, OSID, transmission and definition before interpreting a calibration.
- Keep one change per candidate and record its source hash.
- Validate changed bytes and checksums independently.
- Treat flash reports and subjective sound feedback as user-reported until supported by readback/log evidence.
- Stop testing for knock, misfire, abnormal temperatures, oil pressure, warning lamps, DTCs or unacceptable drivability.
- Respect all third-party copyright and licence notices.

Nothing in this repository should be interpreted as an approved flash procedure or as evidence that any candidate is safe for another vehicle.
