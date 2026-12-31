# Burble / overrun calibration definitions

## Start here: what these tables relate to

This register covers calibration items associated with **coast-down**, **overrun spark** and **deceleration fuel cut-off (DFCO)** on the GM E38.

- **Coast-down / overrun** is the period when the driver lifts off the accelerator while the vehicle is still moving.
- **DFCO** is the ECU strategy that can stop fuel injection during deceleration. Fuel is restored when the strategy's exit conditions are met.
- **Spark timing** is the point in the engine cycle when the spark plug fires. Advancing or retarding spark can affect torque and exhaust energy, but the final timing is also influenced by other ECU controls.
- A **burble** is an exhaust sound. It is not controlled by one calibration item alone; fuel-cut entry/exit, spark, operating conditions and exhaust hardware all matter.

The tables below document the definitions and mapping evidence behind the VE's existing burble calibration. The owner has confirmed that this calibration works on the vehicle and has personally heard its exhaust sound. This register explains the calibration; it is not a set of values to copy into another vehicle.

## 1. Main coast-down spark definitions

### B5122 — Coast Down Spark

The VE EFILive export contains a distinctive low-airflow region: the two columns labelled 0.08 and 0.12 g/cyl show −5° from 1,400 to 4,400 RPM. The corresponding G8 export cells remain positive.

This pattern is consistent with deliberate coast-down spark retard in the VE export. However, the binary mapping is unresolved:

- An XDF object named **Spark advance, coast down** starts at file offset `0x1F9BC7`. It is a 33 × 33 signed 8-bit map, scaled by dividing stored values by 2.
- The EFILive B5122 payload has a same-address candidate, but the reviewed code trace identifies a separate coast base-map lookup at `0x1F992F`.
- The 33 × 33 candidate span also overlaps the first two bytes of the B5123 candidate address. This is another reason not to call the B5122 identity confirmed.

The labels and address are useful research clues, not proof that the ECU reads this exact object in the way the export describes it.

### B5123 and B5124 — coast-down correction curves

| Calibration ID | Export definition | Candidate file offset | Stored format | Evidence |
|---|---|---:|---|---|
| B5123 | Coast Down Spark High RPM Correction | `0x1FA00A` | 33 signed big-endian 16-bit points; divide by 128 for degrees | Static code trace associates this curve with the negative processed-error branch. |
| B5124 | Coast Down Spark Low RPM Correction | `0x1FA04E` | 33 signed big-endian 16-bit points; divide by 128 for degrees | Static code trace associates this curve with the nonnegative processed-error branch. |

A **processed-error branch** means the code has calculated an internal error value and follows a different path depending on whether that value is negative or nonnegative. The export's axis label alone does not prove that this value is simply instantaneous engine RPM error.

The reviewed VE/G8 exports differ in 31 of 33 B5123 points and 32 of 33 B5124 points. The code lookup evidence supports the two candidate addresses, but the physical axis meaning, real-world activation conditions and final delivered spark remain unverified.

## 2. Other DFCO and overrun definitions

The following items differ between the VE and G8 EFILive exports. An EFILive difference is not, by itself, proof of a confirmed binary address or of a change that should be copied into another vehicle.

| ID | Plain-English description | VE vs G8 export difference | Mapping status |
|---|---|---|---|
| B5148 | Spark transition delay | Throttle-position-indexed reference-pulse curve differs. | No shared binary offset established. |
| B5149 | Spark timing when DFCO begins | VE is 5° throughout; G8 is 10° throughout. | No unique binary offset established. |
| B5150 | Spark timing when DFCO ends | VE curve ranges from −20° to −5°; G8 ranges from −10° to +10°. | Candidate at `0x1FA987`; no direct code reference. |
| B2416 | Delay before injector cut | VE export shows 90–250 crank pulses; G8 shows zero. | Search was incomplete; no shared offset established. |
| B2407 | Per-cylinder injector shutoff delay | VE shows zero for all cylinders; G8 shows 8–64 crank pulses. | No confirmed binary address. |
| B2401 | Delay before DFCO entry | VE shows 0.1 seconds in each gear; G8 shows 0.3–0.4 seconds. | No confirmed binary address. |
| B2418 | DFCO spark blend | VE rises from 90 to 250 reference pulses; G8 rises from 0 to 60. | Multiple possible offsets; encoding not unique. |
| B2402 | DFCO speed thresholds | Gear-specific enable/disable values differ. | Candidate at `0x1FA922`; signedness and meaning unresolved. |
| B2409 | RPM threshold for DFCO disable | VE shows 1,100 RPM; G8 shows 1,340 RPM. | Scalar candidate at `0x1FA91C`; meaning not confirmed. |
| B2410 | RPM threshold for DFCO enable | VE shows 1,250 RPM; G8 shows 1,500 RPM. | Candidate at `0x1FA916`; uniqueness not established. |
| B2413 | Fuel-cut transition count | VE shows 40; G8 shows 500. | No candidate found under the tested search methods. |
| B2411 | Coast-spark exit count | VE shows 125; G8 shows 200. | No candidate found under the tested search methods. |
| B2415 | RPM difference used for DFCO exit | VE shows 200 RPM; G8 shows 300 RPM. | Scalar candidate at `0x1FA950`; meaning not confirmed. |
| B0804 | Catalytic-converter protection enable | VE export says No; G8 export says Yes. | Export-level setting difference. |

B2422 — DFCO Cat Protection — is not included in the difference table because both exports show 1.5 seconds. It is unchanged in this comparison.

### A note about pulse-based values

Some exported delays are expressed in **crank pulses** or **reference pulses**, not milliseconds. A pulse count cannot be converted into a time without knowing the clock or event rate used by the ECU. The values above are therefore kept in their exported units.

## 3. How this differs from ghost-cam

The P/N idle ghost-cam pair is separate:

- B5131 — P/N idle underspeed spark correction.
- B5130 — P/N idle overspeed spark correction.

Those are 33-point, one-dimensional idle correction curves. The B5122 candidate is a 33 × 33 coast-down map, while B5123/B5124 are 33-point coast-down correction curves. They operate in different strategies and should not be confused.

B5128/B5129 are the In-Gear idle correction pair. B5104 is base idle spark. B5132 is minimum idle spark. They are listed here only to distinguish the idle strategy from the overrun strategy.

## 4. Protection and interpretation

B0804 is a catalytic-converter protection setting. The VE export says No and the G8 export says Yes. This is a difference between the exports, not evidence that the setting should be changed. It is not a burble adjustment target.

The G8 comparison file is a same-OS calibration sample. Its provenance and manual-transmission equivalence are not independently authenticated. Its values are comparison evidence, not a calibration recipe for the VE manual.

## 5. Glossary

| Term | Meaning |
|---|---|
| Calibration ID | EFILive's identifier for a named calibration item. |
| File offset | A byte location inside the saved calibration image; it is not a live ECU memory address. |
| XDF | A definition file that tells tuning software how to display and scale calibration data. |
| Signed value | A stored number that can represent positive or negative values. |
| Big-endian (BE16) | A 16-bit number stored with its most significant byte first. |
| Scale `/128` | Divide the stored integer by 128 to get the displayed engineering value, here degrees. |
| Static code evidence | A lookup or branch found by examining ECU code, not by observing a live vehicle. |

## 6. Scope and evidence limits

This register concerns the 2008 VE SS L98 manual, GM E38, OSID 12624402. It records export definitions, binary candidates and static code evidence. It does not claim that every candidate is correctly identified or active in every operating condition.

The original binary images, EFILive exports and XDF payloads are not distributed in this repository. No modified calibration binary or ready-to-flash burble tune is included.
