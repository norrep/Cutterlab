"""Engineering Analysis — dérivation conceptuelle Sprint 6.5.1."""

from __future__ import annotations

from .types import EngineeringAnalysis, EngineeringContext

LARGE_CUTTER_WIDTH_MM = 100.0
HIGH_DETAIL_LEVELS = frozenset({"fine", "high"})
HIGH_FEATURE_DENSITY = 0.65


def derive_analysis(context: EngineeringContext) -> EngineeringAnalysis:
    """Construit une analyse à partir du contexte.

    Les seuils dimensionnels vivent ici — pas dans le Blade Solver.
    """
    flags: list[str] = []

    if context.size is not None:
        if context.size.max_dimension_mm >= LARGE_CUTTER_WIDTH_MM:
            flags.append("large_cutter")
    elif context.tool.width_mm >= LARGE_CUTTER_WIDTH_MM:
        flags.append("large_cutter")

    detail_level = context.drawing.detail_level.lower()
    if detail_level in HIGH_DETAIL_LEVELS or context.drawing.feature_density >= HIGH_FEATURE_DENSITY:
        flags.append("high_detail")

    if context.user.kid_safe:
        flags.append("kid_safe")

    stiffness = "medium"
    if "large_cutter" in flags and context.material.intent.value in {"clay", "food_dough"}:
        stiffness = "low"

    detail_score = 0.5
    if "high_detail" in flags:
        detail_score = 0.85
    elif detail_level == "coarse":
        detail_score = 0.35

    return EngineeringAnalysis(
        flags=tuple(dict.fromkeys(flags)),
        feature_density=context.drawing.feature_density,
        estimated_stiffness=stiffness,
        detail_preservation_score=detail_score,
        manufacturability_score=0.7,
        notes=(),
    )
