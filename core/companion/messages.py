"""Companion — traduction bénéfices utilisateur (Sprint 6.5.1 ter + 6.5.2 bis + 6.5.4)."""

from __future__ import annotations

from core.engineering_intelligence.ergonomics_models import ErgonomicsDecision, GripIntent
from core.engineering_intelligence.structure_models import StructureDecision, StructureStrategy
from core.engineering_intelligence.types import BladeSolverDecision, ConfidenceLevel
from core.manufacturing_profiles import HandleProfile
from core.material_intent.parameters import MaterialResolveResult
from core.material_intent.types import MaterialIntent

_COMPANION_INTRO = "Nous préparons automatiquement un outil adapté à votre projet."

_LOW_CONFIDENCE_NOTE = (
    "Votre dessin comporte quelques zones délicates. "
    "Nous avons choisi un compromis afin de préserver un maximum de détails."
)

_MATERIAL_CONTEXT: dict[MaterialIntent, str] = {
    MaterialIntent.CLAY: "La découpe sera adaptée à l'argile.",
    MaterialIntent.FOOD_DOUGH: "La découpe conviendra à votre pâte.",
    MaterialIntent.CREATIVE_DOUGH: "La forme restera nette dans la pâte créative.",
    MaterialIntent.POLYMER_CLAY: "Les détails tiendront dans l'argile polymère.",
}

_BLADE_BENEFITS: dict[str, str] = {
    "ultra_fine": "Les moindres détails de votre dessin seront préservés.",
    "fine": "Les petits détails de votre dessin seront préservés.",
    "standard": "La découpe sera nette et fiable pour un usage courant.",
    "reinforced": "Nous renforçons légèrement la lame pour éviter qu'elle ne se déforme.",
    "heavy_duty": "L'outil restera suffisamment robuste pour un usage quotidien.",
}

_STRUCTURE_BENEFITS: dict[StructureStrategy, str] = {
    StructureStrategy.HANDLE_ONLY: (
        "Nous renforçons la base de votre outil pour améliorer sa tenue."
    ),
    StructureStrategy.SINGLE_RIB: (
        "Une traverse discrète stabilise votre outil pendant la découpe."
    ),
    StructureStrategy.MULTI_RIB: (
        "Plusieurs renforts maintiennent une bonne rigidité sur ce format."
    ),
    StructureStrategy.GRID: (
        "La structure est renforcée dans les deux directions pour ce grand format."
    ),
}

_SKIP_PREFIXES = (
    "Material Intelligence",
    "Votre outil a été adapté pour",
    "Vous travaillez avec",
)

_COMPACT_GRIP_BENEFIT = (
    "Nous privilégions une prise compacte pour conserver la précision."
)
_EXPANDED_GRIP_BENEFIT = (
    "Nous avons élargi la zone d'appui pour améliorer le confort."
)


def _ergonomics_companion_benefit(
    decision: ErgonomicsDecision,
    *,
    had_visible_effect: bool,
) -> str | None:
    if not had_visible_effect:
        return None
    if decision.grip_intent in (GripIntent.PINCH, GripIntent.FINGERTIPS):
        return _COMPACT_GRIP_BENEFIT
    if decision.grip_intent in (GripIntent.PALM, GripIntent.TWO_HANDS):
        return _EXPANDED_GRIP_BENEFIT
    if decision.handle_profile in (
        HandleProfile.COMFORT,
        HandleProfile.XL,
        HandleProfile.ERGONOMIC,
    ):
        return _EXPANDED_GRIP_BENEFIT
    if decision.handle_profile == HandleProfile.MINIMAL:
        return _COMPACT_GRIP_BENEFIT
    return None


def _is_displayable_material_message(message: str) -> bool:
    stripped = message.strip()
    if not stripped:
        return False
    if any(stripped.startswith(prefix) for prefix in _SKIP_PREFIXES):
        return False
    if "R-" in stripped or "BladeProfile" in stripped:
        return False
    return True


def build_companion_messages(
    material: MaterialResolveResult,
    blade_decision: BladeSolverDecision | None = None,
    structure_decision: StructureDecision | None = None,
    *,
    ergonomics_decision: ErgonomicsDecision | None = None,
    ergonomics_had_visible_effect: bool = False,
    max_messages: int = 3,
) -> tuple[list[str], str | None]:
    """Retourne (companionMessages, lowConfidenceNote optionnelle)."""
    benefits: list[str] = []
    seen: set[str] = set()

    def add(message: str) -> None:
        text = message.strip()
        if not text or text in seen:
            return
        seen.add(text)
        benefits.append(text)

    if blade_decision is not None:
        blade_benefit = _BLADE_BENEFITS.get(blade_decision.profile_id)
        if blade_benefit:
            add(blade_benefit)

    if (
        structure_decision is not None
        and structure_decision.strategy != StructureStrategy.NONE
    ):
        structure_benefit = _STRUCTURE_BENEFITS.get(structure_decision.strategy)
        if structure_benefit:
            add(structure_benefit)

    if ergonomics_decision is not None:
        ergonomics_benefit = _ergonomics_companion_benefit(
            ergonomics_decision,
            had_visible_effect=ergonomics_had_visible_effect,
        )
        if ergonomics_benefit:
            add(ergonomics_benefit)

    material_context = _MATERIAL_CONTEXT.get(material.parameters.material_intent)
    if material_context:
        add(material_context)

    for message in material.parameters.companion_messages:
        if _is_displayable_material_message(message):
            add(message)
        if len(benefits) >= max_messages:
            break

    low_confidence_note: str | None = None
    low_confidence_levels = {ConfidenceLevel.LOW, ConfidenceLevel.EXPERIMENTAL}
    if blade_decision is not None and blade_decision.confidence in low_confidence_levels:
        low_confidence_note = _LOW_CONFIDENCE_NOTE
    elif (
        structure_decision is not None
        and structure_decision.confidence in low_confidence_levels
    ):
        low_confidence_note = _LOW_CONFIDENCE_NOTE

    return benefits[:max_messages], low_confidence_note


def companion_intro() -> str:
    return _COMPANION_INTRO
