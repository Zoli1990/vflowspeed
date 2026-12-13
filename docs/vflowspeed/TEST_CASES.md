# VFlowSpeed test cases

## Status conventions

`PASS` means the executed check met its stated numerical criteria for analyzed moves. `UNCERTAIN` means the available G-code contains unsupported or unmapped commands, so the complete file cannot be certified. `FAIL` means at least one analyzed target-known move is outside the expected range and the available evidence does not explain it. These statuses do not establish physical printer behavior.

The six files below were read from `D:\Mi\Desktop\VFlowSpeed_test_evidence.zip`. Their sizes and SHA-256 digests match the archive's `SHA256SUMS.txt`. The ZIP was not modified. The validator ran on temporary copies; G-code files and generated reports were not added to Git.

## Original evidence results

| File | Selected logical tools | Selected straight segments | Layers | Numerical result | Overall CLI result | Relevant exclusions |
| --- | --- | ---: | ---: | --- | --- | --- |
| `plate_1.gcode` | 0 | 14,250 | 284 | 13,842 rounding-consistent; 272 target-reached; 136 MVS-capped | UNCERTAIN (282 zero-length/missing-feedrate positive-E moves) | No extrusion arcs; special Bambu commands recognized |
| `adaptiv_multicolor_10vflow_20vflow.gcode` | 0 only | 33,669 | 152 | 29,663 rounding-consistent; 572 target-reached; **3,434 below target; cooling strongly supported at group level** | **FAIL** | 1,666 extrusion arcs; special Bambu commands recognized |
| `multicolor_fvlow10_vflow20.gcode` | 0, 1 | 29,507 | 125 | 28,933 rounding-consistent; 574 target-reached | UNCERTAIN (arcs excluded) | 3,925 extrusion arcs; special Bambu commands recognized |
| `adaptive_multicolor.gcode` | 0, 1 | 34,549 | 154 | 33,977 rounding-consistent; 572 target-reached | UNCERTAIN (arcs excluded) | 5,529 extrusion arcs; special Bambu commands recognized |
| `700mms.gcode` | 0, 1 | 34,541 | 154 | 572 target-reached; 33,969 classified as consistent with the active MVS constraint | UNCERTAIN (arcs excluded) | 5,539 extrusion arcs; special Bambu commands recognized |
| `100mms.gcode` | 0, 1 | 34,549 | 154 | 33,211 target-reached; 1,338 classified as consistent with the active MVS constraint | UNCERTAIN (arcs excluded) | 5,529 extrusion arcs; special Bambu commands recognized |

For `adaptiv_multicolor_10vflow_20vflow.gcode`, only logical tool 0 was selected in analyzed feature moves; the configured MVS 20 filament was not exercised in those moves. The 3,434 below-target segments are 10.20% of the 33,669 selected segments and cluster in layers 132–151 (zero-based; G-code layer labels 133–152). Feature counts are inner wall 1,071, internal solid infill 1,218, outer wall 1,021, top surface 112, and sparse infill 12. A representative move is line 79817: inner wall, tool 0 MVS 10 mm³/s, flow ratio 0.98, setting 100%, target `1.00 × 10 × 0.98 = 9.80 mm³/s`; measured 8.1453 mm³/s with a 7.8287–8.4828 mm³/s interval. The interval excludes target, confirming the G-code deviation.

Layer cooling is the strongly supported group-level explanation: file metadata lines 511–513 enable cooling slowdown, set a 6-second layer-time threshold and a 20 mm/s minimum; line 369 does not exempt outer walls. Approximate emitted layer times are 5.84–5.88 seconds for layers 132–134 and 136–146, then 5.46/5.31/4.66/2.19 seconds for layers 147–150 and 14.54 seconds for layer 151. Thirty affected moves reach 20 mm/s, including six in layer 151 around lines 90546–90573. Source pathways in `GCodeEditor.cpp:117,225,273`, `CoolingBuffer.cpp:259,310–342`, and `GCode.cpp:3909` support the mechanism. Since final G-code does not retain pre-cooling segment speeds, no individual segment's cause is proven. This does not establish a physical print result or a confirmed implementation defect.

