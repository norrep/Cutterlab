"""Blade Solver — Sprint 6.5.1.

Choisit un BladeProfile symbolique uniquement.
Aucune valeur physique (mm, °) — voir manufacturing_intelligence.blade_mapping.
"""

from __future__ import annotations

from core.manufacturing_profiles import BladeProfile
from core.material_intent.types import MaterialIntent

from .types import (
    BladeSolverDecision,
    ConfidenceLevel,
    EngineeringAnalysis,
    EngineeringContext,
    EngineeringObjective,
    EngineeringObjectives,
)


def solve_blade(
    context: EngineeringContext,
    objectives: EngineeringObjectives,
    analysis: EngineeringAnalysis,
) -> BladeSolverDecision:
    """Résout le profil lame — règles MVP simples, architecture extensible."""
    flags = set(analysis.flags)
    material = context.material.intent
    objectives_used: list[str] = [objectives.primary.value]
    rule_refs: list[str] = []
    reasons: list[str] = []

    if "kid_safe" in flags and material == MaterialIntent.CREATIVE_DOUGH:
        profile = BladeProfile.HEAVY_DUTY
        rule_refs.extend(["R-002", "R-006", "R-008"])
        reasons.append("Usage enfant + pâte créative — solidité lame prioritaire")
        objectives_used.extend(
            [EngineeringObjective.SAFETY.value, EngineeringObjective.ROBUSTNESS.value]
        )
        confidence = ConfidenceLevel.MEDIUM
    elif "large_cutter" in flags and material == MaterialIntent.FOOD_DOUGH:
        profile = BladeProfile.REINFORCED
        rule_refs.extend(["R-002", "R-008"])
        reasons.append("Grand format + matière alimentaire — lame renforcée")
        objectives_used.extend(
            [EngineeringObjective.ROBUSTNESS.value, EngineeringObjective.CUTTING.value]
        )
        confidence = ConfidenceLevel.MEDIUM
    elif "high_detail" in flags and material == MaterialIntent.CLAY:
        profile = BladeProfile.FINE
        rule_refs.extend(["R-001", "R-005"])
        reasons.append("Argile + détail élevé — profil lame fin")
        objectives_used.append(EngineeringObjective.FIDELITY.value)
        confidence = ConfidenceLevel.MEDIUM
    elif objectives.primary == EngineeringObjective.FIDELITY and "high_detail" in flags:
        profile = BladeProfile.FINE
        rule_refs.extend(["R-001", "R-005"])
        reasons.append("Objectif fidélité + détail élevé")
        confidence = ConfidenceLevel.LOW
    elif objectives.primary == EngineeringObjective.ROBUSTNESS or "large_cutter" in flags:
        profile = BladeProfile.REINFORCED
        rule_refs.extend(["R-002", "R-008"])
        reasons.append("Robustesse prioritaire ou grand format")
        objectives_used.append(EngineeringObjective.ROBUSTNESS.value)
        confidence = ConfidenceLevel.MEDIUM
    else:
        profile = BladeProfile.STANDARD
        rule_refs.append("R-002")
        reasons.append("Cas général — profil lame standard")
        confidence = ConfidenceLevel.MEDIUM

    return BladeSolverDecision(
        profile_id=profile.value,
        rule_refs=tuple(dict.fromkeys(rule_refs)),
        reasons=tuple(reasons),
        objectives_used=tuple(dict.fromkeys(objectives_used)),
        confidence=confidence,
    )
