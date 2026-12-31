# G8 reference comparison against the original VE E38 read

## Beginner summary

This report compares two saved GM E38 calibration images:

- **Original VE read:** the original calibration image for the worked-example VE SS.
- **G8 reference:** a separate image identified by its supplied filename as a 2009 Pontiac G8 reference.

Both images contain OSID **12624402**. Their operating-system segment is identical, but their calibration segments differ.

**The important distinction:** the G8 file is useful for comparison. It is not a verified tune for the VE SS manual, and its values should not be treated as a performance upgrade recipe. This comparison does not show a horsepower gain.

## 1. What was compared

The two images are each 2 MiB in size. The comparison was performed offline using byte-level image comparison and paired EFILive exports. No calibration was edited and no ECU or vehicle was contacted.

| Check | Result |
|---|---:|
| Full image size | 2 MiB each |
| OSID in both images | 12624402 |
| Operating-system segment | Identical |
| Differing byte positions across the full images | 63,606 |
| Differences inside the five calibration segments | 58,758 |
| Calibration IDs with differences in the paired EFILive exports | 371 |

The remaining 4,848 differing byte positions are before the six master-flash segments. They are not counted as identified tune-table differences.

### E38 segment comparison

An E38 image is organised into sections, often called segments. The operating-system segment contains the ECU software. The other segments contain calibration and related data.

| Segment | Original VE ID | G8 ID | Changed bytes |
|---|---:|---:|---:|
| Operating System | 12624402 | 12624402 | 0 / 1,769,472 |
| Engine Operations | 92226293 | 92225785 | 156 / 5,632 |
| Engine Diagnostics | 92223462 | 92225786 | 3,225 / 8,928 |
| Fuel System | 92223481 | 92221540 | 79 / 864 |
| System | 92223455 | 92225621 | 11,407 / 39,136 |
| Speedometer | 92223440 | 92225620 | 43,891 / 207,584 |

The segment IDs are identifiers stored in the images. The byte counts show how many positions differ within each segment; they do not tell us whether a change is beneficial.

Both images' six stored segment checksum/CVN pairs recomputed successfully using the reviewed PCM Hammer parser rules. This checks internal consistency under those rules. It does not prove that the G8 image is authentic, suitable for this vehicle or safe to flash.

## 2. EFILive calibration comparison

The paired EFILive exports were compared using calibration IDs, table dimensions, axes and values. Each export contains 1,124 unique calibration IDs. The comparison found differences affecting 371 IDs.

A **calibration ID** is the identifier EFILive assigns to a named item. A **cell** is one value inside a table. The counts below show how many cells differed between the two exports; they are not power measurements.

### Idle-spark differences

| Calibration | What it controls, according to the export definition | Different cells |
|---|---|---:|
| B5104 | Base idle spark table | 555 / 1,089 |
| B5128 | In-Gear idle overspeed correction | 32 / 33 |
| B5129 | In-Gear idle underspeed correction | 5 / 33 |
| B5130 | P/N idle overspeed correction | 31 / 33 |
| B5131 | P/N idle underspeed correction | 6 / 33 |

B5132 (minimum idle spark) is identical in both exports, so it is omitted from this differences-only table.

The addresses and storage formats associated with these rows are candidate mappings supported by the existing correlation and code-trace work. A table label does not, by itself, prove which internal selector the ECU uses in every transmission state.

### Coast-down and DFCO differences

The VE export's B5122 **Coast Down Spark** table has a notable pattern in the two low-airflow columns labelled 0.08 and 0.12 g/cyl: both show −5° from 1,400 to 4,400 RPM. The corresponding G8 export values remain positive.

This is consistent with coast-down spark retard in the VE export. The VE's existing burble tune has also been run on the vehicle, and the owner confirms that it works and produces the known exhaust sound. The remaining uncertainty is narrower: the export-to-binary identity and exact internal activation path of B5122 have not been conclusively mapped. That mapping limitation does not mean the vehicle result is unproven.

Other differences appear in the B5123/B5124 coast-down correction curves and in DFCO-related definitions such as spark timing, injector cut delay and entry/exit thresholds. The [burble definitions register](../burble/definitions.md) explains these items and shows which binary mappings are stronger or still unresolved.

One protection-related difference is B0804, **Catalytic Converter Protection Enable**: the VE export says No and the G8 export says Yes. This is a comparison result, not a proposed setting change.

## 3. What this means for a base-performance tune

This comparison shows that the G8 calibration differs from the original VE calibration in several areas. It does not show that the G8 calibration makes more power, nor that it is compatible with the VE's manual transmission and vehicle configuration.

The G8 image's provenance and transmission/application equivalence have not been independently authenticated. The paired export-to-image association is supported by the reported export process and content comparison, but the CSV files do not contain image hashes that cryptographically bind each export to its source image.

For those reasons, the G8 file is treated as a **research reference only**.

The Base Performance folder currently has:
- No verified manual-transmission donor calibration.
- No new base-performance calibration binary.
- No measured dyno result or verified power gain.

## 4. Terms used in this report

| Term | Plain-English meaning |
|---|---|
| OSID | Operating-system identifier stored in the ECU image. |
| Calibration segment | A section of the E38 image containing calibration or related data. |
| Calibration ID | EFILive's name/identifier for a calibration item. |
| Cell | One value in a calibration table. |
| Candidate mapping | A possible link between an exported calibration item and bytes in the image; not a confirmed identity by itself. |
| Checksum / CVN | Values used to check image-segment integrity and identify calibration content. A passing calculation is not a safety or compatibility test. |
| P/N | Park/Neutral. In this project the term identifies the exported idle-correction table pair; physical selector behaviour still requires target-specific evidence. |
| DFCO | Deceleration fuel cut-off: the ECU may stop injecting fuel while the vehicle is slowing with the throttle closed. |

## 5. Source and reproducibility limits

The original calibration images and EFILive exports used for this comparison are not distributed in this repository. This report summarises the offline comparison; it is not a calibration package.

No source binary, XDF or vehicle calibration was modified during this comparison.
