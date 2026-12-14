# E38 RAM and spark lineage — offline continuation v4

15 December 2026. Research candidates only. No verified XDF, firmware edits,
vehicle connection, flash, runtime verification or recommended calibration
changes. This continues `E38-RAM-Spark-Lineage-v3.md` from private repository
`GITitdoneboi/L98-Tuning` main commit
`f87badc6745b27fb55c5b79c11b3b5dbb10689c0`. The workstation was offline;
the two exact repository images and existing code were recovered via
authenticated GitHub read access. Their Git blobs and SHA-256 hashes were
checked before analysis. Source/target OS labels and ROM address = file
offset remain the assumptions from earlier provenance reports.

## Verified input bytes and reproducibility

| Input | Size | SHA-256 |
|---|---:|---|
| work/read1.bin (12624402 label) | 2,097,152 | d7bb0384a75ec1a38800e5968833d35edc42e7bdfdcb4e9aa17d6cc9f25e833c |
| work/test.bin (12607218 label) | 2,097,152 | 6ef498b09329b39361265d42338d5e501655e688bfab3de7de8c032a43da6575 |

All three prior byte checkers and all 30 prior mapper tests passed unchanged.
The v0.4.0 mapper's 43 expanded tests also pass. Exact image identity, not
authenticity or flash suitability, is established.

A second decoder was available: LLVM 19.1's PowerPC backend through the
C disassembler API, with generic 32-bit big-endian PowerPC selection. Unlike
the v3 Capstone display, it decodes `0x7ce65dd7` at source 0x14AB4 as
`mullwo.`, an overflow-recording signed multiplication. It does not decode
0x7c000400 at 0x14AB0 (nor the same word in the 2D helper).
The encoding independently matches legacy `mcrxr cr0` (opcode 31, XO 512,
reserved fields zero), which transfers and clears the XER status bits.
See NXP's published [MPCxxx Instruction Set, mcrxr](https://www.nxp.jp/docs/en/reference-manual/MPC82XINSET.pdf)
and IBM's [PPC405GP user manual volume 2](https://bitsavers.trailing-edge.com/components/ibm/powerpc/PPC405/GK10-3118-03_PowerPC_405GP_Embedded_Processor_Users_Manual_Volume_2_Jun2000.pdf).
This is manual encoding corroboration, not a claim that LLVM decoded that
word or that the precise ECU processor variant has been independently identified.
The installed host GNU objdump advertises x86 targets only; Ghidra and a
PowerPC GNU objdump were not installed in the isolated analysis workspace.
LLVM provides an independent decoder but not a Ghidra decompilation or
independent memory map.

## 1. Second-axis numeric equivalence and upstream producer

The source header 0x1F6CB4 contains **33 unsigned 16-bit breakpoints, exactly
640, 960, ..., 10880**, spaced by 320. Source 0x174F5C–0x174F74 uses
0x14F48 with this table; the target 0x156ACC–0x156AE4 directly normalizes
the input using 0x1454C with 640 and 10880. The first helper's uniform
grid and second helper give the same integer fraction for all 65,536
possible unsigned 16-bit inputs: clamp to 0/65535 outside the endpoints,
otherwise floor((u-640)*65536/10240). The independent raw-word subset
interpreter and direct numeric model agree exhaustively on both inputs.
They are **numerically equivalent under these call arguments**, not proved
to receive the same physical signal or current value.

The previously unresolved input writers are now narrowed further:

| Observation | Source | Target |
|---|---|---|
| Float input | 0x3FD8E0 | 0x3FD690 |
| Float-to-unsigned-word helper | 0xF7A8C | 0xEACAC |
| Writer using float multiplier 8 | 0x127B64 | 0x116964 |
| Writer using float multiplier 128 | 0x127C64 | 0x116A64 |
| Result consumed by axis normalizer | 0x3FCF78 | 0x3FCF6C |

Both helpers multiply in single precision, compare against raw float bounds
0 and 65535, and convert the in-range result to an integer by truncation.
The two writers load 0x41000000 (float 8) and 0x43000000 (float 128)
respectively. Therefore there is not a single unconditional upstream
conversion factor. These are code-supported paths; actual scheduling is
unresolved. Upstream float writers include source 0x121E44, 0x12266C,
0x122690 and target 0x110D10, 0x110D88, 0x110E3C, 0x1115D4, 0x1115F8.
Selected paths compute weighted sums or copy from neighboring float signals;
some target paths use fused multiply-add. Do not label the float as mass
airflow, cylinder air mass, load or torque from this evidence alone.

## 2. All local dispatcher state assignment edges

The eight jump-table entries in each image were analyzed separately with
their state-pointer register seeded from the previously confirmed prologue,
a bounded CFG, conservative register joins, and an explicit conventional
callee-saved register assumption. Branch predicates are not pruned.
All eight indexed local handlers were covered, with no unsupported
instruction in the reached local code for these seeds. There are 26 static
state-store sites in each image, including two writes of state 5 in the
state-3 handler. The following **sets of possible local assignments** match:
 
