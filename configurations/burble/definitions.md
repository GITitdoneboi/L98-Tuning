# Overrun / burble calibration definitions

This register separates **coast-down / DFCO (deceleration fuel cut-off)** items from the ghostcam idle-spark configuration. It distinguishes exported calibration IDs, XDF objects, binary-offset candidates and code-correlated paths. These evidence categories are not equivalent.

The EFILive exports are not cryptographically bound to either binary. A byte match supports an address candidate but does not establish semantic identity. Static code references do not establish activation in a real-world driving state or final spark delivered by the ECU.

## 1. Coast-down spark map and lookup candidates

### XDF coast-down spark object

| Property | Recorded value |
|---|---|
| XDF name | Spark advance, coast down |
| XDF unique ID | `0x15` |
| Start offset | `0x1F9BC7` |
| Dimensions | 33 × 33 |
| Encoding | Signed 8-bit |
| XDF scaling | X / 2 degrees |
| Storage | Column-major |
| Airflow-axis labels | 0.08 and 0.12 g/cyl; physical axis meaning unresolved |

The map occupies `0x1F9BC7–0x1FA008` (end exclusive); the next candidate table B5123 starts at `0x1FA00A`, leaving a two-byte gap. These values describe the XDF object and its layout.

**Identity caveat:** EFILive B5122 is named Coast Down Spark and has a same-address export-payload candidate at `0x1F9BC7`, but the paired mapper did not establish a direct code reference for that B5122 candidate. The separate static coast-routine trace identifies a base-map lookup at `0x1F992F`. Runtime linkage of the `0x1F9BC7` object, airflow-axis meaning and final spark remain unresolved.

### Sign-split coast correction curves

| EFILive ID candidate | Definition | Candidate offset | Format | Code evidence |
|---|---|---:|---|---|
| B5123 | Coast Down Spark High RPM Correction | `0x1FA00A` | 33 signed BE16, `/128` | Static coast routine loads this count-33 curve on the negative processed-error branch. |
| B5124 | Coast Down Spark Low RPM Correction | `0x1FA04E` | 33 signed BE16, `/128` | Static coast routine loads this count-33 curve on the nonnegative processed-error branch. |

The VE/G8 paired exports differ in 31/33 B5123 cells and 32/33 B5124 cells. The branch/call evidence supports the two local lookup paths. Physical axis semantics, activation conditions and final delivered spark are unresolved.

## 2. Additional DFCO / overrun definitions

These identifiers are present in the VE/G8 EFILive exports. Where a unique address and code reference were not established, the register records an export-level definition or a bounded binary candidate. The table lists differing comparison items; unchanged B2422 (DFCO Cat Protection, 1.5 seconds in both exports) is intentionally omitted.

| ID | EFILive definition | VE vs G8 comparison | Binary mapping status |
|---|---|---|---|
| B5148 | DFCO Spark Transition Delay | TPS-indexed reference-pulse curve differs | No shared offset established in the bounded scan |
| B5149 | DFCO Enter Spark Timing | VE is flat 5°; G8 is flat 10° | Low-information scan did not establish a unique offset |
| B5150 | DFCO Exit Spark Timing | VE runs from −17°/−20° toward −5°; G8 runs from −10° toward +10° | Candidate at `0x1FA987`, signed byte `/2`; no direct code reference |
| B2416 | DFCO Injector Cut Delay | VE is 90–250 crank pulses; G8 is zero throughout | Low-information scan truncated; no shared offset established |
| B2407 | DFCO Injector Shutoff Delay | VE is zero for all cylinders; G8 is 8–64 crank pulses | No confirmed binary address |
| B2401 | DFCO Entry Delay | VE 0.1 s across gears; G8 0.3–0.4 s | No confirmed binary address |
| B2418 | DFCO Spark Blend | VE rises from 90 to 250 reference pulses; G8 rises from 0 to 60 | Ambiguous candidates at `0x1FA14C` / `0x1FA14D`; encoding not unique |
| B2402 | DFCO Speed Thresholds | Gear-specific enable/disable thresholds differ | Candidate `0x1FA922`, 6 × 2 BE16 `/128`; signedness/semantics unresolved |
| B2409 | DFCO RPM Disable | VE 1100 RPM; G8 1340 RPM | Scalar candidate `0x1FA91C`, BE16 `/8`; no code/axis confirmation |
| B2410 | DFCO RPM Enable | VE 1250 RPM; G8 1500 RPM | Candidate `0x1FA916`, BE16 `/8`; another encoding search was truncated |
| B2413 | Fuel Cut Transitions | VE 40; G8 500 | No visible candidate under tested hypotheses |
| B2411 | DFCO Coast Spark Exit | VE 125; G8 200 | No visible candidate under tested hypotheses |
| B2415 | DFCO RPM Delta Exit | VE 200 RPM; G8 300 RPM | Scalar candidate `0x1FA950`, BE16 `/8`; no semantic confirmation |
| B0804 | Catalytic Converter Protection Enable | VE No; G8 Yes | Export-level setting difference |

B2416 and B2407 are exported as crank pulses, not milliseconds. B5148 is expressed in reference pulses. The corresponding pulse-clock semantics and conversion to elapsed time are not established by these exports.

## 3. Separation from Ghostcam

The P/N idle ghostcam correction curves are:

- B5131 — P/N idle underspeed spark correction.
- B5130 — P/N idle overspeed spark correction.

These are 33-point one-dimensional correction curves. They are separate from the 33 × 33 coast-down spark object and the DFCO entry/exit definitions.

B5128/B5129 are In-Gear idle corrections. B5104 is base idle spark. B5132 is minimum idle spark. Their meanings and selector behaviour are specific to the target OS definition.

## 4. Protection and calibration boundary

The VE/G8 export comparison shows B0804 catalytic-converter protection as No in the VE export and Yes in the G8 export. This is a protection-setting difference.

The register contains calibration definitions and mapping evidence. The values are comparison data, not a set of target calibration values. Address identity, axes, encoding, active strategy and runtime behaviour have differing levels of evidence.

## 5. Scope and limitations

This is a mapping reference for the 12624402 worked example, not a complete XDF or calibration package. Original binary images, XDF payloads and EFILive exports are not distributed in this repository. Candidate addresses and interpretations retain the evidence limitations stated in this document.
