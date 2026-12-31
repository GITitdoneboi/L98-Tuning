# G8 reference comparison against the original VE E38 read

**Status:** Offline binary and EFILive-export comparison. No calibration was edited and no ECU was contacted.

## Compared files

| Role | Local source | Size | SHA-256 |
|---|---|---:|---|
| Original VE ECU read | `E:\\L98 Tuning\\GHOST-CAM-CURRENT\\01_CALIBRATION\\MASTER_OS12624402_READONLY.bin` | 2,097,152 | `D7BB0384A75EC1A38800E5968833D35EDC42E7BDFDCB4E9AA17D6CC9F25E833C` |
| Archived Read 1 copy | `E:\\L98 Tuning\\2026-12-14\\che\\outputs\\E38-Read1\\E38_12624402_READ1.bin` | 2,097,152 | `D7BB0384A75EC1A38800E5968833D35EDC42E7BDFDCB4E9AA17D6CC9F25E833C` |
| G8 reference image | `E:\\L98 Tuning\\2009_G8_Stock_Eng_NoVIN.bin` | 2,097,152 | `6CF471E998C932DAF9CFB3E25BCFA8F6F966AC05C1C38A50F5783BDEFCC245EC` |

The current immutable master and archived Read 1 copy were freshly hashed and are byte-for-byte identical. The G8 file is the reference identified by its filename and user-supplied description. Its vehicle, stock status and chain of custody have not been independently authenticated.

## Binary comparison result

Both images contain OSID **12624402** at offset `0x1000E`. Their complete Operating System master-flash partition, `0x010000–0x1BFFFF` (1,769,472 bytes), is byte-identical.

- Operating System SHA-256 in both images: `E554EB57DD53D767EED3C816A495193469E0C73BD469809FEF67962A24E59DC1`.
- Full-image comparison: 63,606 differing byte positions (3.0330%).
- Five calibration partitions contain 58,758 differing bytes (22.4144% of their combined 256 KiB).
- A further 4,848 differences are in the pre-partition region `0x000000–0x00FFFF`; these are outside the six master-flash partitions and are not treated as tune-table differences.
- The six stored E38 segment checksum/CVN pairs recomputed successfully in both images under the reviewed PCM Hammer parser rules. That establishes internal consistency, not image authenticity or vehicle compatibility.

| E38 master-flash partition | File range (end exclusive) | Original VE segment ID | G8 segment ID | Differing bytes |
|---|---|---:|---:|---:|
| Operating System | `0x010000–0x1C0000` | 12624402 | 12624402 | 0 / 1,769,472 |
| Engine Operations | `0x1C0000–0x1C1600` | 92226293 | 92225785 | 156 / 5,632 |
| Engine Diagnostics | `0x1C1600–0x1C38E0` | 92223462 | 92225786 | 3,225 / 8,928 |
| Fuel System | `0x1C38E0–0x1C3C40` | 92223481 | 92221540 | 79 / 864 |
| System | `0x1C3C40–0x1CD520` | 92223455 | 92225621 | 11,407 / 39,136 |
| Speedometer | `0x1CD520–0x200000` | 92223440 | 92225620 | 43,891 / 207,584 |

**Interpretation:** this is the same 12624402 software image with a different calibration set, not a different OS. All five calibration segment IDs differ. It is useful for comparing calibration choices under the same OS code, but it is not proof that the G8 calibration is suitable for the VE manual.

## EFILive export comparison

The paired exports used in the existing analysis are:

| Export | SHA-256 |
|---|---|
| `E38_VE.csv` | `EBA8FAB300F2481E7510AA04CD4DEAF4C4901EED4436102A9A5E322B19F9DFDC` |
| `E38_G8_0000.csv` | `D04EF92212F9EBA7AD55699BA4673AFBEE104DB586C6A9DF1F09A90F33C0BCC5` |

