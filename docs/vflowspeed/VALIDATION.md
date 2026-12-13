# VFlowSpeed validation method and results

## Result status and scope

This document separates source inspection, synthetic validator tests, and experimental G-code results. A successful build or analyzer self-test does not establish that a print profile behaves correctly on a particular model or printer.

**Experimental evidence was verified from `D:\Mi\Desktop\VFlowSpeed_test_evidence.zip`.** The archive and its six G-code entries were read only. Every file's byte count and SHA-256 matched the corresponding `SHA256SUMS.txt` entry. Temporary copies were used to run the validator; the ZIP and original G-code content were not modified. The complete file-level results, representative line-numbered excerpts, calculations, and deviations are in [TEST_CASES.md](TEST_CASES.md).

## Validation method

1. Verify the source formula and configuration paths in [IMPLEMENTATION.md](IMPLEMENTATION.md).
2. Verify evidence files against the supplied checksum manifest before parsing. Keep the originals read-only; record filename, byte size, SHA-256, file metadata, and the validator version.
3. Use the independent Python parser in [`tests/vflowspeed`](../../tests/vflowspeed/README.md). It reads G-code metadata in a first pass and movement state in a second pass. It does not call the slicer code.
4. Inspect the JSON per-segment results and diagnostics. Do not treat a sample count as a pass criterion by itself.
5. Investigate every above-target result and every below-target result with no verified cause. Do not widen rounding bounds to obtain a pass.

After extracting a verified evidence file to a temporary directory, a reproducible Windows invocation is:

```powershell
Get-FileHash -Algorithm SHA256 -LiteralPath "$env:TEMP\VFlowSpeed_test_evidence\<file>.gcode"
python tests/vflowspeed/validate_gcode.py "$env:TEMP\VFlowSpeed_test_evidence\<file>.gcode" --json-out "$env:TEMP\<file>.validation.json"
```

The recorded run matched each independently computed hash against the corresponding manifest row before analysis. Do not add the complete G-code files to Git automatically.

## Independent G-code calculation

For each positive-extrusion straight movement, the analyzer calculates:

```text
filament_area = π × filament_diameter² / 4       [mm²]
path_length   = √(ΔX² + ΔY² + ΔZ²)                [mm]
linear_speed  = modal_F / 60                       [mm/s]
Q_commanded   = filament_area × ΔE × linear_speed / path_length  [mm³/s]
```

`F` is G-code units per minute. `ΔE` is filament length in mm, not volume. In absolute E mode it is the difference from the current tool's previous E coordinate; in relative E mode it is the current E word. G92 resets the tracked coordinate. Per-logical-tool E coordinates are tracked independently. Non-positive E movements are not treated as positive extrusion.

For ordinary non-calibration VFlow output, the source-derived comparison target is:

```text
Q_target = min(percentage / 100, 1) × effective_MVS × filament_flow_ratio
```

The filament flow ratio must not be multiplied into `Q_commanded` a second time: it is already represented by the generated E movement. For absolute mm/s settings, compare the emitted path feedrate with the configured speed and check an apparent MVS cap against the measured flow. A lower value is not a pass unless the evidence verifies a specific constraint.

### Source-verified expected values

These values are algebraically verified against `speed_from_vflow_ratio`, the active-filament MVS selection, the MVS cap, and `Extruder::filament_flow_ratio()`. They are expected values; the representative observations from original G-code are documented in [TEST_CASES.md](TEST_CASES.md).

| Configured MVS | Setting | Filament flow ratio | Expected emitted-filament flow |
| ---: | ---: | ---: | ---: |
| 10 mm³/s | 70% | 0.98 | 6.86 mm³/s |
| 10 mm³/s | 100% | 0.98 | 9.80 mm³/s |
| 20 mm³/s | 70% | 0.98 | 13.72 mm³/s |
| 20 mm³/s | 100% | 0.98 | 19.60 mm³/s |

## Modal state and feature identification

The tool tracks `G90`/`G91` XYZ modes, `M82`/`M83` E modes, `G20`/`G21` units, modal feedrate, `G92` resets, and `G28` homing. An absolute movement whose starting coordinate is not established is excluded instead of assuming a start position. It recognizes the observed Bambu `; FEATURE:` and one-based `; layer num/total_layer_count:` comments (mapping the latter to zero-based indices), as well as `;TYPE:` and `;_EXTRUSION_ROLE:` markers. Width/height comments are used if adaptive MVS needs the six-term polynomial.

