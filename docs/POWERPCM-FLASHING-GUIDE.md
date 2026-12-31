# PowerPCM_Flasher 0.0.0.6 — E38 calibration-only write guide

PowerPCM_Flasher 0.0.6 is used with the **Tactrix OpenPort 2.0 USB/J2534 adapter** on the 2008 Holden VE SS L98 manual / GM E38 / OSID 12624402.

The application reads a full 2 MiB E38 image and writes the 256 KiB calibration area.

## 1. Write scope

PowerPCM_Flasher reads a complete 2 MiB E38 image and writes the calibration area only.

| Item | Value |
|---|---|
| Full image size | 2,097,152 bytes (2 MiB) |
| Target OSID | 12624402 |
| Calibration start | `0x1C0000` |
| Calibration length | `0x40000` (262,144 bytes / 256 KiB) |
| Calibration end | `0x200000` (exclusive) |
| OS write | Not supported by the E38 kernel |
| EEPROM write | Not supported by the E38 kernel |

The write operation erases and rewrites the calibration area. It is not a per-table patch. The input file loaded into the application must be the complete 2 MiB image, not a 256 KiB extracted calibration segment.

The original author describes version 0.0.0.6 as supporting full E38 reads and calibration-only writes. The author’s operating sequence is: select the interface from the drop-down, connect, allow the flashloader to load and execute, then read or write. The author explicitly states that a write requires a full 2 MiB binary to have been loaded first, and that the application is disconnected after a read or write.

