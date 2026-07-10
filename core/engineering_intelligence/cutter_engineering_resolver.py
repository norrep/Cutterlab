"""Pipeline Engineering unifié — Material → Blade → Structure → Ergonomics (Sprint 6.5.3 ter).

Point d'entrée unique Atelier : ``resolve_cutter_engineering()`` → ``EngineeringResolvedCutter``.

Alias temporaires (rétrocompat — à retirer quand les appelants migreront) :
- ``CutterEngineeringResolution`` → ``EngineeringResolvedCutter``
- ``engineering_fragment`` (property) → ``engineering_intelligence``
- ``structure_fallback_used`` → doublon explicite de ``fallback_used["structure"]``
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from cutter_engine import CutterParams
from core.manufacturing_intelligence import resolve_blade_physical
from core.manufacturing_intelligence.blade_mapping import BladePhysicalParameters
from core.manufacturing_intelligence.ergonomics_mapping import (
    ErgonomicsPhysicalParameters,
    resolve_ergonomics_physical,
)
from core.manufacturing_intelligence.structure_mapping import (
    StructurePhysicalParameters,
    resolve_structure_physical,
)
from core.manufacturing_profiles import HandleProfile, ReinforcementProfile
from core.material_intent import MaterialIntelligence, MaterialUserOverrides
from core.material_intent.parameters import MaterialResolveResult
from core.workshop_size import WorkshopSizeSpec

from .analysis import derive_analysis
from .ergonomics_bridge import ErgonomicsIntegrationResult, apply_ergonomics_physical
from .ergonomics_models import ErgonomicsDecision
from .ergonomics_solver import solve_ergonomics
from .objectives import derive_objectives
from .structure_bridge import integrate_structure_solver_from_material
from .structure_models import (
    ReinforcementOrientation,
    StructureDecision,
    StructureStrategy,
)
from .types import BladeSolverDecision, ConfidenceLevel
from .workshop_bridge import build_engineering_context, integrate_blade_solver


@dataclass(frozen=True, slots=True)
class EngineeringResolvedCutter:
    """Résultat unifié du pipeline Engineering pour cutters Atelier."""

    material: MaterialResolveResult
    cutter_params: CutterParams
    blade_decision: BladeSolverDecision
    structure_decision: StructureDecision | None
    ergonomics_decision: ErgonomicsDecision
    blade_physical: BladePhysicalParameters
    structure_physical: StructurePhysicalParameters | None
    ergonomics_physical: ErgonomicsPhysicalParameters
    engineering_intelligence: dict[str, Any]
    companion_messages: tuple[str, ...]
    low_confidence_note: str | None
    solidity_label: str
    warnings: tuple[str, ...]
    unsupported_features: tuple[str, ...]
    fallback_used: dict[str, bool]
    ergonomics_applied: dict[str, Any]
    ergonomics_had_visible_effect: bool
    structure_fallback_used: bool

    @property
    def engineering_fragment(self) -> dict[str, Any]:
        """Alias rétrocompat temporaire — préférer ``engineering_intelligence``."""
        return self.engineering_intelligence


# Alias rétrocompat temporaire — préférer EngineeringResolvedCutter (Sprint 6.5.3 ter).
CutterEngineeringResolution = EngineeringResolvedCutter


def companion_structure_decision(
    resolution: EngineeringResolvedCutter,
) -> StructureDecision | None:
    """Décision structure pour Companion — uniquement si renfort réel (pas fallback)."""
    if resolution.structure_fallback_used or resolution.structure_decision is None:
        return None
    return resolution.structure_decision


def _neutral_structure_decision() -> StructureDecision:
    """Décision structure neutre — alimente l'Ergonomics Solver en fallback structure."""
    return StructureDecision(
        reinforcement_profile=ReinforcementProfile.NONE,
        handle_profile=HandleProfile.STANDARD,
        orientation=ReinforcementOrientation.NONE,
        strategy=StructureStrategy.NONE,
        rule_refs=(),
        reasons=("Structure fallback — ergonomie sur base neutre.",),
        confidence=ConfidenceLevel.MEDIUM,
    )


def _ergonomics_manifest_fragment(
    decision: ErgonomicsDecision,
    physical: ErgonomicsPhysicalParameters,
    *,
    structure_fallback_context: bool,
    applied_physical: dict[str, Any],
) -> dict[str, Any]:
    reason = decision.reasons[0] if decision.reasons else ""
    return {
        "ergonomics": {
            "gripIntent": decision.grip_intent.value,
            "handleProfile": decision.handle_profile.value,
            "pressureDistribution": decision.pressure_distribution.value,
            "edgeComfort": decision.edge_comfort.value,
            "cleaningProfile": decision.cleaning_profile.value,
            "visibilityPriority": decision.visibility_priority.value,
            "ruleRefs": list(decision.rule_refs),
            "reason": reason,
            "confidence": decision.confidence.value,
            "physical": {
                "source": physical.source,
                "applied": applied_physical,
            },
            "structureFallbackContext": structure_fallback_context,
        }
    }


def _aggregate_warnings(
    *,
    structure_warning: str | None,
    ergonomics_warnings: tuple[str, ...],
    ergonomics_decision_warnings: tuple[str, ...],
    ergonomics_integration_warnings: tuple[str, ...] = (),
) -> tuple[str, ...]:
    collected: list[str] = []
    if structure_warning:
        collected.append(structure_warning)
    collected.extend(ergonomics_decision_warnings)
    collected.extend(ergonomics_warnings)
    collected.extend(ergonomics_integration_warnings)
    return tuple(dict.fromkeys(w for w in collected if w))


