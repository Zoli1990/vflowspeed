![image](https://user-images.githubusercontent.com/106916061/179006347-497d24c0-9bd6-45b7-8c49-d5cc8ecfe5d7.png)
# VFlowSpeed – Bambu Studio modification

VFlowSpeed is an independent, unofficial public beta based on Bambu Studio 2.9.1.70, maintained by Zoli1990. Its proposed release designation is `1.0.0-beta.1` for release planning only; the application's version metadata is unchanged. It adds volumetric-flow-based percentage input to selected print-speed settings while retaining absolute mm/s input. It is not affiliated with or endorsed by Bambu Lab.
Bambu Studio is a cutting-edge, feature-rich slicing software.  
It contains project-based workflows, systematically optimized slicing algorithms, and an easy-to-use graphic interface, bringing users an incredibly smooth printing experience.

VFlow prebuilt binaries are not published yet. When available, downloads will be listed on the [VFlow releases page](https://github.com/Zoli1990/vflowspeed/releases/). For official Bambu Studio releases, visit the [Bambu Lab releases page](https://github.com/bambulab/BambuStudio/releases/).

Bambu Studio is based on [PrusaSlicer](https://github.com/prusa3d/PrusaSlicer) by Prusa Research, which is from [Slic3r](https://github.com/Slic3r/Slic3r) by Alessandro Ranellucci and the RepRap community.

See the [wiki](https://github.com/bambulab/BambuStudio/wiki) and the [documentation directory](https://github.com/bambulab/BambuStudio/tree/master/doc) for more information.

# What are Bambu Studio's main features?
Key features are:
- Basic slicing features & GCode viewer
- Multiple plates management
- Remote control & monitoring
- Auto-arrange objects
- Auto-orient objects
- Hybrid/Tree/Normal support types, Customized support
- multi-material printing and rich painting tools
- multi-platform (Win/Mac/Linux) support
- Global/Object/Part level slicing parameters

Other major features are:
- Advanced cooling logic controlling fan speed and dynamic print speed
- Auto brim according to mechanical analysis
- Support arc path(G2/G3)
- Support STEP format
- Assembly & explosion view
- Flushing transition-filament into infill/object during filament change

# VFlowSpeed printing speeds

Project philosophy: **“More control, not more complexity.”**

VFlowSpeed addresses a common profile-maintenance problem: a process speed written only in `mm/s` does not adapt when the selected filament has a different volumetric-flow capability. In five existing speed fields, a value such as `70%` expresses a target relative to the active filament's configured **Max volumetric speed (MVS)**. A plain number such as `70` remains an absolute `70 mm/s` value.

The maintainer reports that the original motivation was easier PETG speed tuning without recalculating every feature's absolute speed for each filament.

MVS is the filament profile's configured upper volumetric-flow rate, in `mm³/s`. Reusing a percentage-based process profile across filaments lets each feature speed scale from that filament's MVS, instead of requiring a separate absolute speed profile for every material. MVS is not a promise that a printer can physically sustain that flow.

Percentage input is supported for:

- Outer wall
- Inner wall
- Sparse infill
- Internal solid infill
- Top surface

For each path, the slicer converts volumetric flow to linear speed using that path's extrusion geometry. For a non-bridge rounded-rectangle path, the implementation uses its actual line width and layer height; adaptive layer heights therefore produce path-specific `mm/s` values. Active-filament selection supplies that filament's MVS and extrusion flow ratio. The emitted G-code's E amount reflects the flow ratio, so an analyzer measuring filament-volume flow should account for it exactly once.

Example: with MVS `10 mm³/s` and `filament_flow_ratio = 0.98`, the expected commanded filament-volume flow is `6.86 mm³/s` at `70%`, or `9.80 mm³/s` at `100%`. With MVS `20 mm³/s`, the corresponding values are `13.72 mm³/s` and `19.60 mm³/s`. These are calculation targets, not guaranteed physical print rates. A percentage above `100%` does not bypass the MVS cap.

For example, a process profile can use `Outer wall = 70%` and the other four supported fields at `100%`. Selecting a filament with a different MVS changes the volumetric reference while leaving that process profile reusable. If a fixed linear speed is desired, enter it without `%`, such as `50` for `50 mm/s`.

Existing absolute `mm/s` settings remain available. Existing speed, flow, cooling, overhang, acceleration, and process constraints can lower the final G-code feedrate. First-layer wall speed and first-layer infill speed are separate absolute overrides in the current implementation.

## Validation and release maturity

VFlowSpeed is an **independent public beta**, not a production-ready or universally compatible slicer. Source-level behavior and a Windows incremental Release build have been checked. The standalone validator's synthetic self-tests pass, and six original G-code files were verified against their SHA-256 manifest. Layer-cooling slowdown is the strongly supported explanation for the under-target group in one adaptive test file, although each segment's slowdown cannot be proven individually from the final G-code. Arc coverage is excluded from the standalone validator. Physical printing, firmware behavior, broader printer compatibility, and additional edge cases remain future beta-testing objectives.

See the [implementation notes](docs/vflowspeed/IMPLEMENTATION.md), [validation methodology and results](docs/vflowspeed/VALIDATION.md), [test cases](docs/vflowspeed/TEST_CASES.md), [limitations](docs/vflowspeed/LIMITATIONS.md), [development history](docs/vflowspeed/DEVELOPMENT_HISTORY.md), and [standalone G-code validator](tests/vflowspeed/README.md). Historical build, runtime, network-plugin, and open-test status is also recorded in [DEVELOPMENT_STATUS.md](DEVELOPMENT_STATUS.md).

# How to compile

The VFlow-specific changes have been built on Windows 64-bit. macOS and Linux builds for this VFlow modification have not yet been verified.

The following build guides are maintained by the upstream Bambu Studio project:
- Windows 64-bit, [Compile Guide](https://github.com/bambulab/BambuStudio/wiki/Windows-Compile-Guide)
- Mac 64-bit, [Compile Guide](https://github.com/bambulab/BambuStudio/wiki/Mac-Compile-Guide)
- Linux, [Compile Guide](https://github.com/bambulab/BambuStudio/wiki/Linux-Compile-Guide)

For official Bambu Studio binaries, see the [upstream releases page](https://github.com/bambulab/BambuStudio/releases).
# Report issue
For VFlow-specific bugs and feature requests, use the [VFlow issue tracker](https://github.com/Zoli1990/vflowspeed/issues). For issues affecting unmodified Bambu Studio, check the [upstream Bambu Studio issue tracker](https://github.com/bambulab/BambuStudio/issues).

# License

This repository distributes the VFlow-modified Bambu Studio source under the GNU Affero General Public License, version 3 (AGPL-3.0). The VFlow-specific modifications in this repository are covered by the same license. See the [LICENSE](LICENSE) file for the full license text.

Bambu Studio is based on [PrusaSlicer](https://github.com/prusa3d/PrusaSlicer) by Prusa Research. PrusaSlicer is based on [Slic3r](https://github.com/Slic3r/Slic3r), originally created by Alessandro Ranellucci with contributions from the RepRap community. Original copyright notices and applicable third-party licenses must be retained.

The AGPL-3.0 contains conditions concerning modified versions, distribution and certain forms of network use. The exact obligations depend on the circumstances; this summary does not replace the full license text.

The optional Bambu networking plugin relies on non-free libraries and is not included in this repository. Its installation and redistribution are separate from this source-code license and subject to the applicable Bambu Lab and third-party terms. Do not assume it can be bundled with VFlow releases.
