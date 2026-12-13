![Bambu Studio interface](https://user-images.githubusercontent.com/106916061/179006347-497d24c0-9bd6-45b7-8c49-d5cc8ecfe5d7.png)

# VFlowSpeed

VFlowSpeed is an independent, unofficial **public beta** based on Bambu Studio 2.9.1.70, maintained by Zoli1990. The proposed release designation is `1.0.0-beta.1` for documentation and release planning only; application version metadata has not been changed to that designation. The project is not affiliated with, endorsed by, or supported by Bambu Lab.

No public VFlowSpeed binary or finished end-user installer is currently published. The project source and its validation materials are available in this repository. For official Bambu Studio releases, use the [Bambu Lab releases page](https://github.com/bambulab/BambuStudio/releases/).

- **Source code:** https://github.com/Zoli1990/vflowspeed
- **VFlowSpeed releases:** https://github.com/Zoli1990/vflowspeed/releases/
- **Development and test log:** [DEVELOPMENT_STATUS.md](DEVELOPMENT_STATUS.md)
- **VFlowSpeed issue tracker:** https://github.com/Zoli1990/vflowspeed/issues
- **Upstream project:** https://github.com/bambulab/BambuStudio

## VFlowSpeed printing speeds

Project philosophy: **“More control, not more complexity.”**

VFlowSpeed addresses a profile-maintenance problem: a process speed written only in `mm/s` does not adapt to a selected filament's volumetric-flow capability. In five existing speed fields, a value such as `70%` expresses a target relative to the active filament's configured **Max volumetric speed (MVS)**. A plain number such as `70` remains an absolute `70 mm/s` value.

The maintainer reports that the original motivation was easier PETG speed tuning without recalculating every feature's absolute speed for each filament. MVS is the filament profile's configured upper volumetric-flow rate in `mm³/s`; it is not a promise that a printer can physically sustain that flow.

Percentage input is supported for:

- Outer wall
- Inner wall
- Sparse infill
- Internal solid infill
- Top surface

For each path, the slicer converts volumetric flow to linear speed using that path's extrusion geometry. For a non-bridge rounded-rectangle path, the implementation uses its line width and layer height, so adaptive layer heights can produce path-specific `mm/s` values. Active-filament selection supplies that filament's MVS and extrusion flow ratio. The emitted G-code's E amount reflects the flow ratio; an analyzer measuring filament-volume flow must account for it exactly once.

For example, with MVS `10 mm³/s` and `filament_flow_ratio = 0.98`, the expected commanded filament-volume flow is `6.86 mm³/s` at `70%` and `9.80 mm³/s` at `100%`. With MVS `20 mm³/s`, the corresponding values are `13.72 mm³/s` and `19.60 mm³/s`. These are calculation targets, not guaranteed physical print rates. A percentage above `100%` does not bypass the MVS cap.

A process profile can use `Outer wall = 70%` and the other four supported fields at `100%`. Selecting a filament with a different MVS changes the volumetric reference while leaving that process profile reusable. To request a fixed linear speed, enter a number without `%`, such as `50` for `50 mm/s`.

Existing absolute `mm/s` settings remain available. Existing speed, flow, cooling, overhang, acceleration, and process constraints can lower the final G-code feedrate. First-layer wall speed and first-layer infill speed are separate absolute overrides in the current implementation.

## Network Plugin and Product Host

VFlowSpeed retains upstream Bambu Studio network and device integration. The optional Bambu networking plugin is separate from this source repository and is not bundled with VFlowSpeed.

A manual Product Host test on 2026-12-06 successfully completed the plugin metadata request, automatic Windows plugin ZIP download, and normal plugin installation. An earlier test in the PRE environment returned HTTP 403 at the metadata request; the same build and machine succeeded after switching to Product. This describes that tested scenario and is not a universal explanation for every HTTP 403.

The current source defaults an unset environment selection to Product for a new configuration. A separate clean-profile test of that automatic default remains unverified; an existing saved host selection is not overwritten by this defaulting path. The earlier successful download test used a manually selected Product Host.

The plugin relies on proprietary Bambu Lab and third-party components. Its availability, download, installation, and licensing are separate from this repository's AGPL-3.0 source license. Do not assume the plugin can be redistributed or bundled with VFlowSpeed.

## Validation and release maturity

VFlowSpeed is an independent public beta, not a production-ready or universally compatible slicer. TASK025's 18 focused validator self-tests passed, and all six original G-code evidence files matched their supplied SHA-256 manifest. In one adaptive test file, 3,434 below-target segments are strongly associated with configured layer cooling; the cause of each individual segment's slowdown is not proven. The validator excludes extrusion arcs, and its G-code calculations do not validate firmware execution or physical printing.

The evidence supports a focused public beta, not complete validation coverage. Physical printing, firmware behavior, broader printer compatibility, additional printer configurations, and additional edge cases remain future beta-testing objectives. See the [implementation notes](docs/vflowspeed/IMPLEMENTATION.md), [validation methodology and results](docs/vflowspeed/VALIDATION.md), [test cases](docs/vflowspeed/TEST_CASES.md), [limitations](docs/vflowspeed/LIMITATIONS.md), [development history](docs/vflowspeed/DEVELOPMENT_HISTORY.md), and [standalone G-code validator](tests/vflowspeed/README.md).

## Build status and platform support

An incremental Windows 11 x64 Release build using Visual Studio 2022 and the Visual Studio 17 2022 CMake generator completed successfully in the recorded TASK017/TASK021 work. This does not establish a clean build. The VFlow-specific macOS and Linux builds have not been verified. A previous staged install tree was checked; it is not a finished Windows installer. No public binary package is published.

### Windows: build an already configured tree

After CMake configuration and dependency setup have completed successfully, build the existing tree from the repository root:

```powershell
cmake --build .\build --config Release --target BambuStudio_app_gui --parallel 4
```

This is not a clean-machine dependency bootstrap. The local development machine used `D:/dep_win_new/usr/local`; that is not a required path for other contributors. In Visual Studio, open the generated `build/BambuStudio.sln`, select `Release | x64`, and use `BambuStudio_app_gui` as the startup project.

VFlowSpeed keeps upstream Bambu Studio build options distinct from VFlow-specific options. Do not set `BBL_RELEASE_TO_PUBLIC` merely to hide the Developer Tools page; that option affects other upstream behavior. The separate `VFLOW_SHOW_DEVELOPER_TOOLS` option controls that page and defaults to hidden. The proposed beta designation does not change application version metadata.

Upstream build guides:

- [Windows compile guide](https://github.com/bambulab/BambuStudio/wiki/Windows-Compile-Guide)
- [macOS compile guide](https://github.com/bambulab/BambuStudio/wiki/Mac-Compile-Guide)
- [Linux compile guide](https://github.com/bambulab/BambuStudio/wiki/Linux-Compile-Guide)

## Reporting issues

For a VFlowSpeed issue, include the VFlowSpeed commit, operating system and build configuration, printer/nozzle and filament profile, the five supported speed-field values, filament MVS, layer height and relevant line widths, and a small G-code excerpt or preview observation where applicable. Include a minimal project when possible; a settings screenshot alone may not establish path geometry or other applied constraints.

Use the [VFlowSpeed issue tracker](https://github.com/Zoli1990/vflowspeed/issues) for VFlow-specific problems. For issues that also occur in unmodified Bambu Studio, consult the [upstream issue tracker](https://github.com/bambulab/BambuStudio/issues).

## Upstream project and license

VFlowSpeed is derived from [Bambu Studio](https://github.com/bambulab/BambuStudio), which is based on [PrusaSlicer](https://github.com/prusa3d/PrusaSlicer) by Prusa Research. PrusaSlicer derives from [Slic3r](https://github.com/Slic3r/Slic3r), originally created by Alessandro Ranellucci with contributions from the RepRap community.

This repository's source is distributed under the **GNU Affero General Public License, version 3 (AGPL-3.0)**. See [LICENSE](LICENSE) for the full text. Preserve original copyright and applicable third-party license notices. The optional networking plugin's terms are separate from this source license. This summary is not legal advice.
