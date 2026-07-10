"""Ergonomics Solver — contexte dérivé Sprint 6.5.3 P0.

Centralise les seuils provisoires et la projection du EngineeringContext
vers des entrées stables pour le solver.
"""

from __future__ import annotations

from dataclasses import dataclass

from core.material_intent.types import MaterialIntent

from .structure_models import EvidenceLevel, StructureDecision
from .types import (
    BladeSolverDecision,
    EngineeringAnalysis,
    EngineeringContext,
    EngineeringObjectives,
)

# ---------------------------------------------------------------------------
# Seuils provisoires — hypothèses à calibrer via Field Notes (R-010 → R-015).
# ---------------------------------------------------------------------------

ERGONOMICS_PINCH_MAX_MM = 35.0
"""Hypothèse — très petit outil : prise entre deux doigts."""

ERGONOMICS_FINGERTIPS_MAX_MM = 70.0
"""Hypothèse — petit outil : prise multi-doigts."""

ERGONOMICS_HAND_MAX_MM = 120.0
"""Hypothèse — format moyen : prise classique d'une main."""

ERGONOMICS_PALM_MAX_MM = 180.0
"""Hypothèse — grand outil : pression répartie sur la paume."""

ERGONOMICS_TWO_HANDS_MIN_MM = 180.0
"""Hypothèse — très grand outil : usage à deux mains possible."""

WIDE_GRIP_ASPECT_RATIO = 1.75
"""Hypothèse — forme très allongée : prise paume plutôt que deux mains."""

HIGH_DETAIL_DENSITY = 0.65
"""Aligné sur derive_analysis — détail élevé."""

ERGONOMICS_RULE_EVIDENCE: dict[str, EvidenceLevel] = {
    "R-010": EvidenceLevel.HYPOTHESIS,
    "R-011": EvidenceLevel.HYPOTHESIS,
    "R-012": EvidenceLevel.HYPOTHESIS,
    "R-013": EvidenceLevel.HYPOTHESIS,
    "R-014": EvidenceLevel.HYPOTHESIS,
    "R-015": EvidenceLevel.HYPOTHESIS,
}


@dataclass(frozen=True, slots=True)
class ErgonomicsSolverInputs:
    """Entrées normalisées — indépendantes de Three.js / géométrie mesh."""

    max_dimension_mm: float
    width_mm: float
    height_mm: float
    size_class: str
    aspect_ratio: float
    feature_density: float
    complexity: str
    detail_level: str
    flags: frozenset[str]
    material_intent: MaterialIntent
    kid_safe: bool
    blade_profile_id: str
    structure_handle_profile: str
    structure_strategy: str
    structure_reinforcement: str
    comfort_priority: bool
    cleaning_priority: bool
    visibility_priority: bool


def build_ergonomics_inputs(
    context: EngineeringContext,
    objectives: EngineeringObjectives,
    analysis: EngineeringAnalysis,
    blade_decision: BladeSolverDecision,
    structure_decision: StructureDecision,
) -> ErgonomicsSolverInputs:
    """Projette le contexte engineering vers des entrées ergonomiques."""
    size = context.size
    if size is not None:
        max_dimension_mm = size.max_dimension_mm
        width_mm = size.width_mm
        height_mm = size.height_mm
        aspect_ratio = size.aspect_ratio
        size_class = size.size_class
    else:
        width_mm = context.tool.width_mm
        height_mm = context.tool.height_mm or width_mm
        max_dimension_mm = max(width_mm, height_mm)
        aspect_ratio = context.drawing.aspect_ratio
        size_class = "MEDIUM"

    from .types import EngineeringObjective

    comfort_priority = objectives.primary.value in {
        EngineeringObjective.COMFORT.value,
        EngineeringObjective.SAFETY.value,
    }
    cleaning_priority = objectives.primary.value == EngineeringObjective.CLEANING.value
    visibility_priority = objectives.primary.value == EngineeringObjective.FIDELITY.value

    return ErgonomicsSolverInputs(
        max_dimension_mm=max_dimension_mm,
        width_mm=width_mm,
        height_mm=height_mm,
        size_class=size_class,
        aspect_ratio=aspect_ratio,
        feature_density=analysis.feature_density,
        complexity=context.drawing.complexity.lower(),
        detail_level=context.drawing.detail_level.lower(),
        flags=frozenset(analysis.flags),
        material_intent=context.material.intent,
        kid_safe=context.user.kid_safe,
        blade_profile_id=blade_decision.profile_id,
        structure_handle_profile=structure_decision.handle_profile.value,
        structure_strategy=structure_decision.strategy.value,
        structure_reinforcement=structure_decision.reinforcement_profile.value,
        comfort_priority=comfort_priority,
        cleaning_priority=cleaning_priority,
        visibility_priority=visibility_priority,
    )


def evidence_for_rules(rule_refs: tuple[str, ...]) -> tuple[tuple[str, EvidenceLevel], ...]:
    """Associe chaque règle citée à son niveau de preuve documenté."""
    return tuple(
        (rule, ERGONOMICS_RULE_EVIDENCE.get(rule, EvidenceLevel.HYPOTHESIS))
        for rule in rule_refs
    )
