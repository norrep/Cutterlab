"""Ergonomics Solver — Sprint 6.5.3 P0.

Répond à : quelle stratégie de prise en main permet d'utiliser cet outil
confortablement et sans douleur inutile ?

Choisit des profils symboliques uniquement — jamais de géométrie.
La traduction en poignée / chanfreins : Manufacturing Intelligence.

Philosophie — toujours la solution ergonomique la plus simple :
  1. Poignée minimale suffisante ?
  2. Élargir la zone d'appui ?
  3. Adoucir les arêtes supérieures ?
  4. Renforcer la prise en main ?
  5. Répartir la pression sur la paume ?
  6. Usage à deux mains ?
"""

from __future__ import annotations

from core.manufacturing_profiles import HandleProfile
from core.material_intent.types import MaterialIntent

from .ergonomics_context import (
    ERGONOMICS_FINGERTIPS_MAX_MM,
    ERGONOMICS_HAND_MAX_MM,
    ERGONOMICS_PALM_MAX_MM,
    ERGONOMICS_PINCH_MAX_MM,
    ERGONOMICS_TWO_HANDS_MIN_MM,
    HIGH_DETAIL_DENSITY,
    WIDE_GRIP_ASPECT_RATIO,
    ErgonomicsSolverInputs,
    build_ergonomics_inputs,
    evidence_for_rules,
)
from .ergonomics_models import (
    CleaningProfile,
    EdgeComfort,
    ErgonomicsDecision,
    GripIntent,
    PressureDistribution,
    VisibilityPriority,
)
from .structure_models import StructureDecision, StructureStrategy
from .types import (
    BladeSolverDecision,
    ConfidenceLevel,
    EngineeringAnalysis,
    EngineeringContext,
    EngineeringObjectives,
)

_HANDLE_LADDER: tuple[HandleProfile, ...] = (
    HandleProfile.MINIMAL,
    HandleProfile.STANDARD,
    HandleProfile.ERGONOMIC,
    HandleProfile.COMFORT,
    HandleProfile.KID_SAFE,
    HandleProfile.XL,
)


def solve_ergonomics(
    context: EngineeringContext,
    objectives: EngineeringObjectives,
    analysis: EngineeringAnalysis,
    blade_decision: BladeSolverDecision,
    structure_decision: StructureDecision,
) -> ErgonomicsDecision:
    """Résout la stratégie ergonomique — règles MVP, architecture extensible."""
    inputs = build_ergonomics_inputs(
        context,
        objectives,
        analysis,
        blade_decision,
        structure_decision,
    )
    return _solve_from_inputs(inputs, structure_decision)


def _solve_from_inputs(
    inputs: ErgonomicsSolverInputs,
    structure_decision: StructureDecision,
) -> ErgonomicsDecision:
    rule_refs: list[str] = ["R-010"]
    reasons: list[str] = ["Évaluation ergonomique — confort de prise (R-010)"]
    warnings: list[str] = []
    conflicts: list[str] = []
    confidence = ConfidenceLevel.MEDIUM

    grip = _grip_intent_for_size(inputs)
    reasons.append(_grip_reason(grip))

    handle = _handle_for_grip(grip)
    pressure = _pressure_for_grip(grip)
    edge = _edge_for_grip(grip)
    cleaning = CleaningProfile.STANDARD
    visibility = _visibility_for_grip(grip)

    rule_refs.append("R-013")
    reasons.append("Répartition de pression adaptée au geste (R-013)")

    if grip != GripIntent.PINCH:
        rule_refs.append("R-011")
        reasons.append("Échelle de poignée proportionnelle au format (R-011)")

    rule_refs.append("R-012")
    rule_refs.append("R-014")

    if edge != EdgeComfort.MINIMAL:
        rule_refs.append("R-015")

    handle, edge, visibility, cleaning, reasons = _apply_material_adjustments(
        inputs,
        grip,
        handle,
        edge,
        visibility,
        cleaning,
        reasons,
    )

    handle, edge, pressure, warnings, conflicts, reasons = _coordinate_with_structure(
        inputs,
        structure_decision,
        grip,
        handle,
        edge,
        pressure,
        warnings,
        conflicts,
        reasons,
    )

    if inputs.kid_safe or inputs.material_intent == MaterialIntent.CREATIVE_DOUGH:
        handle = _max_handle(handle, HandleProfile.KID_SAFE)
        edge = _max_edge(edge, EdgeComfort.MAX_COMFORT)
        cleaning = CleaningProfile.EASY
        reasons.append("Usage enfant ou pâte créative — confort et sécurité prioritaires")
        confidence = ConfidenceLevel.LOW

    if inputs.comfort_priority:
        edge = _max_edge(edge, EdgeComfort.COMFORT)
        reasons.append("Objectif confort actif — arêtes adoucies")

    if inputs.cleaning_priority or inputs.material_intent == MaterialIntent.FOOD_DOUGH:
        cleaning = CleaningProfile.EASY
        reasons.append("Nettoyage facilité — éviter les recoins inutiles")

    if (
        inputs.visibility_priority
        or inputs.material_intent == MaterialIntent.POLYMER_CLAY
        or inputs.feature_density >= HIGH_DETAIL_DENSITY
    ):
        visibility = VisibilityPriority.PRESERVE
        handle = _cap_handle(handle, HandleProfile.ERGONOMIC)
        reasons.append("Visibilité du dessin prioritaire — poignée compacte (R-012)")

    if inputs.max_dimension_mm >= ERGONOMICS_PALM_MAX_MM:
        confidence = ConfidenceLevel.LOW

    unique_rules = tuple(dict.fromkeys(rule_refs))
    return ErgonomicsDecision(
        grip_intent=grip,
        handle_profile=handle,
        pressure_distribution=pressure,
        edge_comfort=edge,
        cleaning_profile=cleaning,
        visibility_priority=visibility,
        rule_refs=unique_rules,
        reasons=tuple(reasons),
        confidence=confidence,
        rule_evidence=evidence_for_rules(unique_rules),
        conflicts=tuple(conflicts),
        warnings=tuple(warnings),
    )


