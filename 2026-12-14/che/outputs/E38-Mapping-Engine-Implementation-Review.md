# E38 Mapping Engine: Implementation and Evidence Review

**Status:** Conservative offline MVP; not a validated cross-OS mapper.  
**Project:** `2026-12-14\che\work\e38-map-engine\`  
**Review date:** 2026-12-14

## What was implemented

The Python standard-library tool catalogs local XDF and raw BIN inputs, reads XDF members from ZIPs without extracting them, records file/member hashes and OS-label provenance, scans a bounded subset of UniversalPatcher E38 TableSeek patterns, and reports XDF-to-BIN relocation candidates. XDF export remains behind a human review manifest that binds the candidate and source/target hashes; the manifest is an assertion, not machine-verified evidence. The tool never writes calibration BINs.

ZIP handling is limited to `.xdf` members no larger than 20 MiB. Other members, including archived BINs, are ignored. Invalid ZIPs, unreadable/oversized members, and malformed XDF members are recorded as warnings in inventory output and printed by the catalog command. The filename OS parser now recognizes numeric labels next to underscores (for example `E38_12624402_READ.bin`).

## Observed local input coverage

Read-only input was `C:\Users\Nate Dogg\Downloads\2026-12-14 (2)\2026-12-14\che\outputs`. It contains six loose XDFs (experimental and idle-research v1–v5) and four ZIPs with XDF members. Each archived XDF is byte-identical to one of the loose experimental, v3, v4, or v5 definitions. The inventory records 10 XDF document occurrences, six distinct XDF content hashes, 130 distinct descriptor signatures across revisions, 657 table occurrences, and 154 constant occurrences. Occurrence and descriptor-signature counts do not establish unique semantic calibrations. No archive warnings were raised.

| ZIP archive | SHA-256 | Indexed XDF member |
|---|---|---|
| `E38-12624402-v3.zip` | `9fa2ab31ee569bcbb687a238fea7c896710941da629a173e1291c97a50fbcb38` | `E38_12624402_Idle_Research_v3.xdf` |
| `E38-12624402-v4.zip` | `bf37483215f1021aaa4f761aed544ac8c3c892c1077e3f64b6b4dfc2f575f6ac` | `E38_12624402_Idle_Research_v4.xdf` |
| `E38-12624402-v5.zip` | `b4179a543954ba340b6b465577f763a66dfc9a11f3d38f146c29bd0ce00018ed` | `E38_12624402_Idle_Research_v5.xdf` |
| `e38_12624402.zip` | `5466aaeeba81ef8224faa5c350d1ddb3aaf823c9947f5ca9455fc7d855f90aa6` | `E38_12624402_experimental/E38_12624402_experimental.xdf` |

The two supplied 2 MiB BIN reads have the same SHA-256: `d7bb0384a75ec1a38800e5968833d35edc42e7bdfdcb4e9aa17d6cc9f25e833c`. The corrected parser groups them under the filename label `12624402`; this is not independent OS authentication. Their calibration segment remains unknown.

## Offline run results

Generated JSON is in `2026-12-14\che\work\e38-map-engine\runs\`:

- `inventory.json`: 10 XDF occurrences, 2 BINs, 4 ZIPs, 65 TableSeek rules; zero archive warnings.
- `table-seek-12624402.json`: 65 rules; 7 byte-pattern candidate rules, 15 ambiguous rules, 38 blocked for missing segment mappings, and 0 unsupported patterns. These are heuristic search results, not verified table mappings or decoded PowerPC references.
- `read1-read2-relocation.json`: all 125 in-range v5 items have exact-payload candidates in the second read, with 0 verified mappings. Because the two BIN hashes are identical, this is a same-image behavior check, not relocation validation or cross-OS evidence.

## Evidence boundary and remaining gaps

**Observed:** Only the supplied files and included 65-rule GPL-3.0 UniversalPatcher E38 XML were indexed. The local XDF titles and filenames label the definitions as OS 12624402. The same-image hashes, archive/member hashes, dimensions, and candidate counts are reproducible from the generated runs.

**Inferred only:** Filename/title OS labels and byte-pattern/table-shape hits can guide a human review. They do not prove an ECU OS, calibration segment, table semantics, operating conditions, selector state, or ghost-cam/burble/spark/torque behavior. Repeated definitions and byte-identical BINs are not independent validation.

**Not established:** No second-OS XDF/BIN or independent ground truth was available. No complete UniversalPatcher compatibility, automatic segment identification, target-axis recovery, or true PowerPC code-reference/data-flow tracing is implemented. Ghidra’s PowerPC processor module is open source, but the available Ghidra provider is not configured in this environment. No reliable cross-OS mappings can be exported from these results alone.

## Provenance, rights, and validation

The project is GPL-3.0-only and uses Python’s standard library. The included UniversalPatcher TableSeek XML is unchanged, with source/license details in `SOURCE-REVIEW.md`. User-provided XDFs and BINs were not copied into the project; their redistribution rights were not established. The inventory and candidate outputs retain local paths and hashes for provenance.

`python -m unittest discover -s .\tests -v` passes 11 tests, including ZIP-member inventory and malformed-member warnings, underscore-delimited OS labels, ambiguous candidate handling, reviewed-only export, and a check that BIN bytes remain unchanged. No vehicle/device operation, calibration edit, flash, or safety/emissions change occurred.

## Safe next evidence needed

To validate cross-OS relocation, obtain a lawfully usable, independently identified second-OS XDF and matching BIN with segment provenance, plus an independent reference for table identity/address. For PowerPC reference tracing, configure an available Ghidra installation/provider and verify code/data references against that image. Until those inputs exist, keep all automatic matches labeled candidates and do not treat this MVP as a source of flash-ready calibration definitions or values.