| Entry | State values assigned in the bounded handler |
|---:|---|
| 0 | 1 |
| 1 | 2 |
| 2 | 1, 3, 5 |
| 3 | 1, 2, 4, 5, 7 |
| 4 | 1, 2, 3, 5, 7 |
| 5 | 1, 2, 3, 4, 7 |
| 6 | no local state store |
| 7 | 1, 2, 3, 4, 5 |

See `E38-RAM-Lineage-v4-Evidence.json` for each store PC and handler entry.
State 6 does not prove immobility or a terminal state; shared tail/call
effects and other scheduler writers are not modeled. Common assignments
across images do not establish identical predicates; v3 already identified
differing priorities and related coast gates. Complete path predicates and
physical state names remain open. No state is assigned a vehicle mode.

## 3. Override flag writer recovered

The branch-aware analyzer resolves the indirect-through-register local
store instruction that the straight-line locator missed:

| Role | Source | Target |
|---|---|---|
| Entry | 0xF3E78 | 0xE74C8 |
| Flag address construction | 0xF3E98 | 0xE74E8 |
| Byte store | 0xF3EFC | 0xE754C |
| Flag address | 0x24223E | 0x241E9A |
| Initial nonzero-byte input | 0x3F9E36 | 0x3F9A6A |
| Unsigned comparison input | 0x3F9EC4 | 0x3F9AFC |
| Signed conditioned input | 0x240E84 | 0x240D34 |
| Threshold block | 0x1E0EF8 | 0x1E0FD4 |

The local branch sequence assigns 1 if the first byte is nonzero, the
unsigned comparison input is no greater than the first raw threshold,
the stored enable byte is nonzero, and the signed input lies within the
two signed comparison bounds (inclusive); otherwise it assigns 0.
Both threshold blocks have identical raw records (40, 5632, 640, 1).
The signed input is itself copied from the conditioned floor-axis signal
at source 0x981D4–0x981DC and target 0x97084–0x9708C. This ties the
override and lookup normalization to the same upstream conditioned
quantity. It strengthens the temperature-like hypothesis but does not
establish sensor identity, calibration intent, runtime activation or
complete writer set.

The v3 override signed constant at 0x1F9552 / 0x1F92BA is raw 2048
in both images. The separate downstream conversion described below
supports a 1/128 numeric representation in the relevant signal chain.
It does not independently identify the physical unit of that value.

## 4. Processed-error lineage

A second writer to the first subtraction operand was located by retaining
the pointer across branches and opaque calls: source 0x10BD7C writes
0x3FDF0A through r28; target 0xFB970 writes 0x3FDE7A through r29.
It is not simply an initialization copy. Both routines read a neighboring
unsigned value (source 0x3FDF08 / target 0x3FDE78). Depending on
different flags, the code selects a clamped second input (source
0x241790 / target 0x3FCBE4), or the retained operand, then executes
further helper/compare selection before storing the working result.
The source and target condition sequences differ. Existing initialization
writers remain as in v3. Further upstream the new linear scan records
source 0x10BF08 / 0x10BF34 and target 0xFBD08 / 0xFBD7C writes to the
neighboring unsigned values, and multiple writers to the independent
source/target comparison inputs. These dependencies do not identify
actual/desired RPM or instantaneous physical error.

## 5. Lookup arithmetic and downstream arbitration

With observed count=17 or 33, the signed-word helper divides the input
into equal normalized cells. It loads the two signed neighboring values,
multiplies their difference by the residual fraction, arithmetic-shifts
and uses carry correction to truncate the signed increment toward zero,
then adds that increment to the first cell. The 33x33 signed-byte
helper uses the same kind of truncation in its two interpolation stages,
with the observed header scale byte 2 producing a 64x cell contribution.
For the selected normalized domains and signed-cell widths, the intermediate
products fit signed 32-bit range. Overflow fallback in other, untested
dimensions is not claimed verified. The local helper model is separate
from the raw-word interpreter, and no actual CPU emulator or vehicle was used.

The downstream state-2 output chain is now extended through the signed
blend helper, not merely floor/cap and an override selection.

| Stage | Source RAM | Target RAM |
|---|---|---|
| First scalar working value | 0x3FC962 | 0x3FC974 |
| Indexed working base | 0x3FC9FA | 0x3FCA08 |
| Second scalar working value | 0x3FC964 | 0x3FCA78 |
| First scalar after copy/blend | 0x3FC922 | 0x3FC934 |
| Indexed base after copy/blend | 0x3FC924 | 0x3FC936 |
| Second scalar after copy/blend | 0x3FC966 | 0x3FC976 |
| Later second scalar working value | 0x3FCFBC | 0x3FCFB0 |

Source 0x173F50–0x173FC4 and target 0x155D9C–0x155E10 pass a previous
signed word, a newly selected signed word and an unsigned fraction
into separate but numerically equivalent local blend helpers
(0x12FDC / 0x13324). In the observed signed-16 and unsigned-16 domain,
the function returns a + trunc((b-a)*fraction/65536), including signed
difference handling. Other local paths copy without blending; the
branch selection depends on retained counters and state. The second
scalar is similarly blended or copied at source 0x174210–0x174224
and target 0x15601C–0x156030. More state-dependent arithmetic then
occurs at source 0x177B30–0x177B94 and target 0x158FE0–0x159034;
the target also compares against other signed working limits.

