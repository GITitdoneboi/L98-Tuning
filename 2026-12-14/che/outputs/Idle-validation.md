# E38 12624402 · Idle research v1
14 December 2026 · Holden VE L98 · Offline analysis only

Both 2 MiB reads have SHA-256 D7BB0384A75EC1A38800E5968833D35EDC42E7BDFDCB4E9AA17D6CC9F25E833C. No binary was edited. All addresses below are hexadecimal offsets into these full images. The reference XDF remains separate.

## Evidence from the PowerPC code

| Candidate | Header | First cell | Shape | Interpretation |
|---|---|---|---|---|
| Speed curve A / B | 1E5762 / 1E5786 | 1E5764 / 1E5788 | 17 each | Unsigned big-endian words. Both identical. |
| Speed map A / B | 1E50F4 / 1E533A | 1E50F8 / 1E533E | 17 × 17 each | Unsigned big-endian words. Both identical. |
| Base idle spark | 1F9554 | 1F9557 | 33 × 33 | Signed bytes. Fourth of seven 21 21 02 headers. |

The routine at 10A818 uses a selector at 003FD1BA, stride 0x24, with the first curve header. Its call at 10A858 reaches 14A20. The result goes to 003FE156. The code at 108D60 uses the same selector with stride 0x246 for the two maps. Its call at 108E00 reaches 14AD8. The result goes to 0024262C. The routine at 10A138 takes the maximum of several inputs including these two. A map can therefore raise the result above the base curve. A/B operating states have not been determined.

The first input is normalized over signed raw bounds -5120 to 19456. A temperature scale of 128 counts per degree would imply -40 to 152 °C, but that conversion remains unconfirmed. The second map input is normalized over 0 to 13600 raw. The research XDF uses indices to avoid assigning physical labels.

Both curves contain 6800 × 6, 6440, 5600, 5200 × 9. The provisional divisor 8 gives 850 × 6, 805, 700, 650 × 9. Each map's last row matches that curve. This supports a common scale but cannot independently prove it or establish measured warm idle.

The spark header is referenced at 173664, 1747A4 and 174848. The call at 1747A8 reaches signed-byte lookup 14D50 using the same pair of input locations as the base high-octane lookup at 172540. UniversalPatcher identifies the fourth header as Base idle spark. The spark XDF uses provisional axes from the same-OS high-octane table and provisional X/2 scaling. Actual idle activation, load breakpoints and final delivered timing remain unverified. No idle overspeed or underspeed corrections are claimed.

## Checks and limits

The XML parses. All 32 original items compare unchanged, all 37 item IDs are unique and the data ranges fit in calibration space without overlap. All 1,701 new cells match in both reads. Idle-cells.csv uses zero-based indices. No editor import or vehicle test was performed. No checksum repair is included. Do not flash using this research file. A known same-OS reference or an independently measured log of commanded idle, temperature, operating state and spark source would help test the inferred labels.

## References

- LSxHunter original experimental v1.2 and OS map — https://lsxhunter.com/library/e38/12624402/
- UniversalPatcher search rules — https://github.com/joukoy/UniversalPatcher/blob/master/XML/TableSeek-e38.xml
- TableSeek-e38.xml SHA-256 7C11DCB6457DF951E94685391FCC866EB8440B415D29AA058B53F674DE286B65
- The original LSxHunter package includes GPLv3. Research v1 is a modified definition under the same licence.
