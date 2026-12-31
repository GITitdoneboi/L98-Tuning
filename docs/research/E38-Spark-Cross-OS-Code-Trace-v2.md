# E38 spark cross-image trace: continuation v2

> Continuation: `E38-RAM-Spark-Lineage-v3.md` traces selected RAM writers, internal state transitions and downstream state-2 selection, with explicit unresolved gaps.

14 December 2026. **Offline research candidates only.** This continues `E38-Idle-Cross-OS-Code-Trace.md`, which did not map the base idle-spark candidate or coast-path curves. Here, direct table-address construction, call targets, data headers, lookup helpers and local branch structure narrow those candidates independently of the mapper's payload-matching heuristic. This is not an independent disassembler review, proof of ECU execution, a verified XDF, or a recommendation to change calibration values.

## Scope and evidence

The source `2026-12-14\che\work\read1.bin` is the 12624402-labeled 2 MiB image, SHA-256 `d7bb0384a75ec1a38800e5968833d35edc42e7bdfdcb4e9aa17d6cc9f25e833c`. The target `2026-12-14\che\work\test.bin` is the PCM Hammer test image labeled 12607218, SHA-256 `6ef498b09329b39361265d42338d5e501655e688bfab3de7de8c032a43da6575`. Provenance, shared-definition lineage and authenticity limits are in `E38-12607218-Test-Image-Review.md`. The source image may contain user research values; cell differences do not by themselves establish the effect of an OS change.

As before, Capstone 5.0.7 was used only on saved bytes. Treating PowerPC ROM addresses as full-image file offsets remains an evidence-supported **assumption**, not an independently verified memory map. Bounded byte-level checks re-decode direct pointer construction and branch displacements without using Capstone. They corroborate selected instruction bytes and destinations, not complete control flow, processor runtime, or physical labels. Some interpolation helper instructions remain undecoded by Capstone. No independent reviewer or emulator was used.

## Base idle-spark candidate

Source code at `0x17365C-0x17366C` constructs header `0x1F9554` and calls signed-byte two-dimensional lookup `0x14D50`; corresponding target `0x156218-0x156228` constructs header `0x1F92BC` and calls `0x13720`. The complete observed helper bodies `0x14D50-0x14E17` and `0x13720-0x137E7` are byte-identical. Both headers are `21 21 02`; both data spans are 33 by 33 signed bytes.

| Source first cell | Code-derived target first cell | Raw matching cells |
|---|---|---:|
| `0x1F9557` | `0x1F92BF` | 946 / 1089 |

The v0.2.0 mapper reported no source-to-target candidate and a limited search. The matching branch position and direct pointers support a counterpart in this local path despite that no-match result. They do not prove unique table meaning or rule out other readers.

Both functions normalize a speed-like input using a separate count-33 axis: source header `0x1F6C70`, target `0x1F6A1C`; all 33 raw axis words after the headers are identical. These words include 0, 1600, 3200 and an upper endpoint 65534. The inherited source XDF's 1/8 RPM interpretation is consistent with that axis but is not independently established for the target. The map's other normalized input is source RAM `0x3FCC4C`, target `0x3FCC7C`; its physical meaning, scaling and breakpoints remain unverified. The XDF's `rpm ?`, `g/cyl ?` and `deg ?` labels are hypotheses, not evidence that target axes have those units.

At source `0x173580-0x1735A8` the dispatcher routes internal signed state `0x3FC906 == 2` to this base map path; target `0x156144-0x15616C` does likewise for `0x3FC91A == 2`. The path then invokes the respective regular/alternate spark correction routine before further arbitration. State 2 is an internal branch value, not proven neutral, clutch position, or even the complete necessary condition for actual vehicle activation. Other readers exist: source `0x174798-0x1747A8` and target `0x153CFC-0x153D0C`, and source `0x174840-0x17484C` and target `0x154AEC-0x154AF8`, independently construct the same respective map headers; their caller conditions were not exhaustively traced.

## Coast-path correction curves

The source coast routine `0x1732C4` and target `0x1553C4` read the respective processed signed errors `0x3FDF9E` and `0x3FDF1E`. Both call the byte-identical helper at `0x10980`: it takes the absolute signed 16-bit input, shifts left by four, then caps at 65535. Both then branch on the original input sign, call their matching 33-point signed-word lookup, and add the correction to the respective coast base-map result using signed saturating addition. The compared signed-add helper bodies are byte-identical. These checks do not prove that the processed input equals the instantaneous difference between dashboard values.

