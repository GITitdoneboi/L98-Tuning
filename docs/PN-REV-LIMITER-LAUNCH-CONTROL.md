# P/N RPM limiter research and launch-control implications

**Target:** 2008 Holden VE Series I SS Sportwagon, L98 6.0 L manual, GM E38, OSID 12624402  
**Research state:** offline static analysis and detached PPC emulation; no vehicle operation or ECU programming from this work.

## Executive summary

The investigation has identified a way to introduce an additional stationary RPM-limit candidate into the existing E38 minimum-RPM arbitration routine at `0xB2C34`. The candidate is evaluated at the final arbitration seam (`0xB2E9C`), after the factory P/N/range, cold-engine, oil-temperature and other conditional candidates have competed. If eligible, it can lower the selected minimum; it does not replace the factory candidates.

The stationary predicate is based on the selected raw-speed input being both valid and exactly zero:

- `0x3FCBFC == 0`: speed input valid.
- `0x3FCBFA == 0`: exact raw zero.

This is deliberately stricter than a displayed 0 km/h PID, and it is not proof of physical Neutral or clutch position. It therefore provides a plausible stationary-condition input for a future launch-control strategy, but not a complete launch-control state definition.

The investigation also exercised the proposed helper in detached offline emulation. Candidate-build identifiers and private iteration details are intentionally excluded from this public-facing research summary.
## 1. Existing P/N limiter path

The original `0xB2C34` routine builds a minimum RPM candidate from the transmission-range/P/N path and existing protection or conditional limits.

The original manual P/N branch requires:

- P/N status byte `0x24083E == 2`; and
- speed-derived manual range-classifier state `0x3FCE92` equal to 6 or 8.

