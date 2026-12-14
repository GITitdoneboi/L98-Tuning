# Ghost-cam research: offline follow-up

14 December 2026. Image: Holden E38 OS 12624402. This is an offline research report, not a calibration, vehicle-session plan, or flash recommendation.

## Bottom line

The previously identified nine-point multiplier is controlled by a **temperature-like processed signal**, with stronger evidence that it is coolant-related. Its physical label is still inferred, not proven. The original idle-research XDF was not changed.

Live data is **not required** for further static code tracing. Reliable live data would be necessary to establish actual operating-state activation and correlate ECU behavior with this vehicle, but ordinary RPM and spark readings alone cannot identify the selector or isolate the correction.

The existing logger already includes the desired-idle candidate in its profile. Do **not** rely on it or enable additional speculative identifiers: the shipped parser mishandles a pending response, can accept a short payload, and writes local clock time with a misleading `Z` suffix. Its E38 service-0x22 identifiers and scaling have not been independently verified. These issues must be addressed and tested offline before considering any future vehicle operation.

## Multiplier input and conditions

**Observed from the saved image.**

- `0x171828-0x171838` reads signed RAM `0x3FCBDA` and normalizes it over raw -5120 through 15360. For interior inputs, helper `0x13C8C` calculates the 16-bit normalized fraction using a denominator of 20480; values at or below the lower bound map to zero, while values at or above the upper bound map to 65535.
- The candidate header at `0x1F9B4C` is `0x0009`; the nine unsigned big-endian cells start at `0x1F9B4E`. Lookup `0x14A20` divides the normalized range into eight intervals. Raw input breakpoints are nominally -5120, -2560, 0, 2560, 5120, 7680, 10240, 12800 and 15360. The upper endpoint is nominal: the normalized input saturates at 65535, not 65536.
- `0x17184C` reads the existing alternate overspeed curve; `0x171864` reads the candidate; `0x171868-0x171874` multiplies them with a 15-bit shift and stores the result. Thus the candidate is a factor, with raw / 32768 supported by the operation, not a separate spark-angle correction.
- Before this path, `0x1717C8-0x1717F4` bypasses to zero when RAM byte `0x3FC952` is nonzero and RAM word `0x3FE376` equals 4. Otherwise, `0x1717FC-0x171814` requires RAM word `0x3FD1B6` to be zero and signed RAM `0x3FE164` to be positive; failure takes the other correction path. Do not equate `0x3FD1B6` with the separately documented A/B selector `0x3FD1BA`.
- `0x10A6DC-0x10A6F8` calculates and stores `0x3FE164` using helper `0x13DD8`, which performs saturating first operand minus second. The operands are RAM speed signal `0x241790` and RAM `0x3FE160`; earlier research interprets these as measured and target speed, respectively. Initialization at `0x10A8D4-0x10A8E4` also sets the result to zero. This supports a speed-excess interpretation but does not independently establish every upstream target condition.
- Direct stores to `0x3FCBDA` were located at `0x097D14` and `0x098054` in a bounded aligned-instruction scan of the OS code region. The writer selects or holds RAM `0x3FCBE0`: depending on flags it can take `0x240E80` or `0x3FE066`, and can also update/clamp a retained value. At `0x0980E4-0x0981C4`, a separate path reads a value via `0x37100`, processes it through calibration lookups and stores `0x240E80`. At `0x0A3324-0x0A3344`, `0x3FE066` is selected from other RAM or calibration data. This is a conditioned/selected signal, not necessarily a direct sensor reading in every state. The scan does not rule out indirect writes.

