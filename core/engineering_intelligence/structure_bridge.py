"""Pont Atelier — Structure Solver → CutterParams (Sprint 6.5.2 bis)."""

from __future__ import annotations

import logging
from dataclasses import dataclass, replace
from typing import Any

from cutter_engine import CutterParams
from core.manufacturing_intelligence.structure_mapping import (
    StructurePhysicalParameters,
    resolve_structure_physical,
)
from core.material_intent.parameters import MaterialResolveResult

from .analysis import derive_analysis
from .objectives import derive_objectives
from .structure_models import EvidenceLevel, StructureDecision
from .structure_solver import solve_structure
from .types import BladeSolverDecision, EngineeringContext
from .workshop_bridge import build_engineering_context

logger = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class StructureIntegrationResult:
    """Résultat intégration Structure Solver pour génération Atelier."""

    cutter_params: CutterParams
    decision: StructureDecision | None
    manifest_fragment: dict[str, Any]
    solidity_label: str = "Standard"
    fallback_used: bool = False
    warning: str | None = None


def apply_structure_physical(
    params: CutterParams,
    physical: StructurePhysicalParameters,
) -> CutterParams:
    """Applique les paramètres structurels sans toucher à la lame."""
    return replace(
        params,
        rim_thickness=physical.rim_thickness_mm,
        rim_height=physical.rim_height_mm,
        rib_width=physical.rib_width_mm,
        main_ribs_max=physical.main_ribs_max,
        rib_orientation_mode=physical.rib_orientation_mode,
    )


def _structure_manifest_fragment(
    decision: StructureDecision,
    *,
    fallback_used: bool,
    warning: str | None,
    physical_source: str,
) -> dict[str, Any]:
    reason = decision.reasons[0] if decision.reasons else ""
    evidence = (
        decision.rule_evidence[0][1].value
        if decision.rule_evidence
        else EvidenceLevel.HYPOTHESIS.value
    )
    return {
        "structure": {
            "reinforcementProfile": decision.reinforcement_profile.value,
            "handleProfile": decision.handle_profile.value,
            "strategy": decision.strategy.value,
            "orientation": decision.orientation.value,
            "ruleRefs": list(decision.rule_refs),
            "reasons": list(decision.reasons),
            "reason": reason,
            "confidence": decision.confidence.value,
            "evidenceLevel": evidence,
            "physical": {
                "source": physical_source,
            },
            "source": "legacy_fallback" if fallback_used else "engineering",
            "fallbackUsed": fallback_used,
            **({"warning": warning} if warning else {}),
        }
    }


def _legacy_fallback_fragment(warning: str) -> dict[str, Any]:
    return {
        "structure": {
            "source": "legacy_fallback",
            "fallbackUsed": True,
            "warning": warning,
            "physical": {
                "source": "material_intelligence_legacy",
            },
        }
    }


def integrate_structure_solver(
    params: CutterParams,
    context: EngineeringContext,
    blade_decision: BladeSolverDecision,
    *,
    legacy_params: CutterParams | None = None,
) -> StructureIntegrationResult:
    """Structure Solver → CutterParams structurels (lame inchangée).

    En cas d'échec, restaure ``legacy_params`` (Material Intelligence) pour
    les champs structurels et expose un warning explicite dans le manifest.
    """
    legacy = legacy_params or params
    try:
        objectives = derive_objectives(context)
        analysis = derive_analysis(context)
        decision = solve_structure(context, objectives, analysis, blade_decision)
        physical = resolve_structure_physical(decision)
        updated = apply_structure_physical(params, physical)
        fragment = _structure_manifest_fragment(
            decision,
            fallback_used=False,
            warning=None,
            physical_source="structure_profile_v1",
        )
        return StructureIntegrationResult(
            cutter_params=updated,
            decision=decision,
            manifest_fragment=fragment,
            solidity_label=physical.solidity_label,
        )
    except Exception as exc:
        warning = f"Structure Solver fallback: {exc}"
        logger.warning(warning)
        restored = replace(
            params,
            rim_thickness=legacy.rim_thickness,
            rim_height=legacy.rim_height,
            rib_width=legacy.rib_width,
            main_ribs_max=2,
            rib_orientation_mode="geometry_driven",
        )
        return StructureIntegrationResult(
            cutter_params=restored,
            decision=None,
            manifest_fragment=_legacy_fallback_fragment(warning),
            solidity_label="Standard",
            fallback_used=True,
            warning=warning,
        )


def integrate_structure_solver_from_material(
    material: MaterialResolveResult,
    params: CutterParams,
    blade_decision: BladeSolverDecision,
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
) -> StructureIntegrationResult:
    """Prépare le contexte Workshop puis intègre le Structure Solver."""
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
    legacy_params = material.cutter_params
    result = integrate_structure_solver(
        params,
        context,
        blade_decision,
        legacy_params=legacy_params,
    )
    if result.fallback_used:
        from dataclasses import replace

        return replace(
            result,
            solidity_label=material.solidity_label or "Standard",
        )
    return result
