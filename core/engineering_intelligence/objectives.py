"""Engineering Objectives — dérivation Sprint 6.5.1."""

from __future__ import annotations

from core.material_intent.types import MaterialIntent

from .types import (
    EngineeringContext,
    EngineeringObjective,
    EngineeringObjectives,
    ObjectiveWeight,
)

_DEFAULT_WEIGHTS: tuple[tuple[EngineeringObjective, float], ...] = (
    (EngineeringObjective.FIDELITY, 0.15),
    (EngineeringObjective.CUTTING, 0.20),
    (EngineeringObjective.ROBUSTNESS, 0.20),
    (EngineeringObjective.COMFORT, 0.10),
    (EngineeringObjective.CLEANING, 0.10),
    (EngineeringObjective.MANUFACTURABILITY, 0.15),
    (EngineeringObjective.COST, 0.10),
)

_MATERIAL_PRIMARY: dict[MaterialIntent, EngineeringObjective] = {
    MaterialIntent.CLAY: EngineeringObjective.ROBUSTNESS,
    MaterialIntent.FOOD_DOUGH: EngineeringObjective.CLEANING,
    MaterialIntent.CREATIVE_DOUGH: EngineeringObjective.FIDELITY,
    MaterialIntent.POLYMER_CLAY: EngineeringObjective.FIDELITY,
}


def derive_objectives(context: EngineeringContext) -> EngineeringObjectives:
    """Priorités actives — aucune décision géométrique."""
    weights = list(_DEFAULT_WEIGHTS)
    primary = _MATERIAL_PRIMARY.get(context.material.intent, EngineeringObjective.CUTTING)

    if context.user.kid_safe:
        weights = [
            (EngineeringObjective.SAFETY, 0.35),
            (EngineeringObjective.ROBUSTNESS, 0.30),
            (EngineeringObjective.COMFORT, 0.15),
            (EngineeringObjective.FIDELITY, 0.10),
            (EngineeringObjective.MANUFACTURABILITY, 0.10),
        ]
        primary = EngineeringObjective.SAFETY

    active = tuple(
        ObjectiveWeight(objective=obj, weight=weight, source="material")
        for obj, weight in weights
    )
    return EngineeringObjectives(
        active=active,
        primary=primary,
        rationale=f"MaterialIntent={context.material.intent.value}",
    )
