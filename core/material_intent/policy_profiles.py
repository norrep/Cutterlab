"""Profils déclaratifs MVP — Sprint 6.2."""

from __future__ import annotations

from dataclasses import dataclass

from .types import DetailLevel, MaterialIntent


@dataclass(frozen=True)
class PolicyProfile:
    policy_id: str
    material_intent: MaterialIntent
    cutter_depth: str
    cutter_solidity: str
    stamp_relief: str
    stamp_handle_size: str
    min_printable_thickness_mm: float
    min_feature_size_mm: float
    detail_level: DetailLevel
    draft_angle_deg: float
    simplification_factor: float
    reinforcement_level: float
    companion_on_select: str
    companion_on_apply: tuple[str, ...]


CLAY_PROFILE = PolicyProfile(
    policy_id="ClayPolicy",
    material_intent=MaterialIntent.CLAY,
    cutter_depth="Standard",
    cutter_solidity="Renforcée",
    stamp_relief="Profond",
    stamp_handle_size="Standard",
    min_printable_thickness_mm=1.2,
    min_feature_size_mm=2.0,
    detail_level=DetailLevel.STANDARD,
    draft_angle_deg=5.0,
    simplification_factor=0.15,
    reinforcement_level=0.85,
    companion_on_select="Vous travaillez avec de l'argile — l'outil s'adapte en conséquence.",
    companion_on_apply=(
        "Votre outil a été adapté pour l'argile.",
        "Nous avons renforcé votre outil pour mieux supporter la pression sur la terre.",
    ),
)

FOOD_DOUGH_PROFILE = PolicyProfile(
    policy_id="FoodDoughPolicy",
    material_intent=MaterialIntent.FOOD_DOUGH,
    cutter_depth="Standard",
    cutter_solidity="Standard",
    stamp_relief="Standard",
    stamp_handle_size="Standard",
    min_printable_thickness_mm=1.4,
    min_feature_size_mm=3.0,
    detail_level=DetailLevel.COARSE,
    draft_angle_deg=8.0,
    simplification_factor=0.25,
    reinforcement_level=0.55,
    companion_on_select="Material Intelligence a adapté votre outil à la pâte alimentaire.",
    companion_on_apply=(
        "Votre outil a été adapté pour la pâte alimentaire.",
        "Les parois ont été ajustées pour un démoulage plus fiable après cuisson.",
    ),
)

CREATIVE_DOUGH_PROFILE = PolicyProfile(
    policy_id="CreativeDoughPolicy",
    material_intent=MaterialIntent.CREATIVE_DOUGH,
    cutter_depth="Standard",
    cutter_solidity="Fine",
    stamp_relief="Faible",
    stamp_handle_size="Standard",
    min_printable_thickness_mm=1.0,
    min_feature_size_mm=2.5,
    detail_level=DetailLevel.STANDARD,
    draft_angle_deg=10.0,
    simplification_factor=0.20,
    reinforcement_level=0.35,
    companion_on_select="Votre outil a été pensé pour la pâte créative.",
    companion_on_apply=(
        "Votre outil a été adapté pour la pâte créative.",
        "Il reste léger à l'usage tout en conservant une forme nette.",
    ),
)

POLYMER_CLAY_PROFILE = PolicyProfile(
    policy_id="PolymerClayPolicy",
    material_intent=MaterialIntent.POLYMER_CLAY,
    cutter_depth="Faible",
    cutter_solidity="Fine",
    stamp_relief="Standard",
    stamp_handle_size="Standard",
    min_printable_thickness_mm=0.8,
    min_feature_size_mm=1.5,
    detail_level=DetailLevel.FINE,
    draft_angle_deg=4.0,
    simplification_factor=0.10,
    reinforcement_level=0.50,
    companion_on_select="Votre outil a été adapté pour l'argile polymère.",
    companion_on_apply=(
        "Votre outil a été adapté pour l'argile polymère.",
        "Nous avons privilégié une découpe plus nette.",
    ),
)

ALL_PROFILES: tuple[PolicyProfile, ...] = (
    CLAY_PROFILE,
    FOOD_DOUGH_PROFILE,
    CREATIVE_DOUGH_PROFILE,
    POLYMER_CLAY_PROFILE,
)
