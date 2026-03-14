from __future__ import annotations

import math

from fastapi import FastAPI

from models import (
    ComponentItem,
    ConfigureRequest,
    ConfigureResponse,
    RiggingRequest,
    RiggingResponse,
)
from rigging_engine import analyze_rigging

app = FastAPI(title="Monochrome Sling Configurator API")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "healthy"}


@app.post("/api/rigging/components", response_model=RiggingResponse)
def rigging_components(payload: RiggingRequest) -> RiggingResponse:
    return analyze_rigging(payload)


def _structured_to_description(payload: ConfigureRequest) -> str:
    if payload.mode == "free_text":
        return payload.free_text or ""

    structured = payload.structured.model_dump(exclude_none=True) if payload.structured else {}
    tokens: list[str] = []
    if "legs" in structured:
        tokens.append(f"{structured['legs']}-leg")
    tokens.append("wire rope sling")
    if "wire_rope_diameter_mm" in structured:
        tokens.append(f"{structured['wire_rope_diameter_mm']} mm")
    if "rope_construction" in structured:
        tokens.append(str(structured["rope_construction"]))
    if "rope_type" in structured:
        tokens.append(str(structured["rope_type"]))
    if "safety_standard" in structured:
        tokens.append(str(structured["safety_standard"]))
    if "sling_angle_deg" in structured:
        tokens.append(f"at {structured['sling_angle_deg']} deg")
    if "mass_te" in structured:
        tokens.append(f"WLL {structured['mass_te']} t")
    return ", ".join(tokens)


def _to_legacy_response(result: RiggingResponse) -> ConfigureResponse:
    legacy_components: list[ComponentItem] = []
    for item in result.components:
        qty = max(1, int(math.ceil(item.total_required)))
        legacy_components.append(
            ComponentItem(
                name=item.component_type.replace("_", " ").upper(),
                spec=item.spec.upper(),
                qty=qty,
            )
        )

    top = result.input_spec.topology
    standards = ", ".join(result.input_spec.standards_detected) if result.input_spec.standards_detected else "UNSPECIFIED STANDARD"
    spec_label = f"{top.assembly_family.upper()} | {top.configuration.upper()} | {standards}"
    swl = float(top.load_value or result.derived_values.effective_load)

    return ConfigureResponse(
        components=legacy_components,
        swl=swl,
        spec_label=spec_label,
        component_svg="",
        assembly_svg="",
    )


@app.post("/api/configure", response_model=ConfigureResponse)
def configure(payload: ConfigureRequest) -> ConfigureResponse:
    description = _structured_to_description(payload)
    rigging_payload = RiggingRequest(description=description, strict_mode=False, sling_count=1)
    result = analyze_rigging(rigging_payload)
    return _to_legacy_response(result)
