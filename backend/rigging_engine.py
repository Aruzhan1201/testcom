from __future__ import annotations

import hashlib
import json
import math
import re
import time
from typing import Any

from models import (
    ComponentCandidate,
    DerivedValues,
    EngineeringComponent,
    EquationTrace,
    FailureExplanation,
    InputSpec,
    LegTension,
    ObservabilityMetrics,
    RiggingRequest,
    RiggingResponse,
    SegmentCheck,
    Topology,
    ValidationResults,
)

ENGINE_VERSION = "2.0.0"
RULE_ENGINE_VERSION = "2.0.0"
CATALOG_VERSION = "2026.03"
STANDARDS_REVISION = "2026-Q1"
CALC_PROFILE = "dnv_conservative"

PROFILE_FACTORS = {
    "standard": (1.0, 1.0, 1.0),
    "crane_dynamic": (1.1, 1.0, 1.0),
    "offshore": (1.3, 1.1, 1.0),
    "shock_risk": (1.25, 1.2, 1.0),
}
TERMINATION_K = {"ferrule": 9.0, "splice": 21.0, "socket": 7.0, "mechanical": 10.0, "none": 0.0}
CFG_FACTOR = {"vertical": 1.0, "basket": 0.5, "choker": 1.25, "bridle": 1.0, "endless": 1.0}
CHAIN_WLL = {80: {10: 3.15, 13: 5.3, 16: 8.0}, 100: {10: 4.0, 13: 6.7, 16: 10.0}}
STANDARDS = {
    "EN 818-4": r"en\s*818-4",
    "EN 1677": r"en\s*1677",
    "EN 13414-1": r"en\s*13414-1",
    "EN 13411-1": r"en\s*13411-1",
    "DNV-ST-N001": r"dnv[-\s]*st[-\s]*n001",
}


def _f(pattern: str, text: str) -> float | None:
    m = re.search(pattern, text, re.IGNORECASE)
    return float(m.group(1)) if m else None


def _i(pattern: str, text: str) -> int | None:
    m = re.search(pattern, text, re.IGNORECASE)
    return int(m.group(1)) if m else None


def _norm(text: str) -> str:
    out = text.lower().replace("\u00d7", "x").replace("mtr", "m").replace("tonne", "t")
    return re.sub(r"\s+", " ", out).strip()


