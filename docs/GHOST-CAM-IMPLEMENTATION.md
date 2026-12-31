# Ghost-cam implementation

This guide connects the ghost-cam explanation to the existing ECU read, calibration and flashing guides. It is written for the **2008 Holden VE SS L98 manual, GM E38, OSID 12624402**.

## 1. Understand the flat-spark example

[Watch the flat-spark calibration example](https://www.youtube.com/watch?v=p0Aw0l2Bq5k).

A flat correction curve keeps the same spark correction at every non-zero RPM-error point, while the zero-error point remains 0°. The two sides work together:

- **B5131 — underspeed:** adds spark as RPM falls below the idle target.
- **B5130 — overspeed:** removes spark as RPM rises above the idle target.

The alternating torque change creates the lope. The video is an example of the approach, not proof that its values or table definitions can be copied to another OS.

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


## 4. Default calibration versus the Stage 5 flat curves

The following is the documented before/after comparison for the two P/N-labelled correction tables in this OS. It is included as implementation history, not as a recommendation to copy these values into another vehicle or calibration.

| Table index | Default B5131 underspeed | Stage 5 B5131 | Default B5130 overspeed | Stage 5 B5130 |
|---:|---:|---:|---:|---:|
| 0 | 0° | 0° | 0° | 0° |
| 1 | +1.3984° | **+14°** | −1.5° | **−12°** |
| 2 | +5.25° | **+14°** | −5° | **−12°** |
| 3 | +9° | **+14°** | −7° | **−12°** |
| 4 | +10.5° | **+14°** | −9° | **−12°** |
| 5 | +12° | **+14°** | −9.8906° | **−12°** |
| 6 | +13° | **+14°** | −10.6563° | **−12°** |
| 7 | +14° | **+14°** | −11.0938° | **−12°** |
| 8 | +14° | **+14°** | −11.5781° | **−12°** |
| 9–32 | +14° | +14° | −12° | −12° |

The default values are decoded from the original calibration. The zero-error cell remains 0° in both curves. Stage 5 applies the full +14° underspeed and −12° overspeed correction at every non-zero cell, rather than progressively ramping up to those maxima. The maximum correction was not increased; the principal change was its onset and curve shape.

**Axis caution:** the original baseline export records the physical RPM-error breakpoints as unknown. The Stage 5 design uses a 33-point 16-RPM sequence (16–512 RPM for non-zero points), but do not assume that this independently proves the original controller's physical lookup breakpoints. Treat the table index and decoded cell values as the reliable comparison unless the axis mapping is separately verified.

**Scope:** only B5131 and B5130 were deliberately changed in this Stage 5 spark-table experiment. B5128/B5129 (In-Gear corrections), B5104 (base idle spark) and B5132 (minimum idle spark) were preserved. The P/N labels are XDF definition names; they do not, by themselves, prove which physical state selects these tables on a manual vehicle. Other runtime arbitration can also change delivered spark.

For these two curves, each cell is a signed 16-bit big-endian value at 1/128° per count: +14° is 1792 counts (0x0700) and −12° is −1536 counts (0xFA00). These encodings are descriptive of this calibration, not universal settings.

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
