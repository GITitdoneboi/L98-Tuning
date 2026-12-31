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

## 4. Complete stock-to-Ghost-cam table comparison

The comparison below is between the original VE calibration read and the verified Ghost-cam calibration readback. “Stock” means the original VE master calibration, not the separate G8 comparison image.

All four 33-point correction curves are shown. Ghost-cam changed only the two P/N curves: B5131 underspeed and B5130 overspeed. The In-Gear curves B5129 and B5128 were preserved unchanged.

| Table | Function | Stock range | Ghost-cam range | Ghost-cam change |
|---|---|---:|---:|---|
| B5131 | P/N underspeed | 0 to +14° | 0 to +14° | Flat +14° at every non-zero point |
| B5130 | P/N overspeed | 0 to −12° | 0 to −12° | Flat −12° at every non-zero point |
| B5129 | In-Gear underspeed | 0 to +14° | Unchanged | No change |
| B5128 | In-Gear overspeed | 0 to −12° | Unchanged | No change |

### Full 33-point comparison (degrees)

| Index | B5131 stock | B5131 Ghost-cam | B5130 stock | B5130 Ghost-cam | B5129 stock | B5129 Ghost-cam | B5128 stock | B5128 Ghost-cam |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| 1 | 1.398 | 14.000 | -1.500 | -12.000 | 1.797 | 1.797 | -2.000 | -2.000 |
| 2 | 5.250 | 14.000 | -5.000 | -12.000 | 4.500 | 4.500 | -6.000 | -6.000 |
| 3 | 9.000 | 14.000 | -7.000 | -12.000 | 7.500 | 7.500 | -8.000 | -8.000 |
| 4 | 10.500 | 14.000 | -9.000 | -12.000 | 10.000 | 10.000 | -9.000 | -9.000 |
| 5 | 12.000 | 14.000 | -9.891 | -12.000 | 12.500 | 12.500 | -9.891 | -9.891 |
| 6 | 13.000 | 14.000 | -10.656 | -12.000 | 14.000 | 14.000 | -10.656 | -10.656 |
| 7 | 14.000 | 14.000 | -11.094 | -12.000 | 14.000 | 14.000 | -11.094 | -11.094 |
| 8 | 14.000 | 14.000 | -11.578 | -12.000 | 14.000 | 14.000 | -11.578 | -11.578 |
| 9 | 14.000 | 14.000 | -12.000 | -12.000 | 14.000 | 14.000 | -12.000 | -12.000 |
| 10 | 14.000 | 14.000 | -12.000 | -12.000 | 14.000 | 14.000 | -12.000 | -12.000 |
| 11 | 14.000 | 14.000 | -12.000 | -12.000 | 14.000 | 14.000 | -12.000 | -12.000 |
| 12 | 14.000 | 14.000 | -12.000 | -12.000 | 14.000 | 14.000 | -12.000 | -12.000 |
| 13 | 14.000 | 14.000 | -12.000 | -12.000 | 14.000 | 14.000 | -12.000 | -12.000 |
| 14 | 14.000 | 14.000 | -12.000 | -12.000 | 14.000 | 14.000 | -12.000 | -12.000 |
| 15 | 14.000 | 14.000 | -12.000 | -12.000 | 14.000 | 14.000 | -12.000 | -12.000 |
| 16 | 14.000 | 14.000 | -12.000 | -12.000 | 14.000 | 14.000 | -12.000 | -12.000 |
| 17 | 14.000 | 14.000 | -12.000 | -12.000 | 14.000 | 14.000 | -12.000 | -12.000 |
| 18 | 14.000 | 14.000 | -12.000 | -12.000 | 14.000 | 14.000 | -12.000 | -12.000 |
| 19 | 14.000 | 14.000 | -12.000 | -12.000 | 14.000 | 14.000 | -12.000 | -12.000 |
| 20 | 14.000 | 14.000 | -12.000 | -12.000 | 14.000 | 14.000 | -12.000 | -12.000 |
| 21 | 14.000 | 14.000 | -12.000 | -12.000 | 14.000 | 14.000 | -12.000 | -12.000 |
| 22 | 14.000 | 14.000 | -12.000 | -12.000 | 14.000 | 14.000 | -12.000 | -12.000 |
| 23 | 14.000 | 14.000 | -12.000 | -12.000 | 14.000 | 14.000 | -12.000 | -12.000 |
| 24 | 14.000 | 14.000 | -12.000 | -12.000 | 14.000 | 14.000 | -12.000 | -12.000 |
| 25 | 14.000 | 14.000 | -12.000 | -12.000 | 14.000 | 14.000 | -12.000 | -12.000 |
| 26 | 14.000 | 14.000 | -12.000 | -12.000 | 14.000 | 14.000 | -12.000 | -12.000 |
| 27 | 14.000 | 14.000 | -12.000 | -12.000 | 14.000 | 14.000 | -12.000 | -12.000 |
| 28 | 14.000 | 14.000 | -12.000 | -12.000 | 14.000 | 14.000 | -12.000 | -12.000 |
| 29 | 14.000 | 14.000 | -12.000 | -12.000 | 14.000 | 14.000 | -12.000 | -12.000 |
| 30 | 14.000 | 14.000 | -12.000 | -12.000 | 14.000 | 14.000 | -12.000 | -12.000 |
| 31 | 14.000 | 14.000 | -12.000 | -12.000 | 14.000 | 14.000 | -12.000 | -12.000 |
| 32 | 14.000 | 14.000 | -12.000 | -12.000 | 14.000 | 14.000 | -12.000 | -12.000 |

Index 0 is the zero-error cell and remains 0° in all four curves. Indices 1–32 are the non-zero correction points. The XDF exposes these as ordinal indices; do not treat the index labels as verified physical RPM-error breakpoints. The commonly used 16-RPM interval interpretation remains conditional on the processed-error scaling.

### Encoding

Each correction curve contains 33 signed 16-bit big-endian points at 1/128° per stored count. Ghost-cam's flat P/N values encode as:

| Correction | Signed count | Hex |
|---:|---:|---:|
| +14° | +1792 | `0x0700` |
| −12° | −1536 | `0xFA00` |

The verified ECU readback calibration window matches the Ghost-cam candidate byte-for-byte. This confirms the calibration bytes were present in the readback; it does not prove that a given table is selected in every physical operating state or that its correction equals final delivered spark.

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
