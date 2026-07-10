"""Tests Sprint 6.5.4 — intégration ergonomie Phase 1 (poignée via rim)."""

from __future__ import annotations

import sys
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

FIXTURE = ROOT / "fixtures" / "test-star.svg"

_COMPACT_BENEFIT = "Nous privilégions une prise compacte pour conserver la précision."
_EXPANDED_BENEFIT = "Nous avons élargi la zone d'appui pour améliorer le confort."


def _resolve(**kwargs):
    from core.engineering_intelligence.cutter_engineering_resolver import (
        resolve_cutter_engineering,
    )

    defaults = {
        "material_intent": "clay",
        "context_id": "ergonomics-integration-test",
        "width_mm": 80.0,
        "fine_details": True,
        "max_dimension_mm": 80.0,
    }
    defaults.update(kwargs)
    return resolve_cutter_engineering(**defaults)


def _decision(**overrides):
    from core.engineering_intelligence.ergonomics_models import (
        CleaningProfile,
        EdgeComfort,
        ErgonomicsDecision,
        GripIntent,
        PressureDistribution,
        VisibilityPriority,
    )
    from core.engineering_intelligence.types import ConfidenceLevel
    from core.manufacturing_profiles import HandleProfile

    base = ErgonomicsDecision(
        grip_intent=GripIntent.HAND,
        handle_profile=HandleProfile.STANDARD,
        pressure_distribution=PressureDistribution.BALANCED,
        edge_comfort=EdgeComfort.SOFTENED,
        cleaning_profile=CleaningProfile.STANDARD,
        visibility_priority=VisibilityPriority.BALANCED,
        rule_refs=("R-010",),
        reasons=("test",),
        confidence=ConfidenceLevel.MEDIUM,
    )
    return replace(base, **overrides)


def _mesh_extent(params):
    from cutter_engine import generate_cutter

    mesh, _ = generate_cutter(
        str(FIXTURE),
        params,
        target_max_dimension_mm=80.0,
    )
    bounds = mesh.bounds
    return tuple(float(v) for v in bounds[1] - bounds[0])


def test_handle_profile_changes_physical_and_mesh() -> None:
    from core.engineering_intelligence.ergonomics_models import GripIntent
    from core.manufacturing_profiles import HandleProfile

    minimal = _decision(
        grip_intent=GripIntent.PINCH,
        handle_profile=HandleProfile.MINIMAL,
    )
    comfort = _decision(
        grip_intent=GripIntent.PALM,
        handle_profile=HandleProfile.COMFORT,
    )

    with patch(
        "core.engineering_intelligence.cutter_engineering_resolver.solve_ergonomics",
        side_effect=[minimal, comfort],
    ):
        small = _resolve()
        large = _resolve()

    assert small.ergonomics_applied["handleWidthMm"] < large.ergonomics_applied["handleWidthMm"]
    assert small.cutter_params.rim_thickness < large.cutter_params.rim_thickness
    assert small.cutter_params.rim_height <= large.cutter_params.rim_height
    assert _mesh_extent(small.cutter_params) != _mesh_extent(large.cutter_params)


def test_blade_and_structure_untouched_by_ergonomics_profile() -> None:
    from core.manufacturing_profiles import HandleProfile

    minimal = _decision(handle_profile=HandleProfile.MINIMAL)
    xl = _decision(handle_profile=HandleProfile.XL)

    with patch(
        "core.engineering_intelligence.cutter_engineering_resolver.solve_ergonomics",
        side_effect=[minimal, xl],
    ):
        first = _resolve()
        second = _resolve()

    assert first.cutter_params.blade_height == second.cutter_params.blade_height
    assert first.cutter_params.blade_thickness == second.cutter_params.blade_thickness
    assert first.cutter_params.main_ribs_max == second.cutter_params.main_ribs_max
    assert first.cutter_params.rib_width == second.cutter_params.rib_width
    assert first.cutter_params.rib_orientation_mode == second.cutter_params.rib_orientation_mode


def test_ergonomics_applied_to_cutter_params() -> None:
    resolution = _resolve(width_mm=120.0, max_dimension_mm=120.0)
    assert resolution.cutter_params.rim_thickness == pytest.approx(
        resolution.ergonomics_applied["handleWidthMm"]
    )
    assert resolution.cutter_params.rim_height == pytest.approx(
        resolution.ergonomics_applied["handleHeightMm"]
    )


def test_manifest_lists_only_applied_physical() -> None:
    resolution = _resolve()
    applied = resolution.engineering_intelligence["ergonomics"]["physical"]["applied"]
    assert set(applied) == {"handleWidthMm", "handleHeightMm"}


def test_same_input_same_result() -> None:
    first = _resolve()
    second = _resolve()
    assert first.cutter_params == second.cutter_params
    assert first.ergonomics_applied == second.ergonomics_applied


def test_companion_shows_ergonomics_benefit_when_visible_effect() -> None:
    from core.companion import resolve_workshop_companion
    from core.engineering_intelligence.ergonomics_models import GripIntent
    from core.manufacturing_profiles import HandleProfile

    expanded = _decision(
        grip_intent=GripIntent.PALM,
        handle_profile=HandleProfile.COMFORT,
    )
    with patch(
        "core.engineering_intelligence.cutter_engineering_resolver.solve_ergonomics",
        return_value=expanded,
    ):
        resolution = _resolve(width_mm=220.0, max_dimension_mm=220.0)
        payload = resolve_workshop_companion(
            material_intent="clay",
            width_mm=220.0,
            max_dimension_mm=220.0,
        )

    if resolution.ergonomics_had_visible_effect:
        assert _EXPANDED_BENEFIT in payload["companionMessages"]