Only standalone `Tn` logical tool commands can select a filament index. Upstream `GCodeProcessor.cpp:5966` identifies `T255`, `T1000`, and `T1100` as special Bambu firmware commands; the validator recognizes them without changing the active filament or that filament's E coordinate. Other out-of-range `Tn` values remain explicit unmapped-tool exclusions. Bambu `M620`, `M621`, and `M619` commands are counted separately and are not interpreted as logical filament tools. The analyzer does not reconstruct printer-specific AMS slot remapping. Differing nozzle-indexed speed arrays are reported as ambiguous unless the values are identical.

## Rounding and acceptance criteria

The analyzer derives movement uncertainty from the decimal quantum present in E, F, and XYZ tokens. For absolute coordinates it combines start/end token uncertainty. XYZ path-length uncertainty is propagated from the component bounds, then conservative lower and upper flow bounds are computed. Exact zero coordinate words are treated as exact origins. Filament and target settings in config metadata are treated as explicit configured values. No fixed `±0.05 mm³/s` tolerance is used.

Statuses are:

- `target_reached`: the parsed command equals its target at floating-point comparison precision.
- `consistent_with_numerical_rounding`: the target lies within the interval derived from the serialized motion numbers and geometry.
- `below_target_with_verified_mvs_constraint`: an absolute-speed target is lower than requested but measured flow is consistent with the active MVS cap.
- `below_target_unknown_reason`: the value lies below target and available G-code does not establish why.
- `above_target_beyond_numerical_uncertainty`: the full measured interval exceeds target.
- `unsupported_or_excluded`: the movement has no supported comparison.

`PASS` requires target-known analyzed segments to meet their criteria with no blocking unsupported moves. Unknown below-target results or above-target results are `FAIL`; missing targets, unknown tool mappings, active adaptive-MVS data that cannot be reconstructed, unsupported arcs, and other blocking omissions are `UNCERTAIN`. The CLI exit codes are documented in the validator README.

## Arc, segment, and physical limits

`G2`/`G3` extrusion arcs are counted and excluded; the tool does not approximate their length by a straight chord. In the six evidence files, 22,188 of 375,260 positive-E movements (5.91%) are extrusion arcs. Per file: `plate_1.gcode` 0/15,085 (0%); `adaptiv_multicolor_10vflow_20vflow.gcode` 1,666/60,458 (2.76%); `multicolor_fvlow10_vflow20.gcode` 3,925/58,126 (6.75%); `adaptive_multicolor.gcode` 5,529/80,529 (6.87%); `700mms.gcode` 5,539/80,533 (6.88%); `100mms.gcode` 5,529/80,529 (6.87%). Positive-extrusion commands with zero length, unknown coordinate origins, missing feedrate/configuration, unknown tools, or unsupported volumetric E mode are also reported as exclusions. Very short segments can have a wide rounding interval; that is a limitation to report, not a reason to loosen the interval.

G-code feedrate and machine-axis velocity projections describe commanded motion. They do not prove firmware enforcement, acceleration-limited physical velocity, extrusion pressure response, actual melt throughput, print quality, or a successful physical print. The analyzer does not validate G-code semantics outside the documented command set.

## Evidence inventory for this run

The original directory was not present, but the user-provided ZIP was available. All six expected files matched their manifest entry in both byte size and SHA-256:

| File | Bytes | SHA-256 | Validator result | Selected segments | Key finding |
| --- | ---: | --- | --- | ---: | --- |
| `plate_1.gcode` | 963,117 | `8300c12c990f9a8bccf509e99f9eb8f26c64b1d5360f7ceb50c68502b6d5a05a` | UNCERTAIN | 14,250 | 282 zero-length/missing-feedrate positive-E moves; special commands recognized. |
| `adaptiv_multicolor_10vflow_20vflow.gcode` | 2,287,287 | `a07b1742710e9593ad6f24f59ed17a6a23bcaf86ec7f5db92a3262a4bcdbf11f` | FAIL | 33,669 | Only tool 0 selected; 3,434 below-target segments strongly associated with cooling at group level; arcs excluded. |
| `multicolor_fvlow10_vflow20.gcode` | 2,491,226 | `e0b351a48155026806f588dd5a1789318ce0541b7837ba054b4b644b50291349` | UNCERTAIN | 29,507 | Tools 0 and 1 selected; arcs excluded. |
| `adaptive_multicolor.gcode` | 3,258,487 | `014af53e538770f8d4f040d5bfe91017843e6cb6f019eb2d04277d9d46d3b371` | UNCERTAIN | 34,549 | Tools 0 and 1 selected; arcs excluded. |
| `700mms.gcode` | 3,257,806 | `ee8db95c7ce11775227538ba070e4d28896f82e212167874dbd02c6fd6a2fc61` | UNCERTAIN | 34,541 | Tools 0 and 1 selected; 33,969 moves classified as consistent with MVS limiting; arcs excluded. |
| `100mms.gcode` | 3,246,999 | `ca2e7ae730abf51663593de9fe2f1ed5b44f81a4f89a807838050d8231a106ca` | UNCERTAIN | 34,549 | Tools 0 and 1 selected; 1,338 moves classified as MVS-limited; arcs excluded. |