Sources:
- [Original PowerPCM_Flasher release thread and author instructions](https://pcmhacking.net/forums/viewtopic.php?t=6666)
- [E38 calibration-only scope clarification](https://pcmhacking.net/forums/viewtopic.php?start=270&t=6666)

## 2. Tactrix OpenPort 2.0 interface and PowerPCM application

The project uses a **Tactrix OpenPort 2.0** USB adapter with the 32-bit J2534 DLL. PowerPCM_Flasher is a 32-bit application.

- [Tactrix OpenPort 2.0 product information](https://www.tactrix.com/index.php?option=com_virtuemart&page=shop.product_details&product_id=17)
- [Official OpenPort 2.0 Windows driver and J2534 DLL download](https://www.tactrix.com/index.php?option=com_content&view=category&layout=blog&id=38&Itemid=61)
- [OpenPort J2534 driver project](https://github.com/bisak/openport-j2534)
- [OpenPort J2534 driver releases](https://github.com/bisak/openport-j2534/releases)

The project copy reviewed was **PowerPCM_Flasher 0.0.0.6**, a 32-bit x86 Windows application.

The project OpenPort J2534 installation has these details:

| Item | Project host value |
|---|---|
| Interface | Tactrix OpenPort 2.0 |
| J2534 package | `openport-j2534` 0.5.0 |
| J2534 API registration | 04.04 |
| 32-bit library | `C:\Program Files\openport-j2534-0.5.0\openport-x86.dll` |
| 32-bit library SHA-256 | `8322D0F3091595DA189DD22699B13E3410C0EF76725EB87211A9406B78A96640` |
| Adapter firmware observed during adapter-only test | 1.17.4877 |

The PowerPCM executable is x86, so its J2534 path is the 32-bit provider. The host inspection found both x86 and x64 OpenPort registrations. The x64 library is not the matching architecture for this executable.

The host’s OpenPort 2.0 completed `PassThruOpen`, `PassThruReadVersion` and `PassThruClose` during an adapter-only test. That test did not connect PowerPCM_Flasher to the vehicle ECU.

The PowerPCM executable uses dynamic J2534 loading. The author’s version 0.0.5 update moved the DLL path setting into the Settings menu. The exact J2534 selector caption in the 0.0.6 UI is not established in the available screenshots.

The project records a successful full-image read by PowerPCM_Flasher 0.0.6 from the target 2008 VE SS / E38 on 24 December 2026. The returned image was 2,097,152 bytes with SHA-256 `14E001C4C827609C72D2E44B33B72E29B8EF2C7BB75372F1517C92797AE4BA6D`. All six E38 segment checksum/CVN pairs passed independent recalculation.

## 2A. Jaycar OBD-II splitter arrangement

The project uses the **Jaycar OBD-II Splitter Cable, Cat. No. LA9055** as a modified breakout lead for the OpenPort 2.0 connection. **Jaycar OBD-II Splitter Cable, Cat. No. LA9055** — [Jaycar product page](https://www.jaycar.com.au/obd-ii-splitter-cable-30cm-plug-to-2-x-sockets/p/LA9055). This is the 30 cm, one-male-to-two-female OBD-II splitter shown in the reference photo; Jaycar specifies 20 AWG conductors. The splitter separates the other OBD wiring from the OpenPort connection.

![Close-up of the modified Jaycar OBD-II splitter wiring](images/jaycar-obd-splitter-modified.jpg)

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

1. Obtain an OBD-II splitter with a vehicle-side male plug and the splitter's female diagnostic connection(s).
2. Identify the vehicle-side plug and the branch that will be used for the OpenPort. Keep the splitter disconnected from both the vehicle and the OpenPort while identifying the wiring.
3. Use the photograph as the visual reference for the modified wire arrangement. It shows the physical wire terminations used in this setup; it is not a wire-colour chart.
4. Identify each conductor by its OBD connector cavity/pin number using the connector's numbered face and a continuity test. Do not identify a circuit from insulation colour alone.
5. The other OBD conductors are removed from the splitter arrangement so they are not carried through to the OpenPort branch. Preserve the conductors shown retained in the reference arrangement. The photograph does not provide enough information to assign every visible wire to a pin number, so this guide does not claim a pin-by-pin cut list.
6. Connect the splitter's vehicle-side plug to the vehicle OBD-II socket, then connect the OpenPort 2.0 to the intended female diagnostic connection.

With the OpenPort plugged in, the vehicle did not crank. After the OpenPort was unplugged, the vehicle cranked normally again. This is the observed behaviour of the documented arrangement; it does not establish the electrical cause.

## 3. Read the ECU before writing

1. Connect the OpenPort 2.0 to the PC and vehicle diagnostic connector.
2. Start `PowerPCM_Flasher_0006.exe`.
3. Select the **Tactrix OpenPort 2.0 J2534** interface from the interface/tool drop-down.
4. Select **Connect**.
5. The application establishes the ECU connection and sends/executes its RAM flashloader. This is the connection sequence described by the original author.
6. Select the application’s **Read** operation.
7. Allow the full 2 MiB read to complete.
8. Save the returned image as the pre-write read using the application’s File controls.
9. Select **Disconnect** after the read has completed.

The original author reports approximately two minutes for the full 2 MiB read. This is the author’s published approximate duration, not a guaranteed completion time.


## 4. Prepare the candidate BIN

1. Use the full 2 MiB pre-write read from Step 3 as the source.
2. Make a separate copy and edit the calibration tables in that copy using the OSID 12624402 XDF.
3. Export the complete 2 MiB image. PowerPCM expects the full image, not an extracted 256 KiB segment.
4. The candidate must retain OSID `12624402` at offset `0x1000E`. Calibration data occupies `0x1C0000–0x1FFFFF`.

The adopted OSID 12624402 XDF contains 589 table definitions and 435 constant definitions, all within the PowerPCM calibration write window.

## 5. Load and write the calibration

1. Open PowerPCM_Flasher 0.0.6.
2. Select **File → Load** and choose the intended full 2 MiB candidate.
3. Select **File → Check**.
4. Confirm the File panel identifies a 2 MiB image and OSID 12624402, and displays the six segment CVN/SUM values. In the recorded project file check, all six pairs matched the independent calculation.
5. Confirm the loaded file is the intended candidate by its filename, 2,097,152-byte size and recorded SHA-256.
6. Select the **Tactrix OpenPort 2.0 J2534** interface from the interface/tool drop-down.
7. Select **Connect**. The application establishes communication and loads/executes its RAM flashloader.
8. Select **Write** after the full candidate image has been loaded. The author states that Write is available only when a full 2 MiB binary is loaded.
9. The E38 kernel erases and rewrites the calibration area at `0x1C0000–0x1FFFFF`. The OS and EEPROM are outside the write scope.
10. Record the application’s completion or error message.
11. Select **Disconnect** after the write operation has finished.

The File → Check operation and the ECU write operation are separate. File → Check inspects the loaded image; it does not connect to or program the ECU.

The original author lists file-structure checks, checksum handling and CVN correction as implemented in the tool. The project’s static review did not independently validate these functions against OSID 12624402. The independent project checksum/CVN validation and the post-write readback comparison are separate verification records.

## 6. Read back and compare

1. Connect again using the Tactrix OpenPort 2.0 J2534 interface.
2. Select **Read**, save the new full 2 MiB image as the post-write readback, then select **Disconnect**.
3. Compare the readback calibration area `0x1C0000–0x1FFFFF` with the candidate.
4. Compare the bytes outside that area with the pre-write read.
5. Confirm OSID `12624402` and the six E38 segment checksum/CVN pairs.

The calibration-area comparison confirms whether the intended payload is present. The comparison outside the write area shows whether the remaining image data was preserved.

## 7. Project-specific notes

PowerPCM_Flasher 0.0.6 has successfully completed a full 2 MiB read from this vehicle. Its offline **File → Load / File → Check** operation has also matched an independent checksum calculation for an OSID 12624402 candidate.

The available post-write readback record does not identify PowerPCM_Flasher as the writer, so a PowerPCM calibration write on this exact vehicle is not recorded as verified.

## 8. Application notes

The original release documentation does not specify an ignition-switch sequence or numeric vehicle supply-voltage target.

## 9. Tool roles

| Application | Role in this project |
|---|---|
| PowerPCM_Flasher 0.0.0.6 | E38 full-image read and calibration-area-only write. |
| PCM Hammer | Separate GM PCM diagnostic, reading and logging application. The reviewed upstream capability table lists E38 segment write as unsupported. |
| PCM Logger | Separate logging application. |

