"""Structure Solver — Sprint 6.5.2 P0.

Répond à : comment obtenir un cutter suffisamment rigide,
avec le minimum de matière supplémentaire ?

Choisit des profils symboliques uniquement — jamais de géométrie.
La traduction en nervures / parois : Manufacturing Intelligence.

Philosophie — toujours la solution la moins intrusive :
  1. Rien faire
  2. Transition lame ↔ poignée
  3. Renforcer la poignée
  4. Traverse unique
  5. Traverses multiples
  6. Réseau complet
"""

from __future__ import annotations

from core.manufacturing_profiles import BladeProfile, HandleProfile, ReinforcementProfile
from core.material_intent.types import MaterialIntent

from .structure_context import (
    HIGH_COMPLEXITY_DENSITY,
    STRUCTURE_GRID_MIN_MM,
    STRUCTURE_LARGE_MIN_MM,
    STRUCTURE_NONE_MAX_MM,
    STRUCTURE_VERY_LARGE_MIN_MM,
    TALL_ASPECT_RATIO,
    VERY_HIGH_COMPLEXITY_DENSITY,
    WIDE_ASPECT_RATIO,
    StructureSolverInputs,
    build_structure_inputs,
    evidence_for_rules,
)
from .structure_models import (
    ReinforcementOrientation,
    StructureDecision,
    StructureStrategy,
)
from .types import (
    BladeSolverDecision,
    ConfidenceLevel,
    EngineeringAnalysis,
    EngineeringContext,
    EngineeringObjectives,
)

_REINFORCEMENT_LADDER: tuple[ReinforcementProfile, ...] = (
    ReinforcementProfile.NONE,
    ReinforcementProfile.LIGHT,
    ReinforcementProfile.STANDARD,
    ReinforcementProfile.HEAVY,
    ReinforcementProfile.INDUSTRIAL,
)


def solve_structure(
    context: EngineeringContext,
    objectives: EngineeringObjectives,
    analysis: EngineeringAnalysis,
    blade_decision: BladeSolverDecision,
) -> StructureDecision:
    """Résout le besoin structurel — règles MVP, architecture extensible."""
    inputs = build_structure_inputs(context, objectives, analysis, blade_decision)
    return _solve_from_inputs(inputs)


def _solve_from_inputs(inputs: StructureSolverInputs) -> StructureDecision:
    rule_refs: list[str] = []
    reasons: list[str] = []

    reinforcement = ReinforcementProfile.NONE
    strategy = StructureStrategy.NONE
    orientation = ReinforcementOrientation.NONE
    handle = _default_handle(inputs)
    confidence = ConfidenceLevel.MEDIUM

    high_detail = "high_detail" in inputs.flags
    large_cutter = "large_cutter" in inputs.flags
    very_complex = (
        high_detail
        or inputs.feature_density >= HIGH_COMPLEXITY_DENSITY
        or inputs.detail_level in {"fine", "high"}
    )
    extremely_complex = inputs.feature_density >= VERY_HIGH_COMPLEXITY_DENSITY

    # --- Palier 0 : petit cutter, faible contrainte → rien faire (R-006 hypothèse) ---
    if inputs.max_dimension_mm < STRUCTURE_NONE_MAX_MM and not very_complex:
        reasons.append(
            "Petit format sous le seuil R-006 — aucun renfort structurel nécessaire"
        )
        return _finalize(
            reinforcement,
            handle,
            orientation,
            strategy,
            rule_refs,
            reasons,
            confidence,
        )

    # --- À partir d'ici : un renfort ou une adaptation est envisagé ---
    rule_refs.append("R-006")
    reasons.append("Seuil R-006 atteint — évaluation structurelle requise")

    # --- Palier 1 : transition lame ↔ poignée avant tout renfort lourd ---
    if (
        inputs.max_dimension_mm < STRUCTURE_LARGE_MIN_MM
        and inputs.blade_profile_id
        in {BladeProfile.REINFORCED.value, BladeProfile.HEAVY_DUTY.value}
    ):
        reinforcement = ReinforcementProfile.LIGHT
        strategy = StructureStrategy.HANDLE_ONLY
        orientation = ReinforcementOrientation.NONE
        reasons.append(
            "Lame déjà renforcée — améliorer d'abord la transition poignée (moins intrusif)"
        )
        rule_refs.append("R-008")
        return _apply_complexity_and_material_caps(
            inputs,
            reinforcement,
            handle,
            orientation,
            strategy,
            rule_refs,
            reasons,
            confidence,
        )

    # --- Palier 2 : grand cutter → renfort léger + traverse unique (R-008 hypothèse) ---
    if large_cutter and inputs.max_dimension_mm < STRUCTURE_VERY_LARGE_MIN_MM:
        reinforcement = ReinforcementProfile.LIGHT
        strategy = StructureStrategy.SINGLE_RIB
        orientation = _orientation_for_aspect(inputs.aspect_ratio)
        reasons.append("Grand format — renfort léger et traverse unique")
        rule_refs.extend(["R-007", "R-008"])
        return _apply_complexity_and_material_caps(
            inputs,
            reinforcement,
            handle,
            orientation,
            strategy,
            rule_refs,
            reasons,
            confidence,
        )

    # --- Palier 3 : très grand → renfort standard + traverses multiples ---
    if inputs.max_dimension_mm >= STRUCTURE_VERY_LARGE_MIN_MM:
        reinforcement = ReinforcementProfile.STANDARD
        strategy = StructureStrategy.MULTI_RIB
        orientation = ReinforcementOrientation.BOTH
        reasons.append("Très grand format — renfort standard et traverses multiples")
        rule_refs.extend(["R-007", "R-008"])
        confidence = ConfidenceLevel.LOW

    # --- Palier intermédiaire : entre 80 et 100 mm sans flag large_cutter ---
    elif inputs.max_dimension_mm >= STRUCTURE_NONE_MAX_MM:
        reinforcement = ReinforcementProfile.LIGHT
        strategy = StructureStrategy.HANDLE_ONLY
        orientation = ReinforcementOrientation.GEOMETRY_DRIVEN
        reasons.append("Format moyen — renfort poignée avant traverses")
        rule_refs.append("R-008")

    # --- Palier 4 : réseau complet — dernier recours (R-007 / R-009 hypothèses) ---
    if (
        inputs.max_dimension_mm >= STRUCTURE_GRID_MIN_MM
        and extremely_complex
    ):
        reinforcement = ReinforcementProfile.HEAVY
        strategy = StructureStrategy.GRID
        orientation = ReinforcementOrientation.GEOMETRY_DRIVEN
        reasons.append(
            "Très grand format + dessin très complexe — réseau structurel complet"
        )
        rule_refs.extend(["R-009"])
        confidence = ConfidenceLevel.EXPERIMENTAL

    return _apply_complexity_and_material_caps(
        inputs,
        reinforcement,
        handle,
        orientation,
        strategy,
        rule_refs,
        reasons,
        confidence,
    )


