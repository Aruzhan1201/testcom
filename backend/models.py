from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field, model_validator


# --------------------------
# Legacy /api/configure contract
# --------------------------


class StructuredInput(BaseModel):
    mass_te: float | None = Field(default=None)
    legs: int | None = Field(default=None, ge=1, le=8)
    safety_factor: float | None = Field(default=None, gt=0)
    material_type: str | None = None
    safety_standard: str | None = None
    useful_length_m: float | None = Field(default=None, gt=0)
    wire_rope_diameter_mm: float | None = Field(default=None, gt=0)
    rope_construction: str | None = None
    rope_type: str | None = None
    galvanized: bool | None = None
    steel_grade: str | None = None
    fitting_hardware: str | None = None
    end_termination: str | None = None
    sling_angle_deg: float | None = Field(default=None, ge=0, le=89)
    additional_marking: str | None = None


class ConfigureRequest(BaseModel):
    mode: Literal["structured", "free_text"]
    structured: StructuredInput | None = None
    free_text: str | None = None

    @model_validator(mode="after")
    def check_mode_payload(self) -> "ConfigureRequest":
        if self.mode == "structured" and self.structured is None:
            self.structured = StructuredInput()
        if self.mode == "free_text" and not (self.free_text or "").strip():
            raise ValueError("free_text is required when mode is free_text")
        return self


class ComponentItem(BaseModel):
    name: str
    spec: str
    qty: int = Field(ge=1)


class ConfigureResponse(BaseModel):
    components: list[ComponentItem]
    swl: float
    spec_label: str
    component_svg: str
    assembly_svg: str


# --------------------------
# New /api/rigging/components contract
# --------------------------


class Point3D(BaseModel):
    x: float
    y: float
    z: float


class RiggingRequest(BaseModel):
    description: str = Field(min_length=3)
    sling_count: int = Field(default=1, ge=1, le=100)
    strict_mode: bool = True
    lifting_profile: Literal["standard", "crane_dynamic", "offshore", "shock_risk"] = "standard"
    component_selection_policy: Literal[
        "smallest_compliant", "lowest_weight", "preferred_manufacturer"
    ] = "smallest_compliant"
    preferred_manufacturer: str | None = None
    advanced_mode: bool = False
    dynamic_factor: float | None = Field(default=None, gt=0)
    impact_factor: float | None = Field(default=None, gt=0)
    environment_factor: float | None = Field(default=None, gt=0)
    angle_deg: float | None = Field(default=None, ge=0.0, le=89.9)
    load_attachment_spacing: float | None = Field(default=None, gt=0)
    hook_height: float | None = Field(default=None, gt=0)
    sling_headroom: float | None = Field(default=None, gt=0)
    pickup_points_coordinates: list[Point3D] | None = None
    asymmetric_load_flag: bool = False
    center_of_gravity_offset: float | None = None
    load_distribution_factor: list[float] | None = None


class Topology(BaseModel):
    assembly_family: Literal["wire_rope_sling", "chain_sling", "textile_sling", "unknown"]
    sling_mode: Literal["single", "multi_leg", "endless", "grommet", "adjustable"] = "single"
    configuration: Literal["vertical", "choker", "basket", "bridle", "endless"] = "vertical"
    legs: int = Field(default=1, ge=1, le=8)
    leg_element_type: Literal["chain", "wire_rope", "textile", "unknown"] = "unknown"
    leg_structure: list[str] = Field(default_factory=list)
    leg_length: float | None = None
    leg_material_grade: int | None = None
    rope_diameter: float | None = None
    chain_diameter: float | None = None
    termination_upper: str | None = None
    termination_lower: str | None = None
    termination_method: Literal["ferrule", "splice", "socket", "mechanical", "none"] = "mechanical"
    connector_type: str | None = None
    hook_type: str | None = None
    eye_type: str | None = None
    master_link_required: bool = False
    adjustable: bool = False
    load_value: float | None = None
    load_unit: Literal["t", "kg"] = "t"
    angle_deg: float | None = None
    length_definition: Literal["bearing_to_bearing", "clear_length", "nominal_unspecified"] = "nominal_unspecified"


class InputSpec(BaseModel):
    description: str
    assembly_family: str
    legs: int
    topology: Topology
    standards_detected: list[str] = Field(default_factory=list)


class SegmentCheck(BaseModel):
    segment_id: str
    component_id: str
    required_load: float
    segment_capacity: float
    status: Literal["ok", "fail"]


class LegTension(BaseModel):
    leg_index: int
    tension: float


class DerivedValues(BaseModel):
    angle_deg: float
    geometry_source: Literal["explicit", "coordinates", "spacing_height", "default"]
    dynamic_factor: float
    impact_factor: float
    environment_factor: float
    effective_load: float
    assembly_weight: float
    effective_load_total: float
    per_leg_tensions: list[LegTension]
    segment_checks: list[SegmentCheck]


class FailureExplanation(BaseModel):
    failure_type: Literal["INPUT_ERROR", "DESIGN_VIOLATION", "CATALOG_MISSING", "CALCULATION_ERROR"]
    failed_component: str
    equation_reference: str
    engineering_reason: str
    recommended_fix: str


class ValidationResults(BaseModel):
    weakest_link_wll: float | None = None
    weakest_link_component_id: str | None = None
    compatibility_ok: bool = True
    failures: list[FailureExplanation] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    risk_level: Literal["SAFE", "CAUTION", "UNSAFE", "INVALID"]


class ComponentCandidate(BaseModel):
    manufacturer: str
    part_code: str
    wll: float
    weight: float
    compatible_chain_diameter: float | None = None
    hook_throat: float | None = None
    max_attachment_diameter: float | None = None
    bearing_offset: float | None = None
    takeup_length: float | None = None
    rejected_reason: str | None = None


class EngineeringComponent(BaseModel):
    component_id: str
    component_type: str
    role: Literal[
        "primary_load_path",
        "load_attachment",
        "central_connection",
        "termination",
        "protection",
        "adjustment",
    ]
    spec: str
    unit: str
    per_sling: float
    total_required: float
    selected_wll: float | None = None
    selected_grade: int | None = None
    equation_id: str
    catalog_options: list[ComponentCandidate] = Field(default_factory=list)


class EquationTrace(BaseModel):
    equation_id: str
    formula: str
    substitution: str
    result: float
    unit: str


class ObservabilityMetrics(BaseModel):
    analysis_duration_ms: float
    catalog_lookup_count: int
    fallback_usage_count: int
    rule_failures_count: int
    cache_hit_rate: float
    unsafe_rate: float


class RiggingResponse(BaseModel):
    engine_version: str
    rule_engine_version: str
    catalog_version: str
    standards_revision: str
    calculation_profile: str
    request_hash: str
    input_spec: InputSpec
    derived_values: DerivedValues
    validation_results: ValidationResults
    components: list[EngineeringComponent]
    equations: list[EquationTrace]
    observability: ObservabilityMetrics
    rejected_catalog_candidates: list[ComponentCandidate] = Field(default_factory=list)
    contradictions: list[str] = Field(default_factory=list)


# Lightweight shared type for internal compatibility adapters.
RiggingRawDict = dict[str, Any]
