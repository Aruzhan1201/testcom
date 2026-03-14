from __future__ import annotations

from typing import Any


def build_components(data: dict[str, Any]) -> list[dict[str, Any]]:
    legs = min(max(int(data.get("legs") or 1), 1), 4)
    dia = data.get("wire_rope_diameter_mm")
    dia_label = f"{dia} MM" if dia else "UNSPECIFIED DIA"

    end_term = (data.get("end_termination") or "STANDARD TERMINATION").upper()
    fitting = (data.get("fitting_hardware") or "STANDARD FITTING").upper()
    galvanized = "GALVANIZED" if data.get("galvanized") else "UNGALVANIZED"

    return [
        {"name": "WIRE ROPE LEG", "spec": f"{dia_label} {galvanized}", "qty": legs},
        {"name": "MASTER LINK", "spec": fitting, "qty": 1},
        {"name": "END TERMINATION", "spec": end_term, "qty": legs},
    ]