The owner reported exporting each file after opening its corresponding image in EFILive. The G8 CSV header names `E38_G8_0000.csv`; the VE export header names `E38_0000.csv`, not the supplied VE image basename. Neither CSV contains the image hash, so the pairing is reported and corroborated by content, not cryptographically bound.

Each export contains 1,482 entry occurrences and 1,124 unique calibration IDs. The paired comparison records 421 entry occurrences with differences in identity, shape, axes or values, affecting 371 calibration IDs. This is a broad calibration difference, not a single performance-table change.

### Relevant idle-spark differences

| Definition | Candidate location / format | VE vs G8 result |
|---|---|---|
| B5104 base idle spark | `0x1F9557`, 33×33 signed byte, `/2`, column-major candidate | 555 of 1,089 cells differ |
| B5128 in-gear overspeed | `0x1F9A66`, 33 signed BE16, `/128` | 32 of 33 cells differ |
| B5129 in-gear underspeed | `0x1F9A22`, 33 signed BE16, `/128` | 5 of 33 cells differ |
| B5130 P/N overspeed | `0x1F99DE`, 33 signed BE16, `/128` | 31 of 33 cells differ |
| B5131 P/N underspeed | `0x1F999A`, 33 signed BE16, `/128` | 6 of 33 cells differ |
| B5132 minimum idle spark | `0x1F9B06`, 17 signed BE16, `/128` | Identical in the two exports |

The address/format rows are paired-payload candidates supported by the existing calibration-correlation and code-trace reports. They are not permission to copy the G8 idle strategy or assume its internal selector means the same physical transmission state.

### Relevant overrun / DFCO differences

The VE export has a conspicuous retard pattern in the low-airflow region of the EFILive **B5122 Coast Down Spark** table: the 0.08 and 0.12 g/cyl labelled columns are −5° from 1400–4400 RPM, while the corresponding G8 cells remain positive. B5122 is a calibration-export/address candidate, not a direct code-confirmed ID-to-table assignment.

Other differences include the B5123/B5124 sign-split coast correction curves, B5149/B5150 DFCO spark timing, B2416 injector cut delay, B2401 entry delay and several other DFCO thresholds. The separate [burble definitions register](../burble/definitions.md) records these definitions, address confidence and unresolved points.

**Do not copy G8 values into the VE on the basis of this comparison.** In particular, the VE export says B0804 catalytic-converter protection is No while the G8 export says Yes. This is a material protection-setting difference, not a performance recommendation.

## What this means for Base Performance

The G8 image is a valuable same-OS comparison sample. It is **not** an approved Base Performance tune for the VE SS manual. The five differing calibration segments include engine operation, diagnostics, fuel, system and speedometer data, and the paired export shows hundreds of calibration IDs with differences. The G8's transmission/application equivalence has not been established.

The Base Performance profile therefore remains **not prepared**. A suitable base tune still needs a known manual-transmission, vehicle-correct source and a defined hardware/performance objective. No power gain, safe table transfer or flash-ready candidate is claimed.

## Local source evidence

- G8 image review: `E:\\L98 Tuning\\2026-12-14\\che\\outputs\\E38-Stock-G8-Image-Review.md`; stable ID `04dfb26a-945e-5182-8af5-55afe88cd891`.
- Paired calibration correlation v3: `E:\\L98 Tuning\\2026-12-14\\che\\outputs\\E38-EFILive-Calibration-Correlation-v3.md`; stable ID `f2de7141-a4c6-50c2-927a-3eaaa48286d7`.
- Overrun/burble binary mapping v1: `E:\\L98 Tuning\\2026-12-14\\che\\outputs\\E38-Overrun-Burble-Binary-Mapping-v1.md`; stable ID `09d9a167-9d49-5461-980e-b32452e6abe2`.

This report was built from fresh hashes and a direct byte comparison of the current immutable original master and the current G8 reference file, cross-checked against the retained offline EFILive comparison reports. No source binary, XDF or vehicle calibration was modified.
