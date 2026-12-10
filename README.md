![Bambu Studio interface](https://user-images.githubusercontent.com/106916061/179006347-497d24c0-9bd6-45b7-8c49-d5cc8ecfe5d7.png)

# VFlowSpeed

**VFlowSpeed is an unofficial Bambu Studio modification that adds volumetric-flow-based percentage input to selected print-speed settings.** It retains the original absolute speed input in mm/s and adds a second way to describe a speed: as a percentage of the selected filament's configured maximum volumetric flow.

The project is based on Bambu Studio **02.09.01.70**. It is developed independently and is not affiliated with, endorsed by, or supported by Bambu Lab.

> **Development status:** VFlowSpeed is under active development. No public VFlowSpeed binary release or finished end-user installer is currently published.

- **Source code:** https://github.com/Zoli1990/vflowspeed
- **Releases:** https://github.com/Zoli1990/vflowspeed/releases
- **Development and test log:** [DEVELOPMENT_STATUS.md](DEVELOPMENT_STATUS.md)
- **VFlow issue tracker:** https://github.com/Zoli1990/vflowspeed/issues
- **Upstream project:** https://github.com/bambulab/BambuStudio

---

## Contents

- [Why VFlowSpeed?](#why-vflowspeed)
- [How VFlow speed input works](#how-vflow-speed-input-works)
- [Supported speed settings](#supported-speed-settings)
- [Understanding Max volumetric speed](#understanding-max-volumetric-speed)
- [Other speed and cooling limits](#other-speed-and-cooling-limits)
- [Examples](#examples)
- [Network Plugin and Product Host](#network-plugin-and-product-host)
- [Build status and platform support](#build-status-and-platform-support)
- [Building from source](#building-from-source)
- [Repository layout](#repository-layout)
- [Testing and reporting issues](#testing-and-reporting-issues)
- [Upstream project and license](#upstream-project-and-license)

## Why VFlowSpeed?

A conventional print-speed field specifies a linear movement speed, normally in millimetres per second. The amount of filament that must be melted and extruded at that speed depends on the extrusion geometry. A setting that is suitable for a narrow line may request too much material flow when used with a wider or taller line.

VFlowSpeed lets the user express the requested speed relative to a filament's **Max volumetric speed**. The slicer converts that volumetric-flow target into the corresponding linear movement speed for the extrusion path being processed.

This makes one percentage-based setting meaningful across toolpaths with different extrusion cross-sections, while preserving the original mm/s input for users who prefer to specify an exact linear speed.

VFlowSpeed is a speed-input and conversion feature. It is **not** an automatic flow-calibration system, does not measure a filament, and does not determine the correct Max volumetric speed for a material. That value still needs to be configured appropriately in the filament profile.

## How VFlow speed input works

The same speed field accepts either an absolute number or a percentage:

| Input | Meaning |
|---|---|
| `50` | Absolute print speed of 50 mm/s |
| `50%` | Target 50% of the selected filament's Max volumetric speed |
| `100%` | Target the filament's full configured Max volumetric speed |

A percentage is first converted into a volumetric-flow target:

~~~text
Target flow (mm³/s) = percentage / 100 × filament Max volumetric speed
~~~

The slicer then converts that flow target into a linear speed for the extrusion path. Conceptually:

~~~text
Linear speed (mm/s) = target flow (mm³/s) / path extrusion volume per mm (mm³/mm)
~~~

The effective extrusion volume per millimetre depends on the path's extrusion geometry. Consequently, the same percentage can produce different mm/s values for different line widths, layer heights, or extrusion paths. This is expected: the percentage describes the target volumetric flow, not a fixed linear speed.

### Input behaviour

- A value without a percent sign remains an absolute mm/s value.
- A value ending in `%` is interpreted relative to the selected filament's Max volumetric speed.
- The percentage reference comes from the active filament profile.
- There is no separate VFlow target field that must be configured.
- Changing the filament's Max volumetric speed changes the reference used by percentage-based values.
- The original absolute mm/s workflow remains available.

## Supported speed settings

Percentage-based VFlow input is currently implemented for these five existing settings in the Speed category:

1. **Inner wall**
2. **Outer wall**
3. **Sparse infill**
4. **Internal solid infill**
5. **Top surface**

Other speed settings retain their original input behaviour. VFlow is intentionally scoped to the five settings above; it does not convert every speed field in the application.

## Understanding Max volumetric speed

The filament's **Max volumetric speed** has two connected roles:

1. **Percentage reference.** For example, if the value is 10 mm³/s, entering 50% requests 5 mm³/s.
2. **Upper volumetric-flow limit.** The configured maximum remains a cap for both percentage-based and absolute mm/s speed settings.

Percentage input does not bypass the filament's maximum volumetric-flow limit. A value above 100% is not a way to force the extruder beyond that configured cap.

The quality and usefulness of percentage-based input therefore depend on the Max volumetric speed value in the selected filament profile. An incorrectly high value can request more flow than the material and hotend can reliably handle; an overly conservative value can unnecessarily limit print speed.

## Other speed and cooling limits

VFlowSpeed calculates a nominal linear speed for the requested flow. It does not remove or bypass the slicer's other motion, geometry, or cooling constraints.

The final speed can still be reduced by, among other things:

- maximum print-speed limits;
- acceleration and motion-planning limits;
- overhang and bridge rules;
- minimum layer-time constraints;
- cooling slowdowns and fan-related logic;
- the filament's Max volumetric speed limit.

A percentage value should therefore be treated as a **requested flow target**, not a guarantee that every matching toolpath will run at the corresponding nominal speed.

Always inspect the sliced preview and generated G-code when validating a profile. The G-code is the relevant place to check the speeds the slicer actually emits for a particular model and configuration.

## Examples

Assume the selected filament profile has a Max volumetric speed of **10 mm³/s**.

| Speed field input | Requested flow target |
|---|---:|
| 25% | 2.5 mm³/s |
| 50% | 5.0 mm³/s |
| 75% | 7.5 mm³/s |
| 100% | 10.0 mm³/s |

The resulting linear speed is calculated separately for each extrusion path. A wider or taller extrusion normally has a greater volume per millimetre, so it needs a lower linear speed to deliver the same volumetric flow.

For this filament, 50% continues to mean a 5 mm³/s flow target, but it does not mean every supported feature will print at the same mm/s value.

## Network Plugin and Product Host

VFlowSpeed is based on Bambu Studio and retains its upstream network and device integration code. The optional Bambu networking plugin is separate from this source repository and is not bundled with the VFlowSpeed source.

A manual Product Host test on **2026-12-06** successfully completed the plugin metadata request, automatic Windows plugin ZIP download, and normal plugin installation. An earlier test using the PRE environment returned an HTTP 403 at the metadata request; the same build and machine succeeded after changing the environment to Product. This result applies to that tested scenario and should not be interpreted as a universal explanation for every HTTP 403 response.

The Product Host default for a fresh VFlowSpeed profile and the behaviour of existing saved host selections are part of the current local development work. They must be verified with a clean profile before being described as a completed release feature.

The plugin relies on proprietary Bambu Lab and third-party components. Its availability, download, installation, and licensing are separate from the AGPL-3.0 source license for this repository. Do not assume that the plugin can be redistributed or bundled with VFlowSpeed.

## Build status and platform support

VFlow-specific compilation has been verified on **Windows 11 x64** with:

- Visual Studio Community 2022, version 17.14.45;
- the Visual Studio 17 2022 CMake generator;
- CMake;
- the Bambu Studio dependency bundle;
- a Windows x64 Release configuration.

A Release build of the application target has completed successfully. A staged install tree from an earlier build was launched and checked. The latest local changes for Product Host defaults and the Developer Tools visibility option still require a fresh Release build and clean-profile verification.

| Platform | VFlow-specific status |
|---|---|
| Windows x64 | Release build verified; latest local configuration changes pending rebuild and retest |
| macOS | VFlow-specific build not yet verified |
| Linux | VFlow-specific build not yet verified |

The repository contains upstream Windows, macOS, and Linux build scripts. Their presence does not mean that the VFlow-specific changes have been tested on all those platforms.

No public VFlowSpeed binary release or finished end-user installer is currently published. The successful staged install-tree test should not be confused with a finished Windows installer.

## Building from source

VFlowSpeed uses the Bambu Studio CMake build system and dependency layout. A fresh build requires the toolchain and dependencies documented by the upstream project. Start with the relevant upstream guide:

- [Windows compile guide](https://github.com/bambulab/BambuStudio/wiki/Windows-Compile-Guide)
- [macOS compile guide](https://github.com/bambulab/BambuStudio/wiki/Mac-Compile-Guide)
- [Linux compile guide](https://github.com/bambulab/BambuStudio/wiki/Linux-Compile-Guide)

### Windows: build an already configured tree

From the repository root, after CMake configuration and dependency setup have completed successfully:

~~~powershell
cmake --build .\build --config Release --target BambuStudio_app_gui --parallel 4
~~~

The target name is inherited from Bambu Studio. It builds the Windows GUI launcher and its application dependency. The configured build tree and dependency paths must match the machine being used; this command is **not** a complete clean-machine dependency bootstrap.

The VFlow development environment used a dependency prefix under `D:/dep_win_new/usr/local`. That is a developer-machine path, not a required installation path for other contributors.

### Build configuration notes

VFlowSpeed keeps upstream Bambu Studio build options distinct from VFlow-specific options. In particular, do not set `BBL_RELEASE_TO_PUBLIC` to 1 merely to hide an internal UI tab: that option changes upstream behaviour beyond the visibility of the Developer Tools page.

The current local working copy introduces a separate `VFLOW_SHOW_DEVELOPER_TOOLS` CMake option, defaulting to 0. This work still requires a fresh Release build and has not yet been merged into the repository's main source snapshot.

## Repository layout

| Path | Purpose |
|---|---|
| `src/` | Main C++ application, slicer engine, GUI, and supporting libraries |
| `resources/` | Application resources, profiles, images, UI files, and translations |
| `deps/` | Third-party dependency build definitions |
| `tests/` and `t/` | C++ and Perl-based upstream test suites |
| `.github/workflows/` | Build and dependency workflows |
| `version.inc` | Application version and CMake-level build settings |
| `DEVELOPMENT_STATUS.md` | Development history, test evidence, open work, and next steps |

## Testing and reporting issues

When reporting a VFlow-specific issue, include as much of the following as possible:

- VFlowSpeed version and Git commit;
- operating system and build configuration;
- printer model, nozzle size, and filament profile;
- the five supported speed-field values, including whether each value uses mm/s or %;
- filament Max volumetric speed;
- layer height and relevant line widths;
- sliced preview observations and a small G-code excerpt where applicable;
- whether the issue reproduces with the same profile after restarting the application.

For speed or flow discrepancies, include the model or a minimal reproducible project where possible. A screenshot of the settings alone may not be sufficient to determine the path geometry and the other constraints applied by the slicer.

Use the [VFlowSpeed issue tracker](https://github.com/Zoli1990/vflowspeed/issues) for VFlow-specific bugs and feature requests. For issues that also occur in unmodified Bambu Studio, consult the [upstream issue tracker](https://github.com/bambulab/BambuStudio/issues).

## Upstream project and license

VFlowSpeed is derived from [Bambu Studio](https://github.com/bambulab/BambuStudio), which is based on [PrusaSlicer](https://github.com/prusa3d/PrusaSlicer) by Prusa Research. PrusaSlicer in turn derives from [Slic3r](https://github.com/Slic3r/Slic3r), originally created by Alessandro Ranellucci with contributions from the RepRap community.

This repository's source is distributed under the **GNU Affero General Public License, version 3 (AGPL-3.0)**. The VFlow-specific source modifications in this repository are covered by the same license. See [LICENSE](LICENSE) for the full text. Preserve original copyright notices and applicable third-party license notices.

The AGPL-3.0 includes requirements relating to distribution of modified versions and certain forms of network use. This README is a project summary, not legal advice; consult the complete license text for the applicable obligations.

VFlowSpeed is an independent community modification. Bambu Studio, Bambu Lab, and related product names are used only to identify the upstream project and related components.
