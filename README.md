# L98 / GM E38 tuning research

A practical, evidence-led learning resource for understanding and documenting calibration work on GM E38 engine controllers, using a 2008 Holden VE SS L98 6.0L manual as the worked example.

> **This repository is a research and learning project, not a ready-to-flash tune.** Nothing here should be treated as a universal calibration, a guaranteed result, or permission to write a file to an ECU. Compatibility depends on the exact controller, operating system, vehicle configuration and verified binary.

## New here? Start in this order

1. [Start here](docs/START-HERE.md) — project scope and beginner orientation.
2. [Ghost-cam fundamentals](docs/GHOST-CAM-FUNDAMENTALS.md) — the idle-spark mechanism and relevant E38 tables.
3. [Experiment history](docs/EXPERIMENT-HISTORY.md) — what changed, what was reported and what is verified.
4. [Validation and safety workflow](docs/VALIDATION-WORKFLOW.md) — controlled changes, evidence and validation.
5. [Fresh Windows setup](docs/WINDOWS-SETUP.md) — OpenPort 2.0 purchase links, Windows USB/J2534 installation, PCM Hammer, TunerPro and optional legacy dependencies.
6. [PowerPCM Flasher and other flashing tools](docs/FLASHING-TOOLS.md) — what PowerPCM_Flasher 0.0.0.6 does, its E38 limits, and how it differs from PCM Hammer and PCMflash.

## Worked-example platform

| Item | Project configuration |
|---|---|
| Vehicle | 2008 Holden VE SS |
| Engine | L98 6.0 L V8, fixed cam timing |
| Transmission | Manual |
| Controller | GM E38 |
| Target OSID | 12624402 |
| Main calibration definition | LSxHunter E38 OS 12624402 XDF |
| Main experiment | P/N idle spark correction for a ghost-cam-style idle |

These details describe the worked example only. Do not assume another VE, L98, E38 or OSID has identical hardware, calibration layout, table scaling or transmission-state behaviour.

## What is a ghost-cam idle?

The L98 has fixed cam timing. The ghost-cam effect discussed here is an artificial idle sound created by deliberately shaping the engine controller's idle spark corrections. The controller removes timing when RPM is above the desired idle speed and adds timing when RPM is below it. A stronger, carefully controlled correction can create a more noticeable RPM oscillation.

This is not a mechanical camshaft change. It is not simply a matter of entering large positive and negative numbers: airflow control, spark arbitration, operating-state selection and engine protections remain important.

## Evidence labels

- **Verified:** directly checked against a source file, binary, readback, test or reproducible calculation.
- **User-reported:** an action or observation reported by the vehicle owner, without independent readback or measurement.
- **Observed:** present in a log, recording or test result.
- **Interpretation:** an explanation consistent with the evidence, but not directly proven.
- **Unresolved:** evidence is not sufficient to make a reliable claim.

A checksum pass proves that the tested checksum calculation matches the candidate. It does **not** prove that the calibration is safe, compatible, correctly selected by the ECU, or suitable for another vehicle.

## Repository contents

The repository contains historical E38 research, calibration-definition work, diagnostic/logging material and supporting tools. Some folders are chronological archives rather than a recommended learning sequence. The four guides linked above are the intended entry point for new readers.

## Important boundaries

- Do not flash a calibration simply because it appears in this repository.
- Never overwrite or lose the original stock read.
- Confirm the exact OS and vehicle configuration before interpreting an XDF.
- Make one deliberate change at a time and record its source hash.
- Validate the binary and checksums independently.
- Assess actual behaviour, not just whether a file builds or a checksum passes.
- Stop testing if there is misfire, knock, abnormal temperature, abnormal oil pressure, warning lamps, DTCs or unacceptable drivability.
- Respect copyright and licence notices for third-party software, definitions and reference material.

See the [validation and safety workflow](docs/VALIDATION-WORKFLOW.md) before attempting any calibration work.


## Repository scope and distribution

This repository also contains historical PCM Hammer/E38 engineering work, source code, calibration research and binary artifacts. Those materials are not all part of the beginner ghost-cam learning path. Their presence here does not mean that every file is current, tested for your vehicle, or licensed for redistribution.

A previous publication review explicitly did **not** approve the existing repository contents for public release. It noted that firmware and other binary data were already present and that third-party provenance, licensing, privacy and sensitive-content review remained incomplete. Keep the repository's current access restrictions in place unless a separate full publication audit is completed. Do not redistribute third-party software, firmware, calibration images or definitions based only on their presence here.

The beginner guides in the docs folder are intended to explain the concepts and document this one project's evidence. They do not replace the original technical sources or a vehicle-specific calibration review.
