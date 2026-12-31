# Calibration validation and safety workflow

This guide describes evidence discipline for the L98/E38 research in this repository. It is not a flashing procedure and does not authorize ECU writes.

## 1. Identify the exact application

Before opening or editing a calibration, record:

- Vehicle year, model and engine.
- Transmission type.
- ECM/PCM hardware identity where available.
- OSID from the actual binary or controller.
- Calibration identifiers and service numbers as separate fields.
- Read method and date.
- File size and SHA-256 hash.

Do not treat a matching OSID as proof that two vehicles have identical hardware, transmission logic, calibration segments or operating behaviour.

## 2. Preserve the original

- Keep an untouched original read in a separate, read-only location.
- Make at least one independently verified backup.
- Hash every original, candidate and readback.
- Never edit the only copy of the stock file.
- Record the exact parent/source file for every new candidate.

A filename such as final.bin is not sufficient provenance. Use a unique change identifier and retain a change report.

## 3. Validate the definitions before editing

For every table or constant being considered, verify:

1. Address and data size.
2. Table dimensions.
3. Axis addresses and values.
4. Signed or unsigned interpretation.
5. Byte order.
6. Scaling and units.
7. Raw bytes in the exact source binary.
8. Whether the definition matches the target OS.

An XDF is a map to calibration data, not proof that its interpretation is correct. Never assume an index of 4 means 4 RPM or that a displayed number is in degrees until the axis and scaling are checked.

## 4. Make a controlled change

- State the hypothesis before editing.
- Change one independent variable at a time.
- Keep unrelated tables and protection logic unchanged unless there is a documented reason.
- Build a new candidate from a known source.
- Record old and new decoded values.
- List every changed byte range.
- Calculate the candidate SHA-256.
- Do not overwrite the source.

A useful change record should answer: what changed, where, by how much, why, from which exact source, and what evidence would show whether it worked?

## 5. Validate the candidate offline

At minimum, review:

- Binary size and expected layout.
- Exact changed-byte ranges.
- Decoded table values after writing.
- Unchanged regions and tables.
- Segment checksum calculations.
- Independent verifier output.
- Candidate SHA-256.
- Any assumptions or unresolved semantics.

A checksum pass means only that the checksum calculation passed. It does not establish correct vehicle fitment, correct state selection, safe spark, knock margin, combustion stability, thermal safety or drivability.

## 6. Separate file validation from vehicle validation

These are different questions:

| Question | Appropriate evidence |
|---|---|
| Did the intended bytes change? | Binary diff and decoded table comparison. |
| Is the candidate internally consistent? | Independent checksum and structural validation. |
| Is this the file installed in the ECU? | Fresh ECU readback and comparison. |
| Did the change alter idle behaviour? | Matched logs and synchronized audio. |
| Is the behaviour acceptable? | Review of RPM control, spark, misfire, knock, temperature, oil pressure and drivability. |
| Does it activate only in the intended state? | Validated gear/neutral/clutch/pedal state evidence and controlled observation. |

Do not substitute one evidence type for another.

## 7. Compare tests fairly

For an idle comparison, keep the conditions as similar as practical:

- Fully warmed engine and comparable coolant temperature.
- Same gear/neutral and clutch state.
- Same accessory loads.
- Same location and microphone position for audio.
- Same logging channels and sampling setup.
- Similar duration and stable stationary conditions.

Useful channels include actual RPM, desired idle RPM where validated, spark advance, coolant temperature, MAP, MAF/airflow, ETC position, knock retard, misfire counters and oil pressure where available. Include clutch and transmission-state channels only when their definitions are known to be valid for the target OS.

Do not rely on a questionable torque PID or generic throttle percentage without checking its scaling and meaning.

## 8. Stop criteria

Stop testing and investigate if any of the following occur:

- Misfire or severe unstable combustion.
- Knock activity or unexpected knock retard.
- Abnormal coolant or oil temperature.
- Low or abnormal oil pressure.
- Warning lamps or new DTCs.
- Poor return to normal idle when the activation condition ends.
- Unexpected behaviour in gear or with accelerator input.
- Unacceptable drivability.

Do not keep increasing spark correction to chase a sound if the engine's operating behaviour is not understood.

## 9. Before any write

This repository does not provide a ready-to-use flashing recipe. A write requires a separate, explicit decision after the exact controller, calibration, candidate provenance, write method, power stability, compatibility and recovery arrangements have been reviewed by a competent operator.

Never treat a checksum-validated file as automatically flash-ready. Never assume a candidate is installed without a readback.

## 10. Suggested experiment record template

Copy this structure for each new experiment:

    Change ID:
    Date:
    Vehicle / engine / transmission:
    ECM hardware:
    OSID:
    Source file:
    Source SHA-256:
    Candidate file:
    Candidate SHA-256:

    Hypothesis:
    Single variable changed:
    Tables / addresses:
    Old values:
    New values:
    Unchanged areas:
    Changed byte ranges:
    Checksum result:
    Independent validation result:

    Flash status:
    Readback status:
    Operating conditions:
    Measured observations:
    Driver's sound/feel feedback:
    Known limitations:
    Next decision:

This format makes the work reproducible and helps another tuner distinguish what was built, what was flashed, what was measured and what is still unknown.
