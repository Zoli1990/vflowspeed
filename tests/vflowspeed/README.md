# VFlow G-code validator

`validate_gcode.py` is a read-only, standard-library Python tool that measures commanded extrusion flow from a G-code file and compares selected linear extrusion moves with the documented VFlow target. It is independent of the slicer's calculation code. It does not launch the slicer, edit the input, or establish physical printer behavior.

## Requirements and commands

Python 3.10 or later; no third-party packages are required.

```powershell
python tests/vflowspeed/validate_gcode.py path\to\print.gcode --json-out path\to\report.json
python -m unittest discover -s tests/vflowspeed -p "test_*.py" -v
```

The JSON report includes input filename, byte size and SHA-256, parsed configuration metadata, layer and movement counts, excluded-movement reasons, per-feature and per-logical-tool statistics, per-segment measurements, target comparisons, axis velocity projections, and diagnostics. Choose a JSON output path outside the repository when validating private or large evidence files.

Exit codes:

- `0`: all selected, target-known straight segments meet the target or are consistent with their calculated serialization uncertainty; no blocking unsupported moves were found.
- `1`: at least one selected segment is above target beyond uncertainty or below target for an unexplained reason.
- `2`: input or metadata is unavailable/inadequate, or blocking unsupported moves make the result incomplete.

`PASS` applies only to analyzed G-code commands. It is not a successful slice, application test, firmware test, or physical print result.

## Parsing and assumptions

- Configuration comments are collected from the entire file before movement analysis, so both header and trailer config blocks are supported. Filament arrays are comma/semicolon-separated and indexed by the active logical `Tn` tool.
- The five feature-speed and first-layer speed options are nozzle-indexed in the slicer. If G-code metadata contains differing values for multiple nozzles, the validator reports an unavailable layer-specific nozzle mapping instead of incorrectly indexing those settings by filament tool. Identical values can be applied safely to each tool.
- `Tn` selects a logical filament tool only when `n` is represented by the G-code filament metadata. Bambu-specific `T255`, `T1000`, and `T1100` commands are counted as special firmware commands and do not change the active filament or its E-coordinate state, matching this repository's `GCodeProcessor::process_T` handling. Bambu `M620`, `M621`, and `M619` commands are also counted separately. Other out-of-range `Tn` values are reported as unmapped and make the result incomplete; they are never silently ignored. This does not reconstruct printer-specific AMS slot remapping; confirm tool-to-filament mapping from the G-code and printer configuration before interpreting multi-material results.
- XYZ position mode (`G90`/`G91`), extrusion mode (`M82`/`M83`), units (`G20`/`G21`), feedrate modal state, `G92`, and `G28` are tracked. Bambu's numbered layer metadata is one-based and mapped to zero-based indices for first-layer checks. E coordinates are tracked per logical tool. An absolute move before its coordinate origin is established is excluded rather than guessed.
- Layer markers (`;LAYER_CHANGE`, `;CHANGE_LAYER`, and `; layer num/total_layer_count`) and feature markers (`;TYPE:`, `;FEATURE:`, and `;_EXTRUSION_ROLE:`) are recognized. Width/height markers are used for adaptive-MVS calculations when present.
- Only positive-extrusion `G0`/`G1` straight moves in the five supported feature classes are evaluated. Retracts, travel, non-target feature roles, zero-length moves, unknown tools, and unsupported motion are counted or explained. `G2`/`G3` extrusion arcs are explicitly counted and excluded; arc length is not approximated as a chord.
- Feedrate `F` is interpreted in the G-code convention of units per minute and converted to mm/s. Linear path length uses the XYZ Euclidean distance. Axis projections are `path_speed * axis_delta / path_length`.
- Actual commanded flow is independently reconstructed as `Q = (π d² / 4) × ΔE × (F / 60) / L`, where `d` is filament diameter in mm, `ΔE` is positive filament extrusion in mm, `F` is modal feedrate in mm/min, and `L` is straight XYZ path length in mm. The resulting `Q` is mm³/s. The filament flow ratio is already reflected in emitted E and must not be multiplied into measured `Q` again.
- Expected percentage flow is `min(max(p, 0) / 100, 1) × effective_MVS × filament_flow_ratio`. This reflects the source's target conversion, effective MVS cap, and filament E multiplier. Absolute settings are compared as mm/s; a lower move is attributed to the MVS constraint only when measured flow is consistent with the active MVS cap. Otherwise it remains unexplained.
- Adaptive volumetric speed uses the six-term polynomial and per-path width/height when its metadata is complete. If an active adaptive MVS cannot be reconstructed, the segment is not assigned a guessed target.
- Rounding bounds use the decimal quantum printed for each relevant E, F and XYZ movement value. Exact zero coordinates are treated as exact origins. For absolute axes, endpoint uncertainties are combined; the XYZ length bound is propagated geometrically. Filament and target metadata are treated as explicit configuration values. The flow interval uses conservative lower/upper bounds. No fixed tolerance is added to force a pass.
- Firmware dynamics, acceleration, jerk, step quantization, pressure advance, machine-axis limits, and physical extrusion are outside this calculation. A below-target value is not automatically considered acceptable.

## Status meanings

- `target_reached`: the parsed commanded result equals the stated target at the analyzer's floating-point comparison precision.
- `consistent_with_numerical_rounding`: the target lies within the interval derived from serialized numeric precision and movement geometry.
- `below_target_with_verified_mvs_constraint`: an absolute-speed target is below the requested mm/s but the measured flow interval includes the active MVS cap.
- `below_target_unknown_reason`: the measured interval is below target and available G-code evidence does not establish a cause.
- `above_target_beyond_numerical_uncertainty`: the target lies below the measured interval.
- `unsupported_or_excluded`: the move was retained for statistics but does not have a supported target comparison.

## Self-tests

The focused unit tests use temporary synthetic G-code only. They cover modal XYZ/E state, G90/G91, M82/M83, G92, logical tool changes versus Bambu firmware commands (including preservation of the active filament and E state for T255/T1000/T1100), unknown out-of-range tools, first-layer overrides, machine-axis projections, rounding intervals, missing metadata, deliberate over/under-target flows, MVS-limited absolute speed, and arc exclusion. They do not substitute for validation of original sliced evidence.
