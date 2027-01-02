# L98 / GM E38 tuning reference

A practical reference for tuning a **2008 Holden VE SS L98 6.0 L manual** with a **GM E38 ECM**, operating-system ID **12624402**.

The documentation covers three areas:

- [Base performance](configurations/base-performance/README.md) — original vehicle configuration and same-OS comparison research.
- [Ghostcam](configurations/ghostcam/README.md) — idle-spark correction tables and their operation.
- [Overrun / burble](configurations/burble/README.md) — coast-down spark and deceleration fuel cut-off (DFCO).
- [P/N RPM limiter and launch-control research](docs/PN-REV-LIMITER-LAUNCH-CONTROL.md) — stationary-speed qualification, E38 RPM arbitration and launch-control implications.

## Vehicle and original tune

| Item | Configuration |
|---|---|
| Vehicle | 2008 Holden VE SS |
| Engine | L98 6.0 L V8, fixed cam timing |
| Transmission | Manual |
| Controller | GM E38 |
| OSID | 12624402 |
| Intake | Over-the-radiator (OTR) |
| Exhaust | Headers and exhaust system |
| Fuel | 98 RON petrol only |

The original base tune was configured for the OTR intake, headers and exhaust, and 98 RON fuel only.

[Configuration index](configurations/README.md) · [Vehicle profile](configurations/vehicle-profile.json)

## Tools Required

### Hardware
| Item | Purpose and link |
|---|---|
| **Tactrix OpenPort 2.0 J2534** | Vehicle diagnostic and programming interface. [AliExpress marketplace](https://www.aliexpress.com/w/wholesale-openport-2.0.html) · [Tactrix product information](https://www.tactrix.com/index.php?option=com_virtuemart&page=shop.product_details&product_id=17) |
| **Jaycar OBD-II splitter LA9055** | 30 cm, one plug to two sockets. Used as the modified OpenPort breakout lead. [Jaycar product page](https://www.jaycar.com.au/obd-ii-splitter-cable-30cm-plug-to-2-x-sockets/p/LA9055) |
| **USB data cable** | USB-A to Mini-USB connection between the OpenPort and PC. |
| **Windows PC** | Project software environment: Windows 11 64-bit. |

#### Modified OBD splitter

The LA9055 splitter separates the OpenPort connection from the vehicle's other OBD circuits. The OpenPort branch retains:

| OBD-II pin | Circuit |
|---:|---|
| 4 | Chassis ground |
| 5 | Signal ground |
| 6 | CAN High |
| 14 | CAN Low |
| 16 | Battery +12 V |

The other populated circuits are isolated from the OpenPort branch. These include older or separate diagnostic networks such as J1850 and K-line.

![Modified Jaycar LA9055 OBD-II splitter, wire side](docs/images/jaycar-obd-splitter-modified.jpg)

1. Use the vehicle-side male plug of the LA9055 to connect the splitter to the vehicle.
2. Use one female socket as the OpenPort connection.
3. Modify that branch so pins 4, 5, 6, 14 and 16 remain connected and the other populated OBD circuits are isolated.
4. Connect the OpenPort 2.0 to the modified female socket.

With the OpenPort connected through the original unmodified arrangement, the vehicle did not crank. The modified splitter separates the other OBD circuits from the OpenPort branch.

### Software

| Software | Purpose and link |
|---|---|
| **OpenPort J2534 driver** | [Project and installation](https://github.com/bisak/openport-j2534) · [Releases](https://github.com/bisak/openport-j2534/releases) · [Tactrix driver downloads](https://www.tactrix.com/index.php?option=com_content&view=category&layout=blog&id=38&Itemid=61). Driver release: 0.5.0. |
| **PowerPCM_Flasher 0.0.6** | E38 full-image read and calibration-area write. [Original release thread](https://pcmhacking.net/forums/viewtopic.php?t=6666). |
| **PCM Hammer / PCM Logger** | E38 diagnostic, read and logging tools. [Project](https://github.com/PcmHammer/PcmHammer) · [Releases](https://github.com/PcmHammer/PcmHammer/releases). |
| **TunerPro** | Calibration viewing and editing with an XDF. [Downloads](https://www.tunerpro.net/downloads.html) · [Release archive](https://www.tunerpro.net/downloads-archive.html). |
| **LSxHunter E38 XDF** | OSID 12624402 definition. [Definition page](https://lsxhunter.com/library/e38/12624402/) · [Direct XDF download](https://lsxhunter.com/p12/E38_12624402_experimental.xdf). |

## Recommended reading order

1. [Start here](docs/START-HERE.md) — controller, calibration and tuning terminology.
2. [Windows setup](docs/WINDOWS-SETUP.md) — install and configure the software and J2534 interface.
3. [Flashing tools](docs/FLASHING-TOOLS.md) — what each application does.
4. [PowerPCM flashing guide](docs/POWERPCM-FLASHING-GUIDE.md) — read the ECU, prepare the full BIN, write the calibration and read it back.
5. [Ghost-cam fundamentals](docs/GHOST-CAM-FUNDAMENTALS.md) — understand the idle-spark correction tables.
6. [Ghost-cam implementation](docs/GHOST-CAM-IMPLEMENTATION.md) — table identification, editing concepts and validation.
7. [P/N RPM limiter and launch-control research](docs/PN-REV-LIMITER-LAUNCH-CONTROL.md) — stationary RPM candidate and its limits as a launch-control foundation.
8. [Validation workflow](docs/VALIDATION-WORKFLOW.md) — file, calibration and vehicle data.

## Configuration topics

- [Base performance](configurations/base-performance/README.md)
- [Ghostcam](configurations/ghostcam/README.md)
- [Overrun / burble](configurations/burble/README.md)
- [Configuration index](configurations/README.md)
- [Vehicle profile](configurations/vehicle-profile.json)

## Repository contents

The repository contains Markdown documentation, JSON manifests, calibration-definition research and binary-comparison results. Original calibration BIN/PHZ files and third-party XDF payloads remain in the project working files.