def _grip_intent_for_size(inputs: ErgonomicsSolverInputs) -> GripIntent:
    size = inputs.max_dimension_mm
    if size < ERGONOMICS_PINCH_MAX_MM:
        return GripIntent.PINCH
    if size < ERGONOMICS_FINGERTIPS_MAX_MM:
        return GripIntent.FINGERTIPS
    if size < ERGONOMICS_HAND_MAX_MM:
        return GripIntent.HAND
    if size < ERGONOMICS_PALM_MAX_MM:
        return GripIntent.PALM
    if (
        size >= ERGONOMICS_TWO_HANDS_MIN_MM
        and inputs.aspect_ratio < WIDE_GRIP_ASPECT_RATIO
    ):
        return GripIntent.TWO_HANDS
    return GripIntent.PALM


def _grip_reason(grip: GripIntent) -> str:
    mapping = {
        GripIntent.PINCH: "Très petit format — prise en pince (PINCH)",
        GripIntent.FINGERTIPS: "Petit format — prise multi-doigts (FINGERTIPS)",
        GripIntent.HAND: "Format moyen — prise classique d'une main (HAND)",
        GripIntent.PALM: "Grand format — pression répartie sur la paume (PALM)",
        GripIntent.TWO_HANDS: "Très grand format — usage à deux mains envisagé (TWO_HANDS)",
    }
    return mapping[grip]


def _handle_for_grip(grip: GripIntent) -> HandleProfile:
    return {
        GripIntent.PINCH: HandleProfile.MINIMAL,
        GripIntent.FINGERTIPS: HandleProfile.STANDARD,
        GripIntent.HAND: HandleProfile.ERGONOMIC,
        GripIntent.PALM: HandleProfile.COMFORT,
        GripIntent.TWO_HANDS: HandleProfile.XL,
    }[grip]


def _pressure_for_grip(grip: GripIntent) -> PressureDistribution:
    return {
        GripIntent.PINCH: PressureDistribution.LOCAL,
        GripIntent.FINGERTIPS: PressureDistribution.LOCAL,
        GripIntent.HAND: PressureDistribution.BALANCED,
        GripIntent.PALM: PressureDistribution.PALM_SPREAD,
        GripIntent.TWO_HANDS: PressureDistribution.TWO_HAND,
    }[grip]


def _edge_for_grip(grip: GripIntent) -> EdgeComfort:
    return {
        GripIntent.PINCH: EdgeComfort.SOFTENED,
        GripIntent.FINGERTIPS: EdgeComfort.SOFTENED,
        GripIntent.HAND: EdgeComfort.SOFTENED,
        GripIntent.PALM: EdgeComfort.COMFORT,
        GripIntent.TWO_HANDS: EdgeComfort.COMFORT,
    }[grip]


def _visibility_for_grip(grip: GripIntent) -> VisibilityPriority:
    if grip in {GripIntent.PINCH, GripIntent.FINGERTIPS}:
        return VisibilityPriority.PRESERVE
    if grip == GripIntent.HAND:
        return VisibilityPriority.BALANCED
    return VisibilityPriority.SECONDARY


