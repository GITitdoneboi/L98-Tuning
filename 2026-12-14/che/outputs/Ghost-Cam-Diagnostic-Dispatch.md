# E38 OS 12624402: offline diagnostic dispatch investigation

## Result and boundaries

Static analysis identifies DID `0x11C9` as a promising one-byte view of a
variable used in the alternate idle overspeed calculation. Its physical name,
RPM scale, operational availability, and relationship to the final desired
idle speed are **not independently verified**. Do not enable it in the
logger yet. DID `0x0005` exposes a related upstream temperature variable,
but not necessarily the conditioned variable used by the multiplier.
Candidate `0x1192` is absent from the searched service-`0x22` static table in
this image. None of these observations is a live ECU response.

This work read `2026-12-14\che\work\read1.bin` and compared the separate saved
`verify1.bin`. Both have SHA-256
`d7bb0384a75ec1a38800e5968833d35edc42e7bdfdcb4e9aa17d6cc9f25e833c`.
Identical reads are not independent
OS or calibration evidence. They are raw 2 MiB PowerPC images; treating file
offsets as code addresses is an analysis assumption consistent with prior
work. The headerless image could not be opened by the available REA native
provider; local Capstone disassembly and independent byte-level checks were
used instead. There has been no independent disassembler review or runtime
execution. No device or vehicle was contacted, calibration changed, or new
logger signal enabled.

## Dispatch and the bounded `0x1192` finding

- The six-byte service entry at `0x1427DE` is
  `22 00 00 13 C9 18`; the service dispatcher around `0x14265C-0x1426A8`
  searches the service table and calls `0x13C918` for service `0x22`.
- `0x13C918` checks a request length of three, forms the 16-bit identifier
  from request bytes, and on successful handling prepares positive response
  service `0x62`. Special ranges use separate paths. The arithmetic is
  subtraction by `0xFE00` and `0xFF00`, respectively, and unsigned comparison
  against `0x3F`; the corresponding ranges are `0xFE00-0xFE3F` and
  `0xFF00-0xFF3F`, **not** `0x0200-0x023F` and `0x0100-0x013F`.
  `0x1192` is in neither range.
- The remaining path calls lookup helper `0x13E004`. At file offset
  `0x13E5E6` are 735 strictly ascending eight-byte entries, interpreted as
  a big-endian two-byte DID, four-byte handler pointer, one-byte response
  length and one-byte flag. Binary search places `0x1192` between `0x1190`
  at `0x13E8E6` and `0x119C` at `0x13E8EE`; the handler checks for an exact
  match before calling a table entry.
- On the no-match path, code at `0x13CB44-0x13CB48` can prepare negative
  response code `0x31` depending on RAM state `0x24312A`. This is not a
  claim of an unconditional response or a live refusal. Other diagnostic
  mechanisms, RAM modification, and different OS images are outside this
  finding.

## Candidate `0x11C9`: reference used by the alternate error path

The entry at `0x13E926` is `11 C9 00 10 EC 74 01 00`, pointing to
`0x10EC74` with one response byte. At `0x10EC8C-0x10ECA0`, the handler reads
unsigned 16-bit RAM `0x3FE160`, passes it with denominator `0x4000` to helper
`0x139C8`, and stores the resulting byte. Static arithmetic yields zero for
zero, `255` for input at or above `16384`, and
`floor(raw / 64)` otherwise. Thus the output also first reaches 255 at raw
`16320` due to quantization.

At `0x10A6DC-0x10A6F8` the code reads this same variable and `0x241790`, calls
the saturating subtraction helper, and writes `0x3FE164`, which feeds the
alternate overspeed path documented in `Idle-validation-v2.md`. This is a
direct structural link, not proof of an ordinary idle target, selector
activation, or final commanded speed. If the earlier inferred raw scale of
RPM times eight is correct, the output multiplied by eight approximates this
reference in 8 RPM steps and saturates at 2040 RPM; both physical naming and
that scaling remain hypotheses requiring independent confirmation.

