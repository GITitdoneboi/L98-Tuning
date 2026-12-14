# Reference and coverage review

Review date: 2026-12-14. Only public metadata and local, user-provided files were inspected. No user binary or XDF is redistributed in this project.

## Local input coverage

The attached read-only folder `C:\Users\Nate Dogg\Downloads\2026-12-14 (2)\2026-12-14\che\outputs` contains six loose XDFs (experimental plus idle research v1–v5) and four ZIPs with XDF members (`E38-12624402-v3.zip`, `v4.zip`, `v5.zip`, and `e38_12624402.zip`). Each archive member is byte-identical to one of the loose v3, v4, v5, or experimental definitions. The inventory therefore records 10 document occurrences but only six distinct XDF content hashes; the XDF item descriptor-signature count is 130 across the versions. Those are occurrence/signature counts, not counts of semantically verified unique calibrations. V5 has 95 tables and 30 constants. ZIPs were read without extraction; only `.xdf` members up to 20 MiB were indexed, and no archived binaries were imported.

The XDF titles identify OS 12624402; these are successive revisions of one OS-specific definition, not six OSs. The supplied two 2 MiB BINs are byte-identical (SHA-256 `d7bb0384a75ec1a38800e5968833d35edc42e7bdfdcb4e9aa17d6cc9f25e833c`). A repeated image is not cross-OS or independent ground truth. The filename parser now recognizes this OS string when surrounded by underscores; the resulting BIN group remains filename-labeled, not independently authenticated.

The workspace also contains the earlier v1/v2 XDF copies and logger/compiler artifacts. The nearby PcmHammer source package describes support for GM P01/P59 modules; its `Parameters.12587603.xml`, `Parameters.12593358.xml`, `Parameters.Standard.xml`, and `Parameters.RAM.xml` are logger/parameter definitions, not an E38 XDF corpus. Its `Apps/COPYING.txt` says the application code is GPLv3 but separately licenses kernels and excludes third-party boot-library files; none of those kernels or binaries are used here.

No separate, verified cross-OS E38 calibration BIN or XDF was found in the supplied local set. OS and segment assignments in the generated inventory remain source-labeled or unknown. The source image and target image must be explicitly supplied for relocation work.

## Public free/open source checked

- **UniversalPatcher**: [repository](https://github.com/joukoy/UniversalPatcher) declares GPL-3.0. Its [E38 TableSeek XML](https://github.com/joukoy/UniversalPatcher/blob/master/XML/TableSeek-e38.xml) has Git blob SHA-1 `6e4c5153079019cae39aec4d1beacaca017d92ff`, SHA-256 `7c11dcb6457df951e94685391fcc866eb8440b415d29aa058b53f674de286b65`, and 65 table-search rules. The file is included unchanged under `references/` with the upstream GPL text in `references/UniversalPatcher-LICENSE` and `LICENSE`. These are byte-signature/table-shape heuristics; the file does not establish complete OS coverage or ground truth. Entries that require segment scope are not mapped by this MVP without an explicit segment map.
- **PcmHammer**: the [current source repository](https://github.com/PcmHammer/PcmHammer) documents P01/P59 support. Its `Apps/COPYING.txt` distinguishes GPLv3 application code from separately licensed kernels and third-party files. We inspect local documentation and parameter-file headers only; we do not bundle or invoke PcmHammer, its kernels, or its device-facing code.
- **Ghidra**: [source](https://github.com/NationalSecurityAgency/ghidra) is Apache-2.0 and includes a PowerPC processor module. The local REA status reports its Ghidra provider unavailable with `not_configured` (`GHIDRA_INSTALL_DIR` absent); no Ghidra launcher or headless binary was found on PATH. Therefore no instruction decoding, code-reference tracing, or data-flow proof is claimed.
- **TunerPro**: used only as the requested XDF output format. Its application is not a dependency and was not needed to create or inspect XML.
- **PCM Hacking forums**: the forum page returned HTTP 403 in this review, and user-posted definitions do not have a verified redistribution license here. No forum files were scraped or included.
- **HP Tuners / EFILive forums**: public forum pages were reachable, but no open-license E38 definition dataset was established in this review. Their proprietary software/data are not dependencies and are not imported.

The engine itself uses only Python's standard library. No closed-source tuning tool, proprietary calibration database, or vehicle interface is required. The only copied external file is the GPL-3.0 UniversalPatcher E38 rule XML noted above.

## Capability boundary

Implemented: local XDF/BIN cataloging, hash and shape/axis extraction, OS-label provenance, unknown-segment grouping, a bounded TableSeek pattern scanner, exact/anchor-based binary relocation candidates, explicit ambiguity and unresolved states, and a reviewed-only XDF export gate.

Not implemented or not verifiable here: complete UniversalPatcher grammar/behavior parity; automatic calibration-segment identification; PowerPC disassembly and true code-reference/data-flow tracing; full XDF support for every producer-specific encoding; cross-OS relocation verified against independent ground truth; and live operating-condition semantics. Unsupported, segment-scoped, or ambiguous cases remain unresolved rather than being silently generalized.

The engine records hashes and evidence summaries, not vehicle-operation authority. It does not communicate with a vehicle, edit calibration binaries, flash, or change safety/emissions protections.