def _apply_material_adjustments(
    inputs: ErgonomicsSolverInputs,
    grip: GripIntent,
    handle: HandleProfile,
    edge: EdgeComfort,
    visibility: VisibilityPriority,
    cleaning: CleaningProfile,
    reasons: list[str],
) -> tuple[HandleProfile, EdgeComfort, VisibilityPriority, CleaningProfile, list[str]]:
    if inputs.material_intent == MaterialIntent.CLAY:
        edge = _max_edge(edge, EdgeComfort.SOFTENED)
        if grip in {GripIntent.PALM, GripIntent.TWO_HANDS}:
            pressure_note = "Argile — pression importante, confort et répartition prioritaires"
            reasons.append(pressure_note)

    elif inputs.material_intent == MaterialIntent.FOOD_DOUGH:
        edge = _max_edge(edge, EdgeComfort.SOFTENED)
        cleaning = CleaningProfile.EASY
        reasons.append("Pâte alimentaire — prise confortable et nettoyage facilité")

    elif inputs.material_intent == MaterialIntent.CREATIVE_DOUGH:
        handle = _max_handle(handle, HandleProfile.KID_SAFE)
        edge = EdgeComfort.MAX_COMFORT
        cleaning = CleaningProfile.EASY
        reasons.append("Pâte créative — confort renforcé et arêtes très adoucies")

    elif inputs.material_intent == MaterialIntent.POLYMER_CLAY:
        if grip == GripIntent.PINCH:
            handle = HandleProfile.MINIMAL
        else:
            handle = _cap_handle(handle, HandleProfile.STANDARD)
        visibility = VisibilityPriority.PRESERVE
        reasons.append("Argile polymère — précision et visibilité, poignée compacte")

    return handle, edge, visibility, cleaning, reasons


def _coordinate_with_structure(
    inputs: ErgonomicsSolverInputs,
    structure_decision: StructureDecision,
    grip: GripIntent,
    handle: HandleProfile,
    edge: EdgeComfort,
    pressure: PressureDistribution,
    warnings: list[str],
    conflicts: list[str],
    reasons: list[str],
) -> tuple[
    HandleProfile,
    EdgeComfort,
    PressureDistribution,
    list[str],
    list[str],
    list[str],
]:
    strategy = structure_decision.strategy

    if strategy in {
        StructureStrategy.SINGLE_RIB,
        StructureStrategy.MULTI_RIB,
        StructureStrategy.GRID,
    }:
        warnings.append(
            "Les traverses structurelles ne constituent pas des zones de prise"
        )

    if structure_decision.handle_profile != HandleProfile.MINIMAL:
        reasons.append(
            "Poignée structurelle existante sert de base ergonomique"
        )
        if grip in {GripIntent.PINCH, GripIntent.FINGERTIPS}:
            if inputs.material_intent != MaterialIntent.POLYMER_CLAY:
                handle = _max_handle(handle, structure_decision.handle_profile)
        else:
            handle = _max_handle(handle, structure_decision.handle_profile)

    if strategy == StructureStrategy.GRID:
        handle = _cap_handle(handle, HandleProfile.COMFORT)
        warnings.append(
            "Structure lourde susceptible de réduire la zone de prise confortable"
        )
        if grip in {GripIntent.HAND, GripIntent.FINGERTIPS}:
            conflicts.append(
                "Réseau structurel dense sur un format encore maniable — "
                "confort de prise potentiellement réduit"
            )
        reasons.append(
            "Stratégie GRID — pas de poignée massive supplémentaire"
        )

    if (
        structure_decision.reinforcement_profile.value
        in {"heavy", "industrial"}
        and grip in {GripIntent.PINCH, GripIntent.FINGERTIPS, GripIntent.HAND}
    ):
        conflicts.append(
            "Rigidité structurelle élevée — attention à ne pas sacrifier le confort"
        )
        reasons.append(
            "Besoin de rigidité structurelle — confort de prise maintenu"
        )

    return handle, edge, pressure, warnings, conflicts, reasons


def _handle_index(profile: HandleProfile) -> int:
    return _HANDLE_LADDER.index(profile)


def _max_handle(current: HandleProfile, candidate: HandleProfile) -> HandleProfile:
    return _HANDLE_LADDER[max(_handle_index(current), _handle_index(candidate))]


def _cap_handle(current: HandleProfile, ceiling: HandleProfile) -> HandleProfile:
    return _HANDLE_LADDER[min(_handle_index(current), _handle_index(ceiling))]


_EDGE_LADDER: tuple[EdgeComfort, ...] = (
    EdgeComfort.MINIMAL,
    EdgeComfort.SOFTENED,
    EdgeComfort.COMFORT,
    EdgeComfort.MAX_COMFORT,
)


def _edge_index(level: EdgeComfort) -> int:
    return _EDGE_LADDER.index(level)


def _max_edge(current: EdgeComfort, candidate: EdgeComfort) -> EdgeComfort:
    return _EDGE_LADDER[max(_edge_index(current), _edge_index(candidate))]
