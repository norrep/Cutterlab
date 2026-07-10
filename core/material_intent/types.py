"""Material Intent — Sprint 6.2 (types internes)."""

from __future__ import annotations

from enum import Enum


class MaterialIntent(str, Enum):
    CLAY = "clay"
    FOOD_DOUGH = "food_dough"
    CREATIVE_DOUGH = "creative_dough"
    POLYMER_CLAY = "polymer_clay"


class DetailLevel(str, Enum):
    COARSE = "coarse"
    STANDARD = "standard"
    FINE = "fine"


MATERIAL_INTENT_VALUES: frozenset[str] = frozenset(m.value for m in MaterialIntent)


def parse_material_intent(value: str | MaterialIntent | None) -> MaterialIntent:
    if value is None:
        return MaterialIntent.CLAY
    if isinstance(value, MaterialIntent):
        return value
    normalized = value.strip().lower()
    if normalized not in MATERIAL_INTENT_VALUES:
        raise ValueError(f"MaterialIntent inconnu: {value!r}")
    return MaterialIntent(normalized)
