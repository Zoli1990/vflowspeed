# VFlowSpeed implementation

## Scope and evidence levels

This document describes the current repository implementation. “Source-verified” means the behavior is present in the cited code. It does not mean every printer, profile, or generated G-code case has been experimentally validated. G-code and physical validation status is tracked separately in [VALIDATION.md](VALIDATION.md).

VFlowSpeed adds percentage-based volumetric-flow input to five existing feature-speed settings while preserving the existing absolute `mm/s` form. It reuses the active filament's `filament_max_volumetric_speed`; it does not add a separate target-flow filament setting.

## Architecture and configuration representation

The five settings are registered as `coFloatsOrPercents` in [`PrintConfig.cpp`](../../src/libslic3r/PrintConfig.cpp#L2749), [`PrintConfig.cpp`](../../src/libslic3r/PrintConfig.cpp#L4708), [`PrintConfig.cpp`](../../src/libslic3r/PrintConfig.cpp#L5353), [`PrintConfig.cpp`](../../src/libslic3r/PrintConfig.cpp#L6116), and [`PrintConfig.cpp`](../../src/libslic3r/PrintConfig.cpp#L6807):

| Setting key | UI feature |
| --- | --- |
| `outer_wall_speed` | Outer wall |
| `inner_wall_speed` | Inner wall |
| `sparse_infill_speed` | Sparse infill |
| `internal_solid_infill_speed` | Internal solid infill |
| `top_surface_speed` | Top surface |

[`FloatOrPercent`](../../src/libslic3r/Config.hpp#L30) stores a numeric value and a `percent` flag. The vector option type is [`ConfigOptionFloatsOrPercentsTempl`](../../src/libslic3r/Config.hpp#L1367). The GUI field accepts a trailing `%` for float-or-percent fields in [`Field.cpp`](../../src/slic3r/GUI/Field.cpp#L301). Without `%`, the value remains the traditional absolute speed. The option definitions and tooltips are translated through `bbl/i18n/BambuStudio.pot`; English and Hungarian entries are present in the corresponding `.po` catalogs.

This representation preserves the distinction between `50` (50 mm/s) and `50%` (a volumetric-flow ratio). Source inspection confirms both forms remain accepted. Automated compatibility testing of old user profiles has not been performed for this documentation task.

## Calculation pipeline

For a selected feature, [`speed_from_vflow_ratio`](../../src/libslic3r/Config.hpp#L47) receives the configured `FloatOrPercent`, effective MVS, and the path's volumetric cross-section `mm3_per_mm`:

```text
v_setting = (p / 100) × MVS / A_path       when the setting is a percentage
v_setting = v_absolute                     when the setting is an absolute mm/s value
```

Here `p` is a percentage in percent units, `MVS` is in `mm³/s`, `A_path` is in `mm³/mm` (numerically `mm²`), and the result is in `mm/s`. A zero-like feature speed follows the source helper's “use MVS-derived speed” path. The path caller also caps speed so the effective MVS is not exceeded. Percentages over 100% therefore do not bypass the MVS limit.

### Extrusion geometry

[`Flow::mm3_per_mm`](../../src/libslic3r/Flow.cpp#L235) returns the path volume per unit length. For a normal rounded-rectangle extrusion with width `w` and height `h`:

```text
A_path = h × (w − h × (1 − π/4))     [mm³/mm]
```

For a bridge path, the implementation uses the thread's circular cross-section:

```text
A_bridge = π × w² / 4                [mm³/mm]
```

Thus a target volumetric rate becomes a path speed through `v = Q / A_path`. Equal percentages can produce different `mm/s` values when path width or height changes. The G-code path carries its own `mm3_per_mm`, width, and effective height into the speed logic; variable/adaptive layer heights are therefore handled per generated path in source code.

### Active filament, MVS, and flow ratios

In [`GCode::_extrude`](../../src/libslic3r/GCode.cpp#L7702), the path's area is adjusted by `print_flow_ratio`, top-solid-infill flow ratio where applicable, initial-layer flow ratio for bed-contact paths, and an adaptive sub-layer factor when used. These are volumetric area-per-length terms; the percentage-derived speed divides by the adjusted term so the requested nominal volumetric rate is not multiplied by those same geometric/process factors a second time.

The effective MVS begins with the active filament's `filament_max_volumetric_speed`. When `filament_adaptive_volumetric_speed` is enabled, [`calc_max_volumetric_speed`](../../src/libslic3r/GCode.cpp#L7581) evaluates the six configured coefficients against that path's height and width, and the smaller of the configured and fitted MVS is used. The feature-speed settings are nozzle-config indexed; MVS and filament flow ratio are resolved from the active filament. The source resolves the filament's configuration indices through the print's filament/nozzle mapping. A G-code report that cannot establish this mapping must not silently equate every firmware slot with a slicer filament.

[`Extruder`](../../src/libslic3r/Extruder.cpp#L18) converts requested path volume to filament length using `filament_flow_ratio / filament_cross_section`. Consequently, for ordinary non-calibration slicing, an independent measurement based on emitted E distance has the nominal target:

```text
Q_G-code ≈ min(p / 100, 1) × effective_MVS × filament_flow_ratio
```

The flow ratio is already represented in emitted E. When calculating measured `Q` from G-code E movement, do not multiply by `filament_flow_ratio` again. Flow-rate calibration has a special speed denominator in `GCode.cpp`; calibration G-code needs a separate analysis mode and is not covered by the standalone validator's current target equation.

### Source-checked example

For configured MVS `10 mm³/s`, `70%`, and filament flow ratio `0.98`:

```text
nominal percentage flow = 10 × 0.70 = 7.00 mm³/s
expected emitted-filament flow = 7.00 × 0.98 = 6.86 mm³/s
```

At `100%`, emitted-filament flow is `10 × 1.00 × 0.98 = 9.80 mm³/s`. For MVS `20 mm³/s`, the corresponding results are `13.72 mm³/s` and `19.60 mm³/s`. These calculations follow the source's target conversion and E multiplier; they are not experimental measurements of the missing G-code evidence.

## GUI behavior and translations

[`Field.cpp`](../../src/slic3r/GUI/Field.cpp#L301) distinguishes a value ending in `%` from an unmarked numeric speed. [`PrintConfig.cpp`](../../src/libslic3r/PrintConfig.cpp#L2749) and the other four setting definitions provide user-facing descriptions that explain the selected filament's MVS reference and the continuing upper flow limit. The English and Hungarian tooltip strings are present in `bbl/i18n/BambuStudio_en.po` and `bbl/i18n/BambuStudio_hu.po`; their template strings are in `bbl/i18n/BambuStudio.pot`.

## Filament selection and multiple materials

The G-code path speed logic uses the writer's current filament and resolves filament-specific configuration for that ID. A multi-filament slice can therefore use a different MVS and flow ratio for each logical filament. The five process speed settings are nozzle-indexed, so multi-nozzle or dynamic nozzle mapping must also be considered. Source inspection confirms these mappings exist; the available evidence files were not present during this validation run, so no multi-filament G-code result is asserted here.

## Existing limits and special cases

- The effective MVS caps both percentage-based and absolute speed results in the path emitter.
- Overhang/bridge roles may select dedicated speed settings rather than one of the five VFlow fields.
- First-layer paths touching the bed use `initial_layer_speed`, except bottom-surface paths, which use `initial_layer_infill_speed`. The bottom-surface branch also treats raft-gap/bridge cases separately. See [`GCode.cpp`](../../src/libslic3r/GCode.cpp#L7773) and [`GCode.cpp`](../../src/libslic3r/GCode.cpp#L7799).
- Height-based slowdown and existing role-specific behavior can lower a nominal target. Other slicing, cooling, or machine constraints may further affect emitted motion.
- G-code feedrate `F` expresses a commanded path speed; it does not prove that the firmware or machine physically achieved it.

The branch behavior above is source-verified. Exact G-code results for first-layer overrides, adaptive geometry, multiple materials, and special toolpaths remain unverified until the original evidence is available and analyzed.

## Related source

- [`PrintConfig.cpp`](../../src/libslic3r/PrintConfig.cpp): five setting registrations and tooltips.
- [`Config.hpp`](../../src/libslic3r/Config.hpp): `FloatOrPercent` and speed conversion helper.
- [`Field.cpp`](../../src/slic3r/GUI/Field.cpp): GUI parsing and presentation of percentage values.
- [`Flow.cpp`](../../src/libslic3r/Flow.cpp): extrusion cross-section.
- [`GCode.cpp`](../../src/libslic3r/GCode.cpp): active settings, adaptive MVS, feature selection, first-layer behavior, and emitted feedrate.
- [`Extruder.cpp`](../../src/libslic3r/Extruder.cpp): filament flow ratio and filament-area conversion.
- [`Print.cpp`](../../src/libslic3r/Print.cpp): active filament/nozzle configuration index resolution.