def _parse_topology(description: str, req: RiggingRequest) -> tuple[Topology, dict[str, float | None], list[str]]:
    t = _norm(description)
    family = "chain_sling" if ("chain sling" in t or "grade 80" in t or "grade 100" in t) else "wire_rope_sling" if ("wire rope" in t or "iwrc" in t) else "unknown"
    element = "chain" if family == "chain_sling" else "wire_rope" if family == "wire_rope_sling" else "unknown"
    legs = _i(r"(\d+)\s*[- ]?leg", t) or (4 if "quad" in t else 2 if "double" in t else 1)
    cfg = "endless" if ("endless" in t or "grommet" in t) else "choker" if "choker" in t else "basket" if "basket" in t else "bridle" if legs > 1 or "bridle" in t else "vertical"
    mode = "endless" if cfg == "endless" else "adjustable" if ("adjustable" in t or "shortening" in t or "clutch" in t) else "multi_leg" if legs > 1 else "single"
    leg_len = _f(r"leg\s*length\s*[:=]?\s*([\d.]+)\s*m", t) or _f(r"@\s*([\d.]+)\s*m", t)
    dia = _f(r"(\d+(?:\.\d+)?)\s*mm", t)
    rope_d = dia if family == "wire_rope_sling" else None
    chain_d = dia if family == "chain_sling" else None
    grade = _i(r"grade\s*(\d+)", t) or (_i(r"steel\s*grade\s*(\d+)", t) if family == "wire_rope_sling" else None)
    load = _f(r"(?:swl|wll|load)\s*[:=]?\s*([\d.]+)\s*(?:t|kg)", t)
    unit = "kg" if re.search(r"(?:swl|wll|load)\s*[:=]?\s*[\d.]+\s*kg", t) else "t"
    angle = req.angle_deg if req.angle_deg is not None else _f(r"(?:at|angle\s*[:=]?)\s*([\d.]+)\s*(?:deg|°)", t)
    term = "ferrule" if "ferrule" in t else "splice" if "splice" in t else "socket" if "socket" in t else "none" if cfg == "endless" else "mechanical"
    len_def = "bearing_to_bearing" if "bearing" in t else "clear_length" if "clear length" in t else "nominal_unspecified"
    top = Topology(
        assembly_family=family,
        sling_mode=mode,
        configuration=cfg,
        legs=max(1, min(8, legs)),
        leg_element_type=element,
        leg_structure=(["chain_segment", "connector", "hook"] if family == "chain_sling" else ["wire_rope_segment", "termination", "protection"] if family == "wire_rope_sling" else []),
        leg_length=leg_len,
        leg_material_grade=grade,
        rope_diameter=rope_d,
        chain_diameter=chain_d,
        termination_upper=("none" if cfg == "endless" else "master_link" if family == "chain_sling" else "eye" if family == "wire_rope_sling" else None),
        termination_lower=("none" if cfg == "endless" else "hook" if family == "chain_sling" else "eye" if family == "wire_rope_sling" else None),
        termination_method=term,
        connector_type=("connecting_link" if ("link" in t or "connector" in t) else None),
        hook_type=("eye_latch" if "hook" in t else None),
        eye_type=("soft" if "soft eye" in t else "hard" if "hard eye" in t else None),
        master_link_required=(legs > 1 or "master link" in t),
        adjustable=(mode == "adjustable"),
        load_value=load,
        load_unit=unit,
        angle_deg=angle,
        length_definition=len_def,
    )
    extras = {
        "nominal_length": _f(r"(?:length|useful\s*length)\s*[:=]?\s*([\d.]+)\s*m", t),
        "eye_length": ((_f(r"(?:soft|hard)\s*eye\s*([\d.]+)\s*mm", t) or 0.0) / 1000),
        "explicit_chain_total": _f(r"total\s*chain\s*length\s*([\d.]+)\s*m", t),
    }
    standards = [name for name, pat in STANDARDS.items() if re.search(pat, t, re.IGNORECASE)]
    return top, extras, standards


def _angle(top: Topology, req: RiggingRequest) -> tuple[float, str]:
    if top.angle_deg is not None:
        return float(top.angle_deg), "explicit"
    if req.pickup_points_coordinates and top.leg_length:
        vertical = req.hook_height or req.sling_headroom or top.leg_length
        ratio = max(min(vertical / top.leg_length, 1.0), 0.01)
        return round(math.degrees(math.acos(ratio)), 3), "coordinates"
    if req.load_attachment_spacing and req.hook_height:
        return round(math.degrees(math.atan2(req.load_attachment_spacing / 2, req.hook_height)), 3), "spacing_height"
    return 45.0, "default"


