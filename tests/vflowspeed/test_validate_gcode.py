"""Focused synthetic tests for the standalone VFlow G-code verifier."""

import math
import contextlib
import hashlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from validate_gcode import Analyzer, geometric_area, main


def analyze_text(text):
    with tempfile.TemporaryDirectory(prefix="vflow-validator-test-") as temp:
        path = Path(temp) / "synthetic.gcode"
        path.write_text(text, encoding="utf-8", newline="\n")
        return Analyzer().parse(path)


def header(two_tools=False, speed="100%", flow_ratio="0.98,0.98"):
    diameter = "1.75,1.75" if two_tools else "1.75"
    mvs = "10,20" if two_tools else "10"
    speeds = f"{speed},{speed}" if two_tools else speed
    return "\n".join((
        f"; filament_diameter = {diameter}",
        f"; filament_max_volumetric_speed = {mvs}",
        f"; filament_flow_ratio = {flow_ratio if two_tools else flow_ratio.split(',')[0]}",
        f"; outer_wall_speed = {speeds}",
        "; inner_wall_speed = 100%", "; sparse_infill_speed = 100%",
        "; internal_solid_infill_speed = 100%", "; top_surface_speed = 100%",
        "; initial_layer_speed = 12", "; initial_layer_infill_speed = 8",
    ))


def extrusion_line(q, length=10.0, speed=None, width=0.4, height=0.2, ratio=0.98):
    area = geometric_area(width, height)
    if speed is None:
        speed = q / area
    filament_area = math.pi * 1.75**2 / 4.0
    e = q * length / (filament_area * speed)
    return (f";_WIDTH:{width:.6f}\n;_HEIGHT:{height:.6f}\n"
            f"G1 X{length:.6f} Y0 Z0.200000 E{e:.8f} F{speed * 60:.5f}")


def two_layer_body(q, tool=1):
    return """G28
G90
M82
G92 X0 Y0 Z0.2 E0
;LAYER_CHANGE
;LAYER_CHANGE
;TYPE:Outer wall
M620 S0A
T{tool}
{line}
""".format(tool=tool, line=extrusion_line(q))