An additional independent numeric scaling observation: the source
0xD14F0–0xD1520 loads 0x3FCFBC, converts the signed word to float
and multiplies by float 0x3C000000 = 1/128 (source constant at
0xD1290); target 0xC74D4–0xC7508 similarly converts 0x3FCFB0 using
the float multiplier set at 0xC7480. This is a numeric conversion
in this consumer, not independent proof of crank-angle degrees or
ignition actuator output. Source 0xD142C–0xD145C also converts the
conditioned floor-axis signal with that numeric factor, supporting
the v3 128-units-per-temperature-unit hypothesis. Final physical
actuator/diagnostic provenance and all scheduling remain unverified.

The isolated checker exercised, per exact image:
- 65,536 unsigned-axis normalizations and 65,536 signed floor-axis normalizations;
- 327,680 signed-word curve evaluations (five selected curves across every possible normalized input);
- 19,216 signed-byte map evaluations (grid boundary neighborhoods and seeded random pairs);
- 10,125 signed blend evaluations (extremes and seeded random pairs).
Across both images, **976,186** numeric comparisons passed, plus
local dispatcher and writer checks. This is numeric testing of code/model
and supplied bytes, not runtime testing of actual ECU activation.

## 6. Broad bounded XDF candidate inventory

The private repository contains the v2 definition (44 items), not the
v5 125-item source XDF referred to in older workspace reports. A new
v0.4 payload relocation run and a separate whole-range code-call inventory
were run on the available v2 XDF. Of 44 items:
- 26 produce at least one raw payload/anchor candidate;
- 37 produce at least one code-call-derived candidate;
- 43 produce at least one of either kind;
- 13 have at least one matching candidate location between methods;
- 37 payload searches report limits;
- **zero verified mappings**.

The code scan yielded 557 candidate locations across items, often
many plausible alternatives for a shared helper. The count is not a
coverage or confidence percentage. Candidate agreement is not independent
semantic validation. The v0.4 local coast match further distinguishes
the nonnegative/negative pair by the same exclusive fall-through/taken
edge of a local conditional branch; all alternatives remain in the output.

### Previously unlocated full-range transfer curve

The sole item without a raw or code-prefix candidate in the 44-item
automated run is the XDF-labelled 101x1 float MAF transfer curve
(source first cell 0x1EB35C). Manual independent decoding reveals why:
source 0x127558 and 0x127634 call the same 101-point float helper
0xF8E38. The corresponding target local computation has two separate
33-cell unsigned-word tables at 0x1EAA9C and 0x1EAADE (distinct ranges
selected by float comparison), both read through 0xEC1D4 at
0x116308 / 0x11633C (also at 0x116468 / 0x116498, exact call
sites). The target table spans are contiguous, each 66 bytes; the
lower-span final raw value equals the upper-span first raw value.
The target helper scales via a supplied float factor (one observed
path 1/128) and interpolates based on supplied count. The source
clamped normalization uses raw float bounds 0 and 15000 in the observed
path; target branches use 1000, 5800, 12200. This is a **candidate
change of representation**, not a relocated 101x1 array: do not
copy the source XDF format to the target or treat these as a verified
matching physical transfer function. The actual signal identity is
unverified. Consequently all 44 available XDF items have been
investigated to at least an automated or manual candidate level,
but resolution/verification remains incomplete.

## 7. External evidence and limitations

The supplied private repo's recursive tree contains only two unique
2 MiB image blobs; repeated reads are duplicates. The pinned PCM Hammer
test corpus contains only one full E38 image and smaller kernel binaries.
The [LSxHunter 12612381 release](https://lsxhunter.com/library/e38/12612381/)
provides an experimental XDF, not an independently authenticated matching
image. Other public listings were found but do not establish authorized
binary access or independent parameter ground truth. No third image
was downloaded, purchased or asserted as authenticated.

The public 12624402 / 12612381 experimental definitions are useful
candidate references but do not certify absolute physical semantics.
No parameter was promoted to verified, no new XDF was exported, and
no binary has been changed. The original images remain at the same digests.
Further bounded alias/value-flow research is technically possible; these
results are not a claim that all offline reverse engineering has been
exhausted. See the durable task register.

## Reproduce

From `work/e38-map-engine`, execute:

```powershell
python -m unittest discover -s tests -q
python ../../outputs/E38-RAM-Lineage-v4-Check.py ../read1.bin ../test.bin --out ../../outputs/E38-RAM-Lineage-v4-Evidence.json
python ppc_llvm.py ../read1.bin 0x14a80 0x14ad8
python ppc_llvm.py ../test.bin 0x133d0 0x13428
```

See the updated README for raw relocation, XDF code catalog, summary, local
control-flow and cross-image candidate matching commands. The saved evidence
records summarize bounded checks; they do not independently validate a memory
map, full CFG, real-world signal labels, or runtime spark behavior.
