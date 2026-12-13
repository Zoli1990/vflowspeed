#!/usr/bin/env python3
"""Independent, standard-library VFlow G-code verifier.

This tool measures commanded filament flow from serialized G-code. It does not
call or link against the slicer implementation. See README.md for assumptions,
scope, status meanings, and known limits.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import sys
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Iterable

VERSION = "1.0.0"
SPECIAL_BAMBU_TOOL_COMMANDS = {255, 1000, 1100}
FEATURES = {
    "outer_wall_speed": ("outer wall", "external perimeter", "outer perimeter"),
    "inner_wall_speed": ("inner wall", "perimeter", "inner perimeter"),
    "sparse_infill_speed": ("sparse infill", "internal infill"),
    "internal_solid_infill_speed": ("internal solid infill", "solid infill"),
    "top_surface_speed": ("top surface", "top solid infill", "top skin"),
}
NUMBER = r"[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?"
WORD_RE = re.compile(rf"([A-Za-z])\s*({NUMBER})")
COMMAND_RE = re.compile(r"^\s*(?:N\d+\s*)?([GMTgmt])\s*(\d+)")
META_RE = re.compile(r"^\s*([A-Za-z][A-Za-z0-9_.-]*)\s*=\s*(.*?)\s*$")
FLOAT_RE = re.compile(NUMBER)
REPORT_METADATA_KEYS = {
    "filament_diameter", "filament_max_volumetric_speed", "filament_flow_ratio",
    "filament_adaptive_volumetric_speed", "volumetric_speed_coefficients",
    "outer_wall_speed", "inner_wall_speed", "sparse_infill_speed",
    "internal_solid_infill_speed", "top_surface_speed", "initial_layer_speed",
    "initial_layer_infill_speed", "print_flow_ratio", "initial_layer_flow_ratio",
    "top_solid_infill_flow_ratio", "initial_layer_print_height", "layer_height",
}


class ValidationError(Exception):
    """Invalid or insufficient input for a meaningful analysis."""


def decimal_quantum(token: str) -> float:
    """Smallest written decimal step represented by a G-code number token."""
    value = token.lower().split("e", 1)
    mantissa = value[0]
    exponent = int(value[1]) if len(value) == 2 else 0
    decimals = len(mantissa.partition(".")[2])
    return 10.0 ** (exponent - decimals)


def written_uncertainty(token: str) -> float:
    value = float(token)
    # Exact zero coordinates are commonly emitted without decimal places and
    # denote the origin explicitly, rather than a rounded non-zero endpoint.
    return 0.0 if value == 0.0 else decimal_quantum(token) / 2.0


def values(raw: str) -> list[str]:
    return [part.strip().strip('"') for part in re.split(r"[,;]", raw) if part.strip()]


def number(raw: str | None) -> float | None:
    if raw is None:
        return None
    match = re.fullmatch(rf"\s*({NUMBER})\s*(?:mm/s|mm/min|mm3/s|mm\^3/s)?\s*", raw, re.I)
    if not match:
        return None
    result = float(match.group(1))
    return result if math.isfinite(result) else None


def number_list(metadata: dict[str, str], key: str) -> list[float]:
    raw = metadata.get(key)
    if raw is None:
        return []
    result: list[float] = []
    for item in values(raw):
        parsed = number(item)
        if parsed is None:
            return []
        result.append(parsed)
    return result


def value_for(items: list[float], tool: int | None) -> float | None:
    if not items:
        return None
    if len(items) == 1:
        return items[0]
    if tool is None or tool < 0 or tool >= len(items):
        return None
    return items[tool]


def raw_value_for(metadata: dict[str, str], key: str, tool: int | None) -> str | None:
    raw = metadata.get(key)
    if raw is None:
        return None
    items = values(raw)
    if len(items) == 1:
        return items[0]
    # Speed options are nozzle-indexed in the slicer, not filament-indexed.
    # Without the layer-specific nozzle resolver, only identical values are safe.
    if all(item == items[0] for item in items[1:]):
        return items[0]
    return None


def setting(raw: str | None) -> tuple[float, bool] | None:
    if raw is None:
        return None
    match = re.fullmatch(rf"\s*({NUMBER})\s*(%)?\s*", raw)
    if not match:
        return None
    result = float(match.group(1))
    if not math.isfinite(result):
        return None
    return result, bool(match.group(2))


def feature_for(label: str) -> str | None:
    normalized = re.sub(r"[^a-z0-9 ]+", " ", label.lower()).strip()
    if normalized in ("bottom surface", "bottom solid surface"):
        return "bottom_surface"
    for key, aliases in FEATURES.items():
        if any(normalized == alias or normalized.startswith(alias + " ") for alias in aliases):
            return key
    return None


def geometric_area(width: float | None, height: float | None) -> float | None:
    """Bambu/Prusa rounded-rectangle extrusion area; bridge paths are excluded."""
    if width is None or height is None or width <= 0 or height <= 0:
        return None
    return height * (width - height * (1.0 - math.pi / 4.0))


def adaptive_mvs(metadata: dict[str, str], tool: int | None, mvs: float,
                 width: float | None, height: float | None) -> tuple[float | None, str | None]:
    flags = values(metadata.get("filament_adaptive_volumetric_speed", ""))
    active = len(flags) == 1 and flags[0].lower() in ("1", "true", "yes")
    if len(flags) > 1 and tool is not None and tool < len(flags):
        active = flags[tool].lower() in ("1", "true", "yes")
    if not active:
        return mvs, None
    if width is None or height is None:
        return None, "adaptive MVS enabled but path width/height is unavailable"
    # ConfigOptionStrings is emitted as a space-separated polynomial. Accept
    # either one six-term polynomial or six terms per configured filament.
    coeff_raw = metadata.get("volumetric_speed_coefficients", "")
    coeffs = [float(v) for v in FLOAT_RE.findall(coeff_raw)]
    count = max(1, len(number_list(metadata, "filament_diameter")))
    if len(coeffs) == 6 * count and count > 1 and tool is not None:
        coeffs = coeffs[tool * 6:(tool + 1) * 6]
    if len(coeffs) != 6:
        return None, "adaptive MVS enabled but six polynomial coefficients are unavailable"
    if all(v == 0 for v in coeffs):
        return mvs, None
    x, y = height, width
    fitted = (coeffs[0] * x * x + coeffs[1] * y * y + coeffs[2] * x * y
              + coeffs[3] * x + coeffs[4] * y + coeffs[5])
    if not math.isfinite(fitted) or fitted <= 0:
        return None, "adaptive MVS polynomial produced a non-positive value"
    return min(mvs, fitted), None


@dataclass
class Segment:
    line: int
    layer: int | None
    feature: str
    tool: int | None
    length_mm: float
    extrusion_mm: float
    feed_mm_min: float
    speed_mm_s: float
    flow_mm3_s: float
    flow_low_mm3_s: float
    flow_high_mm3_s: float
    target_kind: str | None
    target: float | None
    target_unit: str | None
    status: str
    vx_mm_s: float
    vy_mm_s: float
    vz_mm_s: float
    reason: str | None = None


class Analyzer:
    def __init__(self) -> None:
        self.metadata: dict[str, str] = {}
        self.hash = hashlib.sha256()
        self.state = {axis: 0.0 for axis in "XYZE"}
        self.state_unc = {axis: 0.0 for axis in "XYZE"}
        self.known = {axis: False for axis in "XYZE"}
        self.e_by_tool: dict[int | None, tuple[float, float, bool]] = {}
        self.pending_e_state: tuple[float, float, bool] | None = None
        self.absolute_xyz = True
        self.absolute_e = True
        self.unit_scale = 1.0
        self.feed_mm_min: float | None = None
        self.feed_unc: float | None = None
        self.tool: int | None = None
        self.feature: str | None = None
        self.layer: int | None = None
        self.width: float | None = None
        self.height: float | None = None
        self.volumetric_e_mode = False
        self.counts: Counter[str] = Counter()
        self.excluded: Counter[str] = Counter()
        self.segments: list[Segment] = []
        self.lines = 0

    def _comment(self, comment: str) -> None:
        match = META_RE.match(comment)
        if match:
            self.metadata[match.group(1).lower()] = match.group(2).strip()
        upper = comment.strip().upper()
        if "LAYER_CHANGE" in upper or "CHANGE_LAYER" in upper:
            self.layer = 0 if self.layer is None else self.layer + 1
        layer_match = re.search(r"\bLAYER\s+NUM(?:/TOTAL_LAYER_COUNT)?\s*[:=]\s*(\d+)", upper)
        if layer_match:
            # Bambu's `layer num/total_layer_count` is one-based; map layer 1
            # to zero so first-layer overrides apply to the actual first layer.
            self.layer = max(0, int(layer_match.group(1)) - 1)
        role = re.search(r"(?:TYPE|FEATURE|_EXTRUSION_ROLE)\s*:\s*(.+)", comment, re.I)
        if role:
            self.feature = role.group(1).strip()
        width = re.search(r"(?:_WIDTH|LINE_WIDTH|WIDTH)\s*:\s*([+-]?[\d.]+)", comment, re.I)
        if width:
            self.width = float(width.group(1))
        height = re.search(r"(?:_HEIGHT|LAYER_HEIGHT|HEIGHT)\s*:\s*([+-]?[\d.]+)", comment, re.I)
        if height:
            self.height = float(height.group(1))

    def _tool_count(self) -> int:
        lengths = [len(number_list(self.metadata, key)) for key in
                   ("filament_diameter", "filament_max_volumetric_speed", "filament_flow_ratio")]
        return max(lengths, default=0)

    def _select_or_classify_tool(self, selected: int) -> None:
        """Apply a real Tn selection or account for a special/unknown T command."""
        if selected in SPECIAL_BAMBU_TOOL_COMMANDS:
            self.counts["special_bambu_firmware_tool_commands"] += 1
            return
        if selected >= self._tool_count():
            self.counts["special_or_unmapped_tool_commands"] += 1
            self.excluded["tool_index_outside_filament_metadata"] += 1
            return

        current_e = (self.state["E"], self.state_unc["E"], self.known["E"])
        if self.tool is not None:
            self.e_by_tool[self.tool] = current_e
        elif current_e[2]:
            self.pending_e_state = current_e
        self.tool = selected
        restored = self.e_by_tool.get(selected)
        if restored is None and self.pending_e_state is not None:
            restored = self.pending_e_state
            self.pending_e_state = None
        if restored is None:
            restored = (0.0, 0.0, False)
        self.state["E"], self.state_unc["E"], self.known["E"] = restored
        self.counts["logical_tool_changes"] += 1

    def _metadata_value(self, key: str, tool: int | None) -> float | None:
        return value_for(number_list(self.metadata, key), tool)

    def _target(self, feature_key: str, layer: int | None, tool: int | None,
                area: float | None, mvs: float | None, ratio: float | None) -> tuple[str | None, float | None, str | None, str | None]:
        if layer == 0:
            first_key = "initial_layer_infill_speed" if feature_key == "bottom_surface" else "initial_layer_speed"
            raw = raw_value_for(self.metadata, first_key, tool)
            if raw is not None:
                parsed = setting(raw)
                if parsed and not parsed[1]:
                    if parsed[0] <= 1e-6 and mvs is not None and ratio is not None:
                        return "auto_mvs", mvs * ratio, "mm3/s", None
                    return "absolute", parsed[0], "mm/s", None
                return None, None, None, f"unsupported first-layer setting: {raw!r}"
            if first_key in self.metadata and len(values(self.metadata[first_key])) > 1:
                return None, None, None, f"{first_key} has differing nozzle-indexed values; layer-specific nozzle mapping is unavailable"
        config_key = "internal_solid_infill_speed" if feature_key == "bottom_surface" else feature_key
        raw_setting = raw_value_for(self.metadata, config_key, tool)
        if raw_setting is None and config_key in self.metadata and len(values(self.metadata[config_key])) > 1:
            return None, None, None, f"{config_key} has differing nozzle-indexed values; layer-specific nozzle mapping is unavailable"
        parsed = setting(raw_setting)
        if parsed is None:
            return None, None, None, f"missing or invalid {config_key} metadata"
        value, is_percent = parsed
        if is_percent:
            if mvs is None or ratio is None:
                return "percentage", None, "mm3/s", "MVS or filament flow ratio unavailable"
            percentage = 1.0 if value <= 1e-6 else min(value / 100.0, 1.0)
            flow = percentage * mvs * ratio
            return "percentage", flow, "mm3/s", None
        if value <= 1e-6 and mvs is not None and ratio is not None:
            return "auto_mvs", mvs * ratio, "mm3/s", None
        return "absolute", value, "mm/s", None

    def _move(self, cmd: str, params: dict[str, tuple[float, str]], line_no: int) -> None:
        axes = "XYZ"
        deltas: dict[str, float] = {}
        delta_unc: dict[str, float] = {}
        unknown_position_origin = False
        for axis in axes:
            if axis not in params:
                deltas[axis] = 0.0
                delta_unc[axis] = 0.0
                continue
            value, token = params[axis]
            value *= self.unit_scale
            uncertainty = written_uncertainty(token) * self.unit_scale
            if self.absolute_xyz:
                if not self.known[axis]:
                    unknown_position_origin = True
                    deltas[axis] = value
                    delta_unc[axis] = uncertainty
                else:
                    deltas[axis] = value - self.state[axis]
                    delta_unc[axis] = uncertainty + self.state_unc[axis]
                self.state[axis] = value
                self.state_unc[axis] = uncertainty
            else:
                deltas[axis] = value
                delta_unc[axis] = uncertainty
                self.state[axis] += value
                self.state_unc[axis] += uncertainty
            self.known[axis] = True

        e_delta = 0.0
        e_unc = 0.0
        if "E" in params:
            value, token = params["E"]
            value *= self.unit_scale
            uncertainty = written_uncertainty(token) * self.unit_scale
            if self.absolute_e:
                if not self.known["E"]:
                    unknown_position_origin = True
                e_delta = value - self.state["E"] if self.known["E"] else value
                e_unc = uncertainty + (self.state_unc["E"] if self.known["E"] else 0.0)
                self.state["E"] = value
                self.state_unc["E"] = uncertainty
            else:
                e_delta = value
                e_unc = uncertainty
                self.state["E"] += value
                self.state_unc["E"] += uncertainty
            self.known["E"] = True
        if "F" in params:
            value, token = params["F"]
            self.feed_mm_min = value * self.unit_scale
            self.feed_unc = written_uncertainty(token) * self.unit_scale
        if e_delta <= 0:
            if any(axis in params for axis in "XYZ"):
                reason = "retraction_or_unretraction_move" if e_delta < 0 else "travel_or_non_extrusion_move"
                self.excluded[reason] += 1
                self.counts["non_positive_extrusion_movements"] += 1
            return
        self.counts["positive_extrusion_movements"] += 1
        if self.volumetric_e_mode:
            self.excluded["volumetric_extrusion_mode_unsupported"] += 1
            return
        if cmd in ("G2", "G3"):
            self.excluded["extrusion_arc_geometry_unsupported"] += 1
            return
        if cmd not in ("G0", "G1"):
            self.excluded["unsupported_motion_command"] += 1
            return
        if unknown_position_origin:
            self.excluded["absolute_coordinate_origin_unestablished"] += 1
            return
        if self.feature is None or feature_for(self.feature) is None:
            self.excluded["feature_not_in_vflow_scope"] += 1
            return
        key = feature_for(self.feature)
        if self.tool is None and self._tool_count() == 1:
            self.tool = 0
        if self.tool is None:
            self.excluded["active_filament_tool_unknown"] += 1
            return
        d = self._metadata_value("filament_diameter", self.tool)
        flow_ratio = self._metadata_value("filament_flow_ratio", self.tool)
        mvs = self._metadata_value("filament_max_volumetric_speed", self.tool)
        if d is None or d <= 0 or flow_ratio is None or flow_ratio <= 0 or mvs is None or mvs <= 0:
            self.excluded["filament_metadata_missing_or_invalid"] += 1
            return
        mvs, adaptive_error = adaptive_mvs(self.metadata, self.tool, mvs or 0.0, self.width, self.height)
        dx, dy, dz = (deltas[a] for a in axes)
        length = math.sqrt(dx * dx + dy * dy + dz * dz)
        length_unc = math.sqrt(sum(delta_unc[a] ** 2 for a in axes))
        if length <= 0 or self.feed_mm_min is None or self.feed_mm_min <= 0:
            self.excluded["zero_length_or_missing_feedrate"] += 1
            return
        speed = self.feed_mm_min / 60.0
        area = math.pi * d * d / 4.0
        q = area * e_delta * speed / length
        # Filament diameter is an explicit configuration value, not a rounded
        # motion coordinate; treat the parsed configuration value as exact.
        area_low = area_high = area
        feed_unc = (self.feed_unc or 0.0) / 60.0
        length_low = max(1e-15, length - length_unc)
        q_low = area_low * max(0.0, e_delta - e_unc) * max(0.0, speed - feed_unc) / (length + length_unc)
        q_high = area_high * (e_delta + e_unc) * (speed + feed_unc) / length_low
        if adaptive_error:
            target_kind, target, target_unit, reason = None, None, None, adaptive_error
        else:
            target_kind, target, target_unit, reason = self._target(key, self.layer, self.tool, area, mvs, flow_ratio)
        status = "unsupported_or_excluded"
        if target is not None and target_unit == "mm3/s":
            if abs(q - target) <= 1e-12:
                status = "target_reached"
            elif q_low <= target <= q_high:
                status = "consistent_with_numerical_rounding"
            elif q_low > target:
                status = "above_target_beyond_numerical_uncertainty"
            else:
                status = "below_target_unknown_reason"
        elif target is not None and target_unit == "mm/s":
            speed_low = max(0.0, self.feed_mm_min - (self.feed_unc or 0.0)) / 60.0
            speed_high = (self.feed_mm_min + (self.feed_unc or 0.0)) / 60.0
            mvs_flow = (mvs * flow_ratio) if mvs is not None else None
            if mvs_flow is not None and q_low > mvs_flow:
                status = "above_target_beyond_numerical_uncertainty"
            elif abs(speed - target) <= 1e-12:
                status = "target_reached"
            elif speed_low <= target <= speed_high:
                status = "consistent_with_numerical_rounding"
            elif speed_low > target:
                status = "above_target_beyond_numerical_uncertainty"
            elif mvs_flow is not None and q_low <= mvs_flow <= q_high:
                status = "below_target_with_verified_mvs_constraint"
            else:
                status = "below_target_unknown_reason"
        else:
            reason = reason or "target metadata unavailable"
        segment = Segment(
            line_no, self.layer, self.feature or "unknown", self.tool, length,
            e_delta, self.feed_mm_min, speed, q, q_low, q_high,
            target_kind, target, target_unit, status,
            speed * dx / length, speed * dy / length, speed * dz / length, reason)
        self.segments.append(segment)
        self.counts["selected_straight_segments"] += 1

    def parse(self, path: Path) -> dict[str, Any]:
        # Metadata is sometimes emitted in a trailer config block. Read it
        # first so tool mapping and targets are available for earlier moves.
        with path.open("rb") as source:
            for raw in source:
                self.hash.update(raw)
                line = raw.decode("utf-8", errors="replace").strip()
                _, sep, comment = line.partition(";")
                if sep:
                    match = META_RE.match(comment)
                    if match:
                        self.metadata[match.group(1).lower()] = match.group(2).strip()
        with path.open("r", encoding="utf-8", errors="replace", newline=None) as source:
            for line_no, line in enumerate(source, 1):
                self.lines = line_no
                line = line.strip()
                code, sep, comment = line.partition(";")
                if sep:
                    self._comment(comment)
                code = re.sub(r"\([^)]*\)", "", code).strip()
                if not code:
                    continue
                command_match = COMMAND_RE.match(code)
                if not command_match:
                    # A standalone Tn is a logical filament tool selection.
                    tool_match = re.match(r"^\s*T\s*(\d+)\s*$", code, re.I)
                    if tool_match:
                        self._select_or_classify_tool(int(tool_match.group(1)))
                    continue
                letter, digits = command_match.groups()
                command = f"{letter.upper()}{int(digits)}"
                rest = code[command_match.end():]
                if letter.upper() == "T":
                    self._select_or_classify_tool(int(digits))
                    continue
                if command in ("G90", "G91"):
                    self.absolute_xyz = command == "G90"
                    continue
                if command in ("M82", "M83"):
                    self.absolute_e = command == "M82"
                    continue
                if command == "G20":
                    self.unit_scale = 25.4
                    continue
                if command == "G21":
                    self.unit_scale = 1.0
                    continue
                if command == "G92":
                    for axis, token in WORD_RE.findall(rest.upper()):
                        axis = axis.upper()
                        if axis in self.state:
                            self.state[axis] = float(token) * self.unit_scale
                            self.state_unc[axis] = 0.0
                            self.known[axis] = True
                            if axis == "E":
                                current = (self.state[axis], self.state_unc[axis], self.known[axis])
                                if self.tool is None:
                                    self.pending_e_state = current
                                else:
                                    self.e_by_tool[self.tool] = current
                    continue
                if command == "G28":
                    # Axis words on homing commands are commonly bare (G28 X Y).
                    requested = set(re.findall(r"(?<![A-Z])([XYZ])(?=\s|$)", rest.upper()))
                    for axis in (requested or set("XYZ")):
                        self.state[axis] = 0.0
                        self.state_unc[axis] = 0.0
                        self.known[axis] = True
                    continue
                if command == "M200":
                    diameter = next((float(token) for axis, token in WORD_RE.findall(rest.upper()) if axis == "D"), 0.0)
                    self.volumetric_e_mode = diameter > 0.0
                    self.counts["volumetric_e_mode_commands"] += 1
                    continue
                if command in ("M620", "M621", "M619"):
                    self.counts["special_bambu_firmware_tool_commands"] += 1
                    continue
                if command in ("G0", "G00", "G1", "G01", "G2", "G02", "G3", "G03", "G5"):
                    canonical = {"G00": "G0", "G01": "G1", "G02": "G2", "G03": "G3"}.get(command, command)
                    params: dict[str, tuple[float, str]] = {}
                    for axis, token in WORD_RE.findall(rest):
                        axis = axis.upper()
                        if axis in "XYZE F".replace(" ", ""):
                            params[axis] = (float(token), token)
                    self._move(canonical, params, line_no)
        return self.report(path)

    def report(self, path: Path) -> dict[str, Any]:
        feature_stats: dict[str, dict[str, Any]] = {}
        filament_stats: dict[str, dict[str, Any]] = {}
        for group, key_fn in ((feature_stats, lambda s: s.feature),
                              (filament_stats, lambda s: str(s.tool))):
            grouped: dict[str, list[Segment]] = defaultdict(list)
            for segment in self.segments:
                grouped[key_fn(segment)].append(segment)
            for key, items in grouped.items():
                stats = Counter(s.status for s in items)
                flows = [s.flow_mm3_s for s in items]
                group[key] = {
                    "segments": len(items), "statuses": dict(sorted(stats.items())),
                    "flow_min_mm3_s": min(flows), "flow_mean_mm3_s": sum(flows) / len(flows),
                    "flow_max_mm3_s": max(flows),
                }
        severe = sum(1 for s in self.segments if s.status in (
            "above_target_beyond_numerical_uncertainty", "below_target_unknown_reason"))
        blocking_exclusions = {
            "extrusion_arc_geometry_unsupported", "active_filament_tool_unknown",
            "tool_index_outside_filament_metadata", "filament_metadata_missing_or_invalid",
            "zero_length_or_missing_feedrate", "absolute_coordinate_origin_unestablished",
            "unsupported_motion_command", "volumetric_extrusion_mode_unsupported",
        }
        insufficient = (not self.segments or any(s.target is None for s in self.segments)
                        or any(self.excluded[k] for k in blocking_exclusions))
        return {
            "validator_version": VERSION,
            "input": {"filename": path.name, "bytes": path.stat().st_size,
                      "sha256": self.hash.hexdigest(), "lines": self.lines},
            "metadata": {key: value for key, value in sorted(self.metadata.items())
                          if key in REPORT_METADATA_KEYS},
            "counts": {**dict(sorted(self.counts.items())),
                       "layers": (self.layer + 1) if self.layer is not None else 0,
                       "excluded_by_reason": dict(sorted(self.excluded.items()))},
            "summary": {"status": "FAIL" if severe else "UNCERTAIN" if insufficient else "PASS",
                        "segments_with_unexplained_or_above_target_results": severe,
                        "note": "PASS means only that analyzed G-code commands meet the stated numerical criteria; it is not a physical print result."},
            "per_feature": feature_stats,
            "per_filament": filament_stats,
            "segments": [asdict(s) for s in self.segments],
        }


def analyze(path: Path) -> dict[str, Any]:
    if not path.is_file():
        raise ValidationError(f"Input file does not exist: {path}")
    return Analyzer().parse(path)


def main(argv: Iterable[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gcode", type=Path, help="G-code file to inspect (read-only)")
    parser.add_argument("--json-out", type=Path, help="write machine-readable JSON to this path")
    args = parser.parse_args(argv)
    try:
        result = analyze(args.gcode)
    except (OSError, ValidationError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    counts = result["counts"]
    print(f"VFlow G-code validation {VERSION}: {result['input']['filename']}")
    print(f"SHA-256: {result['input']['sha256']}")
    print(f"Result: {result['summary']['status']}")
    print(f"Selected straight extrusion segments: {counts.get('selected_straight_segments', 0)}")
    print(f"Positive extrusion movements: {counts.get('positive_extrusion_movements', 0)}")
    print(f"Excluded movements: {counts.get('excluded_by_reason', {})}")
    print(f"Special Bambu tool commands ignored as filament selection: {counts.get('special_bambu_firmware_tool_commands', 0)}")
    for label, groups in (("feature", result["per_feature"]), ("logical filament tool", result["per_filament"])):
        print(f"By {label}:")
        for key, summary in sorted(groups.items()):
            print(f"  {key}: {summary['segments']} segments, flows {summary['flow_min_mm3_s']:.5g}"
                  f"/{summary['flow_mean_mm3_s']:.5g}/{summary['flow_max_mm3_s']:.5g} mm3/s, "
                  f"statuses={summary['statuses']}")
    for segment in result["segments"]:
        if segment["status"] in ("below_target_unknown_reason", "above_target_beyond_numerical_uncertainty"):
            print(f"{segment['status']}: line {segment['line']} feature={segment['feature']} tool={segment['tool']} "
                  f"flow={segment['flow_mm3_s']:.6g} target={segment['target']} {segment['target_unit']} "
                  f"uncertainty=[{segment['flow_low_mm3_s']:.6g},{segment['flow_high_mm3_s']:.6g}]", file=sys.stderr)
        elif segment.get("reason"):
            print(f"{segment['status']}: line {segment['line']}: {segment['reason']}", file=sys.stderr)
    if args.json_out:
        try:
            args.json_out.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        except OSError as exc:
            print(f"ERROR writing JSON report: {exc}", file=sys.stderr)
            return 2
    if result["summary"]["status"] == "FAIL":
        return 1
    if result["summary"]["status"] == "UNCERTAIN":
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