**Inference, not a validated physical label.** The same `0x3FCBDA` value feeds the X axis of the same-OS XDF item “Spark correction vs coolant temperature” via `0x171544-0x17157C`; the normalized raw bounds -2560 to 17920 match that item's -20 to 140 degree-C labels if divided by 128. [UniversalPatcher's E38 search rules](https://github.com/joukoy/UniversalPatcher/blob/master/XML/TableSeek-e38.xml) independently describe a generic coolant-spark pattern and that same -20 to 140 axis. This is consistent corroboration, not an independently proven same-OS label or proof of the underlying sensor's source. On that assumption only, the candidate's nominal raw axis would correspond to -40 through 120 C in 20 C steps. Do not label it verified coolant temperature or infer actual coolant from its raw value without further evidence.

**Reference boundary.** The available same-OS [LSxHunter map](https://lsxhunter.com/p12/12624402_map.csv) does not identify this multiplier. The public UniversalPatcher rule is generic and the two local reads are identical copies, not independent calibrations. A bounded public-code search for OS 12624402 yielded no independent, relevant multiplier definition. No second verified same-OS reference or independent disassembler review was found; do not treat the absence of a match as proof none exists.

## Logger investigation

The existing `Holden-Idle.LogProfile` requests `DesiredIdleSpeed` with the local definition `0x1192`, one byte, X * 12.5 RPM, along with RPM, ignition timing, coolant and vehicle speed. Neither saved idle CSV includes a desired-idle column. The startup path creates the output header from the columns left in the logging session, and the CAN logger removes parameters it classifies as refused (`work\src\PcmLibrary\Logging\GmlanPollingLogger.cs:40-99`; `work\src\PcmLibrary\Logging\Logger.cs:274-320`; `outputs\Holden-PCM-Logger\Source\MainForm.LoggingThread.cs:365-390`). A removal or a different selection are possible; **the existing files do not establish which happened**, because no corresponding raw responses or debug log were found.

### Confirmed offline on the shipped DLL

The following tests called the shipped `outputs\Holden-PCM-Logger\pcmlibrary.dll` directly with fabricated in-memory inputs; no device or vehicle was accessed.

1. A response `7F 22 78` was classified as `Refused`. In the library, `0x78` is named response-pending; treating it as permanent refusal can remove a candidate column. A genuine refusal remains possible, so this test does not prove why the historical desired-idle column disappeared. `Gmlan.cs:571-579` and `GmlanPollingLogger.cs:62-75` show the path. **Correction to the old START-HERE guidance:** a “refused” message from this build alone does not establish that the PID is unavailable.
2. A purported positive `62 00 0C 01`, containing only one data byte for the two-byte RPM definition, was classified as `Success`. `GmlanPollingLogger.cs:114-140` copies up to the supplied length into a zero-initialized buffer and advances by the declared width. A short RPM reply can therefore be zero-padded and decoded as a value; the old logs contain no raw frames to determine whether this occurred.
3. An in-memory `LogFileWriter` row printed local clock `17:10:14Z` while the host's actual local offset was `+10:30`. `LogFileWriter.cs:43,58-60` formats `DateTime.Now` using `\"u\"` without converting it to UTC. The trailing Z must not be interpreted as genuine UTC. Clock and elapsed values are stamped on the writer thread **after** the row is queued (`MainForm.LoggingThread.cs:468-487,849-883`), not at each individual ECU response.

The two existing CSVs have median row spacing about 25 ms. In the 16:48 file the first 820 RPM rows are zero, and in the 15:13 file all RPM, ignition, coolant and vehicle-speed values remain unchanged over 1,225 rows. These are observations only: neither repeated values nor their regular timestamps prove stale data, polling rate at the ECU, or engine state. CAN polling requests the selected parameters sequentially; one row is not a simultaneous sensor snapshot, and writer-queue delay is not recorded. No raw request/response timestamps or sample-freshness indicator are present.

### Protocol and E38 compatibility limits

The logger's CAN path sends GMLAN service `0x22` with a two-byte identifier (`Gmlan.cs:561-565`), not standard OBD service `0x01`. Public [OBD-II PID documentation](https://en.wikipedia.org/wiki/OBD-II_PIDs) describes service 01 and its standard parameter formulas; matching numbers or formulas alone do **not** prove equivalent E38 service-22 identifiers, response widths or units. The existing readings and profile labels are not a raw protocol trace or independent validation.

The shipped build exposes only engine speed, ignition timing, desired idle, coolant and vehicle speed in its current filtered picker (`work\buildlog.ps1:11-12`). The saved profile already requests all five. Its source explicitly does not support CAN RAM-address parameters (`GmlanPollingLogger.cs:48-59`). No defensible PID, scaling or response format was established for the internal selector, processed error, correction output, coolant-like internal signal, transmission/neutral or clutch state. The A/C-clutch feedback entry is not a transmission clutch signal.

## What live evidence would and would not establish

| Signal | Role | Current support and limits |
|---|---|---|
| ECU operating-state/selector and idle-spark path or correction output | Needed to establish which branch or correction actually runs. | No verified E38 identifier, scaling or safe existing CAN RAM reader was found; do not invent one. |
| Actual and desired idle speed, with individual response times | Needed to compare measured and commanded behavior; still insufficient alone to prove a particular correction table. | RPM and desired-idle entries exist, but E38 service-22 identity, payload and scaling are unverified. Desired idle is absent from both saved logs. |
| Coolant temperature, reported ignition timing, vehicle speed | Useful context and consistency checks, not proof of the internal selector or processed temperature. | Existing entries and logged numbers exist, but their E38 service-22 semantics and historical data freshness remain unverified. |
| Clutch, neutral and gear | Useful to relate operator observations to selector behavior. | No verified electrical state IDs in this build. Human markers are observations, not proof of the ECU's state, and the existing markers precede the first nonzero logged RPM. |

No new channels or profile were enabled: there are no independently verified E38 service-22 definitions for the missing research signals, and changing the logger would not by itself establish their meanings. An offline-only follow-up produced the separate `Holden-PCM-Logger-Offline-Fixes-v1` package. Synthetic tests cover pending-response handling, rejecting short responses and UTC labeling; per-response timestamps and freshness are still not available. The retained original idle profile requests the unverified `0x1192` candidate. A reliable ECU-specific reference or existing trustworthy raw capture is still needed; neither was available here.

If a later, separately approved vehicle session becomes appropriate, first agree a safe stationary capture with the owner and an independent qualified observer; preserve diagnostic request/response evidence, timing and manual observations, and stop on unexpected behavior. Identifying a device already initiates ECU identification, and logging actively polls the ECU; neither is authorized by this offline task. Do not treat a later generic timing trace as proof of the multiplier, selector or a safe tuning value.

## Provenance and preservation

- Both original 2 MiB images have SHA-256 `D7BB0384A75EC1A38800E5968833D35EDC42E7BDFDCB4E9AA17D6CC9F25E833C`. Static instruction offsets above use the existing analysis's file-to-code mapping. Capstone decoding and bounded reference searches do not establish live execution or exclude indirect references.
- Local evidence is under `2026-12-14\che\outputs`: the two reads, research XDFs, `Idle-validation-v2.md`, logger profiles, logs, shipped DLL and modified UI source. Library source cited above is under `2026-12-14\che\work\src`. The shipped and staging `pcmlibrary.dll` hashes match; source-to-binary reproducibility was not independently established for every library method, so the two parser cases and writer behavior were also verified directly against the shipped DLL.
- No original file, definition, logger binary, calibration binary, safety or emissions setting was modified. No vehicle tool was executed and no device or vehicle was contacted. This report and the separately versioned logger package are workspace additions.