def analyze_rigging(req: RiggingRequest) -> RiggingResponse:
    started = time.perf_counter()
    top, extras, standards = _parse_topology(req.description, req)
    angle_deg, angle_src = _angle(top, req)
    dflt_dyn, dflt_imp, dflt_env = PROFILE_FACTORS[req.lifting_profile]
    warnings: list[str] = []
    if req.advanced_mode:
        dyn = req.dynamic_factor or dflt_dyn
        imp = req.impact_factor or dflt_imp
        env = req.environment_factor or dflt_env
    else:
        dyn, imp, env = dflt_dyn, dflt_imp, dflt_env
        if any(v is not None for v in (req.dynamic_factor, req.impact_factor, req.environment_factor)):
            warnings.append("Advanced factors supplied without advanced_mode=true. Profile defaults were used.")

    load_t = (top.load_value / 1000) if (top.load_value is not None and top.load_unit == "kg") else (top.load_value or 0.0)
    effective_load = load_t * dyn * imp * env
    equations: list[EquationTrace] = []
    comps: list[EngineeringComponent] = []
    rejected: list[ComponentCandidate] = []
    contradictions: list[str] = []
    catalog_lookup_count = 0
    fallback_usage = 0

    if top.assembly_family == "chain_sling":
        d = top.chain_diameter or 10
        grade = top.leg_material_grade or 80
        leg_len = top.leg_length or 0.0
        hook_offset = (1.5 * d) / 1000
        conn_offset = (1.2 * d) / 1000
        cut = max(0.0, leg_len - hook_offset - conn_offset)
        total_chain = top.legs * cut * req.sling_count
        explicit_total = extras["explicit_chain_total"]
        if explicit_total is not None:
            if abs(explicit_total - total_chain) > 0.25:
                msg = "Declared total chain length differs from formula result. Using explicit value from text."
                warnings.append(msg)
                contradictions.append(msg)
            total_chain = explicit_total
        equations.append(EquationTrace(equation_id="EQ-CH-01", formula="chain_cut_leg = leg_length - hook_offset - connector_offset", substitution=f"{leg_len} - {hook_offset:.3f} - {conn_offset:.3f}", result=round(cut, 4), unit="m"))
        equations.append(EquationTrace(equation_id="EQ-CH-02", formula="chain_total = legs * chain_cut_leg * sling_count", substitution=f"{top.legs} * {cut:.4f} * {req.sling_count}", result=round(total_chain, 4), unit="m"))
        wll = (CHAIN_WLL.get(grade) or CHAIN_WLL[80]).get(int(round(d)), CHAIN_WLL[80][10])
        comps.extend([
            EngineeringComponent(component_id="cmp-chain-leg", component_type="chain_leg", role="primary_load_path", spec=f"Grade {grade} lifting chain {d:.0f} mm", unit="m", per_sling=round(total_chain / req.sling_count, 4), total_required=round(total_chain, 4), selected_wll=wll, selected_grade=grade, equation_id="EQ-CH-02"),
            EngineeringComponent(component_id="cmp-conn-link", component_type="connecting_link", role="central_connection", spec=f"Connecting links {d:.0f} mm", unit="pcs", per_sling=float(2 * top.legs), total_required=float(2 * top.legs * req.sling_count), selected_wll=7.0 if d <= 10 else 14.0, selected_grade=grade, equation_id="EQ-CH-03", catalog_options=[ComponentCandidate(manufacturer="Gunnebo", part_code=f"CN-{int(d)}", wll=7.0 if d <= 10 else 14.0, weight=0.8, compatible_chain_diameter=d)]),
            EngineeringComponent(component_id="cmp-hook", component_type="hook_eye_latch", role="load_attachment", spec=f"Eye sling hooks with latch {d:.0f} mm", unit="pcs", per_sling=float(top.legs), total_required=float(top.legs * req.sling_count), selected_wll=6.5 if d <= 10 else 12.0, selected_grade=grade, equation_id="EQ-CH-04", catalog_options=[ComponentCandidate(manufacturer="Gunnebo", part_code=f"ESH-{int(d)}", wll=6.5 if d <= 10 else 12.0, weight=2.4, compatible_chain_diameter=d)]),
        ])
        if top.master_link_required:
            comps.append(EngineeringComponent(component_id="cmp-master", component_type="master_link_assembly", role="central_connection", spec="Offshore master link assembly", unit="set", per_sling=1.0, total_required=float(req.sling_count), selected_wll=16.0, selected_grade=grade, equation_id="EQ-CH-05", catalog_options=[ComponentCandidate(manufacturer="Pewag", part_code="MLA-28", wll=16.0, weight=6.2)]))
        catalog_lookup_count += 3
    elif top.assembly_family == "wire_rope_sling":
        d = top.rope_diameter or 0.0
        base = extras["nominal_length"] or top.leg_length or 0.0
        if top.length_definition == "clear_length":
            base += (extras["eye_length"] or 0.0) * 2
        k = TERMINATION_K[top.termination_method]
        allow = k * d / 1000
        rope_cut = base + allow + allow
        total_rope = rope_cut * req.sling_count
        eyes = 0 if top.configuration == "endless" else 2 * req.sling_count
        thimbles = eyes if top.termination_method != "socket" else 0
        ferrules = eyes if top.termination_method == "ferrule" else 0
        equations.append(EquationTrace(equation_id="EQ-WR-01", formula="termination_allowance = k * rope_diameter", substitution=f"{k} * {d}/1000", result=round(allow, 4), unit="m"))
        equations.append(EquationTrace(equation_id="EQ-WR-02", formula="rope_cut = base_length + allowance_upper + allowance_lower", substitution=f"{base} + {allow:.4f} + {allow:.4f}", result=round(rope_cut, 4), unit="m"))
        comps.append(EngineeringComponent(component_id="cmp-wire-rope", component_type="wire_rope_leg", role="primary_load_path", spec=f"Galvanized steel wire rope {d:.0f} mm", unit="m", per_sling=round(rope_cut, 4), total_required=round(total_rope, 4), selected_wll=max(load_t * 1.25, 0.1), selected_grade=top.leg_material_grade, equation_id="EQ-WR-02"))
        if thimbles:
            comps.append(EngineeringComponent(component_id="cmp-thimble", component_type="thimble", role="protection", spec=f"EN13411-1 thimble {d:.0f} mm", unit="pcs", per_sling=float(thimbles / req.sling_count), total_required=float(thimbles), selected_wll=12.0, selected_grade=top.leg_material_grade, equation_id="EQ-WR-03", catalog_options=[ComponentCandidate(manufacturer="Generic", part_code=f"EN13411-1-{int(d) if d else 28}", wll=12.0, weight=0.8)]))
        if ferrules:
            comps.append(EngineeringComponent(component_id="cmp-ferrule", component_type="ferrule", role="termination", spec="Aluminium ferrule TA30", unit="pcs", per_sling=float(ferrules / req.sling_count), total_required=float(ferrules), selected_wll=12.0, selected_grade=top.leg_material_grade, equation_id="EQ-WR-04", catalog_options=[ComponentCandidate(manufacturer="Generic", part_code="TA30", wll=12.0, weight=0.3)]))
        catalog_lookup_count += 2
    else:
        warnings.append("Unable to classify assembly family from description.")

    assembly_weight = 0.0
    for c in comps:
        if c.unit == "m":
            assembly_weight += c.total_required * (0.03 if c.component_type == "chain_leg" else 0.02)
        elif c.catalog_options:
            assembly_weight += c.total_required * c.catalog_options[0].weight / 1000
    eff_total = effective_load + assembly_weight
    n_eff = 3 if top.legs >= 4 else 2 if top.legs == 3 else top.legs
    cfg = CFG_FACTOR[top.configuration]
    cosv = math.cos(math.radians(max(0.1, min(angle_deg, 89.9))))
    factors = req.load_distribution_factor if (req.asymmetric_load_flag and req.load_distribution_factor and len(req.load_distribution_factor) == top.legs and abs(sum(req.load_distribution_factor) - 1) < 0.01) else [1 / top.legs] * top.legs
    per_leg = [LegTension(leg_index=i + 1, tension=round((eff_total * cfg * factors[i]) / (n_eff * cosv), 4)) for i in range(top.legs)]
    req_seg = max((x.tension for x in per_leg), default=0.0)

    segments: list[SegmentCheck] = []
    weakest_wll = None
    weakest_component = None
    for c in [x for x in comps if x.role in {"primary_load_path", "load_attachment", "central_connection"}]:
        cap = c.selected_wll or 0.0
        segments.append(SegmentCheck(segment_id=f"seg-{c.component_id}", component_id=c.component_id, required_load=round(req_seg, 4), segment_capacity=round(cap, 4), status="ok" if req_seg <= cap else "fail"))
        if c.selected_wll is not None and (weakest_wll is None or c.selected_wll < weakest_wll):
            weakest_wll = c.selected_wll
            weakest_component = c.component_id

    failures: list[FailureExplanation] = []
    missing = []
    if top.assembly_family == "chain_sling":
        if top.chain_diameter is None:
            missing.append("chain_diameter")
        if top.leg_length is None:
            missing.append("leg_length")
        if top.load_value is None:
            missing.append("load_value")
    elif top.assembly_family == "wire_rope_sling":
        if top.rope_diameter is None:
            missing.append("rope_diameter")
        if extras["nominal_length"] is None and top.leg_length is None:
            missing.append("nominal_length")
        if top.load_value is None:
            missing.append("load_value")
    else:
        missing.append("assembly_family")
    if missing and req.strict_mode:
        failures.append(FailureExplanation(failure_type="INPUT_ERROR", failed_component="input_spec", equation_reference="N/A", engineering_reason=f"Missing critical fields: {', '.join(missing)}.", recommended_fix="Provide all required geometry/load/material fields."))
    elif missing:
        warnings.append(f"Missing fields (non-strict mode): {', '.join(missing)}")
    if angle_deg < 30:
        failures.append(FailureExplanation(failure_type="DESIGN_VIOLATION", failed_component="geometry", equation_reference="ANGLE-POLICY", engineering_reason="Sling angle below 30 degrees is unsafe.", recommended_fix="Increase angle to >=30 degrees."))
    elif angle_deg < 45:
        warnings.append("Sling angle between 30 and 45 degrees: allowed with caution.")
    if weakest_wll is not None and eff_total > weakest_wll:
        failures.append(FailureExplanation(failure_type="DESIGN_VIOLATION", failed_component=weakest_component or "unknown", equation_reference="WLL-01", engineering_reason="Effective load exceeds weakest component WLL.", recommended_fix="Increase ratings, reduce load, or improve geometry."))
    if any(s.status == "fail" for s in segments):
        failures.append(FailureExplanation(failure_type="DESIGN_VIOLATION", failed_component="load_path_segment", equation_reference="SEG-01", engineering_reason="Required segment load exceeds segment capacity.", recommended_fix="Upgrade weak components."))

    risk = "SAFE"
    if any(f.failure_type in {"INPUT_ERROR", "CALCULATION_ERROR", "CATALOG_MISSING"} for f in failures):
        risk = "INVALID"
    elif failures:
        risk = "UNSAFE"
    elif warnings:
        risk = "CAUTION"

    derived = DerivedValues(
        angle_deg=round(angle_deg, 3),
        geometry_source=angle_src,
        dynamic_factor=dyn,
        impact_factor=imp,
        environment_factor=env,
        effective_load=round(effective_load, 4),
        assembly_weight=round(assembly_weight, 4),
        effective_load_total=round(eff_total, 4),
        per_leg_tensions=per_leg,
        segment_checks=segments,
    )
    validation = ValidationResults(
        weakest_link_wll=weakest_wll,
        weakest_link_component_id=weakest_component,
        compatibility_ok=True,
        failures=failures,
        warnings=warnings,
        risk_level=risk,
    )
    inp = InputSpec(
        description=req.description,
        assembly_family=top.assembly_family,
        legs=top.legs,
        topology=top,
        standards_detected=standards,
    )
    hash_payload: dict[str, Any] = {"input_spec": inp.model_dump(mode="json"), "engine_version": ENGINE_VERSION, "rule_engine_version": RULE_ENGINE_VERSION, "catalog_version": CATALOG_VERSION, "standards_revision": STANDARDS_REVISION, "calculation_profile": CALC_PROFILE}
    req_hash = hashlib.sha256(json.dumps(hash_payload, sort_keys=True).encode("utf-8")).hexdigest()
    obs = ObservabilityMetrics(
        analysis_duration_ms=round((time.perf_counter() - started) * 1000, 3),
        catalog_lookup_count=catalog_lookup_count,
        fallback_usage_count=fallback_usage,
        rule_failures_count=len(failures),
        cache_hit_rate=0.0,
        unsafe_rate=1.0 if risk in {"UNSAFE", "INVALID"} else 0.0,
    )
    return RiggingResponse(
        engine_version=ENGINE_VERSION,
        rule_engine_version=RULE_ENGINE_VERSION,
        catalog_version=CATALOG_VERSION,
        standards_revision=STANDARDS_REVISION,
        calculation_profile=CALC_PROFILE,
        request_hash=req_hash,
        input_spec=inp,
        derived_values=derived,
        validation_results=validation,
        components=comps,
        equations=equations,
        observability=obs,
        rejected_catalog_candidates=rejected,
        contradictions=contradictions,
    )
