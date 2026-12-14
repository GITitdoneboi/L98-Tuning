# E38 RAM and spark lineage: offline continuation v3

15 December 2026. **Research only; no calibration changes or verified XDF.** This continues `E38-Spark-Cross-OS-Code-Trace-v2.md`, including its image provenance and ROM-address-as-file-offset assumption. Static code is not an execution trace. Physical names and units below remain hypotheses unless explicitly identified as numeric machine behavior.

## Inputs and coverage

The 2 MiB source `2026-12-14\che\work\read1.bin` has SHA-256 `d7bb0384a75ec1a38800e5968833d35edc42e7bdfdcb4e9aa17d6cc9f25e833c`; target `2026-12-14\che\work\test.bin` has SHA-256 `6ef498b09329b39361265d42338d5e501655e688bfab3de7de8c032a43da6575`. OS labels 12624402 and 12607218 are as described in the prior provenance reports, not newly independently authenticated here. See `E38-12607218-Test-Image-Review.md` for target rights and ground-truth limits. No third independently identified, lawfully usable ground-truthed OS image was established; local small kernel files are not ECU calibration images. The 12612381 XDF alone is not a matching image.

The v0.3.0 bounded scanner examines aligned words in `[0x10000, 0x1C0000)`, treating supported instructions as code candidates. It invalidates register constants across branches and unsupported instructions. It supports selected displacement and indexed loads/stores when the complete effective address is known, and separately reports constructed address candidates. It does **not** follow a register across branches, dereference unknown pointers, resolve indexed accesses with unknown indices, detect overlapping accesses at a different start address, or separate all code from data. Thus counts are neither exhaustive nor proven executed. It reported 5,858/4,815 unresolved indexed accesses in the respective scans, a count of unresolved indexed instruction candidates, not a count of accesses to these four signals.

## RAM signal lineage

| Source / target | Selected new static observations | Remaining interpretation |
|---|---|---|
| `0x3FCC4C` / `0x3FCC7C` | Source `0x174F5C-0x174F74` passes header `0x1F6CB4` and unsigned RAM `0x3FCF78` to `0x14F48`, then stores its result. Target `0x156ACC-0x156AE4` passes unsigned `0x3FCF6C` and raw bounds `0x0280`, `0x2A80` to `0x1454C`, then stores its result. Both are read by the base-map paths noted in v2. | Similar consumer role does not prove identical producer semantics, air mass, load or units. The two producer shapes differ. Trace the upstream inputs and both helpers before asserting equivalence. |
| `0x3FC906` / `0x3FC91A` | Initializer `0x1742A0` / `0x15660C` stores 1. The dispatcher constructs the state address in `r29` / `r30` at `0x170AC0` / `0x1530D4`, then writes via `0(r29)` / `0(r30)` across branches. See state diagram. | The straight-line xref found only the initializer as a resolved store; this is **not** the only writer. Register-held pointer inspection reveals additional stores. Physical state is unknown. |
| `0x3FDF9E` / `0x3FDF1E` | Source at `0x10D000-0x10D00C` computes saturating signed-16 subtraction of unsigned `0x3FDF0A` minus unsigned `0x3FDFA2`, then may select a different subtraction result. Target `0x0FCFAC-0x0FCFC8` analogously subtracts `0x3FDF22` from `0x3FDE7A`. Corresponding subtraction helper bodies `0x13DD8` and `0x14884` are byte-identical. Source `0x10D0E4-0x10D108` and target `0x0FD09C-0x0FD0C0` either store a coefficient-scaled selected value or the selected value directly, depending on flags; initialization also stores zero. | The raw subtraction is a concrete upstream dependency, not proof either operand is a desired/actual RPM. Conditional selection, coefficient and previous-state logic mean the coast input is not established as an instantaneous simple difference. |
| `0x3FCC46` / `0x3FCC76` | Source `0x17513C`, `0x175180-0x175194` reads signed `0x3FCBDA`, normalizes raw bounds -5120..15360 and stores the result. Target `0x156CE8`, `0x156D2C-0x156D40` similarly reads signed `0x3FCB96` and uses those bounds. Other direct stores exist in each image. | A 0..65535 normalized fraction is supported for these paths. Earlier source work links `0x3FCBDA` to a conditioned, selected temperature-like quantity and generic coolant-spark definitions: see `Ghost-Cam-Offline-Follow-up.md`. That is consistent with, but does not prove, coolant temperature or target physical units. |

