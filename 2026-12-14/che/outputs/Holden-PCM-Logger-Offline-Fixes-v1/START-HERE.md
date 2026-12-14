# Holden PCM Logger: offline fixes v1

**Experimental, unsigned, and not vehicle-validated.** Do not select a device or connect to a vehicle without fresh, separate approval. Device selection initiates ECU identification; logging actively polls the ECU. This package has not been run against the application UI, an adapter, an ECU or a vehicle.

This is a separate copy of the previously restricted Holden logger UI with a rebuilt library. The original logger remains unchanged. The inherited idle profile still requests desired idle (`0x1192`) and the other original service-`0x22` identifiers; none has been independently validated for E38, and no new identifiers or signals were enabled. The old profile is retained for research, not a claim that its values are correct. Internal selector, correction, and conditioned temperature signals still have no verified logger identifiers.

## What changed

- Response-pending (`7F 22 78`) is distinguished from refusal. The existing device receiver handles up to 50 pending frames; if it returns another pending frame, the read reports a timeout instead of incorrectly removing a channel as refused. A genuine refusal remains possible and does not explain the old missing column by itself.
- A response shorter than the configured parameter width prevents logging startup, or discards the affected later row instead of zero-padding it. A debug message identifies discarded short rows.
- CSV wall-clock timestamps are converted to UTC before the `Z` suffix is written. They are still assigned by the writer thread after queuing, not at each individual ECU response. Rows contain sequential polls, not simultaneous samples; neither exact freshness nor polling latency is recorded.

These are response-handling fixes, not proof of protocol semantics, scaling, vehicle compatibility, safety, actual operating state, or a particular idle-spark table. Do not interpret repeated values alone as proof of stale data. More static analysis can continue offline; demonstrating branch activation in a real vehicle would require reliable, independently identified internal state/correction signals and appropriately approved live observations. RPM, desired RPM, coolant, vehicle speed and timing alone cannot establish that branch.

## Evidence and limits

The included in-memory regression tests exercise pending then success, the pending limit, genuine refusal, short startup and row rejection, a complete row, and UTC timestamp formatting. They use a fake device and do not load or execute the logger application. The rebuilt library has the original assembly identity, no embedded slave archive, and retains all 3,130 original exported type/member signatures and 314 public constant values checked. This is a bounded compatibility check, not an end-to-end UI test.

An independent rebuild from the included source archive and `SourceChanges` passed those tests. Its 3,360 method IL bodies matched the distributed library in a reflection comparison, but the DLL hashes differed and their embedded PDB paths differ. **The build is not established as byte-for-byte reproducible**, and IL equality alone is not proof of complete binary or runtime equivalence. No live device testing was performed.

## Source and build provenance

- `PcmLogger.exe` is the unchanged original restricted UI, SHA-256 `FEC789CCAB4F243C8E83E787E7A73A5A47A88BCDB18F965BB582265006BF0B8E`. Its modified source is in `Source`; `original-ui-buildlog.ps1` records its earlier build process and is not a standalone reproduction script.
- `PcmHammer-source-a8c8d9.zip` is the original source archive at PcmHammer commit `a8c8d9cbadd9eb3e7c4aabdcdaa3302bcf56ebd6`, SHA-256 `160D2E35C1492896F2FA2BD9003108EC21C3F393C8EEFF581CD399475303AF5D`. It and the source overlays provide the library source; see `LICENSE.txt` for GPL-3.0 terms.
- `SourceChanges` mirrors the paths to overlay onto the extracted source tree; it includes the regression project. The project omits the slave archive by default to match the original DLL's empty resource list; it is not a flashing build.
- Rebuild validation used Windows and .NET SDK 10.0.102. Extract the archive into a new empty directory, copy the contents of `SourceChanges` over the matching paths in its extracted `PcmHammer-a8c8d9cbadd9eb3e7c4aabdcdaa3302bcf56ebd6` directory, then run `dotnet run --project OfflineLoggerRegression\OfflineLoggerRegression.csproj --configuration Release` from that directory. Dependency restoration may require the existing NuGet cache or access to configured package sources. This runs the fake-device tests, not the logger.
- The packaged library SHA-256 is `94F3B4DD7FF5C21E4E47E2F84742EEF804FC76DCE14DB648B7A532350D0F8186`. The unmodified original DLL is `A6C4E0F7689E53B92167B7D56740A23D3DEA2FC957D861A6144AE9F0FE85CCB3`.

Research details and limits: `..\Ghost-Cam-Offline-Follow-up.md`.
