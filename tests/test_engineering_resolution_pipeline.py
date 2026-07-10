"""Tests Sprint 6.5.3 ter — pipeline Engineering Resolution unifié."""

from __future__ import annotations

import sys
from pathlib import Path
from unittest.mock import patch

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def _resolve(**kwargs):
    from core.engineering_intelligence.cutter_engineering_resolver import (
        resolve_cutter_engineering,
    )

    defaults = {
        "material_intent": "clay",
        "context_id": "engineering-pipeline-test",
        "width_mm": 120.0,
        "fine_details": True,
        "max_dimension_mm": 120.0,
    }
    defaults.update(kwargs)
    return resolve_cutter_engineering(**defaults)


def test_same_input_same_result() -> None:
    first = _resolve()
    second = _resolve()
    assert first.cutter_params == second.cutter_params
    assert first.engineering_intelligence == second.engineering_intelligence
    assert first.companion_messages == second.companion_messages
    assert first.blade_decision == second.blade_decision
    assert first.structure_decision == second.structure_decision
    assert first.ergonomics_decision == second.ergonomics_decision


def test_pipeline_contains_all_engineering_domains() -> None:
    resolution = _resolve(width_mm=150.0, max_dimension_mm=150.0)
    manifest = resolution.engineering_intelligence

    assert "blade" in manifest
    assert "structure" in manifest
    assert "ergonomics" in manifest
    assert resolution.blade_decision is not None
    assert resolution.structure_decision is not None
    assert resolution.ergonomics_decision is not None
    assert resolution.blade_physical is not None
    assert resolution.structure_physical is not None
    assert resolution.ergonomics_physical is not None


def test_companion_and_preview_share_same_decisions() -> None:
    from core.companion import resolve_workshop_companion
    from core.engineering_intelligence.cutter_engineering_resolver import (
        companion_structure_decision,
    )

    width_mm = 120.0
    resolution = _resolve(width_mm=width_mm, max_dimension_mm=width_mm)
    payload = resolve_workshop_companion(
        material_intent="clay",
        width_mm=width_mm,
        fine_details=True,
        max_dimension_mm=width_mm,
    )

    assert list(resolution.companion_messages) == payload["companionMessages"]
    assert resolution.low_confidence_note == payload.get("lowConfidenceNote")

    structure_for_companion = companion_structure_decision(resolution)
    if structure_for_companion is not None:
        assert (
            resolution.engineering_intelligence["structure"]["strategy"]
            == structure_for_companion.strategy.value
        )


def test_blade_structure_ergonomics_coherent() -> None:
    resolution = _resolve(width_mm=220.0, max_dimension_mm=220.0)

    assert resolution.cutter_params.blade_height == pytest.approx(
        resolution.blade_physical.blade_height_mm
    )
    assert resolution.cutter_params.blade_thickness == pytest.approx(
        resolution.blade_physical.blade_thickness_mm
    )
    if resolution.structure_physical is not None:
        assert resolution.cutter_params.rim_thickness == pytest.approx(
            resolution.structure_physical.rim_thickness_mm
        )
        assert resolution.cutter_params.rim_height == pytest.approx(
            resolution.structure_physical.rim_height_mm
        )

    ergo = resolution.ergonomics_decision
    physical = resolution.ergonomics_physical
    assert physical.handle_width_mm > 0
    assert physical.handle_height_mm > 0
    assert physical.profile_version == physical.source


def test_structure_fallback_propagates_warnings_and_hides_companion_structure() -> None:
    from dataclasses import replace

    from core.companion import build_companion_messages
    from core.engineering_intelligence.cutter_engineering_resolver import (
        companion_structure_decision,
    )
    from core.engineering_intelligence.structure_bridge import (
        integrate_structure_solver_from_material,
    )
    from core.engineering_intelligence.workshop_bridge import integrate_blade_solver
    from core.material_intent import MaterialIntelligence

    material = MaterialIntelligence.resolve("clay", tool_type="cutter")
    blade = integrate_blade_solver(
        material,
        context_id="pipeline-fallback",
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
            context_id="pipeline-fallback",
            product_type="cutter",
            width_mm=150.0,
            max_dimension_mm=150.0,
        )

    resolution = _resolve(width_mm=40.0, max_dimension_mm=40.0)
    resolution = replace(
        resolution,
        cutter_params=structure.cutter_params,
        structure_decision=structure.decision,
        structure_physical=None,
        structure_fallback_used=True,
        fallback_used={"structure": True},
        warnings=(structure.warning,) if structure.warning else (),
        engineering_intelligence=structure.manifest_fragment,
    )

    assert resolution.fallback_used["structure"] is True
    assert resolution.structure_fallback_used is True
    assert companion_structure_decision(resolution) is None
    assert resolution.engineering_intelligence["structure"]["fallbackUsed"] is True

    messages, _ = build_companion_messages(
        resolution.material,
        resolution.blade_decision,
        companion_structure_decision(resolution),
    )
    structure_benefits = {
        "Nous renforçons la base de votre outil pour améliorer sa tenue.",
        "Une traverse discrète stabilise votre outil pendant la découpe.",
        "Plusieurs renforts maintiennent une bonne rigidité sur ce format.",
        "La structure est renforcée dans les deux directions pour ce grand format.",
    }
    assert not any(message in structure_benefits for message in messages)