The previous same-OS XDF and the independent generic UniversalPatcher E38 rule supply supporting context for the temperature-like hypothesis, but do not validate this specific RAM value or OS mapping. The generic rule is not an independently measured 12607218 signal. No independent document in the available local review proved the four physical labels.

One layer farther upstream, source `0x10BF28-0x10BF58` initializes `0x3FDF0A` from `0x3FE160`; target `0x0FBD68-0x0FBD84` initializes `0x3FDE7A` from `0x3FE0B8`. These are initialization paths, not proof of their current values or all writers. Source `0x10D9F4-0x10DA60` either copies unsigned `0x241790` into `0x3FDFA2` or passes the retained value, that input and a coefficient to a helper and writes its result through a pointer. Target `0x0FCEE4-0x0FCF50` does the analogous selection for `0x3FDF22`, but its input is unsigned `0x3FCBE4`; the input addresses and conditions differ. `spark-inputs-*-v030.json` records bounded reference candidates, including the constructed pointers; it cannot exhaustively trace their aliases.

The target conditioned-input path at `0x096DC0-0x096E04` selects between signed `0x240D30` and `0x3FDFE2` under flags, then stores to `0x3FCB96`. A separate path at `0x096E0C-0x096EA8` stores a held/updated value from `0x3FCB9C` there. This supports a selected or conditioned input rather than a guaranteed direct sensor reading; neither source's physical identity is independently established.

## State-machine evidence

Both entry routines load their state and indirect-jump through eight 32-bit entries: source table `0x170AEC`, target `0x153100`. For indices 0..7, the corresponding labels are respectively:

```
source: 170CF0 170D1C 170D70 170E54 171078 170B0C 1714EC 171304
target: 153298 1532C4 153318 15340C 1535A4 153120 1539B0 153834
```

In the following diagram, edges mean a conditional assignment in the corresponding indexed handler, not a statement that all combinations are reachable. It is intentionally a **partial** transition graph; other paths, pointer aliases and scheduler behavior remain unverified. In particular no named vehicle modes should be inferred.

```mermaid
stateDiagram-v2
    [*] --> S1: initializer writes 1
    S0 --> S1: flag condition
    S1 --> S2: flag condition
    S2 --> S1: condition
    S2 --> S3: condition
    S2 --> S5: condition
    S5 --> S2: ordered flags
    S5 --> S3: ordered flags
    S5 --> S4: condition
    S5 --> S7: condition
    S5 --> S1: condition
```

For example, in the source state-5 handler, if earlier branches do not divert it, a nonzero byte at `0x3FD1BD` selects state 3 (`0x170C88-0x170C9C`); otherwise a nonzero byte at `0x3FD1BC` selects state 2 (`0x170CBC-0x170CD0`). Target uses bytes `0x3FD141` and `0x3FD140` at `0x153230-0x153278`. Other higher-priority conditions exist and differ across images. State 3 and state 2 are subsequently routed to the respective coast and base lookup paths by the separate dispatcher in v2; this does not establish actual operation, neutral, clutch or coast-down.

## Fixed-point and spark output boundary

For the specific floor-axis call, source helper `0x13C8C` and target helper `0x14590` compare against the supplied signed input bounds, return 0 at or below -5120 and 65535 at or above 15360, and use unsigned integer division of `(input - lower) << 16` by 20480 for interior values. The implementations differ in register/sign-extension details; their equivalence is only claimed for this sign-extended call context.

The byte-identical signed multiply/shift helpers at source `0x14E70` and target `0x13C3C` use `mullw`, arithmetic right shift, and `addze` correction on negative shifted results before clamping to signed 16-bit. `mullw` retains the low 32 bits; this is not a claim of unbounded-precision multiplication. The caller at source `0x10D0E4-0x10D0FC` uses shift 15 and a coefficient from `0x1E5B9E`; the target analogous call uses `0x1E55B0`. Dividing a provisional coefficient by 32768 is a fixed-point interpretation, not a proven physical conversion.

The signed lookup body still contains instructions shown as `.byte` by the available Capstone version at source `0x14AB0-0x14AB4`. The installed `C:\msys64\ucrt64\bin\objdump.exe` and `C:\msys64\usr\bin\objdump.exe` do not advertise a PowerPC backend. The available REA provider previously rejected the headerless image; no separate Ghidra setup or installation was authorized. Therefore interpolation rounding/overflow, complete helper behavior and absolute angle scaling are **not independently reconstructed**. Byte identity between helpers is not independent decoding.

