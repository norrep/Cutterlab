"""Companion Atelier — résolution depuis Material + Blade + Structure Solver."""

from __future__ import annotations

from typing import Any

from core.engineering_intelligence.cutter_engineering_resolver import (
    companion_structure_decision,
    resolve_cutter_engineering,
)
from core.material_intent import MaterialIntelligence, MaterialUserOverrides
from core.material_intent.migrate import legacy_use_case_to_material_intent

from .messages import build_companion_messages, companion_intro


def resolve_workshop_companion(
    *,
    use_case: str | None = None,
    material_intent: str | None = None,
    width_mm: float,
    product_type: str = "cutter",
    fine_details: bool = True,
    context_id: str = "workshop-companion",
    height_mm: float | None = None,
    max_dimension_mm: float | None = None,
    aspect_ratio: float | None = None,
    size_class: str | None = None,
) -> dict[str, Any]:
    """Produit companionMessages[] — sans regénération mesh."""
    intent = legacy_use_case_to_material_intent(material_intent or use_case)
    material = MaterialIntelligence.resolve(
        intent,
        tool_type=product_type,
        overrides=MaterialUserOverrides(fine_details=fine_details),
    )

    blade_decision = None
    structure_decision = None
    if product_type == "cutter":
        resolution = resolve_cutter_engineering(
            material_intent=intent,
            context_id=context_id,
            width_mm=width_mm,
            fine_details=fine_details,
            height_mm=height_mm,
            max_dimension_mm=max_dimension_mm,
            aspect_ratio=aspect_ratio,
            size_class=size_class,
        )
        material = resolution.material
        blade_decision = resolution.blade_decision
        structure_decision = companion_structure_decision(resolution)

    messages, low_confidence_note = build_companion_messages(
        material,
        blade_decision,
        structure_decision,
    )

    payload: dict[str, Any] = {
        "ok": True,
        "companionIntro": companion_intro(),
        "companionMessages": messages,
    }
    if low_confidence_note:
        payload["lowConfidenceNote"] = low_confidence_note
    return payload