class ValidatorTests(unittest.TestCase):
    def test_percentage_target_uses_active_filament_and_flow_ratio(self):
        # Tool 1 uses MVS 20 and flow ratio 0.98: 100% nominally yields 19.6 mm3/s.
        report = analyze_text(header(two_tools=True) + "\n" + two_layer_body(19.6))
        segment = report["segments"][0]
        self.assertEqual(segment["tool"], 1)
        self.assertEqual(segment["status"], "consistent_with_numerical_rounding")
        self.assertAlmostEqual(segment["target"], 19.6)
        self.assertEqual(report["counts"]["special_bambu_firmware_tool_commands"], 1)
        self.assertEqual(report["counts"]["logical_tool_changes"], 1)

    def test_percentage_above_100_is_capped_at_mvs(self):
        text = header(speed="150%") + "\n" + two_layer_body(9.8, tool=0)
        report = analyze_text(text)
        self.assertAlmostEqual(report["segments"][0]["target"], 9.8)
        self.assertEqual(report["segments"][0]["status"], "consistent_with_numerical_rounding")

    def test_expected_70_percent_targets_include_filament_flow_ratio(self):
        report = analyze_text(header(two_tools=True, speed="70%") + "\n" + two_layer_body(13.72))
        segment = report["segments"][0]
        self.assertAlmostEqual(segment["target"], 13.72)
        self.assertEqual(segment["status"], "consistent_with_numerical_rounding")

    def test_absolute_e_coordinates_are_tracked_per_logical_tool(self):
        text = header(two_tools=True, speed="100") + """
G28
G90
M82
G92 X0 Y0 Z0.2 E0
T0
;LAYER_CHANGE
;TYPE:Outer wall
;_WIDTH:0.4
;_HEIGHT:0.2
G1 X1 Y0 Z0.2 E1 F600
T1
G92 E0
G1 X2 Y0 E2
T0
G1 X3 Y0 E1.5
"""
        segments = analyze_text(text)["segments"]
        self.assertEqual([s["tool"] for s in segments], [0, 1, 0])
        self.assertEqual([s["extrusion_mm"] for s in segments], [1.0, 2.0, 0.5])

    def test_first_layer_wall_and_bottom_surface_use_distinct_absolute_overrides(self):
        text = header() + """
G28
G90
M82
G92 X0 Y0 Z0.2 E0
;LAYER_CHANGE
;TYPE:Outer wall
;_WIDTH:0.4
;_HEIGHT:0.2
G1 X10 Y0 Z0.2 E1 F720
G92 X0 Y0 Z0.2 E0
;TYPE:Bottom surface
G1 X10 Y0 Z0.2 E1 F480
"""
        report = analyze_text(text)
        wall, infill = report["segments"]
        self.assertEqual(wall["target_kind"], "absolute")
        self.assertEqual(wall["target"], 12)
        self.assertEqual(wall["speed_mm_s"], 12)
        self.assertEqual(infill["target"], 8)
        self.assertEqual(infill["speed_mm_s"], 8)

    def test_modal_xyz_e_modes_and_g92_resets(self):
        text = header() + """
G28
G90
M83
G92 X0 Y0 Z0.2 E0
;LAYER_CHANGE
;TYPE:Outer wall
;_WIDTH:0.4
;_HEIGHT:0.2
G1 X3 Y4 Z0.2 E0.5 F600
G91
G1 X3 Y4 E0.2
G92 X0 Y0 E0
G1 X0 Y5 E0.1
G90
M82
G92 X0 Y0 Z0.2 E0
G1 X10 Y0 Z0.2 E1 F600
G92 E0
G1 X12 Y0 E0.2
"""
        segments = analyze_text(text)["segments"]
        self.assertEqual([round(s["length_mm"], 6) for s in segments], [5, 5, 5, 10, 2])
        self.assertEqual([s["extrusion_mm"] for s in segments], [0.5, 0.2, 0.1, 1.0, 0.2])

    def test_partial_g28_homes_only_requested_axes(self):
        text = header() + """
G28 X
G90
M83
G92 E0
;LAYER_CHANGE
;TYPE:Outer wall
;_WIDTH:0.4
;_HEIGHT:0.2
G1 Y10 E1 F600
"""
        report = analyze_text(text)
        self.assertEqual(report["segments"], [])
        self.assertEqual(report["counts"]["excluded_by_reason"]["absolute_coordinate_origin_unestablished"], 1)

    def test_bambu_feature_comment_is_recognized(self):
        text = header() + """
G28
G90
M83
G92 X0 Y0 Z0.2
;LAYER_CHANGE
; FEATURE: Outer wall
;_WIDTH:0.4
;_HEIGHT:0.2
G1 X10 Y0 E0.5 F600
"""
        report = analyze_text(text)
        self.assertEqual(len(report["segments"]), 1)
        self.assertEqual(report["segments"][0]["feature"], "Outer wall")

    def test_bambu_one_based_layer_number_maps_to_first_layer(self):
        text = header() + """
G28
G90
M83
G92 X0 Y0 Z0.2
; CHANGE_LAYER
; layer num/total_layer_count: 1/2
; FEATURE: Outer wall
;_WIDTH:0.4
;_HEIGHT:0.2
G1 X10 Y0 E0.5 F720
"""
        segment = analyze_text(text)["segments"][0]
        self.assertEqual(segment["layer"], 0)
        self.assertEqual(segment["target"], 12)
        self.assertEqual(segment["speed_mm_s"], 12)

    def test_machine_axis_velocity_projections(self):
        text = header() + """
G28
G91
M83
;LAYER_CHANGE
;TYPE:Outer wall
;_WIDTH:0.4
;_HEIGHT:0.2
G1 X3 Y4 Z0 E0.5 F600
"""
        segment = analyze_text(text)["segments"][0]
        self.assertAlmostEqual(segment["length_mm"], 5)
        self.assertAlmostEqual(segment["speed_mm_s"], 10)
        self.assertAlmostEqual(segment["vx_mm_s"], 6)
        self.assertAlmostEqual(segment["vy_mm_s"], 8)

    def test_rounding_interval_is_derived_and_contains_expected_target(self):
        report = analyze_text(header() + "\n" + two_layer_body(9.8, tool=0))
        segment = report["segments"][0]
        self.assertLess(segment["flow_low_mm3_s"], segment["flow_mm3_s"])
        self.assertGreater(segment["flow_high_mm3_s"], segment["flow_mm3_s"])
        self.assertLessEqual(segment["flow_low_mm3_s"], 9.8)
        self.assertGreaterEqual(segment["flow_high_mm3_s"], 9.8)
        self.assertEqual(segment["status"], "consistent_with_numerical_rounding")

    def test_deliberately_high_and_low_flows_are_not_automatically_passed(self):
        above = analyze_text(header() + "\n" + two_layer_body(14.0, tool=0))["segments"][0]
        below = analyze_text(header() + "\n" + two_layer_body(4.0, tool=0))["segments"][0]
        self.assertEqual(above["status"], "above_target_beyond_numerical_uncertainty")
        self.assertEqual(below["status"], "below_target_unknown_reason")

    def test_absolute_speed_below_target_can_be_verified_as_mvs_limited(self):
        text = header(speed="100") + "\n" + two_layer_body(9.8, tool=0)
        # Widen the path cross-section so MVS caps the nominal 100 mm/s command.
        line = extrusion_line(9.8, speed=10.0, width=1.0, height=0.5)
        text = text.replace(extrusion_line(9.8), line)
        segment = analyze_text(text)["segments"][0]
        self.assertLess(segment["speed_mm_s"], 100)
        self.assertEqual(segment["status"], "below_target_with_verified_mvs_constraint")

    def test_arcs_are_counted_and_excluded(self):
        text = header() + """
G28
G90
M82
G92 X0 Y0 Z0 E0
;LAYER_CHANGE
;TYPE:Outer wall
G2 X1 Y0 I0.5 J0 E1 F600
"""
        report = analyze_text(text)
        self.assertEqual(report["counts"]["positive_extrusion_movements"], 1)
        self.assertEqual(report["counts"]["excluded_by_reason"]["extrusion_arc_geometry_unsupported"], 1)
        self.assertEqual(report["summary"]["status"], "UNCERTAIN")

    def test_missing_or_invalid_metadata_is_uncertain(self):
        text = "; filament_max_volumetric_speed = 10\n; outer_wall_speed = 100%\nG28\nG92 X0 Y0 Z0.2 E0\nM83\n;TYPE:Outer wall\nG1 X10 E1 F600\n"
        report = analyze_text(text)
        self.assertEqual(report["summary"]["status"], "UNCERTAIN")
        self.assertGreater(report["counts"]["excluded_by_reason"]["filament_metadata_missing_or_invalid"], 0)

    def test_bambu_special_tool_commands_preserve_filament_and_e_state(self):
        text = header(two_tools=True) + """
G28
G90
M82
G92 X0 Y0 Z0.2 E0
T0
;LAYER_CHANGE
;TYPE:Outer wall
;_WIDTH:0.4
;_HEIGHT:0.2
G1 X1 Y0 E1 F600
T1
G92 E0
G1 X2 Y0 E0.5
T255
G1 X3 Y0 E1
T1000
G1 X4 Y0 E1.5
T1100
G1 X5 Y0 E2
"""
        report = analyze_text(text)
        self.assertEqual([s["tool"] for s in report["segments"]], [0, 1, 1, 1, 1])
        self.assertEqual([s["extrusion_mm"] for s in report["segments"]], [1.0, 0.5, 0.5, 0.5, 0.5])
        self.assertEqual(report["counts"]["logical_tool_changes"], 2)
        self.assertEqual(report["counts"]["special_bambu_firmware_tool_commands"], 3)
        self.assertNotIn("tool_index_outside_filament_metadata", report["counts"]["excluded_by_reason"])

    def test_other_out_of_range_tool_indices_are_not_silently_ignored(self):
        text = header(two_tools=True) + """
G28
G90
M82
G92 X0 Y0 Z0.2 E0
T1
G92 E0
;LAYER_CHANGE
;TYPE:Outer wall
;_WIDTH:0.4
;_HEIGHT:0.2
G1 X1 Y0 E0.5 F600
T2
G1 X2 Y0 E1
T999
G1 X3 Y0 E1.5
"""
        report = analyze_text(text)
        self.assertEqual([s["tool"] for s in report["segments"]], [1, 1, 1])
        self.assertEqual([s["extrusion_mm"] for s in report["segments"]], [0.5, 0.5, 0.5])
        self.assertEqual(report["counts"]["special_or_unmapped_tool_commands"], 2)
        self.assertEqual(report["counts"]["excluded_by_reason"]["tool_index_outside_filament_metadata"], 2)
        self.assertEqual(report["summary"]["status"], "UNCERTAIN")

    def test_cli_writes_json_with_input_hash_and_returns_pass(self):
        text = header(two_tools=True) + "\n" + two_layer_body(19.6)
        with tempfile.TemporaryDirectory(prefix="vflow-cli-test-") as temp:
            source = Path(temp) / "input.gcode"
            output = Path(temp) / "report.json"
            source.write_text(text, encoding="utf-8", newline="\n")
            stdout = io.StringIO()
            stderr = io.StringIO()
            with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
                exit_code = main([str(source), "--json-out", str(output)])
            report = json.loads(output.read_text(encoding="utf-8"))
            self.assertEqual(exit_code, 0)
            self.assertEqual(report["input"]["sha256"], hashlib.sha256(source.read_bytes()).hexdigest())
            self.assertEqual(report["summary"]["status"], "PASS")


if __name__ == "__main__":
    unittest.main()