def resolve_cutter_engineering(
    *,
    material_intent: str | None,
    context_id: str,
    width_mm: float,
    fine_details: bool = True,
    kid_safe: bool = False,
    size_spec: WorkshopSizeSpec | None = None,
    height_mm: float | None = None,
    max_dimension_mm: float | None = None,
    aspect_ratio: float | None = None,
    size_class: str | None = None,
) -> EngineeringResolvedCutter:
    """Material → Blade → Structure → Ergonomics → Manufacturing → EngineeringResolvedCutter."""
    material = MaterialIntelligence.resolve(
        material_intent,
        tool_type="cutter",
        overrides=MaterialUserOverrides(fine_details=fine_details),
    )

    computed_width = (
        size_spec.computed_width_mm
        if size_spec
        else (width_mm if height_mm is None else width_mm)
    )
    computed_height = (
        size_spec.computed_height_mm
        if size_spec
        else (height_mm if height_mm is not None else width_mm)
    )
    max_dimension = (
        size_spec.max_dimension_mm
        if size_spec
        else (max_dimension_mm if max_dimension_mm is not None else width_mm)
    )
    resolved_aspect = (
        size_spec.aspect_ratio
        if size_spec
        else (aspect_ratio if aspect_ratio is not None else 1.0)
    )
    resolved_size_class = (
        size_spec.size_class.value if size_spec else size_class
    )

    blade = integrate_blade_solver(
        material,
        context_id=context_id,
        product_type="cutter",
        width_mm=computed_width,
        height_mm=computed_height,
        max_dimension_mm=max_dimension,
        aspect_ratio=resolved_aspect,
        size_class=resolved_size_class,
        fine_details=fine_details,
        kid_safe=kid_safe,
    )
    structure = integrate_structure_solver_from_material(
        material,
        blade.cutter_params,
        blade.decision,
        context_id=context_id,
        product_type="cutter",
        width_mm=computed_width,
        height_mm=computed_height,
        max_dimension_mm=max_dimension,
        aspect_ratio=resolved_aspect,
        size_class=resolved_size_class,
        fine_details=fine_details,
        kid_safe=kid_safe,
    )

    structure_for_ergonomics = (
        structure.decision
        if structure.decision is not None
        else _neutral_structure_decision()
    )
    context = build_engineering_context(
        material,
        context_id=context_id,
        product_type="cutter",
        width_mm=computed_width,
        height_mm=computed_height,
        max_dimension_mm=max_dimension,
        aspect_ratio=resolved_aspect,
        size_class=resolved_size_class,
        fine_details=fine_details,
        kid_safe=kid_safe,
    )
    objectives = derive_objectives(context)
    analysis = derive_analysis(context)
    ergonomics_decision = solve_ergonomics(
        context,
        objectives,
        analysis,
        blade.decision,
        structure_for_ergonomics,
    )

    blade_physical = resolve_blade_physical(blade.decision.profile_id)
    structure_physical = (
        resolve_structure_physical(structure.decision)
        if structure.decision is not None
        else None
    )
    ergonomics_mapping = resolve_ergonomics_physical(
        ergonomics_decision,
        max_dimension_mm=max_dimension,
        width_mm=computed_width,
        height_mm=computed_height,
        structure_physical=structure_physical,
        structure_strategy=structure_for_ergonomics.strategy,
    )

    ergonomics_integration = apply_ergonomics_physical(
        structure.cutter_params,
        ergonomics_mapping.parameters,
        structure_physical=structure_physical,
        cleaning_profile=ergonomics_decision.cleaning_profile,
    )

    engineering_intelligence = dict(blade.manifest_fragment)
    engineering_intelligence.update(structure.manifest_fragment)
    engineering_intelligence.update(
        _ergonomics_manifest_fragment(
            ergonomics_decision,
            ergonomics_mapping.parameters,
            structure_fallback_context=structure.fallback_used,
            applied_physical=ergonomics_integration.applied_physical,
        )
    )

    solidity_label = (
        structure.solidity_label
        if not structure.fallback_used
        else (material.solidity_label or "Standard")
    )

    warnings = _aggregate_warnings(
        structure_warning=structure.warning,
        ergonomics_warnings=ergonomics_mapping.warnings,
        ergonomics_decision_warnings=ergonomics_decision.warnings,
        ergonomics_integration_warnings=ergonomics_integration.warnings,
    )
    fallback_used = {
        "structure": structure.fallback_used,
    }

    structure_for_companion = (
        None
        if structure.fallback_used or structure.decision is None
        else structure.decision
    )
    from core.companion.messages import build_companion_messages

    companion_messages, low_confidence_note = build_companion_messages(
        material,
        blade.decision,
        structure_for_companion,
        ergonomics_decision=ergonomics_decision,
        ergonomics_had_visible_effect=ergonomics_integration.had_visible_effect,
    )

    return EngineeringResolvedCutter(
        material=material,
        cutter_params=ergonomics_integration.cutter_params,
        blade_decision=blade.decision,
        structure_decision=structure.decision,
        ergonomics_decision=ergonomics_decision,
        blade_physical=blade_physical,
        structure_physical=structure_physical,
        ergonomics_physical=ergonomics_mapping.parameters,
        engineering_intelligence=engineering_intelligence,
        companion_messages=tuple(companion_messages),
        low_confidence_note=low_confidence_note,
        solidity_label=solidity_label,
        warnings=warnings,
        unsupported_features=ergonomics_mapping.unsupported_features,
        fallback_used=fallback_used,
        ergonomics_applied=ergonomics_integration.applied_physical,
        ergonomics_had_visible_effect=ergonomics_integration.had_visible_effect,
        structure_fallback_used=structure.fallback_used,
    )
