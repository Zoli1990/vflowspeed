# VFlowSpeed Agent Instructions

These instructions apply throughout this repository. Follow the user's task-specific scope and authorization; preserve existing work.

## 1. PROJECT OVERVIEW

VFlowSpeed is an unofficial Bambu Studio modification that adds volumetric-flow-based percentage input to selected print-speed settings while retaining absolute mm/s input where supported. The percentage is converted to a nominal linear speed using the selected filament's maximum volumetric speed and the toolpath's extrusion cross-section. Existing speed, flow, cooling, and process limits can reduce the achieved result.

Implementation map:
- `src/libslic3r/PrintConfig.cpp`: speed setting definitions and user-facing descriptions.
- `src/libslic3r/Config.hpp`: `speed_from_vflow_ratio` conversion helper.
- `src/libslic3r/GCode.cpp`: per-path speed selection and G-code integration.
- `src/slic3r/GUI/Field.cpp`: shared numeric/percentage field handling.

The supported percentage fields are inner wall, outer wall, sparse infill, internal solid infill, and top surface. Check the current code and README before relying on this list.

## 2. DEVELOPMENT PHILOSOPHY

Core principle: **More control, not more complexity.** Prioritize usability, correct physical calculations, predictable behavior, backward compatibility, low configuration overhead, maintainability, and measurable user benefit. Do not add a setting merely because another slicer has it. Every new user-facing option must solve a real problem and justify its complexity.

## 3. DEVELOPMENT ENVIRONMENT

The currently verified local Windows environment is:
- Windows 11; Visual Studio 2022 and VS Code.
- Visual Studio 17 2022 generator, x64, Release.
- Project: `D:\Mi\Desktop\vflowspeed`
- Primary build: `D:\Mi\Desktop\vflowspeed\build`
- Solution: `build\BambuStudio.sln`
- Release output: `build\src\Release`
- External dependencies: `D:\dep_win_new\usr\local`

These absolute paths describe this workstation, not universal requirements. Open the generated root solution directly in Visual Studio. Use startup project `BambuStudio_app_gui`; debugger command `$(TargetPath)` and working directory `$(OutDir)`. Avoid configuring the legacy CMake folder presets: `CMakePresets.json` points to separate `build\debug` and `build\release` trees.

## 4. BUILD PROCEDURE

Canonical local incremental build:

```powershell
cmake --build "D:\Mi\Desktop\vflowspeed\build" --config Release --parallel 4
```

Prefer incremental builds. Do not clean, manually reconfigure, delete the cache, reinstall dependencies, or create another build tree unless the task explicitly authorizes it. Automatic CMake regeneration performed by an authorized normal build is allowed. Use a supported long-running execution method with adequate runtime; allow at least 30 minutes when appropriate.

Capture the actual process exit code and elapsed time. Classify results accurately: compiled successfully, successful no-op incremental build, compiler failure, linker failure, timeout, or execution-wrapper failure. Keep diagnostic logs outside the repository, preferably in Downloads; use MSBuild binary logging when useful. The known `LNK4098` warning involving `LIBCMT` may occur; do not suppress it or claim it is resolved because a no-op build did not reproduce it.

## 5. GIT WORKFLOW

Before edits, inspect the branch, HEAD, working tree, and staged changes. Preserve all user changes. Never automatically stage, commit, push, switch branches, create branches or tags, stash, reset, restore, or discard work; these require explicit task-specific authorization. Keep changes focused and reviewable. After source edits, run `git diff --check` and report every changed file and its purpose. Do not treat today's HEAD or working-tree contents as permanent repository invariants.

## 6. FILESYSTEM AND SAFETY

Work strictly within the authorized scope and solve ordinary diagnostic uncertainty independently when safe. Do not delete, move, or overwrite unrelated files or perform unsolicited cleanup. Protect source code, Git history, the primary build, dependency installations and build cache, and external backups. Never modify the external backup. Recursive cleanup must not follow junctions or symbolic links. Destructive operations require explicit authorization for the exact targets and appropriate backup verification. Stop if unexpected changes could conflict with the task.

## 7. SOURCE CODE AND ARCHITECTURE

Preserve upstream Bambu Studio architecture and conventions. Avoid unrelated refactoring and behavior changes outside the authorized task. Keep the application display identity distinct from internal compatibility identifiers where applicable; check wider effects before renaming internal identifiers. Retain existing copyright and license notices.

## 8. VFLOW SPEED REQUIREMENTS

When changing speed behavior, verify the interactions among filament maximum volumetric speed, percentage-based feature speed, actual extrusion cross-section, layer height, extrusion width, flow ratio, active filament selection, speed limits, first-layer overrides, bridges, cooling and overhang rules, variable extrusion geometry, and multi-material slicing. These are verification areas, not claims that every case is implemented or tested. Preserve conventional mm/s behavior wherever supported. A requested percentage is a nominal target, not a guarantee of final flow; existing physical and process constraints must remain effective.

## 9. TESTING AND VALIDATION

Choose task-appropriate tests. Where relevant, verify application startup, existing profile compatibility, VFlow UI settings, slicing, G-code extrusion and speed values, conventional mm/s behavior, multiple filament MVS values, first-layer overrides, multi-filament behavior, and application shutdown. Separate observed results from assumptions and untested cases. A successful build alone does not establish functional correctness. G-code checks do not replace physical print tests.

## 10. EXTERNAL REFERENCE PROJECTS

OrcaSlicer may be studied as a separate reference project, but do not modify that repository or automatically copy, cherry-pick, or integrate its code. Before proposing adoption, document the observed behavior and user benefit, architectural and compatibility differences, complexity and maintenance costs, source provenance, and applicable license terms. Preserve VFlowSpeed's independent history. External code adoption requires explicit approval and appropriate license and attribution handling; inspect the applicable license files first.

## 11. REPORTING

Respond to the user in Hungarian. Keep source identifiers, technical documentation, and commit messages in English unless requested otherwise. Report completed work, changed files, validation performed, build and test results, warnings and errors, remaining uncertainties, and a useful next action. Never claim an unperformed test succeeded. Use PASS, FAIL, TIMEOUT, or UNCERTAIN when appropriate.