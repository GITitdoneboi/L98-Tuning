# E38 12624402 · Idle validation v2
14 December 2026 · Offline analysis of two matching Holden L98 main-flash images

**Result.** The code uses separate spark corrections for a speed deficit and a speed excess in each of two selector states. The separation and cell addresses are supported by the instructions in both reads. Divide raw speed by eight to obtain estimated RPM. This scale has strong support from the spark axis. Degrees and the physical meaning of the selector remain provisional. No vehicle measurements were taken.

**Correction to v1.** Both 17-point curves match each other, and both 17×17 maps match each other. Each map's final row differs from its corresponding curve at zero-based index 7. The curve stores 5600 (700 RPM), the row stores 5800 (725 RPM). The other 16 entries agree. The previous claim of a complete row match was incorrect.

## Speed and modes

The input to 0x174768 comes from the speed signal at 0x241776. The 33-point axis at 0x1F6C70 begins with count 33, then raw values 0, 1600, 3200 and so on. Dividing by eight reproduces 32 of the 33 high-octane XDF breakpoints exactly. The last is 65534 / 8 = 8191.75, previously labelled 8200. Paths at 0xC2130 and 0xC23F4 copy the same source into 0x241776 and 0x241774 respectively. At 0xC1EC4–0xC1EE4 the latter can feed 0x241790 directly. Averaged paths also exist. This speed enters the idle error calculation. The base lookup is 850 × 6, 805, 700, 650 × 9 RPM at this scale. Other limits and requests can change the commanded speed. This does not establish a measured or fixed 650 RPM idle.

The branch at 0x10C110 reads calibration byte 0x1C116C, zero on both reads. For that branch, selector 1 (B) is requested when the state word at 0x3FCE92 is 6 or 8 and the flag at 0x3FCE98 is zero. Otherwise selector 0 (A) is requested. Initialization at 0x10C838 sets 1. State changes and timers appear at 0x10C148–0x10C1DC. A different configuration takes the branch at 0x10C1E0. It does not describe this saved calibration.

The same selector at 0x3FD1BA chooses curve A/B, map A/B and the four correction curves. At 0x89530 it selects the table labelled park/neutral by the original XDF for 1 and drive for 0. Those inherited labels are only clues. The manual-transmission state estimator uses additional signals and there is no synchronized gear, clutch or neutral trace. Do not assume selector 1 always means clutch down or neutral.

## Correction tables

All addresses below are first data bytes. A two-byte count immediately precedes each. Data are signed big-endian 16-bit words. The branch calls were verified against lookup 0x14A80.

| Path | Selector | First cell | Lookup call | Estimated degrees at 32 RPM error magnitude |
|---|---|---|---|---|
| Underspeed | A / 0 | 0x1F9A22 | 0x171928 | +4.50 |
| Overspeed | A / 0 | 0x1F9A66 | 0x171960 | −6.00 |
| Underspeed | B / 1 | 0x1F999A | 0x17190C | +5.25 |
| Overspeed | B / 1 | 0x1F99DE | 0x171944 | −5.00 |
| Coast-path underspeed | separate | 0x1FA04E | 0x173394 | +2.703125 |
| Coast-path overspeed | separate | 0x1FA00A | 0x1733A8 | −2.00 |

The subtraction at 0x10D008 computes target minus measured speed, with alternate target logic at 0x10D05C–0x10D0B0. Speed can be filtered at 0x10DA5C. A conditional multiply at 0x10D0F4 uses 0x6000 / 32768 = 0.75. The other branch passes the error unchanged. Therefore 32 RPM here means processed error magnitude, not necessarily the difference between two dashboard readings.

The sign split at 0x1718E4 uses nonnegative error for underspeed and negative for overspeed. Zero returns zero on all four. The magnitude is normalized against 4096 counts at 0x1718DC–0x1718E0. This gives 16 RPM per interval across 32 intervals, nominal end 512 RPM. The coast calculation uses the same signal with a saturating left shift of four at 0x10980. Its separate path uses the table labelled coast down in the original XDF. Do not sum both paths.

A seventh table at 0x1F9B2A has 17 cells. The alternate branch takes positive actual-minus-target speed at 0x10A6EC, normalizes against 8192 counts and calls 0x14A80 at 0x17184C. Its step is approximately 64 RPM and its nominal endpoint 1024 RPM. A temperature-related multiplier and transition logic follow. Other conditions can suppress or blend spark correction.

The signed-byte base spark lookup 0x14D50 expands each raw cell by six bits for the header ending in 02. The correction is added to that result at 0x1724AC. Given the original XDF's half-degree base spark convention, the correction is raw / 128 degrees. The relative factor is supported by code. Absolute degrees still depend on the base convention. Endpoints are nominal because the normalized index saturates at 65535.

## Validation and limitations

- SHA-256 for both main images D7BB0384A75EC1A38800E5968833D35EDC42E7BDFDCB4E9AA17D6CC9F25E833C.
- 42 tables and 2 constants. All 32 publisher items preserved, 5 revised research entries and 7 new curves. All 215 new cells agree across reads. IDs, ranges, overlap, count headers and XML parsing checked. No editor import, live validation or checksum repair.
- Next evidence needed is a synchronized read-only log of actual and commanded speed, spark source, temperature, neutral and clutch states and the mode selector if available. A generic spark timing reading alone cannot isolate the corrections.
- This is an offline research definition. Do not use it for flashing. It does not establish recovery support.
- Original definition and map at https://lsxhunter.com/library/e38/12624402/ and https://lsxhunter.com/p12/12624402_map.csv . This modified XDF retains GPLv3. The new curve addresses come from the supplied images.

