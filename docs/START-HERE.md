# E38 L98 calibration reference

The worked example in this repository is a 2008 Holden VE SS with an L98 6.0 L engine, manual transmission and GM E38 ECM. The target operating-system identifier (OSID) is 12624402.

## Controller and calibration terms

| Term | Meaning |
|---|---|
| ECM / PCM | Engine or powertrain control module. |
| OSID | Identifier for the controller software strategy. It is distinct from a service number, hardware part number and calibration ID. |
| Calibration | Tables, constants and parameters used by the control strategy. |
| XDF | Definition file describing the location, dimensions, axes, scaling and interpretation of calibration data. |
| BIN | Binary image containing the controller data represented in the file. |
| Readback | Binary data read from the controller after a write. |
| Checksum | Integrity calculation over a defined data region. |
| CVN | Calibration Verification Number associated with calibration contents. |
| PID | Parameter identifier used by diagnostic/logging software to request a data item. |
| DTC | Diagnostic trouble code. |

An XDF defines calibration addresses, dimensions, axes, scaling and interpretation for a BIN image.

## Idle control terms

| Term | Meaning |
|---|---|
| Desired idle | Controller target engine speed under current operating conditions. |
| RPM error | Difference between actual and desired RPM; the sign convention is table-specific. |
| Spark advance | Ignition timing relative to top dead centre, normally expressed in crankshaft degrees. |
| Retard | Moving the spark event later. |
| Underspeed | Actual RPM below the desired idle target. |
| Overspeed | Actual RPM above the desired idle target. |
| P/N | Park/Neutral naming used by many GM calibration definitions. |
| In-Gear | Separate idle correction path named for in-gear operation. |

The worked-example vehicle has a manual transmission. Park is not a manual transmission state. The physical clutch/neutral input and the calibration's internal P/N or In-Gear selector state are distinct concepts.

## Ghostcam table definitions

The ghostcam topic concerns idle-speed spark correction around the idle target.

| Table | Purpose | Candidate address |
|---|---|---:|
| B5130 | P/N idle overspeed spark correction | `0x1F99DE` |
| B5131 | P/N idle underspeed spark correction | `0x1F999A` |
| B5128 | In-Gear idle overspeed spark correction | `0x1F9A66` |
| B5129 | In-Gear idle underspeed spark correction | `0x1F9A22` |
| B5104 | Base idle spark vs RPM and load | `0x1F9557` |
| B5132 | Minimum idle spark vs coolant temperature | `0x1F9B06` |

For the adopted OSID 12624402 XDF, the four correction curves contain 33 signed 16-bit big-endian values scaled at 1/128 degree per stored count. The project decode uses 16 RPM increments across the non-zero correction points.

The P/N table labels describe the XDF definitions. The internal selector and its relationship to clutch/neutral inputs are separate runtime questions.

## P/N RPM limiter and launch control

The separate [P/N RPM limiter and launch-control research](PN-REV-LIMITER-LAUNCH-CONTROL.md) documents the `0xB2C34` minimum-candidate arbitration, the valid exact-zero stationary-speed predicate, the experimental 2,300 RPM Stage 10 candidate and the remaining validation limits. A stationary-speed predicate is not, by itself, proof of Neutral or clutch position and does not constitute complete launch control.

## Coast-down and DFCO

The coast-down and DFCO identifiers are documented separately in the [burble definitions register](../configurations/burble/definitions.md). B5122 is a 33 × 33 signed-byte XDF candidate. B5123 and B5124 are 33-point signed 16-bit correction candidates associated with separate branches in the static coast routine.

These definitions are distinct from the B5130/B5131 P/N idle correction curves.

## E38 calibration write boundary

PowerPCM_Flasher 0.0.0.6 is the only currently available E38 calibration-only write method in this project. It reads a 2 MiB E38 image and writes the 256 KiB calibration region at `0x1C0000–0x1FFFFF`. Its E38 kernel does not write the OS or EEPROM. The tool's role, project compatibility evidence and limitations are recorded in [Flashing tools](FLASHING-TOOLS.md).

PCM Hammer is a separate diagnostic/read/logging application in this project. The reviewed upstream capability table lists E38 segment write support as unsupported.

## Tool and evidence references

- [Windows toolchain reference](WINDOWS-SETUP.md)
- [Flashing and diagnostic tools](FLASHING-TOOLS.md)
- [Ghost-cam fundamentals](GHOST-CAM-FUNDAMENTALS.md)
- [Ghost-cam implementation](GHOST-CAM-IMPLEMENTATION.md)
- [Validation and evidence types](VALIDATION-WORKFLOW.md)
- [P/N RPM limiter and launch-control research](PN-REV-LIMITER-LAUNCH-CONTROL.md)
- [Configuration index](../configurations/README.md)
