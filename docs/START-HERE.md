# Start here: learning E38 L98 tuning

This guide is for someone who understands basic engine operation but is new to ECU calibration. It explains the order in which to approach the material in this repository.

## 1. Understand the project before opening a tune

The worked example is a 2008 Holden VE SS with an L98 6.0 L engine, manual transmission and GM E38 ECM. The target operating-system identifier (OSID) is 12624402.

An **ECM/PCM** is the engine or powertrain controller. Its calibration contains tables, constants and logic that influence how the engine operates. An **OSID** identifies a software strategy; it is not the same thing as a service number, hardware part number or calibration ID.

A calibration definition file such as an **XDF** tells editing software how to locate and interpret calibration data. An XDF is not the calibration itself. A definition can be wrong or incomplete, so important addresses, dimensions, axes, scaling and decoded values must be checked against the actual binary.

## 2. Learn the minimum terminology

| Term | Meaning |
|---|---|
| RPM | Engine speed, in revolutions per minute. |
| Desired idle | The RPM the controller is trying to maintain under the current conditions. |
| RPM error | The difference between actual and desired RPM. Confirm the sign convention used by the particular table/definition. |
| Spark advance | Ignition timing relative to top dead centre, normally expressed in crankshaft degrees. |
| Retard | Moving the spark event later. |
| Underspeed | Actual RPM is below the desired idle target. |
| Overspeed | Actual RPM is above the desired idle target. |
| P/N | Park/Neutral table naming used in many GM calibrations. On a manual vehicle, do not assume the ECU's state logic is identical to an automatic transmission. |
| In-Gear | The separate idle correction path intended for an in-gear state. |
| XDF | A calibration definition file used by tuning software to describe tables and constants. |
| Readback | A fresh binary read from the controller after a write, used to check what is actually installed. |
| Checksum | An integrity calculation over a defined data region. A passing checksum is not a safety approval. |
| PID | A parameter identifier used by diagnostic/logging software to request a data item. |
| DTC | Diagnostic trouble code. |

## 3. Understand the ghost-cam mechanism

At idle, the controller uses airflow and spark as part of a feedback strategy to keep engine speed near its target.

- When RPM rises above target, the overspeed correction can remove spark advance and reduce engine torque.
- When RPM falls below target, the underspeed correction can add spark advance and increase engine torque.
- The controller continually responds to changing RPM. Deliberately shaping the two corrections can make that response more pronounced and create an uneven idle note.

The effect depends on more than the table values. The ECU may apply filtering, limits, other spark corrections and operating-state logic. A table value is therefore not necessarily the final spark delivered to the engine.

## 4. The E38 tables used in this example

The following definitions are from the project's adopted LSxHunter XDF for OSID 12624402. Addresses are specific to this calibration definition and must not be copied to another OS without validation.

| Table | Purpose | Address |
|---|---|---:|
| B5130 | P/N idle overspeed spark correction vs RPM error | 0x1F99DE |
| B5131 | P/N idle underspeed spark correction vs RPM error | 0x1F999A |
| B5128 | In-Gear idle overspeed spark correction vs RPM error | 0x1F9A66 |
| B5129 | In-Gear idle underspeed spark correction vs RPM error | 0x1F9A22 |
| B5104 | Base idle spark vs RPM and load | 0x1F9557 |
| B5132 | Minimum idle spark vs coolant temperature | 0x1F9B06 |

For this OS definition, the four correction curves are 33-point signed 16-bit big-endian values scaled at 1/128 degree per stored count. The project decode uses 16 RPM increments across the non-zero correction points. Always confirm this against the exact binary and XDF you are working with.

B5104 and B5132 are supporting idle-control tables, not the two primary ghost-cam correction curves. This project deliberately retained them unchanged during the documented spark-table experiments.

## 5. Why separate P/N and In-Gear tables matter

The intended strategy is to create the effect in the P/N correction pair while retaining the separate In-Gear pair. This is meant to avoid carrying the same artificial lope into normal in-gear driving.

However, the table names alone do not prove how a particular manual-transmission calibration selects the tables. For this vehicle, the calibration image is configured as manual, but physical clutch-state input and the exact live selector behaviour still require appropriate evidence. Do not infer correct activation merely because the P/N tables have been edited.

## 6. A sensible learning sequence

1. Learn how to identify the exact controller and OSID.
2. Learn to preserve and hash an original read.
3. Learn to inspect an XDF and verify its definitions against raw bytes.
4. Understand the normal idle strategy before changing it.
5. Identify the specific correction tables and their axes/scaling.
6. Make one isolated, documented change in an offline copy.
7. Independently validate changed bytes and checksums.
8. Only after separate review and explicit decision, consider a controlled vehicle test.
9. Compare like-for-like operating conditions and record both sound and telemetry.

Do not start by copying an aggressive tune from a different operating system or vehicle.

## 7. What to read next

- [Ghost-cam fundamentals](GHOST-CAM-FUNDAMENTALS.md) for more detail on table behaviour.
- [Experiment history](EXPERIMENT-HISTORY.md) for the actual project stages.
- [Validation and safety workflow](VALIDATION-WORKFLOW.md) for evidence discipline and test controls.
- [Flashing tools](FLASHING-TOOLS.md) to understand the available E38 flasher and the differences between similarly named tools.

## 8. Identify the flashing tool correctly

The project documents **PowerPCM_Flasher 0.0.0.6** as a plausible E38 calibration-only tool. It is not PCM Hammer and it is not the commercial product PCMflash. Read the [flashing tools guide](FLASHING-TOOLS.md) before treating any software as suitable for the target ECU.

PowerPCM_Flasher is described by its author as reading the full 2 MiB E38 image and writing only the 256 KiB calibration region. It does not write the OS or EEPROM. Its compatibility with this exact OSID 12624402 and the actual OpenPort/host combination has not been proven by a successful vehicle operation in this project. The guide explains the evidence and limits; it is not a flashing procedure.

## 9. Set up a new Windows PC

Use the [fresh Windows setup guide](WINDOWS-SETUP.md) to install and verify the OpenPort 2.0 J2534 interface, PCM Hammer/PCM Logger and TunerPro. It includes the AliExpress search link, official driver/software sources, Windows 11 runtime notes and a no-write first-use checklist. A detected adapter is not proof of ECU communication or permission to flash.

### PCM Hammer diagnostic use

For this project, PCM Hammer is also used after connecting to the ECU to **read and clear DTCs associated with the connection/session**. Save the original code list before clearing anything. Clear only codes identified as connection-related, then read again and investigate any codes that remain or return. Do not assume every DTC is harmless just because it appeared after connecting. This diagnostic workflow is separate from PowerPCM_Flasher's calibration-writing role.