After the special-command correction, `T255`, `T1000`, and `T1100` do not create unmapped-filament exclusions. `plate_1.gcode` remains `UNCERTAIN` because 282 positive-extrusion movements have zero length or missing feedrate; the four arc-bearing files remain `UNCERTAIN` due to excluded arcs. The adaptive 10/20 MVS file remains `FAIL` because 3,434 supported straight moves fall below target beyond serialization uncertainty; cooling is a strongly supported group-level explanation, but not a proven cause for each individual segment. These are commanded-G-code analyses, not physical print results. G-code validation does not validate firmware execution, physical extrusion, print quality, or printer compatibility. Keep full G-code and printer-specific metadata out of Git unless separately reviewed.

## Other validation evidence

- The validator's 18 focused synthetic unit tests passed in this run; see [TEST_CASES.md](TEST_CASES.md). They validate parser behavior, not a slicer-generated file.
- All six original G-code SHA-256 entries matched the supplied manifest. No unmapped tool indices remain after classifying the three verified special commands. The adaptive 10/20 MVS file has 3,434 below-target segments strongly associated with layer cooling, with individual segment causes unresolved. See [TEST_CASES.md](TEST_CASES.md) for line-level evidence.
- Task 021 recorded a successful incremental Windows Release build with exit code 0, 0 compiler/linker warnings and 0 errors; all outputs were up to date. It was not a clean build and is not a functional G-code test.
- Task 019 recorded successful Visual Studio solution integration and a user-reported runtime smoke result of 5/5. Those are prior task records, not re-executed tests in this documentation run.
- This evidence covers G-code calculations only. Clean-install, firmware execution, physical printing, and broad compatibility results are not established by these checks; they remain public-beta testing objectives.

## Cooling-related under-target group

In `adaptiv_multicolor_10vflow_20vflow.gcode`, 3,434 of 33,669 selected straight segments (10.20%) fall below their calculated target beyond the serialization interval. They cluster in zero-based layers 132–151 (G-code one-based layer labels 133–152): inner wall 1,071, internal solid infill 1,218, outer wall 1,021, top surface 112, and sparse infill 12. The representative deviation at line 79817 is an inner-wall move in layer 132: 8.1453 mm³/s versus a 9.80 mm³/s target, with an upper rounding bound of 8.4828 mm³/s.

The file metadata at lines 511–513 configures `slow_down_for_layer_cooling=1,1`, `slow_down_layer_time=6,6` seconds, and `slow_down_min_speed=20,20` mm/s; line 369 leaves `no_slow_down_for_cooling_on_outwalls=0,0`. The cooling logic is `uniform` (line 76), while height slowdown is disabled (line 106). This configuration and the concentration in short late layers strongly support layer cooling as the explanation at group level. Reconstructed final G-code layer-time estimates are approximately 5.84–5.88 seconds for layers 132–134 and 136–146, then 5.46, 5.31, 4.66, and 2.19 seconds for layers 147–150; layer 151 is approximately 14.54 seconds. These are estimates reconstructed from emitted moves, not slicer's pre-cooling time values. Thirty affected segments reach the configured 20 mm/s minimum cooling speed; six occur in layer 151 around lines 90546–90573.

Source support: [`GCodeEditor.cpp`](../../src/libslic3r/GCode/GCodeEditor.cpp#L117) sets cooling parameters (also lines 225 and 273 for the outwall exception and stretch bound); [`CoolingBuffer.cpp`](../../src/libslic3r/GCode/CoolingBuffer.cpp#L259) computes cooling slowdown (threshold around lines 310–318 and minimum-speed bound around line 342); [`GCode.cpp`](../../src/libslic3r/GCode.cpp#L3909) invokes cooling processing. These source paths establish that cooling can reduce emitted speed and align with the configured file metadata. Final G-code does not retain each segment's pre-cooling speed, so the cause of every one of the 3,434 segment reductions remains individually unproven. Treat these as a strongly supported interpretation, not per-segment proof.
