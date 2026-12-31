# Overrun / burble calibration definitions

This register separates the **coast-down / DFCO (deceleration fuel cut-off)** items from the ghostcam idle-spark configuration. It distinguishes exported calibration IDs, XDF objects, binary-offset candidates and code-correlated paths. They are not all equally certain.

> **Important:** the EFILive export is not cryptographically bound to either binary. A byte match supports a candidate, not semantic identity. Static code references do not prove that a path activates during a particular real-world driving state or that a table value is final delivered spark.

## 1. Definitions used by the Stage 6 burble experiment

### XDF object edited by Stage 6

| Property | Recorded value |
|---|---|
| XDF name | Spark advance, coast down |
| XDF unique ID | `0x15` |
| Start offset | `0x1F9BC7` |
| Dimensions | 33 × 33 |
| Encoding | Signed 8-bit |
| XDF scaling | X / 2 degrees |
| Storage | Column-major |
| Candidate airflow columns edited | XDF labels 0.08 and 0.12 g/cyl; physical axis meaning unverified |
| Changed rows | RPM labels 2600–4400 |
| Candidate change | −5° plateau tapered in 0.5° steps to 0° |
| Stage 6 total byte differences | 24, including four Engine checksum bytes |
| Stage 6 candidate SHA-256 | `007D0F388754ADB4948E82370C7B8AB0BFFE69FA5CEDE47E7C25B155EB2E2986` |

The map occupies `0x1F9BC7–0x1FA008` (end exclusive); the next candidate table B5123 starts at `0x1FA00A`, leaving a two-byte gap. Stage 6 preserved B5123, B5124 and the Stage 5 ghostcam correction pair B5130/B5131 byte-for-byte.

**Identity caveat:** EFILive B5122 is named Coast Down Spark and has a same-address export-payload candidate at `0x1F9BC7`, but the paired mapper did not establish a direct code reference for that B5122 candidate. The separate static coast-routine trace identifies a base-map lookup at `0x1F992F`. Do not collapse these observations into a claim that runtime use of the `0x1F9BC7` object is fully proven. Stage 6 records what was actually changed in the XDF-defined object; runtime activation, airflow-axis meaning and final spark remain unresolved.

### Sign-split coast correction curves

| EFILive ID candidate | Definition | Candidate offset | Format | Code evidence |
|---|---|---:|---|---|
| B5123 | Coast Down Spark High RPM Correction | `0x1FA00A` | 33 signed BE16, `/128` | Static coast routine loads this count-33 curve on the negative processed-error branch. |
| B5124 | Coast Down Spark Low RPM Correction | `0x1FA04E` | 33 signed BE16, `/128` | Static coast routine loads this count-33 curve on the nonnegative processed-error branch. |

The VE/G8 paired exports differ in 31/33 B5123 cells and 32/33 B5124 cells. The branch/call evidence supports the two local lookup paths, but does not prove physical axis semantics, activation conditions or final spark delivered by the ECU.

## 2. Additional DFCO / overrun definitions

These identifiers are present in the VE/G8 EFILive exports. Where a unique address and code reference were not established, this register deliberately leaves them as export-level definitions or bounded binary candidates.

