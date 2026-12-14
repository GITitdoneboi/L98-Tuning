# E38 12612381 XDF intake: offline review

## Input and index

The supplied `E38_12612381_experimental.xdf` is 83,179 bytes, SHA-256 `4a5ba99972151f74feb342d8fc4c5c4020608f09f7bcbbae6fbbd96ef348e645`. The mapping prototype indexed it without modifying it; the single-input index is `2026-12-14\che\work\e38-map-engine\runs\inventory-12612381-xdf.json`.

Its title says `GM E38 OS 12612381 - experimental`; its description also claims OS 12612381, a 2 MiB image, big-endian layout, and code-derived locations and cell formats. It attributes names and scaling to the open-source UniversalPatcher E38 table seek. The file itself does not identify its author, an originating binary hash, an independent review, or a clear redistribution license for the XDF as a whole. Its header claims are not independently validated by this intake. The XDF explicitly says no checksum is defined and describes certain values/axes as unverified. It is not a flash-ready definition.

The XDF contains 30 tables and 2 constants, organized under AFM, airflow, EGR, fuel, fuel pump, idle and spark. Names and categories are definition claims, not independently established functionality.

## Comparisons with existing 12624402 research v5 XDF

Comparison uses the prototype's parsed definitions only: exact case-insensitive title and kind, not binary content. Thirty-one of the 32 entries have an exact title/kind match in v5; all 31 also have the same recorded row/column counts, element bit widths, and prototype axis signatures. The axis signature covers axis IDs, index counts, units, and listed label values, but not axis address, scaling equations, runtime gating or source provenance. The definitions may share source lineage, so this is not independent confirmation.

| XDF title | Claimed 12612381 address | Claimed 12624402 address | Recorded shape |
|---|---:|---:|---|
| Idle airflow, catalyst light-off, drive | `0x1C4A06` | `0x1C500E` | 33 × 17, 16-bit |
| Idle airflow, catalyst light-off, park / neutral | `0x1C45A0` | `0x1C4BA8` | 33 × 17, 16-bit |
| Spark correction vs coolant temperature | `0x1F95B5` | `0x1F821B` | 33 × 17, 8-bit |

These are paired **XDF claims**, not validated relocation results. The new XDF's `Spark advance, catalyst light-off` has no exact-title match in v5; this alone does not establish that v5 lacks a differently named equivalent. The new XDF has no exact named counterparts to v5's research idle RPM maps/curves or selector-specific idle-spark corrections. In particular, it does not resolve desired-idle selection, correction gating, or ghost-cam operating conditions. Its own description marks the catalyst-light-off spark value units as unverified.

## Matching image search and limits

Read-only filename search covered `E:\L98 Tuning` and the supplied attachment's `2026-12-14\che\outputs` folder. There is no other filename containing `12612381`; the only such workspace file is the supplied XDF. Top-level member lists of the 10 workspace ZIPs and four attachment ZIPs contained no member with `12612381` in its name. No nested archives, unnamed OS metadata, other directories, or entire filesystem were exhaustively searched.

Six loose 2 MiB BIN files occur in the workspace: five have the existing read SHA-256 `d7bb0384a75ec1a38800e5968833d35edc42e7bdfdcb4e9aa17d6cc9f25e833c`; the remaining `2026-12-14\che\work\test.bin` has SHA-256 `6ef498b09329b39361265d42338d5e501655e688bfab3de7de8c032a43da6575` and is not identified here as OS 12612381. The attachment's two loose 2 MiB reads have the existing read hash. A different E38 test image named `E38_2048KiB_12607218.bin` also appears inside local PcmHammer source ZIPs; its filename is only a label, and its identity, provenance and separate redistribution permissions have not been independently established. This discovery narrows the earlier report's coverage statement: the earlier inventory covered the specified output folder and did not inventory source-package test BIN members; it was not an exhaustive workspace archive inventory.

**No matching 12612381 BIN has been independently identified.** An unlabeled file could not be excluded purely by filename, and no unknown binary was relabeled on the basis of XDF fit. No BIN-to-XDF matching, relocation analysis, device operation or calibration modification was performed.

## Next evidence

Obtain a lawfully usable matching 12612381 image with independently supported OS and segment identity, source/hash provenance, and preferably an independent table-address reference. Then compare source bytes, structure and actual code references using the offline prototype plus a configured PowerPC-capable disassembler. Repeated titles or identical shape alone are insufficient to mark a mapping verified or determine when a table is used.