| Local processed-error branch | Source first cell | Code-derived target first cell | Raw matching cells |
|---|---|---|---:|
| Nonnegative | `0x1FA04E` | `0x1F9DB6` | 1 / 33 |
| Negative | `0x1FA00A` | `0x1F9D72` | 31 / 33 |

Both count headers are `0x0021`. Pointer/call pairs are source `0x173388-0x173394` and target `0x155470-0x15547C` for nonnegative; source `0x17339C-0x1733A8` and target `0x155484-0x155490` for negative. The mapper returned no nonnegative candidate; for negative it returned two approximate offsets including the code-referenced `0x1F9D72`, with limits flagged. Equal or nearly equal cells alone would not prove the mapping, and the large nonnegative difference shows why byte similarity alone misses a corresponding branch.

The sole direct branch-and-link to each coast routine within the aligned `0x010000-0x1BFFFF` search was source `0x1737E0` or target `0x156384`, both reached from the local dispatcher when its respective signed state equals 3. This scan does not exclude indirect calls, other memory maps, or data decoded as instructions. State 3 is **not** independently proven to mean real-world coast-down. The published target XDF's separate `Spark advance, coast down` matrix at `0x1F992F` is used as the coast routine's initial base lookup; it is not either correction curve.

There is a material condition difference within that same routine: source `0x17331C-0x173344` computes a secondary base-map lookup when a different internal word is 1, 2 or 3 **or** a separate byte is nonzero; target `0x15541C-0x15542C` does so when its analogous word is 2 or 3. Do not copy the source gate to the target or equate either word with the main dispatcher state.

## Floor and subsequent dynamic cap

Source `0x172644-0x172654` reads count-17 signed floor cells at `0x1F9B06`; target `0x15449C-0x1544AC` reads `0x1F986E`. Each calls its previously compared signed-word helper, and 14 of 17 raw cells match. The mapper's one approximate candidate is this target location; the code reference and count header provide stronger local-path evidence, not an independent physical label. Source and target lookup inputs are RAM `0x3FCC46` and `0x3FCC76`. Their physical meanings are unresolved; the source XDF's axis description is not enough to prove them.

In both routines, the code first raises several working values to at least the lookup result (`0x172658-0x172698`; `0x1544B0-0x1544EC`) and then compares each with a separate computed bound, replacing higher values with that bound (`0x17269C-0x1726E8`; `0x1544F0-0x15453C`). Thus the first table alone is not a guaranteed final floor if the subsequent bound is lower.

The dynamic-bound calculation uses signed coefficients loaded directly from source `0x1F9BC2` and target `0x1F992A`, each raw value 1280, multiplied by changing internal fractions with a 16-bit shift before subtraction from another internal value. A raw equality check does not prove a fixed absolute final limit, nor prove the meanings of those fractions or reference values.

## Units, activation and remaining gaps

The 2D helper reads signed bytes and, for the observed header's third byte `02`, shifts the un-interpolated cell contribution left by six. The paired correction helper returns signed-word values added in that internal representation. The prior XDF's provisional half-degree-per-byte convention would make a correction approximately raw / 128 degrees; code alone establishes the relative representation, **not absolute crank-angle units**. Interpolation, rounding, saturation, other corrections, bounds and final arbitration matter. No measured spark angle or activation is established here.

The base-map match, coast pairs and floor/cap are code-supported candidates; no reviewed definition was exported. Independent mapping and execution evidence, complete upstream signal lineage, input-axis semantics and final arbitration are still missing. A trustworthy PPC-capable independent review would be useful; live evidence might later establish real operating states but is not required for further offline analysis and cannot alone prove a specific table lookup. Any hardware or vehicle activity requires fresh, specific separate approval.

## Reproducibility and archive status

This report is retained as historical technical evidence. Its original byte checker, companion cross-OS checker, source image pair and intermediate files were part of the dated engineering archive that has been removed from the repository's current branch to eliminate duplicate builds and large working-tree artifacts.

The original local workspace still retains the dated research archive; those inputs are not shipped in a fresh clone of this repository. Consequently, the command and input paths from the archived report are not reproducible from this GitHub tree. Do not treat this report as a standalone tool, a current XDF definition, proof of ECU runtime behaviour or a calibration recommendation.

No firmware, XDF, ECU state or original image was modified during the original offline analysis. No vehicle, adapter or other hardware was contacted.
