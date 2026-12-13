# VFlowSpeed development history

## Provenance and scope

Git history is the primary source for repository milestones. This project is maintained as an independent Bambu Studio modification. This documentation and validator work uses the repository's own source and does not copy or integrate code from Orca Slicer.

The project owner identifies PETG speed optimization as the original user motivation. The Git commit messages available here do not independently record that rationale, so it is attributed to the owner rather than presented as a commit-proven historical fact.

## Git milestones

| Date | Commit | Recorded milestone |
| --- | --- | --- |
| 2026-11-21 | `8e7314d` | Repository history begins with a commit titled `Initial commit`. |
| 2026-11-21 | `7789256` | Commit titled `VFlow v1`; earliest VFlow-labeled Git milestone. |
| 2026-11-22 | `a39b475` | Clarify scope of VFlow speed conversion. |
| 2026-11-22 | `f31e327` | Fix VFlow speed map config reads. |
| 2026-11-22 | `55c7564`, `fd3d7b9`, `0bc17c6` | Keep speed-map/model metadata scoped and fix helper references. |
| 2026-11-22 | `dffc7a7`, `aa4aaf2` | Document speed input behavior and clarify speed/filament-flow tooltips. |
| 2026-11-22 | `f2dd671`, `6baab8a` | Update the English tooltip template and strings. |
| 2026-11-22 | `c6b570d`, `496219a`, `70763d9` | Document tooltip behavior and add Hungarian tooltip translations. |
| 2026-12-05 | `9acaa39`, `1541b39` | Add development/test status notes and clarify VFlow project documentation. |
| 2026-12-07 | `eeea2c8` | Document the current development status in README. |

These are commit-title summaries, not claims about unreviewed features. No priority claim over another project is made.

## Implementation and UI milestones

Current source defines the VFlow settings in `src/libslic3r/PrintConfig.cpp`, stores absolute/percentage state with `FloatOrPercent` in `src/libslic3r/Config.hpp`, parses percent input in `src/slic3r/GUI/Field.cpp`, and applies the setting in G-code generation in `src/libslic3r/GCode.cpp`. The current supported fields are outer wall, inner wall, sparse infill, internal solid infill, and top surface. English and Hungarian tooltip entries are in the translation catalogs. These locations describe the current implementation; the commit list above does not attribute every current code path to a particular commit.

## Validation and environment milestones

- `DEVELOPMENT_STATUS.md` records that on 2026-12-06 the Network Plugin metadata request, automatic ZIP download, and normal plugin installation succeeded in the Product API environment. It also distinguishes this from full account/remote-feature testing. A fresh clean-profile plugin installation was not verified in this documentation run.
- Task 019 recorded successful direct Visual Studio solution integration and a user-reported runtime smoke result of 5/5. This is a task record, not a test re-executed here.
- Task 021 recorded a Windows 11 / Visual Studio 2022 x64 incremental Release build on 2026-12-13 with exit code 0, 0 warnings, and 0 errors. MSBuild reported outputs up to date; this does not establish a clean build or functional G-code correctness. The known `LNK4098` warning occurred in an earlier build and was not shown in that no-op run.
- TASK025's standalone validator self-tests ran successfully: 18 synthetic tests passed, including special Bambu tool-command state preservation and explicit unknown-index handling. Six original G-code files were reverified against the supplied checksum manifest. One adaptive 10/20 MVS file contains 3,434 selected moves below target beyond serialization uncertainty; the layer distribution and cooling metadata strongly support cooling slowdown as a group-level explanation, while individual segment causes remain unproven. Extrusion arcs are excluded (22,188/375,260 positive-E movements, 5.91%). Special `T255`, `T1000`, and `T1100` commands are not treated as filament indices. No physical-print milestone is claimed.
- The proposed public-beta release designation is `1.0.0-beta.1`, for documentation and release planning only; application version metadata was not changed for this designation. VFlowSpeed remains an independent public beta based on Bambu Studio 2.9.1.70. Broader printer compatibility, firmware behavior, physical printing, and additional edge cases remain future beta-testing objectives.
- macOS/Linux builds, a clean build after cleanup, installer validation, physical printing, and broad printer compatibility remain unverified.

## License and upstream acknowledgments

The repository's [`LICENSE`](../../LICENSE) is GNU AGPL version 3. README retains attribution to Bambu Studio, PrusaSlicer, Slic3r, and their contributors. Preserve upstream copyright and third-party notices in future changes. This document does not provide legal advice or claim that optional third-party plugins can be redistributed under the repository license.
