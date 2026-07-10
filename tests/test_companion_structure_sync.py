"""Tests Sprint 6.5.2 ter — Companion sync avec Structure Solver."""

from __future__ import annotations

import sys
from pathlib import Path
from unittest.mock import patch

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

_STRUCTURE_MESSAGES = {
    "HANDLE_ONLY": "Nous renforçons la base de votre outil pour améliorer sa tenue.",
    "SINGLE_RIB": "Une traverse discrète stabilise votre outil pendant la découpe.",
    "MULTI_RIB": "Plusieurs renforts maintiennent une bonne rigidité sur ce format.",
    "GRID": "La structure est renforcée dans les deux directions pour ce grand format.",
}


def _structure_message_in(messages: list[str]) -> str | None:
    structure_benefits = set(_STRUCTURE_MESSAGES.values())
    for message in messages:
        if message in structure_benefits:
            return message
    return None


def test_companion_none_announces_no_reinforcement() -> None:
    from core.companion import build_companion_messages
    from core.engineering_intelligence.structure_models import (
        ReinforcementOrientation,
        StructureDecision,
        StructureStrategy,
    )
    from core.engineering_intelligence.types import ConfidenceLevel
    from core.engineering_intelligence.workshop_bridge import integrate_blade_solver
    from core.manufacturing_profiles import HandleProfile, ReinforcementProfile
    from core.material_intent import MaterialIntelligence

    material = MaterialIntelligence.resolve("clay", tool_type="cutter")
    blade = integrate_blade_solver(
        material,
        context_id="companion-none",
        product_type="cutter",
        width_mm=40.0,
        max_dimension_mm=40.0,
    )
    messages, _ = build_companion_messages(
        material,
        blade.decision,
        StructureDecision(
            reinforcement_profile=ReinforcementProfile.NONE,
            handle_profile=HandleProfile.STANDARD,
            orientation=ReinforcementOrientation.NONE,
            strategy=StructureStrategy.NONE,
            rule_refs=(),
            reasons=(),
            confidence=ConfidenceLevel.MEDIUM,
        ),
    )
    assert _structure_message_in(messages) is None


@pytest.mark.parametrize(
    ("width_mm", "expected_key"),
    [
        (90.0, "SINGLE_RIB"),
        (120.0, "MULTI_RIB"),
        (150.0, "GRID"),
        (220.0, "GRID"),
    ],
)
def test_companion_structure_message_per_strategy(
    width_mm: float,
    expected_key: str,
) -> None:
    from core.companion import resolve_workshop_companion

    payload = resolve_workshop_companion(
        material_intent="clay",
        width_mm=width_mm,
        fine_details=True,
    )
    structure_msg = _structure_message_in(payload["companionMessages"])
    assert structure_msg is not None
    assert _STRUCTURE_MESSAGES[expected_key] in structure_msg


def test_companion_and_preview_share_structure_strategy() -> None:
    from core.companion import resolve_workshop_companion
    from core.engineering_intelligence.cutter_engineering_resolver import (
        resolve_cutter_engineering,
    )

    width_mm = 120.0
    resolution = resolve_cutter_engineering(
        material_intent="clay",
        context_id="companion-sync",
        width_mm=width_mm,
        fine_details=True,
        max_dimension_mm=width_mm,
    )
    payload = resolve_workshop_companion(
        material_intent="clay",
        width_mm=width_mm,
        fine_details=True,
    )

    assert resolution.structure_decision is not None
    manifest_strategy = resolution.structure_decision.strategy.name
    structure_msg = _structure_message_in(payload["companionMessages"])
    assert structure_msg is not None
    assert _STRUCTURE_MESSAGES[manifest_strategy] in structure_msg


def test_companion_message_changes_with_size() -> None:
    from core.companion import resolve_workshop_companion

    small = resolve_workshop_companion(material_intent="clay", width_mm=90.0, fine_details=True)
    large = resolve_workshop_companion(material_intent="clay", width_mm=220.0, fine_details=True)

    small_structure = _structure_message_in(small["companionMessages"])
    large_structure = _structure_message_in(large["companionMessages"])
    assert small_structure is not None
    assert large_structure is not None
    assert small_structure != large_structure


def test_companion_fallback_legacy_no_misleading_structure_message() -> None:
    from dataclasses import replace

    from core.companion import build_companion_messages, resolve_workshop_companion
    from core.engineering_intelligence.cutter_engineering_resolver import (
        EngineeringResolvedCutter,
        companion_structure_decision,
        resolve_cutter_engineering,
    )
    from core.engineering_intelligence.structure_bridge import (
        integrate_structure_solver_from_material,
    )
    from core.engineering_intelligence.workshop_bridge import integrate_blade_solver
    from core.material_intent import MaterialIntelligence

    material = MaterialIntelligence.resolve("clay", tool_type="cutter")
    blade = integrate_blade_solver(
        material,
        context_id="companion-fallback",
        product_type="cutter",
        width_mm=150.0,
        max_dimension_mm=150.0,
    )
    with patch(
        "core.engineering_intelligence.structure_bridge.resolve_structure_physical",
        side_effect=KeyError("mapping failure"),
    ):
        structure = integrate_structure_solver_from_material(
            material,
            blade.cutter_params,
            blade.decision,
            context_id="companion-fallback",
            product_type="cutter",
            width_mm=150.0,
            max_dimension_mm=150.0,
        )

    baseline = resolve_cutter_engineering(
        material_intent="clay",
        context_id="companion-fallback-baseline",
        width_mm=40.0,
        max_dimension_mm=40.0,
    )
    resolution = replace(
        baseline,
        material=material,
        cutter_params=structure.cutter_params,
        structure_decision=structure.decision,
        engineering_intelligence=structure.manifest_fragment,
        structure_fallback_used=structure.fallback_used,
        fallback_used={"structure": structure.fallback_used},
        warnings=(structure.warning,) if structure.warning else (),
        ergonomics_applied={},
        ergonomics_had_visible_effect=False,
        companion_messages=(),
        low_confidence_note=None,
    )
    resolution = replace(
        resolution,
        companion_messages=tuple(
            build_companion_messages(
                material,
                blade.decision,
                companion_structure_decision(resolution),
            )[0]
        ),
    )
    assert companion_structure_decision(resolution) is None

    messages, _ = build_companion_messages(
        material,
        blade.decision,
        companion_structure_decision(resolution),
    )
    assert _structure_message_in(messages) is None

    with patch(
        "core.companion.workshop.resolve_cutter_engineering",
        return_value=resolution,
    ):
        payload = resolve_workshop_companion(material_intent="clay", width_mm=150.0)

    assert _structure_message_in(payload["companionMessages"]) is None


def test_companion_messages_never_expose_engineering_internals() -> None:
    from core.companion import resolve_workshop_companion

    payload = resolve_workshop_companion(material_intent="clay", width_mm=220.0, fine_details=True)
    forbidden = ("Strategy", "ReinforcementProfile", "ruleRefs", "HANDLE_ONLY", "GRID")
    for message in payload["companionMessages"]:
        assert not any(token in message for token in forbidden)
        assert " mm" not in message
