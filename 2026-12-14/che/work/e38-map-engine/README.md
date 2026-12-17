# E38 calibration mapping engine

Offline, evidence-first tooling for cataloging XDF and raw E38 images, checking candidate table relocations, and scanning public UniversalPatcher E38 table-search rules. This is an experimental MVP, not a fully validated cross-OS mapper.

Version 0.4.3 adds EFILive CSV analysis, master-segment integrity checks, and additional bounded PowerPC and Ghidra evidence tools. The export gate requires analysis created by the current engine version; rerun older analyses and independently review evidence rather than editing the version field.

**Historical output warning:** Pre-0.2.0 inventories, XDF-overlap scans and relocation results under `runs` may identify an X/Y axis as table cells and omit search limits. Treat them as invalid for mapping and do not export them. Files suffixed `-v020.json` were regenerated with the corrected engine. The separate `12607218-publisher-xdf-comparison.json` used direct XML cell selection, not the old mapper. See `2026-12-14\che\outputs\E38-12607218-Test-Image-Review.md`.

The project is GPL-3.0-only. It uses Python's standard library. The included `references/UniversalPatcher-TableSeek-e38.xml` is an unchanged GPL-3.0 reference dataset; see `PUBLICATION-PROVENANCE.md` for its source, hash, and limits.

## What it does

- Indexes local `.xdf` files, XDF members in `.zip` archives, `.bin` files, and explicit UniversalPatcher `ArrayOfTableSeek` XML references. ZIP members are read without extraction, limited to 20 MiB each, and malformed, unreadable, or oversized XDF entries are listed as warnings; unrelated archive members are ignored. Records SHA-256, XDF item IDs, dimensions, element width, axis labels/units, declared OS hints, and binary groups.
- Counts XDF document occurrences separately from its descriptor-signature count. Documents repeated in loose files and ZIPs remain visible as separate provenance records; the signature count is not a claim that every definition is semantically unique.
- Keeps OS and calibration segment separate. OS values found in a filename or XDF title are labels with provenance, not proof of the firmware identity. A calibration segment remains `unknown` unless supplied as evidence.
- Scans supported UniversalPatcher byte-signature syntax and records signature locations, decoded table-address candidates, dimensions, payload digests, and nearby bytes. Rules requiring segment ranges are blocked unless a segment map is supplied. Every result remains a candidate.
- Selects Z-axis table cells separately from X/Y axis data and constants. Unsupported strides, nonzero base offsets and ambiguous cell layouts are rejected rather than guessed.
- Compares raw table bytes from a source XDF/BIN against a target BIN, finding exact payload occurrences and selected multi-anchor similarities. Reports dimensions and source axes, byte/cell similarity, local context, ambiguity and search-limit metadata. It cannot infer target axes from a raw binary.
- Locates a restricted set of straight-line PowerPC register-relative reads, writes, address constructions and indexed accesses whose complete addresses resolve to supplied RAM addresses. It also compares explicitly supplied table-header candidates by adjacent `lis`/`addi` pointer construction, nearby direct call, a 32-byte helper prefix, and immediate preceding-branch context. These are bounded heuristics, not a disassembler or control-flow graph.
- Exports one XDF item only after a separate review manifest binds the candidate, source XDF hash, target BIN hash, reviewer, target OS, segment, and independent evidence reference. Each embedded X/Y axis needs an explicit reviewed target address and separate evidence. Ambiguous or limited searches require explicit review assertions. Export creates a new XDF and never writes a BIN.
- Parses EFILive CSVs and compares bounded candidate locations across explicitly supplied inputs. Matches remain hypotheses, not proof of calibration identity.
- Checks the E38 master-segment layout, checksums and CVNs, and can write a separate checksum-corrected copy. This does not establish image authenticity, correct calibration, or flashability.
- Compares selected, byte-checked Ghidra exports and bounded PowerPC flow evidence. These incomplete analyses do not establish function identity, reachability, or runtime behavior.

The review manifest is a human assertion, not a cryptographic proof of correctness. A generated XDF is only as defensible as the cited review evidence.

## Run

Use Python 3.10+; no package installation is required.

### Offline editor

`editor.py inspect PATH` identifies an input read-only; passing its OS and
integrity checks does not prove authenticity or safety. Research-definition
browsing is excluded pending review of the definition and image identity.

`python -B .\editor.py synthetic` starts an editor restricted to its exact
generated synthetic fixture. It supports cell edits, undo/redo, change
reports and synthetic XDF export. `export PATH --correct-checksums` writes a
new synthetic-only output inside the workspace without overwriting files.
The synthetic definitions and outputs are not vehicle firmware or usable
calibration definitions.

```powershell
python .\e38map.py catalog `
  --root "C:\path\to\read-only\E38\outputs" `
  --reference ".\references\UniversalPatcher-TableSeek-e38.xml" `
  --out ".\inventory.json"

python .\e38map.py scan `
  --binary "C:\path\to\read-only\E38-Read1.bin" `
  --rules ".\references\UniversalPatcher-TableSeek-e38.xml" `
  --xdf-root "C:\path\to\read-only\E38\outputs" `
  --os-id 12624402 `
  --out ".\table-seek-candidates.json"

python .\e38map.py relocate `
  --source-xdf "C:\path\to\read-only\E38_12624402_Idle_Research_v5.xdf" `
  --source-bin "C:\path\to\read-only\E38-Read1.bin" `
  --target-bin "C:\path\to\another\read-only\image.bin" `
  --target-os-id 12624402 `
  --out ".\relocation-candidates.json"

