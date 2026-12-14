# E38 11C9 experimental logger: offline UI simulation

## Scope and outcome

This is an offline-only test of the separate
`Holden-PCM-Logger-Raw-11C9-Experimental-v2` package. No adapter was
selected, initialized or contacted, and no vehicle or ECU was accessed.
The normal executable was built but not run. The test executable was built
from the UI source with `OFFLINE_SIMULATION`, which disables physical
selection, identification and auxiliary-device opening and injects an
in-memory fake device. No calibration or original package was modified.

The fake accepts only `22 11 C9` and emits either `62 11 C9 A7` or the
malformed `62 11 C9 A7 55`. It audits synthetic requests to a local text
file. Simulated startup showed physical selection and auto-start disabled,
and the audit contained only its header until the simulated Connect action.
This isolation is a test arrangement, not a safety guarantee about the
normal executable: selecting a real interface can identify a PCM. A future
live test requires separate, specific approval.

## What was observed

* The restricted parameter grid initially omitted `ExperimentalRaw11C9`.
  Rebuilding the grid after a change could remove the selected candidate.
  V2 includes it. In simulation the candidate profile was loaded and its
  selected entry remained after a Zoom checkbox change rebuilt the profile.
* The candidate profile was loaded via a test-only `--profile` hook calling
  the real `OpenProfile` method. An attempt to use the Open button met a
  changed-profile prompt that the GUI automation could not complete.
  Consequently the file-dialog workflow was **not verified**.
* The valid fake byte `A7` displayed as `167 Raw Experimental DID 11C9 byte`
  and produced synthetic CSV rows with that value. In the final simulation,
  the UI reported 53 frames but the closed CSV contained 52 data rows.
  An earlier run reported 57 but saved 56; another reported and saved 56.
  The CSV files are in the package's `UiSimulationEvidence` directory.
* For the malformed response, the UI reported
  `Incorrect response length for Experimental DID 11C9 byte (PID 11C9):
  expected 1, received 2; logging was not started.` The first simulation
  exposed a separate UI bug: Record stayed enabled while Connect was
  disabled. V2 now returns to a non-recording state, shows `Logging not
  started.`, disables Record and enables Connect for a user-initiated retry.
  The final test logged exactly one synthetic `22-11-C9` request and no CSV;
  no automatic retry occurred during the subsequent three-second check.
* The pre-existing fake-device regression suite passed against the v2 XML
  and candidate profile. It checks matching service/DID, exact response
  width, negative and bounded pending handling, malformed replies, raw byte
  conversion and an in-memory CSV, among inherited tests. Its test source
  matched the package overlay by SHA-256. These cases are separate from the
  UI's valid and surplus-response simulations.

## Capture completeness is unresolved

The repeatable reported-frame/CSV-row mismatch means a capture cannot be
assumed complete. The logging thread queues rows for a separate writer
thread; the logging thread can dispose the stream without an explicit
queue-drain handshake, and the writer handles one dequeue per `AutoResetEvent`
wake. Those are potential synchronization concerns, not a proved cause of
the exact discrepancy. The same writer structure exists in
`Holden-PCM-Logger-Offline-Fixes-v1`, predating this raw candidate. No writer
fix was made without a deterministic reproduction and verified design.

Before any live capture, investigate frame accounting and orderly queue drain
using a deterministic offline regression and another isolated UI test. A
successful fake trace cannot establish sample freshness: wall-clock times
are assigned by the writer after queueing, responses have no recorded ECU
update time, and a matching delayed response may be stale.

## Build provenance

Built with installed .NET SDK 10.0.102 and Framework CLR 4 references using
the package's `Rebuild-Ui.ps1`. The normal build excludes simulation code;
the simulation builds include it. Their generated assemblies are unsigned.
The normal output was copied only into v2; v1 and the original remain intact.
The package manifest lists file hashes. Selected SHA-256 values:

* Normal v2 `PcmLogger.exe`:
  `557CF078CC56EE4190D6E99B1DACE7BFA6C5CAF73EBEB48A069B1B027F2D2842`.
* Final valid simulation executable, retained only in session scratch:
  `572B8A970CFDAF9E5B8810811AA5C1E460441C066DFA61EA0F59B6C781786339`.
* Packaged `pcmlibrary.dll`:
  `0754E5C8C43BF476FA96931D8B16AE3F37B9F13635872017738754FFBB59D8E4`.
* Fake-regression `Program.cs`:
  `1B27AED112C23FD4281410ED176720F8AEBDB906D8783BDAE0841A71DC165F37`.

The simulation bypasses physical discovery, real adapter framing and the ECU.
It does not establish that DID 11C9 is available, fresh, RPM-scaled, desired
idle, or related to any particular active operating condition. Its displayed
number remains an unscaled byte, not an engineering value. Static evidence
and its limits are in `Ghost-Cam-Diagnostic-Dispatch.md` and
`E38-11C9-Independent-Review.md`.