It then loads the P/N scalar at `0x1C3FA4`, adds `0x0960` (300 RPM at the routine's X/8 scaling) through the existing saturating-add helper at `0x14994`, and stores the P/N candidate at `0x24146A`.

Important interpretation limits:

- The selector state is speed-derived; it is not a direct clutch-switch reading.
- State 6 is an out-of-band/default classification, not proof of physical Neutral.
- The calibration's P/N label, internal selector state, physical gearbox Neutral and clutch position must not be treated as interchangeable.

The factory arbiter also considers cold-engine and oil-temperature limits, a timer/state candidate at `0x241FDE`, and a conditional candidate at `0x3FE054` subject to its existing status/inhibit conditions. The final selected minimum is committed at `0x241464`.

## 2. Stationary-speed candidate

The selected speed-source path writes the raw value to `0x3FCBFA` and its validity flag to `0x3FCBFC`. The candidate stationary predicate is:

```text
speed_valid == 0  AND  raw_speed == 0
0x3FCBFC == 0     AND  0x3FCBFA == 0
```

The raw scale is 128 counts per km/h. A displayed 0 km/h can include nonzero raw values 0–127, so it is not equivalent to exact raw zero.

Do not substitute:

- displayed vehicle-speed PID = 0;
- derived classifier `0x3FCE92`; or
- reciprocal/ratio value `0x3FCE9C`.

The exact-zero predicate is a statically mapped candidate. Its runtime behaviour and signal integrity still require vehicle-level evidence.

## 3. Insertion seam and preservation of arbitration

The identified insertion seam is `0xB2E9C`, immediately before the final store to `0x241464`. The displaced instruction is `lis r30,0x24`; the original address calculation, store and downstream branch remain in place.

The proposed helper evaluates the stationary condition and the original activation/inhibit requirements, calculates a stationary RPM candidate, and lowers the current minimum only if its candidate is smaller. The original protection candidates remain in the arbitration path.

The helper must preserve the original function's register and condition-code contract. In particular, it must preserve `r25–r30`, update `r31` only as the selected minimum, and recompute the compare condition needed by the original branch after changing `r31`.

The separate stationary candidate must not force the original P/N-winner flag `0x241458` or rewrite the source-index field. Existing downstream status logic is left intact; the primary numeric limiter path is through `0x241450` and `0x241464`.

## 4. Activation and protection requirements

The offline helper design retains the existing activation and inhibit conditions rather than forcing internal state. These include:

- feature enable at `0x1C3FA2`;
- runtime inhibit bytes `0x3F899C`, `0x3F899E`, `0x3F8788`, `0x3FC8B5`, `0x3FC805`, `0x240067`, and `0x24201A`;
- the conditional latch checks involving `0x3FE0CB`, `0x3FDEA5`, and signed `0x3FE618`;
- speed availability `0x3FCE98`;
- valid exact-zero raw speed;
- lifecycle state `0x240836`;
- secondary byte threshold `0x240855` against `0x1C3F98`;
- signed conditioned-temperature threshold `0x3FCBDA` against `0x1C3F9A`; and
- final inhibit `0x243BE0`.

The project's separate activation-gate analysis identifies the feature's 65 °C temperature threshold. The helper emulation includes rejection cases for the temperature and other inhibit/lifecycle conditions. These are static/offline findings, not a claim that every runtime input has been observed in the vehicle.

## 5. DeviceControl activation and TesterPresent lifecycle

The stationary/P/N request is not shown to be generated directly by a clutch switch, gearbox Neutral sensor or ordinary vehicle-state broadcast. The OS 12624402 firmware trace identifies a tester-initiated GMLAN DeviceControl ($AE) path:

- CPID `0x10`, control-byte-1 bit 6 (mask `0x40`), feeds the shared P/N request setter.
- CPID `0x20` supplies separate secondary control inputs. It is a multi-field control packet; its fields must not be interpreted as a physical Neutral or clutch indication.
- The parser returns a positive DeviceControl response in the form `0xEE, CPID`.
- TesterPresent (`0x3E`) is handled separately. A valid request clears the TesterPresent counter and can return positive response `0x7E` when the relevant session state is active.

The target watchdog updater accumulates a runtime increment into counter `0x2403111`. When the count reaches 100, it clears the watchdog state and enters the expiry/reset path. That path clears DeviceControl-active state at `0x24030B4` and invokes the CPID reset handlers. The increment's unit and the updater's wall-clock cadence are not established. **The value 100 is a raw counter threshold, not a proven 100-second timeout or a measured runtime interval.** The CPID10 reset trace also does not establish that the P/N request latch itself is directly cleared by that handler; its post-timeout behaviour remains incompletely resolved.

### Isolated host sender — candidate implementation only

An isolated sender component was built and passed five offline fake-transport tests. Its proposed sequence is:

1. Read and verify OSID 12624402.
2. Send CPID20 once and require the matching `0xEE 0x20` response.
3. Start a provisional TesterPresent lease at 100 ms intervals.
4. Send CPID10 once and require the matching `0xEE 0x10` response.
5. Maintain the lease while the host session remains active.

The CPID control bytes (`AE 20 20 00 00 00 00` and `AE 10 40 00 00 00 00`) and CPID20-before-CPID10 ordering are reconstructed from static handler/state analysis. They are not confirmed against an E38-specific CTS/SSTS or supplemental diagnostic definition, and have not been transmitted to a live ECU. The 100 ms interval is a conservative provisional sender setting, not a measured vehicle requirement. The component defaults to denying candidate CPID writes and its offline tests use a fake transport; no adapter was opened and no ECU request was sent.

**Implication for launch control:** this is a diagnostic-session activation/keepalive mechanism, not evidence that clutch depression or selecting a gear autonomously activates the feature. A future launch-control design must separately establish how its intended operating state is requested and validated. Do not treat the CPID control bytes as physical clutch/gear inputs or use guessed payloads.

## 6. Offline validation evidence

A 384-byte branch-island helper was assembled separately for the 0xB2E9C seam. Its harness verifies the immutable master hash, executes the original 0x14994 saturating-add helper, emulates the helper, and continues through the original 0xB2EA0–0xB2EA8 commit/branch sequence. It checks preserved registers, stack pointer, LR, a caller-frame canary, the committed minimum and the original branch outcome.

- **23/23 synthetic PPC emulation cases passed**, covering valid stationary activation; invalid, nonzero or unavailable speed; feature disable; each runtime inhibit; both conditional latch paths; lifecycle, secondary-threshold, temperature and final-inhibit rejection; and competing lower/equal minimums.
- The offline image comparison and checksum checks found no unexpected changes outside the defined change set; all six E38 segment checksum pairs and the independent Universal Patcher XML checksum pairs passed.
- The immutable master remained unchanged.

This is detached instruction-level emulation with synthetic RAM state. It does not prove execution on the target E38, scheduler eligibility, the physical flash mapping of the helper address, OEM flashability or vehicle operation. The specific experimental calibration values and candidate image identifiers are project-development details and are not needed to understand the general limiter architecture.

## 7. What this could contribute to launch control

The useful architectural result is the **additional minimum-candidate pattern**:

1. Qualify an operating state using explicit, valid input predicates.
2. Calculate a candidate RPM ceiling.
3. Compare it with the existing minimum.
4. Apply only the lower candidate.
5. Leave factory temperature, engine-state, torque, knock, inhibit and other RPM protections in the arbitration chain.

This is a promising pattern for a future launch-control ceiling because a launch-control limit can be another conditional candidate in the same arbiter rather than a replacement for the factory limiter. The existing downstream limiter processing already consumes the selected minimum.

However, the current stationary candidate is not launch control by itself. Exact raw zero establishes a candidate stationary condition only. A launch-control mode needs a separately validated activation definition for the intended clutch/gear/pedal state, clear entry and exit behaviour, hysteresis or debounce where required, and fail-safe handling of invalid or stale inputs. The present investigation has not proven a physical clutch signal or a complete gear-state predicate. The clutch/CPP/AN56/QSPI branch remains parked pending discriminating external or authoritative input evidence.

A sensible next engineering phase, after the current code-mapping blocker is resolved, is to specify and validate the launch-control state machine separately from the RPM candidate calculation. Keep the stationary P/N proof case as a bounded first demonstration; do not silently promote it into a clutch-triggered launch mode.
