# E38 persistent offline task register — v4 checkpoint

Initial checkpoint: 15 December 2026. Continue autonomously from this
register; do not confuse "candidate" with "verified", and do not modify
firmware, XDFs, calibrations, or interact with vehicle/ECU hardware.
Source of prior evidence: private L98-Tuning repository, v3 report,
and exact input hashes in E38-RAM-Spark-Lineage-v4.md.

Status vocabulary: DONE = bounded milestone completed and reproducible;
PARTIAL = concrete evidence added but offline research remains;
EXTERNAL = a specific missing capability/input/ground truth blocks that
part of the task. External blockers do not cancel other actionable work.

| ID | Work | Status | Evidence / next action |
|---|---|---|---|
| R01 | Recover exact research workspace | DONE | GitHub source/target image blobs and mapper/test source recovered; exact hashes agree; device offline. |
| R02 | Regression baseline | DONE | All three previous byte checkers and 30 original unit tests passed. |
| R03 | Independent PPC decoder | DONE (bounded) | LLVM 19.1 PPC backend; legacy mcrxr independently checked against architecture encoding. |
| R04 | Full decompiler and verified memory map | EXTERNAL/PARTIAL | No Ghidra installed, GNU objdump x86 only, restricted package network; LLVM alternative used. Hardware/architecture documentation and verified map still missing. Revisit once a suitable toolchain is available. |
| R05 | Cross-OS lookup numeric models | DONE (selected scope) | 976,186 numeric comparisons on exact images; full uint16 domain for chosen 1D/normalization helpers; sampled 2D/blend. No physical units claimed. |
| R06 | State-dispatch local assignments | DONE (local) | All eight local jump-table entries, 26 state-store sites each, identical sets; exact store PCs in evidence JSON. |
| R07 | Complete predicates, state reachability, scheduling | PARTIAL | State assignment graph and some local predicates recovered; full cross-function predicates, alias effects, scheduler branches remain. Implement symbolic compare/path predicates and refine call summaries. |
| R08 | Base second-axis semantics | PARTIAL | Exact numerical equivalence and float input lineage; 8x/128x producer variants identified. Continue upstream float dataflow and caller scheduling; physical units need independent sources. |
| R09 | Processed signed-error operands | PARTIAL | Additional pointer-held writer found; clamped input/retained value selection and further helper calls. Trace remaining writers of neighboring unsigned inputs and return values. |
| R10 | Conditioned floor-axis semantics | PARTIAL | Normalizer, 1/128 consumer multiplier, conditioned-input link to override. Physical sensor identity and units unknown. Continue upstream selection and external signal evidence. |
| R11 | Override flag writer and condition | DONE (local), PARTIAL (physical) | Writer and conjunction, both same raw threshold blocks; two earlier input writers unresolved. Continue their caller/alias lineage. |
| R12 | Spark arbitration | PARTIAL | Floor/cap, separate override constant, signed blend and another 1/128 conversion identified. Continue downstream float consumers, indexed readers, complete selection, limit and output chain. |
| R13 | Mapper: branch-aware and interprocedural evidence | DONE (bounded), PARTIAL (general) | v0.4 entry CFG, explicit jump targets, known base/overlap, FPR memory refs, direct callee argument propagation. Full interprocedural return and memory summaries, indirect pointer/array analysis remain. |
| R14 | Code-aware cross-image candidate discovery | DONE (bounded), PARTIAL (general) | r3 arguments at direct calls, same helper prefix, header and exclusive branch context; broader structural function matching and alternate pointer arguments remain. |
| R15 | Available XDF inventory | DONE (bounded) | All 44 v2 entries investigated; 43 automated candidate-bearing, remaining 101-float item has manually observed split 33+33 target representation candidate. Zero verified. |
| R16 | Larger v5 XDF / old run provenance | EXTERNAL | v5 definition not in repo tree; only v2 44-item definition available. Do not pretend to map missing 125-item XDF. Resume after obtaining exact referenced source XDF. |
| R17 | Independent third OS with ground truth | EXTERNAL | Repo has only 2 unique 2 MiB images, upstream test corpus one full E38; experimental 12612381 XDF alone is not a matching image. No independent authenticated and authorized third image established. |
| R18 | Runtime/physical ground truth | EXTERNAL | Independent sensor/unit/activation/actuator evidence not established; no hardware activity authorized. Seek documented provenance/independent offline traces first. Live activity is out of scope. |
| R19 | Versioned reproducibility and tests | DONE for checkpoint | v4 report, checker, evidence JSON, code catalog summary, coast matches, README and 43 passing tests. Regenerate large intermediate reports using commands, not necessarily commit them. |
| R20 | Full-project completion | PARTIAL | Bounded milestones complete; no claim that all E38 parameters or physically named states are verified. Remaining actionable offline research explicitly listed above. |

## Continuation order

1. Resolve direct call targets and build bounded, conservative return/value
   summaries for input and spark paths; improve conditional/alias analysis
   rather than repeatedly using only straight-line scans. Preserve "unknown".
2. Extend FPR input data-flow and caller tracing of the two conversion modes,
   conditioned temperature-like input and processed error operands.
3. Continue downstream float and indexed working-value consumers; pin
   each observed local result and its unit evidence.
4. Compare target split-curve representation against source float curve
   using independently checked numeric models (different input domains,
   both branches and explicit conversion factors). Do not export a copied
   101-point definition.
5. Extend function signatures, r4/etc pointer arguments, jump-table recovery
   and return summaries; add false-positive/false-negative synthetic tests.
6. Revisit missing v5 and third OS only when accessible and authorized.
   Re-run all numeric checks and regression tests after significant changes.
7. Reassess completion criteria from evidence, not from the number of report
   phases. Keep externally blocked and still-actionable tasks distinct.

All conclusions are offline research. Do not claim task exhaustion,
physical parameter verification, or final spark output until supported.