| ID | EFILive definition | VE vs G8 comparison | Binary mapping status |
|---|---|---|---|
| B5148 | DFCO Spark Transition Delay | TPS-indexed reference-pulse curve differs | No shared offset established in the bounded scan |
| B5149 | DFCO Enter Spark Timing | VE is flat 5°; G8 is flat 10° | Low-information scan did not establish a unique offset |
| B5150 | DFCO Exit Spark Timing | VE runs from −17°/−20° toward −5°; G8 runs from −10° toward +10° | Candidate at `0x1FA987`, signed byte `/2`; no direct code reference |
| B2416 | DFCO Injector Cut Delay | VE is 90–250 crank pulses; G8 is zero throughout | Low-information scan truncated; no shared offset established |
| B2407 | DFCO Injector Shutoff Delay | VE is zero for all cylinders; G8 is 8–64 crank pulses | No confirmed binary address |
| B2401 | DFCO Entry Delay | VE 0.1 s across gears; G8 0.3–0.4 s | No confirmed binary address |
| B2418 | DFCO Spark Blend | VE rises from 90 to 250 reference pulses; G8 rises from 0 to 60 | Ambiguous candidates at `0x1FA14C` / `0x1FA14D`; encoding not unique |
| B2402 | DFCO Speed Thresholds | Gear-specific enable/disable thresholds differ | Candidate `0x1FA922`, 6 × 2 BE16 `/128`; signedness/semantics unverified |
| B2409 | DFCO RPM Disable | VE 1100 RPM; G8 1340 RPM | Scalar candidate `0x1FA91C`, BE16 `/8`; no code/axis confirmation |
| B2410 | DFCO RPM Enable | VE 1250 RPM; G8 1500 RPM | Candidate `0x1FA916`, BE16 `/8`; another encoding search was truncated |
| B2413 | Fuel Cut Transitions | VE 40; G8 500 | No visible candidate under tested hypotheses |
| B2411 | DFCO Coast Spark Exit | VE 125; G8 200 | No visible candidate under tested hypotheses |
| B2415 | DFCO RPM Delta Exit | VE 200 RPM; G8 300 RPM | Scalar candidate `0x1FA950`, BE16 `/8`; no semantic confirmation |
| B2422 | DFCO Cat Protection | 1.5 s in VE and G8 | No difference in the compared exports |
| B0804 | Catalytic Converter Protection Enable | VE No; G8 Yes | Export-level setting difference; do not copy without a separate protection review |

**Units matter:** B2416 and B2407 are exported as crank pulses, not milliseconds. Do not convert them to elapsed time without a verified pulse clock/semantics. B5148 is in reference pulses. Do not infer actual fuel-cut duration from these table values alone.

## 3. Separation from Ghostcam

The following are the P/N idle ghostcam correction curves and stay in the **Ghostcam** configuration, not this burble register:

- B5131 — P/N idle underspeed spark correction.
- B5130 — P/N idle overspeed spark correction.

The Stage 5 ghostcam experiment made these two 33-point curves flat at every non-zero RPM-error point: B5131 +14° and B5130 −12°, with the zero-error point left at 0°. Stage 6 overrun used Stage 5 as its source and preserved both curves. The Stage 9 ghostcam candidate is a later flat-curve experiment (+18° / −12°); it is not a burble change.

Also keep B5128/B5129 (In-Gear idle corrections), B5104 (base idle spark) and B5132 (minimum idle spark) out of the burble change set unless a separate, documented experiment explicitly requires them.

## 4. Protection and calibration boundary

The VE/G8 export comparison shows B0804 catalytic-converter protection as No in the VE export and Yes in the G8 export. This is a protection-related difference, not a power or sound improvement. Do not import the G8 setting or disable additional protections as part of a burble experiment.

No values in this register are recommendations. Before using any definition, verify the exact OS, XDF, table dimensions, axis meaning, encoding, active strategy, hardware configuration and calibration readback. Keep the ghostcam and burble candidate lineages separate. Stage 6 was user-reported flashed on 31 December 2026; a post-flash ECU readback and vehicle validation are not yet documented.

## 5. Local evidence

- Paired EFILive/G8 correlation: `E:\\L98 Tuning\\2026-12-14\\che\\outputs\\E38-EFILive-Calibration-Correlation-v3.md`, stable ID `f2de7141-a4c6-50c2-927a-3eaaa48286d7`.
- Overrun/burble binary mapping: `E:\\L98 Tuning\\2026-12-14\\che\\outputs\\E38-Overrun-Burble-Binary-Mapping-v1.md`, stable ID `09d9a167-9d49-5461-980e-b32452e6abe2`.
- Stage 6 change and checksum report: `E:\\L98 Tuning\\OVERRUN-BURBLE\\STAGE6\\STAGE6_OVERRUN_UPPER_RPM_TAPER_20261227.md`, stable ID `ea9168d2-7921-5cff-a980-dbe2413ae942`.
- Hash-bound cross-OS coast-path trace: `E:\\L98 Tuning\\2026-12-14\\che\\outputs\\E38-Spark-Cross-OS-Code-Trace-v2.md`.