## Representative source excerpts and calculation

From `adaptiv_multicolor_10vflow_20vflow.gcode`, SHA-256 `a07b1742710e9593ad6f24f59ed17a6a23bcaf86ec7f5db92a3262a4bcdbf11f`:

```text
6059: ; layer num/total_layer_count: 10/152
6117: ; FEATURE: Outer wall
6118: ; LINE_WIDTH: 0.42
6150: G1 X96.333 Y86.631 E.17582
6151: G1 X98.143 Y82.75 E.17583
```

The analyzer maps the one-based layer number to zero-based layer index 9. The file metadata gives tool 0 filament diameter 1.75 mm, flow ratio 0.98, MVS 10 mm³/s, and outer-wall speed 70%. For the line 6151 move, `ΔE = 0.17583 mm`, `F = 4167.691 mm/min`, and `L = 4.28231958 mm` from the modal start and end coordinates. Independently reconstructed commanded flow is:

```text
π × 1.75² / 4 × 0.17583 × (4167.691 / 60) / 4.28231958
= 6.8600004 mm³/s
```

The expected target is `min(70%, 100%) × 10 × 0.98 = 6.86 mm³/s`. The calculated serialization interval is 6.85086–6.86916 mm³/s, containing the target; this move is **consistent with numerical rounding**. This confirms one representative move, not the whole file, which remains `FAIL` because of the separate 3,434-move deviation group.

The unexplained example at lines 79801–79817 is:

```text
79801: ; layer num/total_layer_count: 133/152
79814: ; FEATURE: Inner wall
79815: G1 F14479
79817: G1 X120.805 Y87.166 E.00062
```

Its measured command calculation is `π × 1.75² / 4 × 0.00062 × (14479 / 60) / 0.04418144 = 8.1453 mm³/s`, versus 9.80 mm³/s expected. This short-segment result remains below target even at the upper serialization bound. The G-code and report establish the deviation, not its cause.

## VFLOW-TOOL — Validator synthetic self-tests

- **Command:** `python -m unittest discover -s tests/vflowspeed -p "test_*.py" -v`
- **Coverage:** Modal XYZ/E state, G92, partial and full homing, Bambu feature and layer markers, tools, MVS/percentage calculations, first-layer overrides, serialization bounds, exclusions, CLI JSON and exit status.
- **Actual result:** 18 tests passed, including T255/T1000/T1100 state preservation and explicit handling of other out-of-range tool indices.
- **Status:** **PASS** for validator self-tests only.

## Special tool commands and arc coverage

Upstream `GCodeProcessor.cpp:5966` describes `T255`, `T1000`, and `T1100` as special Bambu firmware commands. They are not filament indices: the validator leaves the current logical filament and its E coordinate active. Other unknown tool indices are still reported as unmapped and are not silently ignored. In the six files the literal `T1000` occurs twice and `T255` once in each; no `T1100` occurs. These occurrences are excluded from logical tool selection.

Extrusion arc coverage is excluded, not validated. Counts are 0/15,085 (0%) for `plate_1.gcode`, 1,666/60,458 (2.76%) for `adaptiv_multicolor_10vflow_20vflow.gcode`, 3,925/58,126 (6.75%) for `multicolor_fvlow10_vflow20.gcode`, 5,529/80,529 (6.87%) for `adaptive_multicolor.gcode`, 5,539/80,533 (6.88%) for `700mms.gcode`, and 5,529/80,529 (6.87%) for `100mms.gcode`: 22,188 of 375,260 positive-E movements overall (5.91%). G-code validation and parser tests do not validate firmware behavior, physical extrusion, print quality, or broad printer compatibility; those remain future public-beta objectives.
