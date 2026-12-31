# Ghostcam configuration

**Status: Stage 9 — offline candidate only; not flashed.**

This profile is for the **flat P/N idle-spark correction experiment only**. It is separate from the coast-down / DFCO definitions in [Overrun / burble](../burble/README.md).

## What the ghostcam change actually is

The requested ghostcam sound was produced by making the two one-dimensional P/N idle spark correction curves flat across their non-zero RPM-error points. It is not the coast-down spark map and it is not a change to the B5104 base idle spark table.

| Table | Role | Zero-error cell | Every non-zero RPM-error cell in the flat experiments |
|---|---|---:|---:|
| B5131 | P/N underspeed correction | 0° | Constant positive correction |
| B5130 | P/N overspeed correction | 0° | Constant negative correction |

### Experiment progression

| Stage | B5131 P/N underspeed | B5130 P/N overspeed | Status |
|---|---:|---:|---|
| Stage 5 | +14° flat | −12° flat | Calibration window verified by ECU readback; preferred sound reference at the time |
| Stage 8 | +16° flat | −12° flat | User-reported flashed; no Stage 8 ECU readback supplied |
| Stage 9 | +18° flat | −12° flat | Latest offline candidate; not flashed |

All three leave the zero-error cell at 0°. Each correction curve contains 33 points. Stage 9 is the latest candidate and is built from the corrected Stage 8 candidate file, not from a fresh Stage 8 ECU readback.

**Other idle tables preserved:** B5128/B5129 (In-Gear correction), B5104 (base idle spark) and B5132 (minimum idle spark) were unchanged in the documented flat-spark experiments. Stage 6 overrun/burble also preserved B5130/B5131 byte-for-byte.

## Current offline candidate

Stage 9 is the latest ghostcam candidate:

- B5131 P/N underspeed: +18° at all 32 non-zero points.
- B5130 P/N overspeed: −12° at all 32 non-zero points.
- Idle Speed Control RPM filter: approximately 0.90.
- Candidate SHA-256: `D66796F3D9BF5B360AA474707AC94B248A0B5A0EDD15FD9F71D37E82B65BC012`.
- All six E38 segment checksum pairs independently passed.
- Stage 9 has **not** been flashed.

Stage 5 remains the historical readback-confirmed baseline: its calibration write window matched the ECU readback byte-for-byte. Later Stage 8 and Stage 6 flash events are user-reported and do not establish the currently installed full calibration. A fresh ECU readback is required to identify the current combination.

## Activation objective and limits

The intended effect is stationary in Neutral with accelerator released. Normal idle behaviour should return in gear or with accelerator input. The physical selector/input conditions and complete runtime behaviour still require vehicle evidence. A flat table value is not proof of delivered spark or safe combustion.

The candidate BIN is stored in the local project workspace, not included in this repository. Do not treat checksum validation as safety approval or permission to flash.

Primary local authority:
`E:\\L98 Tuning\\GHOST-CAM-CURRENT\\00_CONTROL\\START-HERE-CURRENT-AUTHORITY.md`

Stage 5 flat-spark design:
`E:\\L98 Tuning\\GHOST-CAM-CURRENT\\03_EVIDENCE\\STAGE5_FLAT_SPARK_14_12_DESIGN_20261225.md`
Stable document ID: `000ecc09-a0c5-5814-bb43-4b33ecfb5466`.

Stage 9 evidence:
`E:\\L98 Tuning\\GHOST-CAM-CURRENT\\03_EVIDENCE\\STAGE9_STAGE8_B5131_PLUS18_FILTER090_20261231.md`
Stable document ID: `3d965a59-d445-5079-96ae-7b481acfbdf3`.

See [ghost-cam fundamentals](../../docs/GHOST-CAM-FUNDAMENTALS.md), [experiment history](../../docs/EXPERIMENT-HISTORY.md), and [validation workflow](../../docs/VALIDATION-WORKFLOW.md).
