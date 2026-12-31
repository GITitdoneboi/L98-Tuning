# Windows ECU toolchain reference

This page records the software and interface configuration associated with the L98 / GM E38 project. It is a factual environment reference, not an installation procedure.

## Project platform

| Item | Recorded configuration |
|---|---|
| Operating system | Windows 11 x64 |
| Vehicle example | 2008 Holden VE SS L98 manual |
| Controller | GM E38 |
| OSID | 12624402 |
| Diagnostic/programming interface | Tactrix OpenPort 2.0 J2534 |
| J2534 driver package inspected | openport-j2534 0.5.0 |
| J2534 API registration | 04.04, x86 and x64 |

## OpenPort 2.0 interface

The project uses a **Tactrix OpenPort 2.0 J2534** USB adapter. Purchase and manufacturer references:

- [AliExpress OpenPort 2.0 marketplace search](https://www.aliexpress.com/w/wholesale-openport-2.0.html) — marketplace search results, not an endorsement or verification of a particular seller or device.
- [Tactrix official OpenPort 2.0 product information](https://www.tactrix.com/index.php?option=com_virtuemart&page=shop.product_details&product_id=17).

The project host inspection recorded these USB and J2534 properties:

| Item | Observed value |
|---|---|
| Windows device | USB Serial Device (COM3) |
| USB hardware ID | USB\\VID_0403&PID_CC4D |
| USB driver | Microsoft usbser.inf |
| J2534 x86 library | openport-x86.dll |
| J2534 x64 library | openport-x64.dll |
| J2534 API | 04.04 |
| Adapter firmware in the adapter-only test | 1.17.4877 |

The 32-bit J2534 library completed PassThruOpen, PassThruReadVersion and PassThruClose during the recorded adapter-only test. No ECU or vehicle communication occurred during that test.

The driver's upstream project and release archive are:
- [OpenPort J2534 driver project](https://github.com/bisak/openport-j2534)
- [OpenPort J2534 driver releases](https://github.com/bisak/openport-j2534/releases)
- [Official Tactrix OpenPort 2.0 driver and J2534 DLL download](https://www.tactrix.com/index.php?option=com_content&view=category&layout=blog&id=38&Itemid=61)

## PowerPCM_Flasher 0.0.0.6

The project’s programming sequence is documented in the [step-by-step PowerPCM E38 flashing guide](POWERPCM-FLASHING-GUIDE.md). PowerPCM_Flasher 0.0.6 is the E38 calibration-only write application used in this project.

| Property | Recorded value |
|---|---|
| Application | PowerPCM_Flasher 0.0.6 |
| Executable architecture | 32-bit x86 |
| Read operation | Full 2 MiB E38 image |
| Write operation | 256 KiB calibration area only |
| Calibration start | 0x1C0000 |
| Calibration length | 0x40000 |
| Calibration end | 0x200000 exclusive |
| OS write | Not supported by the E38 kernel |
| EEPROM write | Not supported |
| Runtime | .NET Framework 2.0 assemblies |
| Native runtime | x86 Microsoft VC80 CRT |
| Interface API | J2534 PassThru |

The inspected project host had .NET Framework 2.0 SP2 registered for x86 and x64 (version 2.0.50727.4927). The supplied x86 executable's embedded manifest requests Microsoft.VC80.CRT version 8.0.50608.0. The host contained an x86 VC80 CRT 8.0.50727.9680 installation and a policy redirect covering the earlier version.

The inspected executable was unsigned according to Authenticode. Static inspection establishes file properties and API references; it does not establish successful communication, OS-specific checksum/CVN handling or a successful write to the target vehicle.

PowerPCM_Flasher references:
- Original author release thread: https://pcmhacking.net/forums/viewtopic.php?t=6666
- Later E38 kernel capability clarification: https://pcmhacking.net/forums/viewtopic.php?start=270&t=6666
- [Project flashing-tool evidence](FLASHING-TOOLS.md)

## PCM Hammer and PCM Logger

PCM Hammer and PCM Logger are separate applications in the PcmHammer project:
- [Official PCM Hammer repository](https://github.com/PcmHammer/PcmHammer)
- [Official PCM Hammer releases](https://github.com/PcmHammer/PcmHammer/releases)

The project uses PCM Hammer for supported E38 diagnostic operations, DTC handling, reading and logging. The reviewed upstream capability table lists E38 logging and reading. E38 segment write and slave write are listed as unsupported.

The PCM Hammer documentation lists .NET Framework 4.6.2 as its minimum runtime. Windows 11 22H2 and later includes .NET Framework 4.8.1 as a later in-place 4.x release.

## TunerPro

TunerPro is used for offline calibration viewing/editing with XDF definition files.

- [Official TunerPro downloads](https://www.tunerpro.net/downloads.html)
- [TunerPro release archive](https://www.tunerpro.net/downloads-archive.html)

The official download page listed TunerPro 6.0.578.0, released 28 December 2026, during the project review. TunerPro standard is listed as free for offline editing. TunerPro RT adds real-time hardware functions.

The worked example uses an LSxHunter XDF for GM E38 OSID 12624402. That XDF contains 1,024 definitions: 589 tables and 435 constants. XDF definitions are separate from the calibration BIN.

## Project calibration files

The worked-example original read is a 2 MiB E38 image with OSID 12624402. The original master and calibration binaries are held outside this repository. The repository contains no calibration BIN/PHZ files or third-party XDF payloads.

The [vehicle profile](../configurations/vehicle-profile.json) records the platform identifiers. The [flashing tools reference](FLASHING-TOOLS.md) records the E38 tool roles and write boundaries.
