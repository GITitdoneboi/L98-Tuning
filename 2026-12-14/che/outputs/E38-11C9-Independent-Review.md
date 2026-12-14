# Independent offline review: E38 DID 0x11C9

Date: 2026-12-14. This is static analysis, not an observed ECU response.

## Bottom line

In the supplied image, the service-0x22 table selects a handler that returns
**one data byte** for `0x11C9`. That byte is a quantized, saturating function
of a 16-bit RAM value. The value is calculated from several inputs and feeds a
conditional difference-based path; an idle-speed relationship is plausible,
but its exact physical meaning, RPM units, and relation to final desired idle
are not independently established. Do not enable this DID or assign it an
RPM conversion on this evidence.

The experimental logger can carry a synthetic one-byte service-0x22 response
through its in-memory poller and decode it as an unsigned byte, but it does not
have a validated definition for this DID. It accepts surplus payload bytes
and ignores them when copying a configured shorter value. Real transport,
freshness, physical scaling, and end-to-end operation remain unverified.

## Scope, identity and independence

The inputs were the original `E38-Read1\E38_12624402_READ1.bin` and
`E38-Read2\E38_12624402_READ2.bin` under
`2026-12-14\che\outputs`. Each is 2,097,152 bytes and each independently
hashes to SHA-256
`d7bb0384a75ec1a38800e5968833d35edc42e7bdfdcb4e9aa17d6cc9f25e833c`.
The bytes at file offset `0x1000E` spell `12624402`. Equal hashes show the
saved binary images are identical, not two independent firmware variants or
independent corroboration of OS behavior.

