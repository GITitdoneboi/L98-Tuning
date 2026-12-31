# E38 flashing and diagnostic tools

This document records the roles and observed capabilities of the tools in the L98 / GM E38 project as at **31 December 2026**.

## Calibration-only flashing

**PowerPCM_Flasher 0.0.0.6 is the only currently available method in this project for writing the E38 calibration area without writing the Operating System or EEPROM.** It is the required tool for this project's configuration-only E38 write operation; it is not an optional alternative to PCM Hammer or PCMflash.

The original author describes the application as an E38/E67 utility with a full-image read and calibration-area-only write:

| Operation | Recorded behaviour |
|---|---|
| Full E38 flash read | Reads the complete 2 MiB image. |
| Calibration write | Erases and rewrites the calibration area only, approximately 256 KiB. |
| OS write | Not supported by the E38 kernel. |
| EEPROM write | Not supported. |
| Boot write | Not supported. |
| Slave controller write | Not supported or established by this utility. |

The calibration write range is:

- Start offset: `0x1C0000`
- Length: `0x40000` (262,144 bytes / 256 KiB)
- End offset: `0x200000` (exclusive)

The later forum maintainer clarification describes the E38 kernel as calibration-only and identifies the OS and EEPROM areas as outside its write range. The calibration operation is a complete calibration-area erase/write, not a partial table patch.

## Project calibration match

The project target is a 2008 Holden VE SS L98 manual with a GM E38 and OSID 12624402.

The adopted OSID 12624402 XDF contains:
- 589 XDFTABLE definitions wholly within `0x1C0000–0x1FFFFF`.
- 435 XDFCONSTANT definitions wholly within the same range.
- 1,024 of 1,024 definitions wholly inside the PowerPCM calibration write window.

This is a structural match between the XDF definition layout and the region described by the utility. The original author does not explicitly certify OSID 12624402. The project's independent review did not establish the utility's OS-specific checksum/CVN behaviour or a successful write to this exact vehicle.

## Application and interface details

| Property | Inspected project copy |
|---|---|
| Application | PowerPCM_Flasher 0.0.0.6 |
| Executable architecture | 32-bit x86 PE GUI |
| Runtime | .NET Framework 2.0 assemblies |
| Native runtime | x86 Microsoft VC80 CRT |
| Interface API | J2534 PassThru loaded dynamically |
| Authenticode | No signature detected on the inspected executable |

The inspected executable contains J2534 API names and dynamic loader calls, and registry paths for 32-bit and 64-bit J2534 providers. This is consistent with runtime discovery of a PassThru library. Static inspection does not establish which provider is selected at runtime or whether a connection succeeds.

The original author release thread identifies J2534 PassThru support and names .NET Framework 2.0 and Visual C++ 2005 runtime dependencies. The supplied executable's embedded manifest requests the x86 Microsoft.VC80.CRT assembly.

## OpenPort 2.0 project environment

The host's OpenPort J2534 registration was inspected in both 32-bit and 64-bit registry views.

| Item | Recorded value |
|---|---|
| Driver package | `openport-j2534` 0.5.0 |
| x86 DLL | `openport-x86.dll` |
| x64 DLL | `openport-x64.dll` |
| J2534 API | 04.04 |
| Adapter firmware in adapter-only test | 1.17.4877 |
| USB device identity | `USB VID_0403 PID_CC4D` |
| Windows USB driver in test | `usbser.inf` |

The 32-bit J2534 library completed `PassThruOpen`, `PassThruReadVersion` and `PassThruClose` during an adapter-only test. That test did not connect to the ECU. A community report describes an OpenPort 2.0 E38 bench-harness read/write; it is not a test of this exact vehicle, ECM and OS.

## PCM Hammer

PCM Hammer is a separate GM PCM read/write/logging project. In this project it is used for supported E38 diagnostic operations, DTC reading/clearing and logging.

The reviewed upstream capability table lists E38 logging and reading support, while E38 segment write and slave write are listed as unsupported. It therefore does not provide the calibration-only write operation used by this project.

## PCMflash

PCMflash is a separate commercial ECU programming product. It is not PowerPCM_Flasher. The project tool inventory contains no configured PCMflash module or verified E38 calibration-only write path.

## Diagnostic trouble codes

PCM Hammer exposes DTC read and clear operations. The project source contains `CreateClearDiagnosticTroubleCodesRequest()` in `Protocol.Misc.cs`. A code-clear request is a diagnostic operation; it does not alter the underlying cause of a DTC.

## Static inspection record

The supplied `PowerPCM_Flasher_0006.zip` was statically inspected without executing its contents.

| Item | Result |
|---|---|
| ZIP size | 35,921 bytes |
| ZIP SHA-256 | `c8af40eacabe73c29265a4fef81360944cea14a8ada9945de133c01bf6d223ea` |
| Member | `PowerPCM_Flasher_0006.exe` |
| Executable size | 98,304 bytes |
| EXE SHA-256 | `d4e77104bf0c28d4cbd9df7969ce7dcf0a22e5075c3b2c274a322ea9b810d152` |
| Architecture | x86 / PE32 |
| Authenticode | No signature detected |
| Archive test | Integrity test passed |

Static file inspection does not demonstrate successful application startup, adapter enumeration, stable CAN communication, correct OS-specific checksum/CVN handling or a completed ECU write. The project record contains no successful PowerPCM calibration-only write on this exact vehicle.

## Sources

- Original PowerPCM_Flasher release thread: https://pcmhacking.net/forums/viewtopic.php?t=6666
- Later E38 kernel capability clarification: https://pcmhacking.net/forums/viewtopic.php?start=270&t=6666
- PCM Hammer project and capability table: https://github.com/PcmHammer/PcmHammer
- OpenPort J2534 driver: https://github.com/bisak/openport-j2534
- Project-specific static review: `E:\\L98 Tuning\\GHOST-CAM-CURRENT\\03_EVIDENCE\\POWERPCM_FLASHER_E38_CALIBRATION_REVIEW_20261224.md`

The calibration-only write role, static executable properties, J2534 host inspection and exact-vehicle operating evidence are separate evidence categories.
