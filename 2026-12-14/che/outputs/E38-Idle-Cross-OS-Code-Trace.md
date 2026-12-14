# E38 idle and spark: cross-image offline code trace

> **Continuation:** `E38-Spark-Cross-OS-Code-Trace-v2.md` adds code-derived base-spark, coast-curve and floor/cap candidates and describes differences in their local gating.

14 December 2026. **Research candidates, not a calibration or flash definition.** This compares the saved 12624402-labeled Holden read with the separately sourced PCM Hammer test image labeled 12607218. Direct code references and corresponding control flow narrow several previously ambiguous matches much more strongly than matching table bytes alone. They do not prove physical labels, vehicle compatibility, activation during a particular drive, or safe values. No XDF was exported.

## Images, method and limits

| Image | Workspace input | SHA-256 |
|---|---|---|
| 12624402 | `2026-12-14\che\work\read1.bin` | `d7bb0384a75ec1a38800e5968833d35edc42e7bdfdcb4e9aa17d6cc9f25e833c` |
| 12607218 | `2026-12-14\che\work\test.bin` | `6ef498b09329b39361265d42338d5e501655e688bfab3de7de8c032a43da6575` |

Both are 2,097,152 bytes. The target's OS label and provenance limitations are detailed in `E38-12607218-Test-Image-Review.md`; the attached v5 XDF and the target publisher XDF are not independent confirmations of each other. The 12624402 image contains user-research values; differences between these images cannot be attributed solely to their OS revisions or to stock calibrations.

The existing task-local Capstone 5.0.7 decoded 32-bit big-endian PowerPC; no installation or environment change was made. Source code windows were matched to target windows after masking address immediates and branch displacements, then inspected instruction by instruction. This signature search is a locator, not proof by itself. Direct `lis`/`addi` address construction, selector indexing, lookup calls and table count headers were checked separately against the raw bytes.

Offsets are full-image file offsets. Treating the constructed ROM addresses and relative branches as equal to file offsets is an **assumption**, supported here by in-range table headers and coherent reader/lookup relationships, not an independently established memory map. Capstone could not decode some two-word sequences in the lookup helpers, displaying them as `.byte`; their raw bytes match in the two images, but their semantics were not independently decoded here. No emulator, execution trace, independent PowerPC review, complete control-flow analysis or PowerPC data-reference graph was available. These are bounded static findings, not claims that no other readers, writers or paths exist.

## Idle curves and maps

The source `0x10A818-0x10A870` and target `0x0FAACC-0x0FAB24` normalize a signed input between raw -5120 and 19456, read their respective selector words, multiply by `0x24`, add that to a curve-header base, then call a 16-bit unsigned lookup helper. The source and target unsigned helper bodies are byte-identical. Both referenced curve headers declare 17 cells; the 36-byte stride includes each two-byte header. The source selector is RAM `0x3FD1BA`; the analogous target reader uses `0x3FD13E`.

| Source XDF research label | Source first cell | Code-derived target first cell | Identical raw 16-bit cells |
|---|---:|---:|---:|
| Idle RPM curve A, selector 0 | `0x1E5764` | `0x1E513C` | 17/17 |
| Idle RPM curve B, selector 1 | `0x1E5788` | `0x1E5160` | 17/17 |

Each source curve yielded 295 mapper candidates. The code-derived indexed base and stride distinguish these two locations **within this observed path** from other matching payloads. Both source curves happen to match each other, as do the target curves; byte equality alone cannot select a bank.

The analogous map path starts at source `0x108D60` and target `0x0F9D64`. Each uses the corresponding processed input, selector and a `0x246`-byte selector stride to supply a 17-by-17 header and cells to its two-dimensional lookup helper. The first 84 bytes of those helpers are byte-identical, including their header reads and indexed data loads. The source v5 XDF's axes are inline labels, not embedded target-axis tables; the code derives normalized indices. The temperature and RPM interpretations are inherited/inferred, not independently established for the target.

| Source XDF research label | Source first cell | Code-derived target first cell | Identical raw 16-bit cells |
|---|---:|---:|---:|
| Idle RPM map A, selector 0 | `0x1E50F8` | `0x1E4C34` | 206/289 |
| Idle RPM map B, selector 1 | `0x1E533E` | `0x1E4E7A` | 206/289 |

Both map headers are `0011 0011`. Each source map had 45 mapper candidates; code narrows the candidate to its indexed lookup site, but cell differences and common inherited definitions prevent independent semantic verification. Same apparent role is not proof of identical complete behavior.

The 25-item 12607218 publisher XDF has no item starting at any of the ten code-derived cell addresses listed in this report. This bounded exact-address check is not a claim about all published definitions or overlapping spans.

**Conditions observed:** both map paths clear the map result when their respective unsigned timer-like RAM values reach the calibration word 9600. Below it, lookup occurs if the first input is less than 12800 **or** the second input is less than 65535; otherwise the map result is zero. The target timer/input/other RAM locations are `0x3FD01E`, `0x3FCBBA`, `0x3FD45E`; source locations are `0x3FD036`, `0x3FCBFA`, `0x3FD67E`. These are internal raw values, not verified elapsed seconds or physical vehicle states. Both map inputs normalize one axis over -5120..19456 and the other over 0..13600, then use 17-point lookup axes. If the earlier source scaling assumptions hold, the first axis is temperature-like and the output speed-like; neither physical conversion has been independently proved for the target.

