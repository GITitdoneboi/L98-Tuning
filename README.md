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
| Intake | Over-the-radiator (OTR) intake |
| Exhaust | Headers and exhaust system |
| Fuel | 98 RON petrol only |

The original base tune was configured for the OTR intake, headers and exhaust, and is calibrated for 98 RON fuel only. These details describe the existing vehicle/base-tune configuration; they do not represent a new or separate base-performance candidate in this repository.

These identifiers describe the worked example. Other VE, L98 and E38 applications can have different hardware, calibration segments, scaling and transmission-state logic.

## Tools Required

### Hardware

- **Tactrix OpenPort 2.0 J2534 interface** — [AliExpress OpenPort 2.0 marketplace search](https://www.aliexpress.com/w/wholesale-openport-2.0.html) · [Tactrix official product information](https://www.tactrix.com/index.php?option=com_virtuemart&page=shop.product_details&product_id=17). The AliExpress URL is a marketplace search page; it does not verify any particular seller or device.
- **USB data cable** — USB-A to Mini-USB connection from the OpenPort to the Windows PC. The OpenPort connects to the vehicle's OBD-II diagnostic connector.
- **Windows PC** — the recorded project environment is Windows 11 64-bit.

### OBD connection arrangement

The project uses the **Jaycar OBD-II Splitter Cable, Cat. No. LA9055** as a modified breakout lead for the OpenPort 2.0 connection. **Jaycar OBD-II Splitter Cable, Cat. No. LA9055** — [Jaycar product page](https://www.jaycar.com.au/obd-ii-splitter-cable-30cm-plug-to-2-x-sockets/p/LA9055). This is the 30 cm, one-male-to-two-female OBD-II splitter shown in the reference photo; Jaycar specifies 20 AWG conductors. The splitter is used to separate the other OBD wiring from the OpenPort connection.

![Close-up of the modified Jaycar OBD-II splitter wiring](docs/images/jaycar-obd-splitter-modified.jpg)

*Reference photograph: the actual modified splitter wiring. This is a close-up of the wire side, not a numbered OBD connector pinout.*

### Why the splitter wires are modified

The E38 in this VE uses **high-speed GMLAN/CAN** for diagnostic communication. The OpenPort connection needs the following OBD-II circuits:

| OBD-II pin | Circuit | What it does |
|---|---|---|
| 4 | Chassis ground | Ground reference for the diagnostic interface. |
| 5 | Signal ground | Signal ground reference. |
| 6 | CAN High | Positive/dominant side of the differential CAN data pair. |
| 14 | CAN Low | Negative side of the differential CAN data pair. |
| 16 | Battery +12 V | Vehicle supply for the OpenPort interface. |

The other populated OBD-II positions can serve different diagnostic networks or vehicle-specific functions. Common examples include pin 2 (J1850 bus +), pin 10 (J1850 bus −), pin 7 (K-line) and pin 15 (L-line). Other positions may be manufacturer-specific.

Those other circuits are not needed for this E38 CAN connection. The splitter modification isolates them from the **OpenPort branch**, leaving the required power, grounds and CAN pair available. It does not remove those circuits from the vehicle itself; it separates the OpenPort from them on the modified splitter branch.

This is why the splitter is used rather than simply plugging the OpenPort into an unmodified shared diagnostic lead: it provides a dedicated, limited connection for the E38 communication path. The modification is an electrical isolation arrangement, not a change to the vehicle's CAN wiring or a CAN termination modification.

The reported no-crank behaviour was observed with the OpenPort connected and normal cranking returned after it was unplugged. That observation explains why this isolated arrangement was adopted, but it does not by itself identify which unused circuit or interface behaviour caused the original no-crank condition.

For someone assembling the arrangement:

1. Obtain an OBD-II splitter with a vehicle-side male plug and the splitter's female diagnostic connection(s).
2. Identify the vehicle-side plug and the branch that will be used for the OpenPort. Do this with the splitter disconnected from both the vehicle and the OpenPort.
3. Use the photograph above as the visual reference for the modified wire arrangement. It shows the physical wire terminations used in this setup; it is not a wire-colour chart.
4. Identify each conductor by its OBD connector cavity/pin number using the connector's numbered face and a continuity test. Do not identify a circuit from insulation colour alone.
5. The other OBD conductors are removed from the splitter arrangement so they are not carried through to the OpenPort branch. Preserve the conductors shown retained in the reference arrangement. The photograph does not provide enough information to assign every visible wire to a pin number, so no pin-by-pin cut list is claimed here.
6. Connect the splitter's vehicle-side plug to the vehicle OBD-II socket, then connect the OpenPort 2.0 to the intended female diagnostic connection.

With the OpenPort plugged in, the vehicle did not crank. After the OpenPort was unplugged, the vehicle cranked normally again. This is the observed behaviour of the documented arrangement; it does not establish the electrical cause.

### Software

- **OpenPort J2534 driver** — [openport-j2534 project and installation details](https://github.com/bisak/openport-j2534) · [releases](https://github.com/bisak/openport-j2534/releases) · [Tactrix official driver/J2534 download page](https://www.tactrix.com/index.php?option=com_content&view=category&layout=blog&id=38&Itemid=61). The project host was tested with openport-j2534 0.5.0.
- **PowerPCM_Flasher 0.0.6** — [original author release thread](https://pcmhacking.net/forums/viewtopic.php?t=6666). This is the project's E38 calibration-area write application; its write scope is limited to the calibration area. See the [step-by-step PowerPCM guide](docs/POWERPCM-FLASHING-GUIDE.md).
- **PCM Hammer and PCM Logger** — [official project](https://github.com/PcmHammer/PcmHammer) · [releases](https://github.com/PcmHammer/PcmHammer/releases). Used for supported E38 diagnostics, DTC handling, reading and logging. The reviewed upstream capability table lists E38 segment write as unsupported.
- **TunerPro** — [official downloads](https://www.tunerpro.net/downloads.html) · [release archive](https://www.tunerpro.net/downloads-archive.html). Used for offline calibration viewing and editing with a matching XDF.
- **GM E38 OSID 12624402 XDF** — [LSxHunter OSID 12624402 definition page](https://lsxhunter.com/library/e38/12624402/) · [direct XDF download](https://lsxhunter.com/p12/E38_12624402_experimental.xdf). LSxHunter identifies the published file as an experimental GPLv3 definition for OSID 12624402. The project's locally adopted definition is stored separately outside this repository; no XDF payload is distributed here.

The [Windows toolchain reference](docs/WINDOWS-SETUP.md) records the project software environment and interface details. The [flashing tools reference](docs/FLASHING-TOOLS.md) records each application's role.

## Reference documents

- [Start here](docs/START-HERE.md) — controller, calibration and table terminology.
- [Windows toolchain reference](docs/WINDOWS-SETUP.md) — recorded Windows, J2534 and tuning-software environment.
- [Ghost-cam fundamentals](docs/GHOST-CAM-FUNDAMENTALS.md) — idle spark feedback and E38 table definitions.
- [Validation and evidence types](docs/VALIDATION-WORKFLOW.md) — distinctions between file integrity, ECU readback and vehicle observations.
- [Flashing tools](docs/FLASHING-TOOLS.md) — PowerPCM_Flasher and PCM Hammer roles.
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
