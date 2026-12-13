# VFlowSpeed limitations and unverified areas

## Release maturity

VFlowSpeed is an independent **public beta** based on Bambu Studio 2.9.1.70. The proposed designation is `1.0.0-beta.1` for documentation and release planning only; application version metadata remains unchanged. Neither source inspection nor an incremental build proves production readiness, universal printer compatibility, print quality, or physical throughput. Do not describe the project as production-ready.

## Experimental evidence and open deviations

The six original G-code files in `D:\Mi\Desktop\VFlowSpeed_test_evidence.zip` match the supplied SHA-256 manifest and were analyzed with the standalone validator. The adaptive 10/20 MVS file has 3,434 selected straight moves below target beyond the serialization interval. Their concentration in layers 132–151 and metadata enabling a 6-second cooling threshold with a 20 mm/s minimum strongly support layer cooling as the group-level explanation. Individual segment slowdown causes remain unresolved because pre-cooling speeds are absent from final G-code. Verified special Bambu T commands are excluded from filament selection; other unknown indices remain explicit. Several files contain excluded extrusion arcs, so whole-file validation remains uncertain. See [TEST_CASES.md](TEST_CASES.md) for counts, hashes, excerpts, and calculations. These are commanded-G-code observations, not proof of physical printing behavior.

## Physical and firmware behavior

- Physical multi-filament printing has not been validated by these checks.
- Firmware-level MVS enforcement and actual melt throughput have not been verified.
- G-code `F` values are commanded path feedrates. They are not direct measurements of machine-axis speeds under acceleration, jerk, step-rate, or firmware limits.
- The validator's X/Y/Z velocity projections are geometric projections of a commanded straight path speed; they do not simulate motor dynamics or motion planning.
- G-code validation and source inspection do not substitute for a physical print, dimensional inspection, or quality assessment.

## Slicer and configuration coverage

- Additional printer configurations, nozzle types, filament materials, bed sizes, and firmware families require beta testing.
- Multi-filament source configuration is selected per active filament, but the analyzer only maps known standalone logical `Tn` values to G-code filament metadata. Upstream special commands `T255`, `T1000`, and `T1100` preserve the active filament state; other out-of-range indices remain reported as unmapped. It counts Bambu `M620`/`M621`/`M619` commands without interpreting AMS slot remapping. Confirm the printer's mapping before using multi-material results as proof.
- Feature-speed settings are nozzle-indexed. If a G-code config block contains differing per-nozzle values, the analyzer reports ambiguity unless it can safely use a shared identical value. Dynamic, layer-specific nozzle mapping is not reconstructed by the standalone tool.
- Adaptive volumetric speed is evaluated from its six coefficients and per-path width/height only when all required metadata is present. Missing tags or coefficients make the target uncertain.
- Flow-rate calibration has special speed-denominator behavior and is outside the validator's current target model.
- First-layer wall and first-layer infill use separate absolute overrides. Raft gaps, supported bottoms, bridges, overhangs, and other role-specific paths can take different code branches and need dedicated evidence.
- Existing acceleration, overhang, cooling, height-slowdown, and process limits can reduce emitted speed. The evidence's 3,434-segment group is strongly associated with configured layer cooling, but individual segment-level causes are not proven. The validator must not convert this inference into a per-segment pass.
- Existing profile backward compatibility is source-supported by the float-or-percent representation, but migration/round-trip tests of representative historical profiles remain future work.

## Analyzer limitations

- Positive-extrusion `G2`/`G3` arcs are counted and excluded; arc length is not approximated by a chord. Across the six files, 22,188/375,260 positive-E movements (5.91%) are arcs. `G5` spline extrusion and volumetric-E mode are also excluded.
- The analyzer focuses on positive-extrusion straight moves. Retractions, travels, special tool commands, non-VFlow feature roles, and unsupported movements are reported separately and are not compared to VFlow targets.
- Short moves can have broad precision-derived uncertainty intervals because a small E or coordinate quantum is large relative to the segment. This uncertainty is reported rather than replaced by a fixed tolerance.
- The current parser covers the command modes documented in [`tests/vflowspeed/README.md`](../../tests/vflowspeed/README.md); custom firmware macros, arbitrary coordinate systems, or vendor-specific motion commands may need explicit support.
- It measures G-code E/F values and configured filament diameter. It does not infer actual pressure advance, extrusion calibration, filament swelling, or nozzle flow.
- G-code metadata may contain printer, profile, or project information. Review it before sharing reports or excerpts publicly. The validator does not upload data.

## Future public-beta objectives

Useful follow-up beta testing includes additional printer configurations, adaptive and fixed layer profiles, independent first-layer cases, segment-level investigation of cooling slowdown, bridge/overhang/cooling constraints, prime-tower and AMS mappings, short segments, arc-bearing output, profile import/export, firmware behavior, and physical prints. These are future objectives, not tests completed by this documentation task. G-code validation is not physical-print validation.

## Platform and packaging

The local Windows 11 / Visual Studio 2022 Release path has incremental-build evidence. A clean build after the cleanup is not verified. VFlow-specific macOS and Linux builds, clean-install/installer behavior, and a fresh network-plugin installation have not been verified in this task. Earlier plugin download/install results do not prove all account, remote-control, or freshly installed plugin functions.
