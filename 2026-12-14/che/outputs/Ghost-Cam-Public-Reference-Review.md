# E38 ghost-cam logging: public reference review

14 December 2026. Scope: offline research for Holden E38 OS 12624402. This is not a validated PID list or a vehicle-session authorization. Prior local static analysis and limitations are in `Ghost-Cam-Offline-Follow-up.md`.

## Result

No public source examined independently validates desired-idle `0x1192`, an idle-spark selector or correction, or the processed coolant-like variable as a service-`0x22` signal on OS 12624402. Do not add or enable a definition on this evidence. A public mode-22 example and independently published broadcast definitions offer useful **leads**, not confirmation for this car or proof of the particular idle-spark branch.

## Source evidence and boundaries

### Desired idle

The [PcmHammer source at commit a8c8d9c](https://github.com/PcmHammer/PcmHammer/blob/a8c8d9cbadd9eb3e7c4aabdcdaa3302bcf56ebd6/Apps/UI/WindowsForms/PcmLogger/Parameters.Standard.xml#L990-L999) defines `0x1192` as unsigned one byte multiplied by 12.5 RPM and labels its OS applicability as `all`. This is the same source lineage as the local logger, **not an independent E38 test**. The all-OS tag is a configuration declaration, not proof of ECU support.

An [independently published P59 reverse-engineering project](https://github.com/LegacyNsfw/12587603/blob/5a563297204add19d43f8e371ffd90aacf900357/Resources/12587603-2004-Corvette-M6.bin.pids.idc#L75) labels a `0x1192` handler as desired idle. Its [author describes](https://github.com/LegacyNsfw/12587603/tree/5a563297204add19d43f8e371ffd90aacf900357) a P59 OS 12587603 and generated labels from PID numbers, firmware pointers and an XDF. This supports a **cross-platform hypothesis**, not independent provenance for the label or an E38 measurement. It does not by itself establish the E38 request, its payload width, scaling, response or OS applicability. P59 instruction addresses must not be transplanted to E38.

The old Holden CSVs lack desired idle. No historical raw request/response was found, so neither refusal nor nonselection is established. The prior shipped logger's pending-response defect is a possible cause, not a diagnosis of the old session.

### Mode-22 context channels: stronger, but not same-OS proof

[tmkdev's mode-22 DBC](https://github.com/tmkdev/canbus_dbc/blob/e5c54cdc7f4d63aba85812f32928c5b2afcbbe5e/m22_obd.dbc) associates two-byte identifiers `0005`, `000C`, `000D`, and `000E` with coolant, RPM, vehicle speed and timing respectively; it describes one, two, one and one data bytes and conversions of raw minus 40 C, raw divided by 4 RPM, raw km/h and raw divided by 2 minus 64 degrees. The repository says this DBC was adapted from an OBD DBC for mode 22, so matching standard OBD formulas are not independent validation of their E38 meaning.

The [published example response capture](https://github.com/tmkdev/canbus_dbc/blob/e5c54cdc7f4d63aba85812f32928c5b2afcbbe5e/tests/OBD2_m22.asc) contains positive `0x62` examples for `0005`, `000C` and `000D`, with the payload widths described above. For one RPM example, those bytes decode to 1084 RPM using the DBC formula. The sample contains no `000E` or `1192` response. Its file does not identify an ECU, OS, corresponding requests, or whether the data was synthesized; a repository [README](https://github.com/tmkdev/canbus_dbc/blob/e5c54cdc7f4d63aba85812f32928c5b2afcbbe5e/README.md) reports a different broadcast DBC tested on a 2009 CTS-V, not that this specific mode-22 capture came from that vehicle. Therefore the capture demonstrates the published example's response format, not a verified E38 12624402 decoding. RPM and coolant are contextual measurements, not the selected, conditioned internal variable.

### Idle state and other broadcast candidates

[l77rodeo's E38/T43 broadcast notes](https://github.com/l77rodeo/gmlan/blob/b24a9b4a7a0365fa54eecf55e0c58e72c5bf12d9/README.md) associate an engine-idle-active label with arbitration ID `0x0C9`; no bit position, source log, specific OS or validation method is given for that label. They separately list clutch-related information in `0x1F5`, without mapping its bits.

[tmkdev's broadcast DBC](https://github.com/tmkdev/canbus_dbc/blob/e5c54cdc7f4d63aba85812f32928c5b2afcbbe5e/gm_global_a_hs.dbc) declares standard-ID decimal 201 (`0x0C9`) with a seven-byte payload; its candidate idle-active flag is payload byte 0 bit 2 and its RPM field is two big-endian bytes at offsets 1 and 2, multiplied by 0.25. It also labels an eight-byte `0x4C1` coolant signal at byte 2 with raw minus 40 C. Its author reports testing the broadcast DBC on a 2009 CTS-V, but does not state the ECU OS, validation procedure for each field, or applicability to the Holden. Independence of the two authors' underlying sources is not established.

A [third-party DBC for a 2007 Chevrolet Express](https://github.com/pddenhar/gm_dbc/blob/1f5a3e3d8e08ce8abb97cae1710b3f970709c131/GM%20HS-CAN.dbc) describes corresponding idle and coolant fields, but its README says 11-bit IDs while the DBC stores the high-bit extended-ID flag for those messages. Per [DBC ID encoding documentation](https://www.csselectronics.com/pages/can-dbc-file-database-intro), the 32-bit flagged `0x800000C9` entry represents an extended frame, not the standard frame `0x0C9`. The DBC declares an eight-byte idle-status message versus tmkdev's seven. This unresolved conflict prevents treating those definitions as interchangeable or importing them as validated frames.

An idle-active broadcast, even if verified on this Holden, would be contextual: no evidence ties it to RAM `0x3FD1B6`, the separate A/B selector `0x3FD1BA`, or the candidate spark correction. Similarly, a reported coolant broadcast cannot establish that the internal selected/conditioned RAM `0x3FCBDA` equals direct coolant. The original logger polls service `0x22`; it does not decode these broadcast signals.

## Evidence needed next

1. Locate a lawful manufacturer or independently reviewed E38 OS 12624402 diagnostic definition or same-OS diagnostic dispatch analysis binding each signal to a service, identifier, payload width and conversion. For `0x1192`, also establish its exact relationship to the ECU's requested idle. A same-OS raw positive response with known request, ECU identity and independent reference value would corroborate behavior but would not alone identify the idle-spark branch.
2. Obtain independent static review tracing the OS's diagnostic handler and its output back to the already identified internal RAM, including scaling and gating; do not assume RAM addresses themselves are readable diagnostic IDs. A verified ECU-specific broadcast specification or pre-existing trustworthy raw frame capture could assess the idle-state lead, including standard versus extended frame format and DLC.
3. Demonstrating actual activation in this vehicle needs reliable time-aligned internal selector/correction evidence, or an equivalently defensible observation method; external RPM and ignition timing alone cannot isolate it. Further static work does not require live data. Any future device selection initiates identification, and logging actively polls; both require fresh separate approval. A passive-capture concept is not authorization to attach hardware.

## Search and licensing limits

The bounded search covered the local profile and reports, GitHub indexed identifier searches, public GMLAN repositories, the two cited broadcast DBCs, the cited mode-22 example, and the previous same-OS map and generic UniversalPatcher rule. No complete public diagnostic catalogue or authoritative GM E38 service document was found in that search; absence from it does not prove a definition does not exist. General search-engine results were obstructed or irrelevant, so this is not an exhaustive web search.

The tmkdev repository declares GPL-3.0; the pddenhar repository's `LICENSE.md` declares CC BY-NC-SA 4.0; the l77rodeo notes and P59 project had no license identified in the inspected repository metadata. Public accessibility does not establish unrestricted reuse or independence of underlying signal sources. This report links to sources and summarizes factual claims; no external DBC, proprietary documentation, calibration data or code was incorporated into the logger.

No vehicle tools were run, no device or vehicle was contacted, and no existing logger, definition or calibration was modified during this review.