The source caller at `0x10CA78-0x10CAAC` invokes both curve and map only when either `0x3FD1D0` or `0x3FD1E5` equals 1. One analogous target caller at `0x0FCC80-0x0FCCA4` uses a different condition: target `0x3FD138` must be nonzero. Other direct call sites exist. Further, target `0x0F9E3C-0x0F9EB8` performs additional curve lookup and flag logic within the same routine after the map logic; the source map routine returns at `0x108E48`. Therefore do not transfer the source routine's entire gate or output interpretation to the target.

## Spark correction paths

Source `0x1717A8-0x1719C4` and target `0x153D28-0x153F40` contain corresponding branches, but differ in registers and RAM addresses. Both first bypass to zero if an internal byte is nonzero and a separate word equals 4. In the non-bypass case, the alternate branch requires a separate control word to be zero and a signed difference to be positive; otherwise control goes to the regular path. The relevant target locations are `0x3FC964`, `0x3FE28C`, `0x3FD13A`, and `0x3FE0BC`; the source analogues are `0x3FC952`, `0x3FE376`, `0x3FD1B6`, and `0x3FE164`. Names or physical meanings of the flags are not established.

On the regular branch, both versions use the sign of a processed signed input and select one of four count-33 signed curves according to selector 0 or 1. Their calls target byte-identical signed lookup helper bodies. The matched code passes magnitude normalized against raw 4096; a 33-point table has 32 nominal intervals. The earlier source interpretation of eight raw counts per RPM would imply 16 RPM per interval; this remains a scaling hypothesis, not a target measurement.

| Processed error branch / selector | Source first cell | Code-derived target first cell | Identical signed raw cells |
|---|---:|---:|---:|
| Nonnegative / 1 | `0x1F999A` | `0x1F9702` | 27/33 |
| Nonnegative / 0 | `0x1F9A22` | `0x1F978A` | 29/33 |
| Negative / 1 | `0x1F99DE` | `0x1F9746` | 26/33 |
| Negative / 0 | `0x1F9A66` | `0x1F97CE` | 26/33 |

The earlier source report calls the nonnegative and negative branches underspeed and overspeed respectively, based on its separate error trace. That is not independent proof of the target input's full lineage. The target paths and branch polarity are observed; their physical labels remain inferred. The mapper returned 170 or 26 possibilities per source item and flagged search limits; these code references identify the local reader's chosen positions, not globally unique uses.

The alternate lookup in each image uses a 17-cell signed curve, followed by a nine-cell unsigned factor and a right shift of 15 in the multiplication path:

| Source item | Source first cell | Code-derived target first cell | Identical raw cells |
|---|---:|---:|---:|
| Alternate curve | `0x1F9B2A` | `0x1F9892` | 1/17 |
| Temperature-like factor | `0x1F9B4E` | `0x1F98B6` | 0/9 |

The mapper found **no** candidates for either, with search limitations flagged. Their direct pointers, headers, call roles, gates and corresponding code sequence are independent evidence from the mapper's byte-similarity heuristic; this illustrates why a no-match result does not establish absence. The factor's input normalizes signed raw -5120..15360, which is consistent with the earlier temperature-like hypothesis, but it does not prove coolant temperature.

The alternate branch's target `0x3FE0BC` is written at `0x0FADB8-0x0FADC4` by a saturating subtraction helper: first operand `0x3FCBE4` minus second operand `0x3FE0B8`. Its helper bytes match the source subtraction helper. Source uses `0x241790` and `0x3FE160` instead. A bounded aligned store scan found target `0x3FCBE4` direct-store candidates at `0x0BEF44`, `0x0BEFD4`, `0x0BF034` and `0x0BF0A8`; at least some preceding code computes, selects or initializes the value. Register context supports those direct stores, but this is not complete data-flow: physical source, all inputs and indirect writes remain unresolved.

The target selector has a writer at `0x0FBF14-0x0FBF58`: it writes 1 when signed `0x3FCE9A` is 6 or 8 and byte `0x3FCEA0` is zero, else writes 0. The source has a similar condition at `0x10C128-0x10C144`, but its broader path includes a configuration branch and other state/timer handling. Neither selector identifies neutral, clutch position, or a specific operating mode.

## Reproducibility and next evidence

The read-only standard-library companion checks both SHA-256 values, selected instructions/address construction, direct lookup branch targets, helper bytes, headers, raw cell equality and the three map gate words. It does **not** establish branch reachability, physical semantics, calibration provenance or runtime use:

```powershell
python '.\2026-12-14\che\outputs\E38-Idle-Cross-OS-Trace-Check.py' `
  '.\2026-12-14\che\work\read1.bin' `
  '.\2026-12-14\che\work\test.bin'
```

The source `Base idle spark candidate` map at `0x1F9557` and separate coast-path curves were not mapped in this pass; see the v2 continuation. Downstream final spark arbitration and complete scheduler timing remain unresolved.

For defensible next steps, obtain an independently reviewed PPC memory map and control-flow/data-flow analysis, including the target selector's other writers, the target speed-like and temperature-like sources, callers and lookup instructions Capstone could not decode. Separately corroborate XDF units and axis labels with a trustworthy independent source. Live data might eventually help observe actual operating states, but is not necessary for those offline steps and could not by itself prove a particular calibration lookup. A future vehicle or device connection requires a separate specific approval. No hardware/device operation, ECU write, calibration modification, or safety/emissions change was performed.
