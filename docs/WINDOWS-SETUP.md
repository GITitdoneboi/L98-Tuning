# Windows ECU toolchain reference

Software and interface setup for the L98 / GM E38 project.

## Project platform

| Item | Recorded configuration |
|---|---|
| Operating system | Windows 11 x64 |
| Vehicle example | 2008 Holden VE SS L98 manual |
| Controller | GM E38 |
| OSID | 12624402 |
| Diagnostic/programming interface | Tactrix OpenPort 2.0 J2534 |
| J2534 driver project | openport-j2534 |

## OpenPort 2.0 interface

The project uses a **Tactrix OpenPort 2.0 J2534** USB adapter. Purchase and manufacturer references:

- [AliExpress OpenPort 2.0 marketplace search](https://www.aliexpress.com/w/wholesale-openport-2.0.html)
- [Tactrix official OpenPort 2.0 product information](https://www.tactrix.com/index.php?option=com_virtuemart&page=shop.product_details&product_id=17).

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
