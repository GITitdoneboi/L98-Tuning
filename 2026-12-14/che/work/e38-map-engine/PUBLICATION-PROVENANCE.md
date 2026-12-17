# Publication provenance

This is a review candidate, not confirmation of redistribution rights or
vehicle safety. The mapper identifies itself as GPL-3.0-only; its license is
included in `LICENSE`.

## UniversalPatcher reference

`references/UniversalPatcher-TableSeek-e38.xml` matches the file at
[UniversalPatcher commit 0465eab19b7c93e371d1c631942cf4d82398fd9a](https://github.com/joukoy/UniversalPatcher/blob/0465eab19b7c93e371d1c631942cf4d82398fd9a/XML/TableSeek-e38.xml),
SHA-256 `7c11dcb6457df951e94685391fcc866eb8440b415d29aa058b53f674de286b65`.
The project's [license at that revision](https://github.com/joukoy/UniversalPatcher/blob/0465eab19b7c93e371d1c631942cf4d82398fd9a/LICENSE)
is GPL-3.0; a copy is included as `references/UniversalPatcher-LICENSE`.
The XML is a community search reference, not verified calibration ground truth.

## PCM Hammer attribution

The E38 segment parser and checksum calculations identify PCM Hammer's
[`FileValidator.cs`](https://github.com/PcmHammer/PcmHammer/blob/a8c8d9cbadd9eb3e7c4aabdcdaa3302bcf56ebd6/Apps/PcmLibrary/Misc/FileValidator.cs)
at commit `a8c8d9cbadd9eb3e7c4aabdcdaa3302bcf56ebd6` as their algorithm
reference. PCM Hammer's [application license](https://github.com/PcmHammer/PcmHammer/blob/a8c8d9cbadd9eb3e7c4aabdcdaa3302bcf56ebd6/Apps/COPYING.txt)
identifies the non-kernel application as GPL version 3 and separately
licenses kernels and third-party binary components. No PCM Hammer kernel,
loader or third-party binary is newly included here. Review applicable
copyright notices, license terms and attribution before distribution.

## Review limitations

New research documents and changes to existing research documents are
withheld pending privacy and rights review. The separate idle-spark model and
its tests remain excluded pending a decision on its owner-image fingerprint;
the editor's research browser is also excluded pending review of its
definition and image identity. No original firmware, vehicle data exports,
or research XDF are introduced by this candidate.

The original inventory also lists potentially relevant omitted files, such as
`E38-Idle-Cross-OS-Trace-Check.py`,
`E38-Context-Callback-Inventory-Tests-v6.py`, and the `PcmLogger.csproj`
project file. Their current content, ownership, dependencies and privacy
status were not verified in this worktree; they require individual review
before inclusion. Generated analysis data, bundled tools and third-party
binaries remain outside this candidate.

The repository is private, but its existing main history contains firmware
and other binary material. A pull request based on main inherits that history
and is not suitable for making public. This document does not approve the
repository or its history for public release. The staged manifest remains
outside the repository because its excluded-path inventory also needs privacy
review.
