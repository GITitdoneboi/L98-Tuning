# L98 ghost-cam experiment history

This is a concise beginner-readable summary of the documented experiments. It is not a calibration recommendation. Values are specific to the project's 2008 Holden VE SS L98 manual / GM E38 OSID 12624402 example.

## How to interpret this history

- **Built** means an offline candidate file was created.
- **Checksum-validated** means the documented E38 segment checksum calculations passed.
- **User-reported flashed** means the owner reported writing the file; it is not the same as an independent ECU readback.
- **Readback-verified** means a fresh ECU read was supplied and the calibration write region was compared.
- **Subjective feedback** is useful for the sound objective but is not a measurement of combustion stability or safety.

## Summary

| Stage | Main change | Reported/verified status | Initial result |
|---|---|---|---|
| Stage 5 | P/N B5131 +14°; B5130 −12°; RPM filter about 0.90 | Flashed and calibration-window readback verified | Owner said it was much closer to the desired sound. |
| Stage 6 | Separate Stage 5-derived upper-RPM overrun taper experiment | Owner reported flashed; readback status not established here | Kept separate from the Stage 7–9 line. |
| Stage 7 | Stage 5 spark values retained; RPM filter reduced from about 0.90 to 0.75 | Owner reported flashed; no readback supplied | Owner felt idle was rougher, without meaningful extra audible lope. |
| Stage 8 | Stage 5 baseline; B5131 increased to +16°; B5130 −12°; filter restored to about 0.90 | Owner reported flashed; no readback supplied | Owner reported a small increase in lope and said it seemed smooth between pulses. |
| Stage 9 | Stage 8 candidate baseline; B5131 increased to +18°; other listed settings unchanged | Built and independently checksum-validated offline; **not flashed** | No vehicle result yet. |

## Stage 5 — first preferred audible baseline

**Configuration**
- B5131 P/N underspeed: 0° at zero error, +14° at all non-zero cells.
- B5130 P/N overspeed: 0° at zero error, −12° at all non-zero cells.
- Idle Speed Control RPM Filter: raw 58,982, approximately 0.90.
- In-Gear tables B5128/B5129, B5104 and B5132 were unchanged.

**Evidence**
- Candidate SHA-256: 09CCCF90C540CC14AA8BC14D00134DEBD5907A004644DCE95BCD382DCA430D55.
- The Stage 5 calibration window was readback-verified after flashing.
- Owner feedback: “It’s definitely more what I was after.”

**Limit**
The initial post-flash idle capture was not a complete fully-warm safety validation. Oil pressure and misfire counters were not logged in that capture. Stage 5 is a useful project baseline, not proof of a universally safe tune.

## Stage 6 — separate overrun experiment

Stage 6 is a separate Stage 5-derived experiment involving an upper-RPM overrun taper. It is not part of the Stage 7, corrected Stage 8 or Stage 9 candidate lineage described below. The owner reported that Stage 6 was flashed, but this summary does not claim an ECU readback or a verified result.

## Stage 7 — RPM filter experiment

**Change**
The Stage 5 spark tables were retained. The Idle Speed Control RPM Filter was changed from raw 58,982 (approximately 0.90) to raw 49,152 (0.75).

**Candidate SHA-256**
8E128ED29CEB625CF47BD35EE1A9B36920A8F56595FF3DF0F8539177FACF9DAA

**Owner feedback**
The owner reported that the idle felt rougher but the audible lope was not meaningfully enhanced.

**Interpretation**
This is subjective feedback. Without matched logs, synchronized audio and an ECU readback, it does not prove how the filter changed the actual RPM response. The experiment is a useful reminder that changing a controller filter can make idle feel rougher without producing the desired sound.

## Stage 8 — incremental underspeed increase

**Change**
- B5131 P/N underspeed: +16° at all non-zero cells.
- B5130 P/N overspeed: −12° at all non-zero cells.
- RPM filter restored to raw 58,982 (approximately 0.90).
- B5128/B5129, B5104 and B5132 unchanged.

**Candidate SHA-256**
B9119D0901799E543EB919EA156CF5880EC2420FF5260238DADEE9445FD2312B

**Owner feedback**
The owner reported a small increase in lope and said the engine seemed smooth between pulses.

**Evidence limit**
The owner reported Stage 8 flashed, but no Stage 8 ECU readback was supplied. The sound assessment is subjective and does not establish knock margin, combustion stability, misfire status, oil-pressure margin or thermal safety.

## Stage 9 — next offline candidate

**Change**
- B5131 P/N underspeed: +18° at all non-zero cells.
- B5130 P/N overspeed: remains −12° at all non-zero cells.
- RPM filter: remains approximately 0.90.
- B5128/B5129, B5104 and B5132 unchanged.

**Candidate SHA-256**
D66796F3D9BF5B360AA474707AC94B248A0B5A0EDD15FD9F71D37E82B65BC012

**Validation**
- 2 MiB candidate.
- Exactly 35 byte positions differ from the Stage 8 candidate: 32 B5131 high-byte changes and three Engine checksum bytes.
- Differences are confined to B5131 and Engine checksum fields.
- All six E38 segment CS1/CS2 checksum pairs independently passed.

**Current status**
Stage 9 is an offline candidate only and has not been flashed. It was built from the Stage 8 candidate file, not from a fresh Stage 8 ECU readback. It is therefore a candidate-to-candidate derivation, not a confirmed one-step change from the ECU-installed image.

## What the stages teach

1. A more aggressive table value does not guarantee a more desirable sound.
2. Filter changes can affect perceived roughness without necessarily improving lope.
3. Keep each experiment isolated and preserve a known baseline.
4. Record the exact source file and SHA-256 for every candidate.
5. Keep owner feedback, measured logs and binary validation as separate evidence types.
6. Do not increase correction simply because the previous step sounded acceptable. Review operating behaviour and safety evidence first.
