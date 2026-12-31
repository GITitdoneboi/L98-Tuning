# Ghost-cam implementation

This guide connects the ghost-cam explanation to the existing ECU read, calibration and flashing guides. It is written for the **2008 Holden VE SS L98 manual, GM E38, OSID 12624402**.

## 1. Understand the flat-spark mechanism

[Watch the flat-spark calibration example](https://www.youtube.com/watch?v=p0Aw0l2Bq5k).

A flat correction curve keeps the same spark correction at every non-zero RPM-error point, while the zero-error point remains 0°. The two sides work together:

- **B5131 — underspeed:** adds spark as RPM falls below the idle target.
- **B5130 — overspeed:** removes spark as RPM rises above the idle target.

The alternating torque change creates the lope. The video illustrates the approach; its values and table definitions must not be assumed to apply to another OS.

## 2. Read and identify your calibration

1. Complete [Windows setup](WINDOWS-SETUP.md) and the [PowerPCM flashing guide](POWERPCM-FLASHING-GUIDE.md).
2. Read and save the original full 2 MiB ECU image. Keep it unchanged.
3. Confirm OSID **12624402**.
4. Open a working copy in TunerPro with the matching [LSxHunter E38 XDF](https://lsxhunter.com/library/e38/12624402/).

## 3. Find and understand the tables

For OSID 12624402, the adopted LSxHunter XDF defines the six relevant idle-spark tables at these calibration-image file offsets:

| Table | Function | Address / file offset | Size |
|---|---|---:|---:|
| B5131 | P/N underspeed correction | `0x1F999A` | 66 bytes |
| B5130 | P/N overspeed correction | `0x1F99DE` | 66 bytes |
| B5129 | In-Gear underspeed correction | `0x1F9A22` | 66 bytes |
| B5128 | In-Gear overspeed correction | `0x1F9A66` | 66 bytes |
| B5104 | Base idle spark vs RPM and load | `0x1F9557` | 1,089 bytes |
| B5132 | Minimum idle spark vs coolant temperature | `0x1F9B06` | 34 bytes |

The four correction curves each contain 33 signed, big-endian 16-bit points, scaled at 1/128 degree per stored count. B5104 is a 33 × 33 signed 8-bit table at 0.5° per count. B5132 is a 17-point signed, big-endian 16-bit curve at 1/128° per count.

**Address convention:** these are file offsets in the 2 MiB OSID 12624402 calibration image, not RAM addresses or universal E38 addresses. They are specific to the matching XDF/OS. Confirm the selected XDF, table dimensions, axes, zero point, signedness, byte order and decoded values against the original BIN before editing. Do not assume another ECU's addresses, axes or values apply.

## 4. Recorded calibration values

The following values preserve the documented calibration profiles without attaching experiment names to them. They are specific to the adopted OSID 12624402 definitions and are not universal E38 settings.

| Profile | B5131 P/N underspeed | B5130 P/N overspeed | Idle RPM filter | Status |
|---|---:|---:|---:|---|
| Flat-spark reference | +14° at every non-zero point | −12° at every non-zero point | Original value not changed by this profile | ECU calibration window was read back and verified |
| Higher underspeed setting | +16° at every non-zero point | −12° at every non-zero point | Approximately 0.90 | User-reported as flashed; no confirming ECU readback supplied |
| Further comparison candidate | +18° at every non-zero point | −12° at every non-zero point | Approximately 0.90 | Offline candidate only; not flashed |

For all three profiles, the zero-error cell remains **0°**. Each correction curve has 33 signed 16-bit big-endian points, with 1/128° per stored count. The values therefore encode as:

| Correction | Signed count | Hex |
|---:|---:|---:|
| +14° | +1792 | `0x0700` |
| +16° | +2048 | `0x0800` |
| +18° | +2304 | `0x0900` |
| −12° | −1536 | `0xFA00` |

The non-zero correction cells cover the defined 16–512 RPM-error range in 16-RPM increments. Do not infer that a stored correction equals final delivered spark: base spark, minimum/maximum limits, knock control, arbitration and operating-state logic remain active. The later +16° and +18° variants are recorded calibration values, not safety recommendations or proof of MBT margin.

## 5. Make and validate a candidate

1. Duplicate the original BIN; never edit the master.
2. Change only the intended P/N correction curves for the first experiment. Preserve the zero-error cells and leave B5128/B5129 (In-Gear), B5104 (base idle spark), B5132 (minimum idle spark) and other protections unchanged unless a separate test justifies a change.
3. Save a complete 2 MiB candidate.
4. Compare the decoded tables and binary against the original. Confirm all changes are confined to the intended calibration locations and required checksum fields.
5. Independently verify all six E38 segment checksum/CVN pairs.

A checksum pass proves file integrity, not safe engine operation or correct runtime table selection.

## 6. Write, read back and test

Follow the [PowerPCM flashing guide](POWERPCM-FLASHING-GUIDE.md) to write the calibration area and read the ECU back. Compare the readback calibration window byte-for-byte with the candidate before starting the engine.

Test conservatively while stationary in a safe, ventilated location. Log RPM, spark, coolant temperature, knock and misfire data; check DTCs and listen for abnormal operation. Stop if knock, misfire, unstable idle, excessive heat or oil-pressure concerns occur. Confirm normal behaviour returns when the activation conditions end.

**Important:** table values are corrections, not guaranteed final spark. ECU arbitration and operating-state logic affect delivered timing. A successful checksum does not establish MBT margin, thermal safety or compatibility with another OS.
