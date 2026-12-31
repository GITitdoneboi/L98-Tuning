# Ghostcam configuration

**Status: Stage 9 — offline candidate only; not flashed.**

The ghostcam profile is kept separate from overrun/burble and base performance.

## Objective

Create a controlled idle lope on the fixed-cam L98 through P/N idle spark corrections. Intended activation is stationary in Neutral/Park with accelerator released; normal idle behaviour should return in gear or when the accelerator is pressed. The actual selector and activation behaviour still require vehicle evidence.

## Current candidate

**Stage 9** is the latest offline candidate:

- B5131 P/N underspeed: +18° at non-zero cells.
- B5130 P/N overspeed: −12° at non-zero cells.
- Idle Speed Control RPM filter: approximately 0.90.
- B5128, B5129, B5104 and B5132 unchanged.
- All six E38 segment checksum pairs independently passed.
- Candidate SHA-256: `D66796F3D9BF5B360AA474707AC94B248A0B5A0EDD15FD9F71D37E82B65BC012`.

The candidate was built from the corrected Stage 8 file. Stage 8 was reported flashed by the owner, but no Stage 8 ECU readback was supplied. Stage 9 itself has **not** been flashed.

## Source and status

The candidate binary is held at the local workspace path in `manifest.json`; it is intentionally not included in this repository. Do not treat its passing checksums as proof of engine safety or as permission to flash.

Primary local authority:
`E:\L98 Tuning\GHOST-CAM-CURRENT\00_CONTROL\START-HERE-CURRENT-AUTHORITY.md`

Stage 9 evidence:
`E:\L98 Tuning\GHOST-CAM-CURRENT\03_EVIDENCE\STAGE9_STAGE8_B5131_PLUS18_FILTER090_20261231.md`
Stable document ID: `3d965a59-d445-5079-96ae-7b481acfbdf3`.

See [ghostcam fundamentals](../../docs/GHOST-CAM-FUNDAMENTALS.md), [experiment history](../../docs/EXPERIMENT-HISTORY.md), and [validation workflow](../../docs/VALIDATION-WORKFLOW.md).