python .\e38map.py ppc-xrefs --binary "C:\path\to\image.bin" `
  --start 0x10000 --end 0x1c0000 --address 0x3fc906 --out ".\ram-candidates.json"

python .\e38map.py ppc-match --source-bin "C:\path\to\source.bin" `
  --target-bin "C:\path\to\target.bin" --start 0x10000 --end 0x1c0000 `
  --source-table 0x1fa04c --target-table 0x1f9db4 --out ".\code-candidates.json"
```

These example addresses are research header/RAM candidates for the specific images described in `2026-12-14\che\outputs\E38-RAM-Spark-Lineage-v3.md`, not general E38 addresses. The user must supply target locations; `ppc-match` does not discover arbitrary relocations. Its output is separate from relocation/export input and cannot itself pass the XDF export gate.

`--os-id` and `--target-os-id` are user-supplied labels. Omit them when unverified. A segment map, if independently established, is JSON shaped as:

```json
{
  "segments": {
    "1": { "start": 0, "end": 2097152 }
  }
}
```

Those numbers are file offsets. Do not construct a segment map from the rule names or a guessed ROM layout.

To export, the review JSON must contain:

```json
{
  "candidate_id": "exact id from relocation-candidates.json",
  "status": "verified",
  "reviewer": "reviewer or review record",
  "reviewed_at": "date or review-record identifier",
  "target_os_id": "independently established OS",
  "target_segment_id": "independently established segment",
  "source_xdf_sha256": "exact source hash",
  "target_bin_sha256": "exact target hash",
  "ambiguity_resolved": true,
  "search_limits_reviewed": true,
  "target_axes": {
    "x": {
      "status": "verified",
      "source_offset": 16,
      "target_offset": 96,
      "independent_evidence": [{ "reference": "durable independent axis evidence" }]
    }
  },
  "independent_evidence": [
    { "reference": "durable evidence identifier or URL" }
  ]
}
```

Then run:

```powershell
python .\e38map.py export-xdf `
  --analysis ".\relocation-candidates.json" `
  --source-xdf "C:\path\to\source.xdf" `
  --target-bin "C:\path\to\target.bin" `
  --candidate-id "exact-id" `
  --review ".\review.json" `
  --out ".\reviewed-map.xdf"
```

The axis offsets above are illustrative decimal file offsets, not calibration addresses. Include exactly one entry for every embedded X/Y axis in the item (both `x` and `y` if present); omit `target_axes` when neither is embedded. The ambiguity flag is required for multiple candidates or a limited search; `search_limits_reviewed` is additionally required for a limited search. Non-default XDF links and unsupported embedded-data structures are rejected.

Do not treat filling this JSON as independent verification. The tool does not verify reviewer identity, evidence truth, segment correctness, XDF-editor compatibility, or inherited axis labels, formulas and units. Review all of those independently; no provided manifest validates any actual mapping.

## Explicit limits

- The two 12624402 reads have the same digest. A separate public-test image labeled 12607218 and a same-OS publisher XDF are also available, but independently verified provenance and ground truth are missing.
- Exact searches return at most 500 occurrences; anchors with at least 1,000 occurrences are skipped. These conditions and the same-image shortcut are flagged per item. Approximate matching considers selected anchors only, so candidate counts and no-match results are never exhaustive, even without a limit flag.
- The UniversalPatcher file is a community table-search heuristic set, not an XDF, complete calibration definition, OS inventory, or ground truth. Its model-year tags do not establish the target OS or operating conditions.
- Segment-restricted signatures are not resolved without a supplied segment map. No segment map is included.
- The PPC locators and flow analysis handle only a bounded opcode subset. They can analyze data or unreachable code, have incomplete control-flow and alias coverage, and invalidate state at unsupported operations. Missing results are inconclusive.
- `ppc-match` recognizes only adjacent pointer instructions with a nearby direct call; it does not prove that the pointer is still passed as an argument. Masked contexts, a branch immediately preceding the site and 32-byte helper equality are not control-flow equivalence. There is no general call graph, cross-block dataflow or independent disassembler. The observed installed `objdump` binaries do not support PowerPC, and the available REA Ghidra provider was not configured for the raw image.
- Automatic table matches are never marked verified. The available second-OS XDF and map share publisher provenance and are not independent proof of a cross-OS table mapping.
- A table identity or lookup location does not establish when the ECU uses it, which mode or selector is active, or whether ghost-cam, burble, ignition-retard, or torque-reduction behavior is engaged.
- Do not use this engine to edit or flash real calibrations or infer safe calibration values. It performs no vehicle communication. The checksum utility can write a separate corrected image, and the synthetic editor can write only its generated fixture; neither establishes flashability or safety.

## Tests

```powershell
python -B -m unittest discover -s .\tests -v
```

For a read-only SPDX declaration check, run
`python -B .\spdx_policy.py PATH [PATH ...]`. The command flags absent or
nonmatching declarations for review. A matching declaration does not verify
authorship, license compatibility, privacy, or permission to publish. The
importable `requires_license_review` function preserves the earlier export
policy of accepting files with no declaration; callers must apply any stricter
missing-declaration policy and independent privacy checks themselves.

The idle-spark model and its tests are withheld pending review of an
owner-image fingerprint. Its suite includes two image-dependent cases: one
requires the omitted original image; the other also requires optional
Unicorn. Neither case is part of the synthetic suite here.
