# G8 reference comparison against the original VE E38 read

**Comparison type:** offline binary and EFILive-export comparison. No calibration was edited and no ECU was contacted during the comparison.

## Comparison scope

The comparison covers an original VE E38 image and a G8 reference image. Both are 2 MiB images carrying OSID 12624402. Local filenames, paths and binary hashes are intentionally omitted.
## Binary comparison result

Both images contain OSID **12624402** at offset `0x1000E`. Their complete Operating System master-flash partition, `0x010000–0x1BFFFF` (1,769,472 bytes), is byte-identical.

- Full-image comparison: 63,606 differing byte positions (3.0330%).
- Five calibration partitions contain 58,758 differing bytes (22.4144% of their combined 256 KiB).
- A further 4,848 differences are in the pre-partition region `0x000000–0x00FFFF`; these are outside the six master-flash partitions and are not classified as tune-table differences.
- The six stored E38 segment checksum/CVN pairs recomputed successfully in both images under the reviewed PCM Hammer parser rules. This result establishes internal consistency under that calculation, not image authenticity or vehicle compatibility.

| E38 master-flash partition | File range (end exclusive) | Original VE segment ID | G8 segment ID | Differing bytes |
|---|---|---:|---:|---:|
| Operating System | `0x010000–0x1C0000` | 12624402 | 12624402 | 0 / 1,769,472 |
| Engine Operations | `0x1C0000–0x1C1600` | 92226293 | 92225785 | 156 / 5,632 |
| Engine Diagnostics | `0x1C1600–0x1C38E0` | 92223462 | 92225786 | 3,225 / 8,928 |
| Fuel System | `0x1C38E0–0x1C3C40` | 92223481 | 92221540 | 79 / 864 |
| System | `0x1C3C40–0x1CD520` | 92223455 | 92225621 | 11,407 / 39,136 |
| Speedometer | `0x1CD520–0x200000` | 92223440 | 92225620 | 43,891 / 207,584 |

**Interpretation:** both images use OSID 12624402. The Operating System partition matches, while all five calibration segment IDs differ. The G8 file is a same-OS calibration reference and is not an authenticated manual-transmission donor calibration for the VE SS.

## EFILive export comparison

The paired EFILive exports were compared by calibration identifier, dimensions, axes and values. Export filenames and hashes are omitted.
Each export contains 1,482 entry occurrences and 1,124 unique calibration IDs. The paired comparison records 421 entry occurrences with differences in identity, shape, axes or values, affecting 371 calibration IDs.

### Relevant idle-spark differences

| Definition | Candidate location / format | VE vs G8 result |
|---|---|---|
| B5104 base idle spark | `0x1F9557`, 33×33 signed byte, `/2`, column-major candidate | 555 of 1,089 cells differ |
| B5128 in-gear overspeed | `0x1F9A66`, 33 signed BE16, `/128` | 32 of 33 cells differ |
| B5129 in-gear underspeed | `0x1F9A22`, 33 signed BE16, `/128` | 5 of 33 cells differ |
| B5130 P/N overspeed | `0x1F99DE`, 33 signed BE16, `/128` | 31 of 33 cells differ |
| B5131 P/N underspeed | `0x1F999A`, 33 signed BE16, `/128` | 6 of 33 cells differ |

B5132 minimum idle spark is identical in the two exports and is intentionally omitted from this differences-only table.

The address/format rows are paired-payload candidates supported by the existing calibration-correlation and code-trace reports. Internal selector identity and physical transmission-state correspondence are not established by the table labels alone.

### Relevant overrun / DFCO differences

The VE export has a retard pattern in the low-airflow region of the EFILive **B5122 Coast Down Spark** table: the 0.08 and 0.12 g/cyl labelled columns are −5° from 1400–4400 RPM, while the corresponding G8 cells remain positive. B5122 is a calibration-export/address candidate, not a direct code-confirmed ID-to-table assignment.

Other differences include the B5123/B5124 sign-split coast correction curves, B5149/B5150 DFCO spark timing, B2416 injector cut delay, B2401 entry delay and other DFCO thresholds. The [burble definitions register](../burble/definitions.md) records these definitions, address confidence and unresolved points.

B0804 catalytic-converter protection is No in the VE export and Yes in the G8 export. This is a protection-setting difference.

## Base-performance status

The G8 image is a same-OS comparison sample. Its five differing calibration segments include engine operation, diagnostics, fuel, system and speedometer data. The paired export contains differences across hundreds of calibration IDs. The G8's transmission/application equivalence is not established.

The Base Performance profile has no verified manual-transmission candidate, no tune binary and no claimed power gain.

## Source and reproducibility boundary

The original calibration images and EFILive exports used for this comparison are not distributed in this repository. The comparison is a summary of aggregate findings, not a self-contained calibration package.

No source binary, XDF or vehicle calibration was modified during this offline comparison.