The writer at `0x10A640` stores `r30` to `0x3FE160`. The preceding code at
`0x10A518-0x10A638` conditionally replaces or adjusts `r30` based on control
values at `0x1FFC48` and `0x1FFC42`, and one path also uses
`0x3FD1C6/0x3FD1C8`; the resulting value is not simply a direct read of one
fixed table cell. The full incoming `r30` lineage and the meaning and
activation of these controls are unresolved. Clearing/initialization stores
also occur at `0x10A788` and `0x10A884`; indirect writes have not been
excluded.

The local `Holden-PCM-Logger\Parameters.Standard.xml` contains no `11C9`
match. An indexed public-code search for `11C9` and idle produced no relevant
independent corroboration; its coverage is not exhaustive. Neither matching
saved image is an independent reference. The candidate must not be presented
as an established E38 PID or silently enabled.

## DID `0x0005`: a related upstream temperature

The entry at `0x13E60E` is `00 05 00 09 7A 94 01 00`. Its handler reads
signed RAM `0x240E80` and uses bounds `-5120` and `27648` in helper
`0x1398C`. Between the bounds the serialized byte is
`floor((raw + 5120) / 128)`, with saturation to 0 or 255 outside the
range. The familiar decoding `byte - 40` is consistent with a hypothesized
raw scale of 128 units per degree C, subject to quantization and saturation;
agreement does not independently establish the physical meaning.

At `0x098034-0x098054` one branch selects `0x240E80` for storage to
`0x3FCBDA`, while another selects `0x3FE066`; other selected or held values
are stored at `0x097D14`. The multiplier reads `0x3FCBDA` at
`0x171828-0x171838`. Consequently `0x0005` may track one upstream source,
but cannot establish the multiplier's actual input in every state.

## Search coverage and reproducibility

A heuristic scan of the 735 static table handlers examined up to 256 bytes
linearly through the first `blr`, looking for direct `lis` plus D-form reads
of `0x3FCBDA`, `0x3FCBE0`, `0x3FD1BA`, `0x3FD1B6`, `0x3FE164`,
`0x3FE160`, `0x3FCE92`, `0x3FE066`, `0x240E80`, `0x241790`, and
`0x241776`. The direct matches were `0x0005` and `0x11C9` as described
above. This is not complete control-flow or interprocedural analysis: it can
miss pointers, aliases, propagated registers, tail calls, later instructions
and dynamic handlers. No conclusion that selector or correction values are
unavailable through other DIDs is justified.

`Ghost-Cam-Diagnostic-Table-Check.py` is a read-only, standard-library
byte-check companion. From the workspace root, for example:

```powershell
python '.\2026-12-14\che\outputs\Ghost-Cam-Diagnostic-Table-Check.py' '.\2026-12-14\che\work\read1.bin'
```

It verifies the image hash, selected instruction bytes, table ordering,
neighboring `0x1192` entries and candidate entries. It does not independently
prove instruction semantics, physical scale, branch execution, or ECU
compatibility. It also passed against `verify1.bin`, whose identical hash
means that is a repeatability check, not independent evidence.

## Safe next steps

1. Obtain a trustworthy, independently sourced same-OS definition or a
   separate PowerPC control-flow review of the handler and the full
   `0x3FE160` lineage. Check the `0xFE00`/`0xFF00` range arithmetic and
   response conditions as part of that review.
2. Resolve how `0x1FFC42`, `0x1FFC48` and `0x3FD1C6/0x3FD1C8` are populated
   and how `0x3FE160` relates to a separately verified desired-idle
   reference. Broader control-flow analysis is needed before drawing a
   negative conclusion about other exposed values.
3. Live data would be **useful**, and ultimately needed to establish actual
   vehicle behavior and signal freshness, but it is not required for these
   offline trace steps and correlation alone would not prove semantic
   identity. Do not poll an unverified DID. Selecting a logger device
   initiates identification, and logging actively polls; either requires
   fresh, separate user approval. Existing logger timestamps are assigned
   by its writer thread after queuing, not per response, so they cannot
   prove sample freshness. The separate offline-fixed logger addresses
   response handling and UTC labeling only, not these semantic limitations.
