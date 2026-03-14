from __future__ import annotations

import re
from typing import Any

from models import ConfigureRequest

DEFAULTS = {
    "safety_factor": 7.0,
    "material_type": "WIRE ROPE SLING ASSY",
    "safety_standard": "EN 13414-1",
    "legs": 1,
    "galvanized": False,
}


def _parse_number(pattern: str, text: str) -> float | None:
    match = re.search(pattern, text, re.IGNORECASE)
    return float(match.group(1)) if match else None


def _parse_int(pattern: str, text: str) -> int | None:
    match = re.search(pattern, text, re.IGNORECASE)
    return int(match.group(1)) if match else None


def _normalize_structured(source: dict[str, Any]) -> dict[str, Any]:
    normalized = dict(DEFAULTS)
    for key, value in source.items():
        if value is not None:
            normalized[key] = value
    normalized["legs"] = min(max(int(normalized.get("legs", 1)), 1), 4)
    return normalized


def _normalize_free_text(text: str) -> dict[str, Any]:
    normalized: dict[str, Any] = dict(DEFAULTS)
    normalized["mass_te"] = _parse_number(r"mass\s*[:=]?\s*([\d.]+)\s*(?:te|t)?", text)
    normalized["legs"] = _parse_int(r"legs?\s*[:=]?\s*(\d)", text) or DEFAULTS["legs"]
    normalized["safety_factor"] = _parse_number(r"(?:sf|safety\s*factor)\s*[:=]?\s*([\d.]+)", text) or DEFAULTS["safety_factor"]
    normalized["useful_length_m"] = _parse_number(r"useful\s*length\s*[:=]?\s*([\d.]+)\s*m", text)
    normalized["wire_rope_diameter_mm"] = _parse_number(r"(?:diameter|dia)\s*[:=]?\s*([\d.]+)\s*mm", text)
    normalized["rope_construction"] = re.search(r"(\d+\s*[xX]\s*\d+)", text).group(1).replace(" ", "") if re.search(r"(\d+\s*[xX]\s*\d+)", text) else None
    normalized["rope_type"] = "IWRC" if re.search(r"\biwrc\b", text, re.IGNORECASE) else None
    normalized["sling_angle_deg"] = _parse_number(r"angle\s*[:=]?\s*([\d.]+)", text)
    normalized["additional_marking"] = text.strip()[:120] if text.strip() else None
    normalized["legs"] = min(max(int(normalized.get("legs", 1)), 1), 4)
    return normalized


def normalize_payload(payload: ConfigureRequest) -> dict[str, Any]:
    if payload.mode == "structured":
        source = payload.structured.model_dump() if payload.structured else {}
        return _normalize_structured(source)
    return _normalize_free_text(payload.free_text or "")
