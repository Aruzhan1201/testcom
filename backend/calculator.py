from __future__ import annotations

import math
from typing import Any


def compute_swl(data: dict[str, Any]) -> float:
    mass_te = max(float(data.get("mass_te") or 0), 0.0)
    safety_factor = max(float(data.get("safety_factor") or 7.0), 0.1)
    legs = min(max(int(data.get("legs") or 1), 1), 4)
    angle_deg = min(max(float(data.get("sling_angle_deg") or 0), 0.0), 89.0)

    angle_factor = math.cos(math.radians(angle_deg)) if angle_deg else 1.0
    swl = (mass_te * legs * angle_factor) / safety_factor
    return round(max(swl, 0.0), 3)


def _piece(data: dict[str, Any], key: str, fallback: str = "-") -> str:
    value = data.get(key)
    if value in (None, ""):
        return fallback
    return str(value)


def build_spec_label(data: dict[str, Any]) -> str:
    material = _piece(data, "material_type", "WIRE ROPE SLING ASSY")
    construction = _piece(data, "rope_construction")
    rope_type = _piece(data, "rope_type")
    diameter = _piece(data, "wire_rope_diameter_mm")
    standard = _piece(data, "safety_standard", "EN 13414-1")

    return f"{material} | {construction} | {rope_type} | {diameter} MM | {standard}"