def test_companion_hides_ergonomics_when_no_visible_effect() -> None:
    from core.companion.messages import build_companion_messages
    from core.material_intent import MaterialIntelligence

    material = MaterialIntelligence.resolve("clay", tool_type="cutter")
    decision = _decision()
    messages, _ = build_companion_messages(
        material,
        ergonomics_decision=decision,
        ergonomics_had_visible_effect=False,
    )
    assert _COMPACT_BENEFIT not in messages
    assert _EXPANDED_BENEFIT not in messages


def test_only_rim_fields_modified_by_bridge() -> None:
    from dataclasses import fields

    from core.engineering_intelligence.ergonomics_bridge import apply_ergonomics_physical
    from core.manufacturing_intelligence.ergonomics_mapping import (
        ErgonomicsPhysicalParameters,
    )
    from cutter_engine import CutterParams

    params = CutterParams(
        blade_thickness=1.1,
        blade_height=10.0,
        rim_thickness=4.0,
        rim_height=4.0,
        main_ribs_max=2,
        rib_width=2.5,
        rib_orientation_mode="horizontal",
    )
    physical = ErgonomicsPhysicalParameters(
        handle_width_mm=5.5,
        handle_height_mm=5.0,
        upper_edge_radius_mm=1.2,
        lower_transition_radius_mm=0.8,
        lower_chamfer_mm=0.6,
        grip_relief_depth_mm=0.0,
        grip_relief_enabled=False,
        cleaning_clearance_mm=1.0,
        open_handle=False,
        pressure_spread_factor=1.0,
        source="ergonomics_profile_v1",
        profile_version="ergonomics_profile_v1",
        assumptions=(),
    )
    result = apply_ergonomics_physical(params, physical)

    for field in fields(params):
        if field.name in ("rim_thickness", "rim_height"):
            continue
        assert getattr(result.cutter_params, field.name) == getattr(params, field.name)

    assert result.cutter_params.rim_thickness == pytest.approx(5.5)
    assert result.cutter_params.rim_height == pytest.approx(5.0)


def test_all_unsupported_integration_parameters_warn_explicitly() -> None:
    from core.engineering_intelligence.ergonomics_bridge import apply_ergonomics_physical
    from core.engineering_intelligence.ergonomics_models import CleaningProfile
    from core.manufacturing_intelligence.ergonomics_mapping import (
        ErgonomicsPhysicalParameters,
    )
    from cutter_engine import CutterParams

    physical = ErgonomicsPhysicalParameters(
        handle_width_mm=4.0,
        handle_height_mm=4.0,
        upper_edge_radius_mm=1.2,
        lower_transition_radius_mm=0.8,
        lower_chamfer_mm=0.6,
        grip_relief_depth_mm=0.0,
        grip_relief_enabled=False,
        cleaning_clearance_mm=1.5,
        open_handle=True,
        pressure_spread_factor=1.15,
        source="ergonomics_profile_v1",
        profile_version="ergonomics_profile_v1",
        assumptions=(),
    )
    result = apply_ergonomics_physical(
        CutterParams(),
        physical,
        cleaning_profile=CleaningProfile.EASY,
    )
    joined = " ".join(result.warnings).lower()
    assert "pressure_spread_factor" in joined
    assert "open_handle" in joined
    assert "cleaning_clearance_mm" in joined


def test_unsupported_parameters_emit_warnings_not_mesh_changes() -> None:
    from core.engineering_intelligence.ergonomics_bridge import apply_ergonomics_physical
    from core.engineering_intelligence.ergonomics_models import (
        CleaningProfile,
        GripIntent,
        PressureDistribution,
    )
    from core.manufacturing_intelligence.ergonomics_mapping import (
        ErgonomicsPhysicalParameters,
    )
    from cutter_engine import CutterParams

    params = CutterParams()
    physical = ErgonomicsPhysicalParameters(
        handle_width_mm=4.0,
        handle_height_mm=4.0,
        upper_edge_radius_mm=1.2,
        lower_transition_radius_mm=0.8,
        lower_chamfer_mm=0.6,
        grip_relief_depth_mm=0.0,
        grip_relief_enabled=False,
        cleaning_clearance_mm=1.5,
        open_handle=True,
        pressure_spread_factor=1.15,
        source="ergonomics_profile_v1",
        profile_version="ergonomics_profile_v1",
        assumptions=(),
    )
    result = apply_ergonomics_physical(
        params,
        physical,
        cleaning_profile=CleaningProfile.OPEN,
    )
    assert result.warnings
    assert any("open_handle" in warning for warning in result.warnings)
    assert any("pressure_spread_factor" in warning for warning in result.warnings)


def test_structure_fallback_still_applies_ergonomics() -> None:
    from core.engineering_intelligence.structure_bridge import (
        StructureIntegrationResult,
    )

    with patch(
        "core.engineering_intelligence.cutter_engineering_resolver.integrate_structure_solver_from_material",
    ) as mock_structure:
        from cutter_engine import CutterParams

        def _fallback(*_args, **_kwargs):
            params = CutterParams()
            return StructureIntegrationResult(
                cutter_params=params,
                decision=None,
                manifest_fragment={
                    "structure": {
                        "source": "legacy_fallback",
                        "fallbackUsed": True,
                        "physical": {"source": "material_intelligence_legacy"},
                    }
                },
                fallback_used=True,
                warning="Structure Solver fallback: test",
            )

        mock_structure.side_effect = _fallback
        resolution = _resolve()

    assert resolution.ergonomics_applied
    assert resolution.cutter_params.rim_thickness == pytest.approx(
        resolution.ergonomics_applied["handleWidthMm"]
    )