def test_ergonomics_fallback_context_when_structure_fallback() -> None:
    from core.engineering_intelligence.cutter_engineering_resolver import (
        resolve_cutter_engineering,
    )

    with patch(
        "core.engineering_intelligence.cutter_engineering_resolver.integrate_structure_solver_from_material",
    ) as mock_structure:
        from core.engineering_intelligence.structure_bridge import (
            StructureIntegrationResult,
        )

        material = None

        def _fake_structure(mat, params, blade_decision, **kwargs):
            nonlocal material
            material = mat
            return StructureIntegrationResult(
                cutter_params=params,
                decision=None,
                manifest_fragment={
                    "structure": {
                        "source": "legacy_fallback",
                        "fallbackUsed": True,
                        "warning": "Structure Solver fallback: test",
                        "physical": {"source": "material_intelligence_legacy"},
                    }
                },
                solidity_label="Standard",
                fallback_used=True,
                warning="Structure Solver fallback: test",
            )

        mock_structure.side_effect = _fake_structure

        resolution = resolve_cutter_engineering(
            material_intent="clay",
            context_id="ergo-fallback-context",
            width_mm=80.0,
            max_dimension_mm=80.0,
        )

    assert resolution.ergonomics_decision is not None
    assert (
        resolution.engineering_intelligence["ergonomics"]["structureFallbackContext"]
        is True
    )


def test_unsupported_features_propagated_from_ergonomics_mapping() -> None:
    resolution = _resolve(width_mm=220.0, max_dimension_mm=220.0)
    assert resolution.unsupported_features
    assert "true_upper_fillet" in resolution.unsupported_features
    assert "grip_relief_geometry" in resolution.unsupported_features


def test_companion_cutter_delegates_to_resolver_only() -> None:
    with patch(
        "core.companion.workshop.resolve_cutter_engineering",
    ) as mock_resolve:
        resolution = _resolve(width_mm=90.0, max_dimension_mm=90.0)
        mock_resolve.return_value = resolution
        from core.companion.workshop import resolve_workshop_companion

        payload = resolve_workshop_companion(material_intent="clay", width_mm=90.0)
        mock_resolve.assert_called_once()
        assert payload["companionMessages"] == list(resolution.companion_messages)


def test_workshop_cutter_wrapper_delegates_to_resolver() -> None:
    source = (ROOT / "core" / "workshop_import_service.py").read_text(encoding="utf-8")
    assert "def _resolve_cutter_with_blade_solver" in source
    assert "return resolve_cutter_engineering(" in source


def test_ergonomics_physical_not_applied_to_cutter_params() -> None:
    """Ergonomics mapping résolu mais non consommé par CutterParams / mesh (6.5.3 ter)."""
    resolution = _resolve(width_mm=220.0, max_dimension_mm=220.0)
    assert resolution.structure_physical is not None
    assert resolution.cutter_params.rim_thickness == pytest.approx(
        resolution.structure_physical.rim_thickness_mm
    )
    assert resolution.cutter_params.rim_height == pytest.approx(
        resolution.structure_physical.rim_height_mm
    )
    assert resolution.ergonomics_physical.handle_width_mm > 0


def test_warnings_and_fallbacks_exposed_not_masked() -> None:
    resolution = _resolve(width_mm=220.0, max_dimension_mm=220.0)
    assert resolution.warnings
    assert resolution.unsupported_features
    assert "structure" in resolution.fallback_used
    if resolution.ergonomics_decision.grip_intent.value == "two_hands":
        assert any("deux mains" in w.lower() or "two" in w.lower() for w in resolution.warnings)


def test_engineering_fragment_alias_matches_intelligence() -> None:
    resolution = _resolve()
    assert resolution.engineering_fragment is resolution.engineering_intelligence
