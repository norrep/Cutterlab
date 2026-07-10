"""Structure Solver — contexte dérivé Sprint 6.5.2.

Centralise les seuils provisoires et la projection du EngineeringContext
vers des entrées stables pour le solver.
"""

from __future__ import annotations

from dataclasses import dataclass

from core.material_intent.types import MaterialIntent

from .structure_models import EvidenceLevel
from .types import (
    BladeSolverDecision,
    EngineeringAnalysis,
    EngineeringContext,
    EngineeringObjectives,
)

# ---------------------------------------------------------------------------
# Seuils provisoires — hypothèses à calibrer via Field Notes (R-006, R-008).
# ---------------------------------------------------------------------------

STRUCTURE_NONE_MAX_MM = 80.0
"""Hypothèse R-006 — en dessous : pas de renfort structurel."""

STRUCTURE_LARGE_MIN_MM = 100.0
"""Hypothèse R-008 — grand cutter : renfort léger minimum."""

STRUCTURE_VERY_LARGE_MIN_MM = 130.0
"""Hypothèse — très grand format : renfort standard."""

STRUCTURE_GRID_MIN_MM = 150.0
"""Hypothèse — réseau complet réservé aux très grands formats complexes."""

HIGH_COMPLEXITY_DENSITY = 0.65
"""Aligné sur derive_analysis — détail élevé."""

VERY_HIGH_COMPLEXITY_DENSITY = 0.85
"""Hypothèse — dessin très dense → palier supplémentaire."""

WIDE_ASPECT_RATIO = 1.25
"""Hypothèse — forme allongée horizontalement."""

TALL_ASPECT_RATIO = 0.8
"""Hypothèse — forme allongée verticalement."""

STRUCTURE_RULE_EVIDENCE: dict[str, EvidenceLevel] = {
    "R-006": EvidenceLevel.HYPOTHESIS,
    "R-007": EvidenceLevel.HYPOTHESIS,
    "R-008": EvidenceLevel.HYPOTHESIS,
    "R-009": EvidenceLevel.HYPOTHESIS,
}


@dataclass(frozen=True, slots=True)
class StructureSolverInputs:
    """Entrées normalisées — indépendantes de Three.js / géométrie mesh."""

    max_dimension_mm: float
    width_mm: float
    height_mm: float
    aspect_ratio: float
    feature_density: float
    detail_level: str
    flags: frozenset[str]
    blade_profile_id: str
    material_intent: MaterialIntent
    estimated_stiffness: str
    kid_safe: bool
    robustness_priority: bool


def build_structure_inputs(
    context: EngineeringContext,
    objectives: EngineeringObjectives,
    analysis: EngineeringAnalysis,
    blade_decision: BladeSolverDecision,
) -> StructureSolverInputs:
    """Projette le contexte engineering vers des entrées structurelles."""
    size = context.size
    if size is not None:
        max_dimension_mm = size.max_dimension_mm
        width_mm = size.width_mm
        height_mm = size.height_mm
        aspect_ratio = size.aspect_ratio
    else:
        width_mm = context.tool.width_mm
        height_mm = context.tool.height_mm or width_mm
        max_dimension_mm = max(width_mm, height_mm)
        aspect_ratio = context.drawing.aspect_ratio

    return StructureSolverInputs(
        max_dimension_mm=max_dimension_mm,
        width_mm=width_mm,
        height_mm=height_mm,
        aspect_ratio=aspect_ratio,
        feature_density=analysis.feature_density,
        detail_level=context.drawing.detail_level.lower(),
        flags=frozenset(analysis.flags),
        blade_profile_id=blade_decision.profile_id,
        material_intent=context.material.intent,
        estimated_stiffness=analysis.estimated_stiffness,
        kid_safe=context.user.kid_safe,
        robustness_priority=objectives.primary.value == "robustness",
    )


def evidence_for_rules(rule_refs: tuple[str, ...]) -> tuple[tuple[str, EvidenceLevel], ...]:
    """Associe chaque règle citée à son niveau de preuve documenté."""
    return tuple(
        (rule, STRUCTURE_RULE_EVIDENCE.get(rule, EvidenceLevel.HYPOTHESIS))
        for rule in rule_refs
    )