```mermaid
flowchart LR
    A["Internal state 2"] --> B["Base map and correction routine"]
    B --> C["Working values"]
    D["Normalized conditioned input"] --> E["Signed floor lookup"]
    C --> F["Raise working values to floor"]
    E --> F
    F --> G["Apply separately computed upper bounds"]
    G --> H["Store scalar and indexed working outputs"]
    H --> J{"Separate internal flag"}
    J -->|"zero"| K["Copy scalar and indexed working outputs"]
    J -->|"nonzero"| L["Select separate signed constant"]
    K --> M["Further routines"]
    L --> M
    M --> I["Final spark arbitration unknown"]
```

The state-2 path directly calls the correction routine and then the routine containing these bounds at source `0x173678-0x17367C` and target `0x156234-0x156238`. After floor and upper-bound comparisons the latter stores scalar `0x3FC9BA` (`0x1726F0`) and indexed values based at `0x3FC9BC` (`0x172708-0x172718`); the target stores scalar `0x3FC9C6` (`0x154544`) and indexed values based at `0x3FC9C8` (`0x15455C-0x15456C`). A later upper bound can override the earlier floor.

On return, a separate byte at source `0x24223E` / target `0x241E9A` chooses between copying those scalar/indexed working values and using a signed constant from source `0x1F9552` / target `0x1F92BA` instead (`0x173680-0x173714`, `0x15623C-0x1562D0`). The source copy writes scalar `0x3FC962` and `0x3FC964` plus indexed values based at `0x3FC9FA`; target writes `0x3FC974`, `0x3FCA78`, plus indexed values based at `0x3FCA08`. The path then calls two more routines: source `0x173CA0` and `0x174128`, target `0x155BC8` and `0x155EEC`. The source routines contain further state and flag conditions; their full effects and later consumers remain unresolved. The flag's physical meaning, array indices, and final commanded spark are not established. This diagram is a local state-2 chain, not a complete arbitration graph or a claim about state 3.

## Confidence and actionable gaps

| Dimension | Assessment |
|---|---|
| Local address correspondence | Code-supported candidate for the selected paths; independent memory-map and full CFG review absent. |
| Physical semantics | Low: XDF/generic-rule labels are hypotheses, especially for target. |
| Scaling | Numeric normalization and selected helper instructions supported in bounded contexts; absolute units and full interpolation unverified. |
| Activation | Internal state values, selected branches and some priorities observed; real operating conditions and complete scheduling unknown. |
| Runtime | Not verified; no vehicle, ECU or adapter was contacted. |

Priority: (1) obtain a preauthorized independent PowerPC disassembler with raw big-endian memory-map support and decode the missing lookup instructions; (2) follow the dispatcher pointer through all branches and trace writers of the two error operands and the selected temperature-like input in both images; (3) follow indexed output consumers and final spark arbitration, with independent axis/unit evidence; (4) acquire a lawfully usable third OS image with independent OS/segment and table ground truth. Live data might help later, but does not by itself prove a lookup; any connection requires fresh specific approval.

## Reproducibility and mapper output

The updated `2026-12-14\che\work\e38-map-engine` includes `ppc_evidence.py` and new `ppc-xrefs` and `ppc-match` commands. `runs\ram-12624402-v030.json`, `runs\ram-12607218-v030.json` and the two `runs\spark-output-*-v030.json` files contain bounded access candidates. `runs\spark-code-candidates-v030.json` records the source coast-positive header `0x1FA04C` against target headers `0x1F9DB4` and `0x1F9D70`. Both have matching helper prefixes and masked local instruction structure; only the first has the same immediately preceding conditional-branch encoding. Both remain candidates: branch adjacency is not a full CFG or proof. These locations are **headers**, not first cell offsets. The existing v0.2 relocation candidate database remains separate; no automated candidate was promoted to verified.

```powershell
python '.\2026-12-14\che\outputs\E38-RAM-Lineage-v3-Check.py' `
  '.\2026-12-14\che\work\read1.bin' '.\2026-12-14\che\work\test.bin'
$env:PYTHONDONTWRITEBYTECODE = '1'
python -m unittest discover -s '.\2026-12-14\che\work\e38-map-engine\tests' -q
```

The checker verifies exact hashes, selected raw words, jump-table data and two helper-byte matches. It does not validate the full diagram, operand meanings, runtime paths or numerical reconstruction. Scanner commands and limitations are in the mapper README. No image, XDF, calibration, hardware or vehicle state was modified.
