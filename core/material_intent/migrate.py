"""Migration legacy useCase -> MaterialIntent."""

from __future__ import annotations

from .types import MaterialIntent, parse_material_intent

LEGACY_USE_CASE_TO_INTENT: dict[str, MaterialIntent] = {
    "ceramic": MaterialIntent.CLAY,
    "pottery": MaterialIntent.CLAY,
    "clay": MaterialIntent.CLAY,
    "pastry": MaterialIntent.FOOD_DOUGH,
    "food": MaterialIntent.FOOD_DOUGH,
    "baking": MaterialIntent.FOOD_DOUGH,
    "other": MaterialIntent.CREATIVE_DOUGH,
    "creative": MaterialIntent.CREATIVE_DOUGH,
    "hobby": MaterialIntent.CREATIVE_DOUGH,
    "polymer": MaterialIntent.POLYMER_CLAY,
    "fimo": MaterialIntent.POLYMER_CLAY,
}


def legacy_use_case_to_material_intent(use_case: str | None) -> MaterialIntent:
    if not use_case:
        return MaterialIntent.CLAY
    key = use_case.strip().lower()
    try:
        return parse_material_intent(key)
    except ValueError:
        return LEGACY_USE_CASE_TO_INTENT.get(key, MaterialIntent.CLAY)
