# Calibration validation and evidence types

This document describes the evidence categories represented in the L98 / GM E38 project. It is a reference taxonomy rather than a sequence of calibration instructions.

## Application identity

The worked example is a 2008 Holden VE SS L98 6.0 L manual with a GM E38 ECM and OSID 12624402.

Application identity fields include:

- Vehicle year and model.
- Engine and transmission.
- ECM hardware identity.
- OSID and calibration segment identifiers.
- Original read file size and SHA-256.
- Calibration definition identity and version.

A matching OSID identifies the same software strategy family. It does not establish identical vehicle hardware, calibration segment identifiers, transmission logic or operating behaviour.

## File and calibration evidence

| Evidence type | What it establishes | What it does not establish |
|---|---|---|
| File hash | Identity of the exact byte sequence. | Origin, vehicle provenance or compatibility. |
| Binary diff | Locations and quantity of changed bytes. | Meaning or physical effect of the changes. |
| XDF parse | Definition structure, addresses, dimensions and declared scaling. | Correct semantic identity of every definition. |
| Decoded table comparison | Values as interpreted under a selected definition. | Runtime selection or final delivered control value. |
| Segment checksum/CVN calculation | Result of the particular integrity calculation over the defined segment. | Engine safety, vehicle fitment or successful programming. |
| ECU readback | Data returned by the controller at the time of the read. | The cause or effect of any change. |

A checksum pass, XDF match, file hash and ECU readback describe different properties of a calibration.

## Vehicle-operation evidence

| Evidence type | Recorded information |
|---|---|
| Engine data log | RPM, desired idle, spark, coolant temperature, airflow, MAP, throttle and other logged parameters. |
| Transmission/input state | Gear, neutral, clutch and accelerator inputs where the PID definition and state logic are established. |
| Audio recording | Acoustic output under the recorded operating conditions. |
| DTC record | Fault codes and their reported status at the time of the diagnostic read. |
| Mechanical observations | Knock, misfire, temperatures, oil pressure and drivability observations. |

Runtime table selection and final delivered spark are not directly represented by a calibration-table edit. They depend on control logic, state inputs, filters, limits and arbitration.

## Comparison conditions

Engine RPM, spark, coolant temperature, accessory loads, transmission/clutch state, audio position, PID definitions and sample rate are variables represented in idle comparison datasets. Different values for these variables affect direct comparison between recordings and logs.

## Repository evidence boundary

The repository includes documentation, table definitions, manifests and selected research reports. It does not include the original calibration BIN/PHZ files or third-party XDF payloads. A local source hash identifies a research input but does not supply its file contents.

The current repository contains no combined ghostcam-plus-burble candidate and no base-performance calibration candidate.
