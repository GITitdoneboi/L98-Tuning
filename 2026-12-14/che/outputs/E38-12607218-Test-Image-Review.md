# E38 12607218 test image: offline mapping evidence

> **Update:** Mapper 0.2.0 corrects Z-cell selection, requires explicit reviewed X/Y axis mappings for export, and discloses occurrence limits. The earlier unversioned mapper outputs described below are historical and invalid for mapping. Corrected results are described in the 0.2.0 section; all remain candidates.

## Provenance and identity

The local `2026-12-14\che\work\test.bin` is byte-identical to `Apps/Tests/TestData/E38_2048KiB_12607218.bin` inside `2026-12-14\che\work\src.zip`. Both are 2,097,152 bytes with SHA-256 `6ef498b09329b39361265d42338d5e501655e688bfab3de7de8c032a43da6575`. The archive SHA-256 is `160d2e35c1492896f2fa2bd9003108ec21c3f393c8eeff581cd399475303af5d`.

The [PCM Hammer source at commit `a8c8d9...`](https://github.com/PcmHammer/PcmHammer/blob/a8c8d9cbadd9eb3e7c4aabdcdaa3302bcf56ebd6/Apps/Tests/TestData/E38_2048KiB_12607218.bin) reports Git blob `e7fd0392a2f47cba2517a5deec0e16214e9b6b94`, matching the locally calculated Git blob hash. Its [introduction commit](https://github.com/PcmHammer/PcmHammer/commit/cc48e5f6502dfb0ff171a72706f21bc1a50301b6) describes the test corpus as real images named by controller, size and OSID. The filename therefore provides the publisher's identification, not an independent hardware read.

The image itself contains ASCII `12607218` at file offset `0x1000E`; PCM Hammer's [`FileValidator.cs`](https://github.com/PcmHammer/PcmHammer/blob/a8c8d9cbadd9eb3e7c4aabdcdaa3302bcf56ebd6/Apps/PcmLibrary/Misc/FileValidator.cs) identifies that field as the E38 OS part number. This was checked directly from the bytes, independently of the filename, **but the field interpretation and corpus attribution both come from PCM Hammer**. It supports the 12607218 label; it does not independently establish authentic ECU origin, file completeness or vehicle compatibility.

The archive's `Apps/COPYING.txt` says application code and other non-kernel project material are GPL-3.0, while separately licensing kernels and excluding third-party material. The test corpus is described as real PCM images; the actual firmware's authorship and the publisher's authority to license third-party ECU content are not established. The image was already present and was read in place only; no firmware bytes are redistributed here. A publicly accessible file or repository-level GPL statement does not by itself establish rights to redistribute the embedded OEM image.

## Segment-table evidence

Using the local PCM Hammer `FileValidator.cs` layout, six start/end values were read as big-endian integers from its described table at `0x10000`. Ends below are **inclusive**. All passed that parser's bounds, ordering and even-start/odd-end checks; independently recomputing its 16-bit word-sum algorithm matched all six stored sums. This checks internal consistency against the same implementation's rules, not an independently validated semantic partition, authenticity, CVN, or flash suitability.

| Parser label | Start | End inclusive |
|---|---:|---:|
| Operating System | `0x010000` | `0x1BFFFF` |
| Engine Operations | `0x1C0000` | `0x1C106F` |
| Engine Diagnostics | `0x1C1070` | `0x1C371F` |
| Fuel System | `0x1C3720` | `0x1C3A1F` |
| System | `0x1C3A20` | `0x1CCE4F` |
| Speedometer | `0x1CCE50` | `0x1FFFFF` |

No separate independent segment specification was located. These parser-derived labels/ranges are not automatically asserted to correspond to UniversalPatcher TableSeek segment IDs. No segment map was supplied to the mapper.

## Published matching definition: correction

The coordinator located [LSxHunter's OS 12607218 release page](https://lsxhunter.com/library/e38/12607218/), [E38 release notes](https://lsxhunter.com/p12/index.html#e38), [XDF](https://lsxhunter.com/p12/E38_12607218_experimental.xdf), and [OS map CSV](https://lsxhunter.com/p12/12607218_map.csv). The earlier search was incomplete: a public matching XDF **does** exist. The supplied `12612381` XDF is a different OS and was not used for this image.

The publisher's unmodified [v1.2 ZIP](https://lsxhunter.com/p12/e38_12607218.zip) was retained at `2026-12-14\che\work\e38-map-engine\references\lsxhunter-e38-12607218-v1.2.zip`, SHA-256 `29558e905a2297754f56a1ee709c9f4fc923ad4c010e99e4b6a133a686ca06b6`. It contains the XDF, README, item list, and a GPLv3 license file. The XDF inside the archive has SHA-256 `916562406b70094f211b880f55a6ac9b6b4610a65bb028de72f5503108852003`. The accompanying terms support use of the released package for this offline comparison; preserving license and attribution matters if it is redistributed. This does **not** resolve rights in the separately obtained ECU firmware. The map CSV was consulted online, not bundled; no separate CSV redistribution license was established (observed CSV SHA-256 `57703d7b786366c8c28bc84ff9426f34872eed2e88b2d75ff9fe07e39f02d65b`).

The release page and README say 26 items, but direct XML inspection of the downloaded archive finds **25** XDF items (matching the 25 item rows in the CSV). All 25 reported contiguous cell spans are within the 2 MiB target image, and each cell address and byte count agrees between the XDF and the publisher's map. This checks internal consistency and file bounds only; it does not establish that the image is the publisher's reference read, validate table structure, prove runtime use or establish physical units. The XDF and map are related work by the same publisher, not independent confirmations; the source 12624402 definition may also share lineage.

The publisher describes its own code tracing, TunerPro check and independent search as release evidence; these claims have not been independently reproduced here. Its README says v1.2 corrected two earlier labels/scalings, including `Equivalence ratio enrichment factor` to `Open loop EQ ratio vs cam (park / neutral, gasoline)`, and corrected `Equivalence ratio air factor` to `Injector offset vs voltage and pressure`. Those are **publisher claims for this OS/release**, not proof of the old source definition or of table identity across both OSs. No XDF-derived instructions to alter checksums or calibrations were followed.

## Candidate-only cross-image experiment

The existing OS-12624402 v5 XDF and matching labeled 12624402 read were used as source, with the PCM Hammer `test.bin` as the target. Results are saved at `2026-12-14\che\work\e38-map-engine\runs\12624402-to-12607218-candidates.json`. The tool examined 125 in-range source items: 86 had candidates, 39 did not, and zero were verified. Of the 86, 80 have multiple candidates and six have one candidate under the tool's search rules. Target axes, instruction references, meaning and operating conditions remain unknown.

Five of those six **reported** source payloads rechecked as having exactly one byte-for-byte occurrence in the target. However, the 18-byte payload labeled `Fuel pump PWM duty cycle` was actually the source X-axis, not the table cells: the parser selected the first embedded axis rather than the Z-axis. Its reported unique target `0x1E41E6` is the published X-axis address, not the table address. The historical count therefore does not mean five unique cell tables. The sixth single candidate, `[V3] Spark floor before dynamic cap`, is an approximate anchor match, not an exact payload. Even correct single-payload hits do not verify table identity or runtime use.

The historical mapper limited exact searches to 500 occurrences and skipped anchors occurring at least 1,000 times without exposing a truncation flag. Its old export also selected the first embedded address and could retain source-axis addresses. Those historical outputs and old export must not be used.

An independent XML-cell selection and byte comparison, saved as `2026-12-14\che\work\e38-map-engine\runs\12607218-publisher-xdf-comparison.json`, found 23 exact-title pairs between the target release and source v5, of which 14 full contiguous cell payloads are byte-identical. Examples:

| Published title | 12624402 source cells | 12607218 target cells | Direct byte observation |
|---|---|---|---|
| Fuel pump PWM duty cycle | `0x1E43B8..0x1E4459` | `0x1E4142..0x1E41E3` | 81 of 81 16-bit cells identical; X/Y axes are separate |
| Ignition dwell (main) | `0x1FAC60..0x1FB0C1` | `0x1FA826..0x1FAC87` | 1,122 of 1,122 bytes identical |
| Ignition dwell temperature multiplier | `0x1FB0C5..0x1FB2F5` | `0x1FAC8B..0x1FAEBB` | 561 of 561 bytes identical |
| Spark correction vs coolant temperature | `0x1F821B..0x1F844B` | `0x1F7F83..0x1F81B3` | 292 of 561 bytes equal; old mapper returned no candidate |

These are validated byte observations and publisher-address agreement, **not** verified cross-OS table semantics, target axes, selectors, or operational behavior. Matching titles and source lineage are not independent ground truth.

Ghost-cam-related matches are especially ambiguous: each of the two source idle RPM curves yields 295 candidates, each idle RPM map yields 45 candidates, and the two catalyst-light-off idle-airflow source tables each yield the same three exact candidates. Those two 1,122-byte source payloads contain just two distinct byte values; repeated simple data make exact equality weak evidence of identity. The source `Base idle spark candidate` and `Spark correction vs coolant temperature` yielded no candidate under this search. A no-match result does not prove absence.

## Mapper 0.2.0 corrected run

The corrected cross-image report is `2026-12-14\che\work\e38-map-engine\runs\12624402-to-12607218-candidates-v020.json`: 125 in-range source items, 86 with at least one candidate, 39 unresolved, 104 with disclosed search limitations, and zero verified. Approximate matching only considers selected anchors, even when no limit is flagged. These counts do not validate identity or prove absence.

For fuel-pump PWM the corrected parser selects source Z cells at `0x1E43B8`, shape 9 by 9, 162 bytes, and includes the byte-identical target candidate at `0x1E4142`, matching the publisher XDF's cell location and dimensions. That item has 53 candidates under the search rules and a search-limit flag. The published target X/Y axes and their semantics are not thereby independently verified. No reviewed XDF was produced.

New `-v020.json` files also record the attached-folder inventory, same-read comparison, and both TableSeek scans. The 12612381-only historical inventory was not regenerated: the catalog CLI requires a directory, not the supplied single-file input. All unversioned mapper-produced inventory, relocation and overlap-scan reports remain preserved **but invalid for mapping**; the independently selected publisher-XDF comparison is separate. The 12624402 source XDF SHA-256 is `97c9ff0a3e89b1f5f99de59edeff89e1879dfff568e7998ace9605fc90ada06` and source BIN SHA-256 is `d7bb0384a75ec1a38800e5968833d35edc42e7bdfdcb4e9aa17d6cc9f25e833c`. The target BIN and release ZIP hashes remain as recorded above.

The new export rejects legacy analyses, missing axis evidence, out-of-bounds axis or cell ranges, unsupported strides and non-default links. Review assertions are not proof: reviewers must independently establish addresses, axis interpretation, formulas, units, OS and segment. The tool does not validate XDF-editor compatibility.

The separate rule scan `2026-12-14\che\work\e38-map-engine\runs\table-seek-12607218-candidates.json` reports 5 single-location candidate rules, 13 ambiguous rules, 38 blocked segment rules and no unsupported patterns among 65 rules. These counts describe the bounded scanner, not verified definitions. REA's `open_binary` rejected the raw image as an unsupported binary format; no PowerPC tracing was performed.

## Remaining work and safety

Obtain independent provenance tying a reference image to the published definition and independent table identity, axes and read-path evidence. Configure a PowerPC-capable disassembler capable of treating this raw image with a justified memory map. Do not equate any source definition or similarity result with confirmed ghost-cam behavior. No device or vehicle was contacted, no binary or calibration was modified, and no new XDF was exported.
