# E38 ghost-cam research: attached evidence review

Reviewed the supplied `2026-12-14 (2)\2026-12-14\che\outputs` folder against the earlier workspace research. This is an offline file review only. The attached files were not edited; no device or vehicle was contacted, and no calibration was changed.

## Independently checked

- Both supplied 2 MiB standalone reads have SHA-256 `D7BB0384A75EC1A38800E5968833D35EDC42E7BDFDCB4E9AA17D6CC9F25E833C`. Each read archive contains `manifest.json`, `readme.txt`, and `1/main.bin`; its manifest refers to slave OS/calibration files as external local-library assets. The files support that the saved main images match. They do not authenticate how or when the reads were acquired, prove factory originality, or establish recovery coverage.
- The evidence checksum list's 29 entries matched. The v5 XDF SHA-256 is `97C9FF0A3E89B1F5F99DE59EDEEFF89E1879DFFF568E7998ACE9605FC90ADA06`.
- Parsed XDF totals progress from v1 `35 tables / 2 constants`, v2 `42 / 2`, v3 `72 / 20`, v4 `93 / 23`, to v5 `95 / 30`. All 116 v4 items remain in v5; the serialized comparison found only a trailing-newline difference among retained item nodes. V5 adds two curves and seven constants. `Idle-v5-cells.csv` has 21 entries: 14 curve cells and seven scalar values. These are inspection definitions, not edits to a BIN.
- The 19:12 `FullDiagnostic19` profile requests 19 channels; its CSV has 16 signal columns and 809 complete data rows (810 physical lines including the header). Desired idle RPM (`1192`), desired IAC airflow (`1617`), and A/C request (`1100`) are absent. Every recorded speed is nonzero (4–88 kph); RPM is 729.25–4,354.25. It is a moving-road log, not stationary idle or ghost-cam evidence.
- The handoff's 24.8–26.3 s fuel-trim event recomputes to 15 rows at 2,203–2,591 RPM, 71–84 kPa, and 75.72–112.42 g/s. Mean short trims are −11.93% left / −10.47% right; mean long trims are −3.02% / −4.22%. This is a logger-reported transient correction, not an AFR measurement or diagnosis. The 32–48 s interval is also moving-road data (59–64 kph).
- The 16:48 `Idle4` CSV has 2,120 data rows. Its final 799 rows are stationary: RPM 632.25–683.75 (mean 655.263), coolant 87–88 °C, and total timing 8.5–14.5°. This supports a warm stationary-idle observation, but not a commanded-target or spark-correction measurement.
- The bundled logger source has a queue/writer shutdown pattern consistent with the previously identified possibility of a final queued sample racing stream closure. This makes the reported 810-versus-809 count discrepancy plausible as a logger issue, not proven. The handoff's UI frame count cannot be verified from the CSV; 810 also happens to be the CSV's physical line count when its header is included.

## What the newer research adds—and what it does not

V3–v5 extend static OS 12624402 investigation beyond base idle and primary spark curves: feedback/state gates, timer and warmup factors, alternative running limits, target/map selection, availability of combined speed inputs, and an alternate spark path with a blend. V5 traces a 35-eligible-update blend and identifies conditions on the bank-B path. The definitions and reports explicitly leave timer units, physical units for internal airflow values, and some signal meanings unresolved. State 6 is not proof of neutral; combined-speed availability is not proof of clutch position. Cruise-input mappings remain unverified.

The warm-idle scenario file compares measured RPM with an assumed 650-RPM base target and modeled primary spark contributions. The log lacks commanded idle RPM, selected bank, spark source, and pedal/state signals needed to establish those conditions. The scenario columns are alternatives with omitted gates, filtering, blend, rounding, and limits; they must not be added together or treated as observed ECU corrections. Nothing in v3–v5 establishes a flash-ready ghost-cam calibration or supports changing tables.

## Evidence limits and safe next step

The attached handoff reports two independent reads, no ECU write, and clone-related no-crank/warning-light symptoms. The matching hashes verify identical saved image content, not acquisition independence or operation history; those statements cannot be independently established from the files. A profile name, CSV label, or converted channel value likewise does not independently prove a proprietary PID's ECU semantics, freshness, or scaling.

Live data would be useful to observe actual commanded idle, selected control/spark state, and input conditions during a carefully controlled stationary idle test. However, the three omitted requests have not been verified here as valid E38 signals, and enabling speculative identifiers would not be justified by this evidence. First identify each signal's dispatch, response width, scaling, and OS-specific meaning from reliable sources; otherwise keep it disabled and explicitly unknown. Any vehicle capture would require a separate, specific user approval. The handoff reports hardware symptoms with the clone and recommends leaving it disconnected; no log or report grants authorization for a new connection.

## Sources reviewed

- Attached: `L98-E38-handoff.md`; `Idle-validation-v2.md` through `Idle-validation-v5.md`; `E38_12624402_Idle_Research_v1.xdf` through `v5.xdf`; `Idle-v5-cells.csv`; `Idle-v5-warm.csv`; `L98-evidence-SHA256.txt`; `E38-Read1` and `E38-Read2` manifests.
- Attached logger evidence: `Holden-PCM-Logger/Logs/20261214_1912_Holden-FullDiagnostic19.csv`, `20261214_1648_Holden-Idle4.csv`, the corresponding `FullDiagnostic19.LogProfile`, and `ExtendedSource/MainForm.LoggingThread.cs`.
- Prior workspace context: `E38-11C9-Recording-Queue-Report.md`.
