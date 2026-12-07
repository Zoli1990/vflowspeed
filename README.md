![image](https://user-images.githubusercontent.com/106916061/179006347-497d24c0-9bd6-45b7-8c49-d5cc8ecfe5d7.png)
# VFlow – Bambu Studio modification

VFlow is an unofficial modification of Bambu Studio 2.9.1.70, maintained in this repository by Zoli1990. It adds volumetric-flow-based percentage input to selected print-speed settings while retaining the original absolute mm/s input. This project is independent and is not affiliated with or endorsed by Bambu Lab.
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

# VFlow printing speed

VFlow adds volumetric-flow-based speed input to five existing print-speed settings. The user can continue entering an absolute speed in mm/s or enter a percentage of the selected filament's `Max volumetric speed` directly in the same field.

## How to enter a speed

- `50` means an absolute print speed of `50 mm/s`.
- `50%` means a target flow equal to 50% of the selected filament's `Max volumetric speed`.
- `100%` targets the filament's full configured maximum volumetric flow.

The percentage is converted to a linear print speed (`mm/s`) using the actual extrusion cross-section of each toolpath, including its line width and layer height. The same percentage can therefore produce different linear speeds for paths with different cross-sections.

For example, with a filament `Max volumetric speed` of `10 mm³/s`, a `50%` setting targets `5 mm³/s`. The slicer calculates the corresponding `mm/s` speed from each path's actual cross-section.

## Filament Max volumetric speed

The filament's `Max volumetric speed` now has two related roles:

1. It is the reference value for percentage-based print speeds. For example, `50%` targets half of this value.
2. It remains the upper volumetric-flow limit for both percentage-based and absolute `mm/s` speed settings.

There is no separate `Target VFlow` filament setting. To speed up or slow down a percentage-based print profile for a different filament, adjust the filament's `Max volumetric speed` value instead of recalculating every feature speed.

## Supported speed settings

VFlow percentage input is currently supported by these existing settings in the Speed category/tab:

- Inner wall
- Outer wall
- Sparse infill
- Internal solid infill
- Top surface

Other speed settings remain unchanged and continue to use their existing input behavior.

## Interaction with cooling and other speed limits

VFlow determines the nominal speed needed to reach the requested volumetric flow. It does not override other slicer limits. Maximum print speed, acceleration, overhang rules, minimum layer-time cooling slowdowns and other existing constraints can reduce the final speed written to G-code. The filament's maximum volumetric speed also remains a hard upper flow limit; percentages above `100%` do not currently bypass it.

The generated G-code should be used to verify the final speed and flow on a specific model, because cooling and geometry-dependent constraints can change the actual motion speed.

# Development status

The latest development notes, verified results, known limitations and next test steps are maintained in [DEVELOPMENT_STATUS.md](DEVELOPMENT_STATUS.md).

**Status as of 2026-12-07:**
- The Network Plugin metadata request, automatic ZIP download and normal installation were successfully tested on 2026-12-06 using the Product API environment.
- The earlier HTTP 403 was traced to the internal build using the PRE environment; the same build succeeded after switching to Product.
- The Product host default for a fresh internal-build configuration is not yet fixed.
- The installer/packaging flow, clean-install validation, full network account features and complete VFlow/G-code/physical-print validation remain pending.
- VFlow-specific macOS and Linux builds have not yet been verified.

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
