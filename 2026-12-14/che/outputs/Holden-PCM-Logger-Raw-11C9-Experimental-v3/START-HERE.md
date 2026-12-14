# Experimental E38 DID 11C9 v3: offline raw-value preparation

**Offline tested only. Do not select a device or connect to a vehicle without
fresh, separate approval for a specific test.** Device selection initiates
ECU identification; starting the logger and loading or changing profiles can
initiate active requests. A simulation-only rebuild exercised the UI with an
in-memory fake, not an adapter, ECU, or vehicle. This file is not approval
for any vehicle action. This remains an experimental build, not authorization
or evidence that vehicle capture is safe or reliable.

This is a separate, unsigned experimental copy. It does not change the
original logger, the prior `Holden-PCM-Logger-Offline-Fixes-v1` package, or
any calibration. The raw candidate appears only in this copy's
`Parameters.Standard.xml`, restricted to OS 12624402. Its sole conversion is
the identity `x`: the value is the unscaled unsigned byte `0..255`, labelled
`Experimental DID 11C9 byte` in `Raw` units. It is not labelled or scaled as
RPM, and no physical meaning is claimed. This is a CAN service-`0x22`
candidate; the OS restriction alone does not enforce the bus. Static research is documented in
`..\Ghost-Cam-Diagnostic-Dispatch.md` and the separate review
`..\E38-11C9-Independent-Review.md`.

The explicit candidate-only profile is
`Experimental-Raw-11C9.LogProfile`. It is **not the default profile**:
`Holden-Idle.LogProfile`, which the existing UI automatically opens on device
selection, is empty in this copy. The old `Holden-Basic.LogProfile` remains
inherited and is not part of this candidate-only experiment; its signals are
not certified. The blank default does **not** make device selection passive
or safe to perform without approval. The candidate definition can also be
selected manually in the UI; do not do so on a connected device without
approval. No procedure here authorizes a live test.

## What response validation does

For a configured one-byte candidate, a successful normalized diagnostic
payload must be exactly `62 11 C9 XX`. The code checks the positive service
and echoed DID, then the poller requires precisely the configured data width
at startup and for every row. Short or surplus responses cannot become raw
samples. This is validation of the payload returned by the library's
transport, not proof of actual adapter framing: an adapter that supplies
padding as payload will have its response rejected, not silently stripped.

- Exact `7F 22 78` is pending, not refusal; waiting is bounded at 50 pending
  frames, with timeout if another is returned. Pending does not resend.
- Exact `7F 22 31` is a refusal; exact `7F 22 11` is a service error. Other
  negative codes for service `22` are treated as refusal, except `11` and
  `78`; the code does not retain every NRC in the CSV.
- Pending for another service or malformed/surplus negatives are not treated
  as pending. The receive loop can skip up to three unrelated messages, such
  as echoes; matching malformed frames fail rather than being hidden by a
  later response. After unrelated messages without a matching response it
  reports an unexpected response, not a successful value.
- A failed probe, including incorrect width, stops startup and is reported to
  the UI without its automatic startup retry. During logging a failed or
  wrong-width response reports the failure and discards that row. The
  existing logging loop can subsequently attempt another row; this is not a
  claim that the session stops at the first later failure.
- A send failure and an unsupported service share an error status; the
  startup message reports both possibilities rather than falsely asserting
  either. It cannot identify the cause without further evidence.

## Verification and limitations

The included source regression uses an in-memory fake device. It loads the
actual candidate definition and profile, checks the blank default and OS
restriction, and exercises synthetic successful bytes `00`, `A7` and `FF`
through the poller, parser, raw conversion, and in-memory CSV writer. It
checks the exact outgoing request `22 11 C9`, pending then success, the
pending limit, refusal, send failure, short and surplus replies, wrong DID or
service, unrelated pending and malformed negative responses. It checks both
startup failure and row rejection. The inherited UTC timestamp and
two-byte-response regressions also run.

Separate simulation builds exercised actual UI source using a compile-time
in-memory transport; no physical interface was selected or opened. The
candidate profile was loaded by a test-only hook calling the real profile
loader, not by completing the file dialog. The fake `A7` byte displayed as
167 Raw and was saved to synthetic CSV. A surplus-byte response was rejected;
the corrected UI reported failure, disabled Record and allowed manual Connect.
The fake request audit showed no requests before simulated Connect and one
request with no automatic retries after that failure.

V2's writer could close a stream while a queued row was still waiting. An
instrumented simulation reproduced an actual lost row and a closed-writer
error. V3 drains queued work before closing, reports writer failures and
waits for shutdown before releasing resources. In simulated delayed-writer,
in-flight, repeated recording and shutdown tests, queued values matched the
saved CSV. The cause of the earlier exact 53-reported/52-saved mismatch was
not independently established; this fix addresses the separately reproduced
row-loss race. See `..\E38-11C9-Recording-Queue-Report.md` and the synthetic
files in `UiSimulationEvidence`.

The final UI save/reopen test used simulation-only hooks for file paths; the
real native dialogs were not validated. Neither UI simulation nor fake-device
tests prove actual CAN/ISO-TP, adapter behavior, availability, freshness,
physical meaning, desired idle, branch activation or vehicle compatibility.

CSV wall-clock timestamps are generated by the writer after queueing, not
per response. Multiple columns are polled sequentially. Even for a single
column, delayed or repeated values can be stale and no request identifier,
ECU update time or end-to-end latency is recorded. An old matching response
cannot necessarily be distinguished from a new one. Do not infer sample
freshness, physical units, branch activation or causation from a trace.

## Source and reproducibility

`PcmLogger.exe` is a newly rebuilt normal v3 UI, not the simulation executable.
The source retains the candidate when the restricted parameter grid is
rebuilt, resets the UI after a non-retrying startup failure, and orders
recording shutdown after queued writes. Simulation
guards and the fake device compile only with `OFFLINE_SIMULATION`; the normal
build was not run or connected. `pcmlibrary.dll` is rebuilt from the included `PcmHammer-source-a8c8d9.zip` plus
`SourceChanges`. The package preserves the prior GPL-3.0 source and license;
see `LICENSE.txt`. The overlay includes the prior fixes and this version's
strict polling, service-specific pending handling, and fake-device tests.
The normal UI was built from `Source` using `Rebuild-Ui.ps1`; the simulation
was built from the same source with `-OfflineSimulation`. This is not a
flashing build.

Run `.\Verify-UiSimulationEvidence.ps1` to check the retained synthetic
event/CSV evidence offline. It verifies existing files; it does not rerun
the application or prove physical transport behavior.

To repeat the **offline-only** source regression, extract the archive to a
new empty scratch directory, overlay the contents of `SourceChanges` on the
extracted `PcmHammer-a8c8d9cbadd9eb3e7c4aabdcdaa3302bcf56ebd6` root, then:

```powershell
dotnet run --project .\OfflineLoggerRegression\OfflineLoggerRegression.csproj --configuration Release -- '<absolute path to this experimental package>'
```

The package directory argument makes the test load the actual XML and
profile. The build used .NET SDK 10.0.102; restoring dependencies may require
a NuGet cache or configured sources. The resulting library is at
`Apps\PcmLibrary\bin\Release\netstandard2.0\PcmLibrary.dll`. Its hash in this
package is listed in `SHA256SUMS.txt`; byte-identical reproducibility across
other build paths or environments has not been established. The prior
`original-ui-buildlog.ps1` is historical, not a standalone UI rebuild.