The external [PcmHammer OS map at commit a8c8d9c](https://github.com/PcmHammer/PcmHammer/blob/a8c8d9cbadd9eb3e7c4aabdcdaa3302bcf56ebd6/Apps/PcmLibrary/Misc/PcmInfo.cs)
lists `12624402` under E38. This supports the OS-family identification only;
it provides no DID meaning or scale, and the reviewed logger source archive
comes from that same project and commit. A bounded GitHub code search for
`"12624402" "11C9"` returned 34 unrelated indexed results, not an independent
same-OS identifier definition. Search coverage is not exhaustive.

The image is headerless. REA's firmware-region tool could not run on this
Windows host because it requires Linux and a caller-supplied Binwalk; REA's
native opener rejected the raw image as an unsupported format. I instead
searched the raw bytes and decoded PowerPC big-endian instructions with
Capstone, installed only in session scratch space. Offsets below are byte
offsets; interpreting pointers and branch targets as same-valued image
offsets is an explicit load-mapping assumption, not a separately verified
loader model. No decompiler, independent second disassembler, or runtime trace
was available. These are instruction-level static observations, not proof of
execution.

The independent image and logger observations were derived before reading
`Ghost-Cam-Diagnostic-Dispatch.md`; the comparison below was made afterwards.
Both analyses still use the same binary and the same type of PowerPC decoding;
they are not independent reference images or a fully independent toolchain.

## Dispatch and output: observed bytes and instructions

* The six bytes at `0x1427DE` are `22 00 00 13 C9 18`. The dispatcher at
  `0x14265C-0x1426A8` searches six-byte service records and invokes the
  function pointer at record offset 2; this record identifies service `0x22`
  and pointer `0x13C918`.
* At `0x13C918-0x13C94C`, the handler checks request length 3 and combines
  two request bytes into an identifier. At `0x13CAA4-0x13CAEC`, the ordinary
  identifier path binary-searches the table at `0x13E5E6`, checks an exact
  match and zero flag, and calls the entry's pointer. The successful path at
  `0x13CAF0-0x13CB20` uses the recorded data length plus three and writes
  `0x62` and the two echoed identifier bytes. This is conditional static
  behavior; diagnostic state and actual ECU availability were not observed.
* Entry index `0x68`, at `0x13E926`, is
  `11 C9 00 10 EC 74 01 00`: identifier `0x11C9`, function `0x10EC74`,
  data length `1`, flag `0`. The length field is read at `0x13CAEC`.
  The handler stores one byte with `stb r3, 0(r31)` at `0x10ECA0`, consistent
  with that length. For this single-DID success path the diagnostic payload
  is therefore `62 11 C9 XX`, where `XX` is one data byte; framing and
  actual successful access are separate questions.
* `0x10EC88-0x10EC94` loads unsigned halfword `R` from RAM `0x3FE160`,
  puts `0x4000` in the second argument, and calls `0x139C8`. That helper
  returns zero when `R` is zero, 255 when `R >= 16384`, and
  `floor(R * 256 / 16384)` otherwise. Equivalently, for unsigned `R`, the
  emitted byte is `min(255, floor(R / 64))`. Thus 255 first occurs at
  `R = 16320`, before the explicit saturation branch at 16384. One byte
  loses the low six bits; 255 represents a range, not a uniquely recoverable
  input. Endianness of a multi-byte response is not applicable here.

## Input lineage and interpretation

* The instruction at `0x10A640` writes `r30` to `0x3FE160`; separate stores
  at `0x10A788` and `0x10A884` clear it. A bounded literal-displacement scan
  found these direct stores; indirect or aliased writers are not excluded.
* `0x10A138-0x10A2D0` compares a sequence of unsigned halfword RAM inputs,
  retaining maxima and storing intermediate selections in `0x3FE166` and
  `0x3FE162`. At `0x10A2E0-0x10A314`, one selection is compared with the
  halfword at image address `0x1E575E`. Further branches at
  `0x10A320-0x10A63C` can substitute, condition or adjust the value, including
  control locations `0x1FFC48`, `0x1FFC42`, and RAM `0x3FD1C6/0x3FD1C8`.
  It is not justified to call it an unmodified single table cell.
* `0x10A6DC-0x10A6F8` passes `0x241790` and `0x3FE160` to the signed
  difference helper and stores the result at `0x3FE164`. At
  `0x171808-0x171874`, a branch reads that value as signed, continues only
  when it is positive, and combines table-derived quantities with another
  signed RAM input. This establishes a conditional control relationship, not
  the operating mode, exact variable name, or final commanded speed.
* Separately, `0x1A0378-0x1A03BC` loads `0x3FE160`, converts it through a
  floating-point sequence, multiplies by the literal float `0.125`
  (`0x3E000000`), and then subtracts another value. This is evidence for an
  internal numerical conversion, not proof that its output is RPM or that
  this path defines the logger's engineering units.
* **Hypothesis only:** if external evidence eventually establishes that
  `R` is in eighths of RPM, `XX * 8` would approximate the input in 8 RPM
  steps, with the top code representing 2040 RPM and above. This review
  cannot independently establish that premise; even under that hypothesis
  code 255 is saturated/ambiguous, and `XX * 8` is not an exact inverse.

## Logger assessment

Source paths below are relative to
`2026-12-14\che\outputs\Holden-PCM-Logger-Offline-Fixes-v1`.

* `SourceChanges\Apps\PcmLibrary\Messages\Gmlan.cs:560-565` constructs
  `22`, then the big-endian identifier; `:571-597` checks a positive `0x62`
  response and echoed identifier, accepts at least one data byte and returns
  the remaining payload. It does not impose an exact expected data width.
  `SourceChanges\Apps\PcmLibrary\Vehicle.Logging.cs:58-90` sends and receives;
  unmatched or unexpected messages are retried only within bounded receive
  handling, and a pending result after receiver handling times out.
* `SourceChanges\Apps\PcmLibrary\Logging\GmlanPollingLogger.cs:62-70,123-150`
  rejects configured-width shortages at startup and discards later short
  rows, but copies only the configured width. Extra bytes are silently
  ignored by this path. One-byte support is therefore conditional on a
  correct parameter definition and transport, not proof of exact-response
  validation.
* `Source\MainForm.LoggingThread.cs:140-180,868-883` formats parsed elements
  for display and recording. `SourceChanges\Apps\PcmLibrary\Logging\LogFileWriter.cs:54-80`
  writes CSV data and assigns the timestamp at writer time; rows contain
  sequential polls, not simultaneous samples. Sample age, ECU update
  frequency, latency, UI behavior and physical unit correctness are not
  established.
* The package's existing fake-device regression covers pending/refusal,
  short two-byte values, a full two-byte `0x000C` value and UTC timestamps.
  I extracted the archived source and overlaid `SourceChanges` into a
  **session-only scratch copy** and ran the documented Release regression:
  it passed. I then added a scratch-only synthetic one-byte `uint8` test
  using fake `0x000C` responses: `62 00 0C A7` decoded to 167; a surplus
  `55` was ignored and the row still decoded to 167. Both tests passed.
  This is a contrived data-width test, not a claim that real `0x000C` is
  one byte, and it neither defines nor polls `0x11C9`.
* These tests exercise source built in scratch with an in-memory device; they
  do not prove actual adapter framing, CAN/ISO-TP behavior, the packaged
  executable's UI, distributed binary equivalence, or reliable on-vehicle
  capture. No device was selected or contacted.

## Comparison with previous dispatch report

After completing the independent trace, I read
`Ghost-Cam-Diagnostic-Dispatch.md`. We agree on the service table, entry
bytes, one-byte width, `0x3FE160` source, division/saturation arithmetic,
conditional downstream difference, and the need not to enable the DID.
There is **no identified byte-level disagreement** in the shared findings.
The earlier report calls the downstream path an alternate idle overspeed
calculation; my independent trace establishes a conditional signed-difference
path but does not independently establish its idle/overspeed label. The
earlier report's `RPM x 8` interpretation is explicitly conditional, not a
verified scale; this review likewise cannot confirm it. The separate
`0.125` multiply above is supporting numerical context but does not resolve
the physical-unit question.

Both analyses assume the raw file offset/load-address correspondence and
PowerPC decoding, share the identical firmware bytes, and lack live execution
and an independent same-OS DID definition. The prior report's assertions
about other identifiers and control paths were not independently re-audited
here. The remaining blocker is trustworthy semantic and scaling evidence,
plus separately authorized transport validation if live reliability is ever
to be established.