def _default_handle(inputs: StructureSolverInputs) -> HandleProfile:
    if inputs.kid_safe:
        return HandleProfile.KID_SAFE
    if inputs.material_intent == MaterialIntent.CREATIVE_DOUGH:
        return HandleProfile.MINIMAL
    if inputs.max_dimension_mm >= STRUCTURE_VERY_LARGE_MIN_MM:
        return HandleProfile.XL
    return HandleProfile.STANDARD


def _orientation_for_aspect(aspect_ratio: float) -> ReinforcementOrientation:
    if aspect_ratio >= WIDE_ASPECT_RATIO:
        return ReinforcementOrientation.HORIZONTAL
    if aspect_ratio <= TALL_ASPECT_RATIO:
        return ReinforcementOrientation.VERTICAL
    return ReinforcementOrientation.GEOMETRY_DRIVEN


def _escalate_reinforcement(
    profile: ReinforcementProfile,
    steps: int = 1,
) -> ReinforcementProfile:
    try:
        index = _REINFORCEMENT_LADDER.index(profile)
    except ValueError:
        return profile
    next_index = min(index + steps, len(_REINFORCEMENT_LADDER) - 1)
    return _REINFORCEMENT_LADDER[next_index]


def _escalate_strategy(strategy: StructureStrategy) -> StructureStrategy:
    ladder = (
        StructureStrategy.NONE,
        StructureStrategy.HANDLE_ONLY,
        StructureStrategy.SINGLE_RIB,
        StructureStrategy.MULTI_RIB,
        StructureStrategy.GRID,
    )
    try:
        index = ladder.index(strategy)
    except ValueError:
        return strategy
    return ladder[min(index + 1, len(ladder) - 1)]


def _apply_complexity_and_material_caps(
    inputs: StructureSolverInputs,
    reinforcement: ReinforcementProfile,
    handle: HandleProfile,
    orientation: ReinforcementOrientation,
    strategy: StructureStrategy,
    rule_refs: list[str],
    reasons: list[str],
    confidence: ConfidenceLevel,
) -> StructureDecision:
    """Ajustements transversaux — complexité, matière, rigidité estimée."""

    if (
        inputs.feature_density >= HIGH_COMPLEXITY_DENSITY
        or "high_detail" in inputs.flags
    ):
        bumped = _escalate_reinforcement(reinforcement)
        if bumped != reinforcement:
            reinforcement = bumped
            strategy = _escalate_strategy(strategy)
            reasons.append("Dessin complexe — palier de renfort supplémentaire")
            if "R-009" not in rule_refs:
                rule_refs.append("R-009")

    # TODO Field Notes — recalibrer le lien estimated_stiffness → palier structurel.

    if inputs.material_intent == MaterialIntent.CREATIVE_DOUGH:
        reinforcement = _cap_reinforcement(reinforcement, ReinforcementProfile.LIGHT)
        reasons.append("Pâte créative — plafond de renfort pour garder l'outil léger")

    return _finalize(
        reinforcement,
        handle,
        orientation,
        strategy,
        rule_refs,
        reasons,
        confidence,
    )


def _cap_reinforcement(
    profile: ReinforcementProfile,
    ceiling: ReinforcementProfile,
) -> ReinforcementProfile:
    profile_index = _REINFORCEMENT_LADDER.index(profile)
    ceiling_index = _REINFORCEMENT_LADDER.index(ceiling)
    return _REINFORCEMENT_LADDER[min(profile_index, ceiling_index)]


def _finalize(
    reinforcement: ReinforcementProfile,
    handle: HandleProfile,
    orientation: ReinforcementOrientation,
    strategy: StructureStrategy,
    rule_refs: list[str],
    reasons: list[str],
    confidence: ConfidenceLevel,
) -> StructureDecision:
    unique_rules = tuple(dict.fromkeys(rule_refs))
    return StructureDecision(
        reinforcement_profile=reinforcement,
        handle_profile=handle,
        orientation=orientation,
        strategy=strategy,
        rule_refs=unique_rules,
        reasons=tuple(reasons),
        confidence=confidence,
        rule_evidence=evidence_for_rules(unique_rules),
    )
