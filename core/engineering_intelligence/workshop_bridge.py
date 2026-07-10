"""Pont Atelier — Material Intelligence → Blade Solver → CutterParams (Sprint 6.5.1 bis)."""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Any

from cutter_engine import CutterParams
from core.manufacturing_intelligence import resolve_blade_physical
from core.manufacturing_profiles import BladeProfile
from core.material_intent.parameters import MaterialResolveResult
from core.material_intent.types import DetailLevel

from .analysis import derive_analysis
from .blade_solver import solve_blade
from .objectives import derive_objectives
from .types import (
    EngineeringContext,
    EngineeringDrawingContext,
    EngineeringMaterialContext,
    EngineeringSizeContext,
    EngineeringToolContext,
    EngineeringUserContext,
    BladeSolverDecision,
)

_DETAIL_LEVEL_MAP: dict[DetailLevel, str] = {
    DetailLevel.COARSE: "coarse",
    DetailLevel.STANDARD: "standard",
    DetailLevel.FINE: "fine",
}

_FEATURE_DENSITY_BY_DETAIL: dict[DetailLevel, float] = {
    DetailLevel.COARSE: 0.35,
    DetailLevel.STANDARD: 0.5,
    DetailLevel.FINE: 0.72,
}


@dataclass(frozen=True, slots=True)
class BladeIntegrationResult:
    """Résultat intégration Blade Solver pour génération Atelier."""

    cutter_params: CutterParams
    decision: BladeSolverDecision
    manifest_fragment: dict[str, Any]


def build_engineering_context(
    material: MaterialResolveResult,
    *,
    context_id: str,
    product_type: str,
    width_mm: float,
    height_mm: float | None = None,
    max_dimension_mm: float | None = None,
    aspect_ratio: float = 1.0,
    size_class: str | None = None,
    fine_details: bool = False,
    kid_safe: bool = False,
    complexity: str = "medium",
) -> EngineeringContext:
    """Construit un EngineeringContext minimal depuis Material Intelligence."""
    parameters = material.parameters
    detail_level = _DETAIL_LEVEL_MAP.get(parameters.detail_level, "standard")
    feature_density = _FEATURE_DENSITY_BY_DETAIL.get(parameters.detail_level, 0.5)

    if fine_details:
        detail_level = "high"
        feature_density = max(feature_density, 0.85)

    resolved_max = max_dimension_mm if max_dimension_mm is not None else width_mm
    resolved_height = height_mm if height_mm is not None else width_mm
    size_ctx = None
    if max_dimension_mm is not None or size_class is not None:
        size_ctx = EngineeringSizeContext(
            max_dimension_mm=resolved_max,
            width_mm=width_mm,
            height_mm=resolved_height,
            size_class=size_class or "MEDIUM",
            aspect_ratio=aspect_ratio,
        )

    return EngineeringContext(
        context_id=context_id,
        drawing=EngineeringDrawingContext(
            complexity=complexity,
            detail_level=detail_level,
            feature_density=feature_density,
            aspect_ratio=aspect_ratio,
        ),
        material=EngineeringMaterialContext(
            intent=parameters.material_intent,
            profile_ref=parameters.policy_id,
        ),
        tool=EngineeringToolContext(
            type=product_type,
            width_mm=width_mm,
            height_mm=resolved_height,
        ),
        size=size_ctx,
        user=EngineeringUserContext(kid_safe=kid_safe),
        handbook_version="1.1",
    )


def integrate_blade_solver(
    material: MaterialResolveResult,
    *,
    context_id: str,
    product_type: str,
    width_mm: float,
    height_mm: float | None = None,
    max_dimension_mm: float | None = None,
    aspect_ratio: float = 1.0,
    size_class: str | None = None,
    fine_details: bool = False,
    kid_safe: bool = False,
    complexity: str = "medium",
) -> BladeIntegrationResult:
    """Material Intelligence (structure) + Blade Solver (lame) → CutterParams."""
    base_params = material.cutter_params
    if base_params is None:
        raise ValueError("Material Intelligence n'a pas produit de paramètres cutter.")

    context = build_engineering_context(
        material,
        context_id=context_id,
        product_type=product_type,
        width_mm=width_mm,
        height_mm=height_mm,
        max_dimension_mm=max_dimension_mm,
        aspect_ratio=aspect_ratio,
        size_class=size_class,
        fine_details=fine_details,
        kid_safe=kid_safe,
        complexity=complexity,
    )
    objectives = derive_objectives(context)
    analysis = derive_analysis(context)
    decision = solve_blade(context, objectives, analysis)
    physical = resolve_blade_physical(decision.profile_id)

    cutter_params = replace(
        base_params,
        blade_height=physical.blade_height_mm,
        blade_thickness=physical.blade_thickness_mm,
    )

    reason = decision.reasons[0] if decision.reasons else ""
    manifest_fragment: dict[str, Any] = {
        "blade": {
            "profile": decision.profile_id,
            "ruleRefs": list(decision.rule_refs),
            "reason": reason,
            "objectivesUsed": list(decision.objectives_used),
            "confidence": decision.confidence.value,
            "physical": {
                "source": "manufacturing_profile_v1",
            },
        }
    }
    if context.size is not None:
        manifest_fragment["size"] = {
            "maxDimensionMm": context.size.max_dimension_mm,
            "widthMm": context.size.width_mm,
            "heightMm": context.size.height_mm,
            "sizeClass": context.size.size_class,
            "aspectRatio": context.size.aspect_ratio,
        }

    return BladeIntegrationResult(
        cutter_params=cutter_params,
        decision=decision,
        manifest_fragment=manifest_fragment,
    )


def blade_profile_from_material(
    material: MaterialResolveResult,
    *,
    context_id: str,
    product_type: str,
    width_mm: float,
    fine_details: bool = False,
    kid_safe: bool = False,
) -> BladeProfile:
    """Raccourci — profil symbolique sans résolution physique."""
    context = build_engineering_context(
        material,
        context_id=context_id,
        product_type=product_type,
        width_mm=width_mm,
        fine_details=fine_details,
        kid_safe=kid_safe,
    )
    decision = solve_blade(
        context,
        derive_objectives(context),
        derive_analysis(context),
    )
    return BladeProfile(decision.profile_id)
