"""Tests mapping Ergonomics → physique Sprint 6.5.3 bis."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def _decision(**overrides):
    from dataclasses import replace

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
        handle_profile=HandleProfile.ERGONOMIC,
        pressure_distribution=PressureDistribution.BALANCED,
        edge_comfort=EdgeComfort.SOFTENED,
        cleaning_profile=CleaningProfile.STANDARD,
        visibility_priority=VisibilityPriority.BALANCED,
        rule_refs=("R-010",),
        reasons=("test",),
        confidence=ConfidenceLevel.MEDIUM,
    )
    return replace(base, **overrides)


def _resolve(decision, *, max_dimension_mm: float = 80.0, **kwargs):
    from core.manufacturing_intelligence import resolve_ergonomics_physical

    return resolve_ergonomics_physical(
        decision,
        max_dimension_mm=max_dimension_mm,
        **kwargs,
    )


def test_pinch_minimal_compact_no_relief() -> None:
    from core.engineering_intelligence.ergonomics_models import (
        EdgeComfort,
        GripIntent,
    )
    from core.manufacturing_profiles import HandleProfile
    from core.manufacturing_intelligence.ergonomics_profiles_v1 import (
        HANDLE_WIDTH_BY_PROFILE,
        UPPER_RADIUS_BY_EDGE_COMFORT,
    )

    result = _resolve(
        _decision(
            grip_intent=GripIntent.PINCH,
            handle_profile=HandleProfile.MINIMAL,
            edge_comfort=EdgeComfort.MINIMAL,
        ),
        max_dimension_mm=20.0,
    )
    params = result.parameters

    assert params.handle_width_mm < HANDLE_WIDTH_BY_PROFILE[HandleProfile.STANDARD]
    assert params.upper_edge_radius_mm == UPPER_RADIUS_BY_EDGE_COMFORT[EdgeComfort.MINIMAL]
    assert params.upper_edge_radius_mm > 0
    assert params.grip_relief_enabled is False
    assert "grip_relief_geometry" in result.unsupported_features


def test_fingertips_standard_softened_upper_edge() -> None:
    from core.engineering_intelligence.ergonomics_models import (
        EdgeComfort,
        GripIntent,
    )
    from core.manufacturing_profiles import HandleProfile
    from core.manufacturing_intelligence.ergonomics_profiles_v1 import (
        HANDLE_WIDTH_BY_PROFILE,
        UPPER_RADIUS_BY_EDGE_COMFORT,
    )

    result = _resolve(
        _decision(
            grip_intent=GripIntent.FINGERTIPS,
            handle_profile=HandleProfile.STANDARD,
            edge_comfort=EdgeComfort.SOFTENED,
        ),
        max_dimension_mm=50.0,
    )
    params = result.parameters

    assert params.handle_width_mm > HANDLE_WIDTH_BY_PROFILE[HandleProfile.MINIMAL]
    assert params.upper_edge_radius_mm == UPPER_RADIUS_BY_EDGE_COMFORT[EdgeComfort.SOFTENED]


def test_hand_ergonomic_balanced_pressure_and_transition() -> None:
    from core.engineering_intelligence.ergonomics_models import (
        GripIntent,
        PressureDistribution,
    )
    from core.manufacturing_profiles import HandleProfile
    from core.manufacturing_intelligence.ergonomics_profiles_v1 import (
        LOWER_TRANSITION_BY_PROFILE,
        PRESSURE_SPREAD_BY_DISTRIBUTION,
    )

    result = _resolve(
        _decision(
            grip_intent=GripIntent.HAND,
            handle_profile=HandleProfile.ERGONOMIC,
            pressure_distribution=PressureDistribution.BALANCED,
        ),
        max_dimension_mm=90.0,
    )
    params = result.parameters

    assert params.pressure_spread_factor == PRESSURE_SPREAD_BY_DISTRIBUTION[
        PressureDistribution.BALANCED
    ]
    assert params.lower_transition_radius_mm >= LOWER_TRANSITION_BY_PROFILE[
        HandleProfile.ERGONOMIC
    ]


def test_palm_xl_wider_comfortable_spread() -> None:
    from core.engineering_intelligence.ergonomics_models import (
        EdgeComfort,
        GripIntent,
        PressureDistribution,
    )
    from core.manufacturing_profiles import HandleProfile
    from core.manufacturing_intelligence.ergonomics_profiles_v1 import (
        PRESSURE_SPREAD_BY_DISTRIBUTION,
        UPPER_RADIUS_BY_EDGE_COMFORT,
    )

    hand = _resolve(
        _decision(grip_intent=GripIntent.HAND, handle_profile=HandleProfile.ERGONOMIC),
        max_dimension_mm=90.0,
    )
    palm = _resolve(
        _decision(
            grip_intent=GripIntent.PALM,
            handle_profile=HandleProfile.XL,
            edge_comfort=EdgeComfort.COMFORT,
            pressure_distribution=PressureDistribution.PALM_SPREAD,
        ),
        max_dimension_mm=150.0,
    )

    assert palm.parameters.handle_width_mm > hand.parameters.handle_width_mm
    assert palm.parameters.upper_edge_radius_mm == UPPER_RADIUS_BY_EDGE_COMFORT[
        EdgeComfort.COMFORT
    ]
    assert palm.parameters.pressure_spread_factor == PRESSURE_SPREAD_BY_DISTRIBUTION[
        PressureDistribution.PALM_SPREAD
    ]


def test_two_hands_bounded_with_warning() -> None:
    from core.engineering_intelligence.ergonomics_models import GripIntent
    from core.manufacturing_profiles import HandleProfile
    from core.manufacturing_intelligence.ergonomics_profiles_v1 import MAX_HANDLE_WIDTH_MM

    result = _resolve(
        _decision(
            grip_intent=GripIntent.TWO_HANDS,
            handle_profile=HandleProfile.XL,
        ),
        max_dimension_mm=220.0,
    )

    assert result.parameters.handle_width_mm <= MAX_HANDLE_WIDTH_MM
    assert any("deux mains" in warning.lower() for warning in result.warnings)
    assert "dual_grip_zones" in result.unsupported_features


def test_kid_safe_max_comfort_no_aggressive_relief() -> None:
    from core.engineering_intelligence.ergonomics_models import (
        CleaningProfile,
        EdgeComfort,
    )
    from core.manufacturing_profiles import HandleProfile
    from core.manufacturing_intelligence.ergonomics_profiles_v1 import (
        UPPER_RADIUS_BY_EDGE_COMFORT,
    )

    result = _resolve(
        _decision(
            handle_profile=HandleProfile.KID_SAFE,
            edge_comfort=EdgeComfort.MAX_COMFORT,
            cleaning_profile=CleaningProfile.EASY,
        ),
        max_dimension_mm=90.0,
    )

    assert result.parameters.upper_edge_radius_mm == UPPER_RADIUS_BY_EDGE_COMFORT[
        EdgeComfort.MAX_COMFORT
    ]
    assert result.parameters.grip_relief_enabled is False
    assert result.parameters.cleaning_clearance_mm >= 1.0


def test_cleaning_easy_and_open_increase_openness() -> None:
    from core.engineering_intelligence.ergonomics_models import CleaningProfile

    standard = _resolve(
        _decision(cleaning_profile=CleaningProfile.STANDARD),
        max_dimension_mm=90.0,
    )
    easy = _resolve(
        _decision(cleaning_profile=CleaningProfile.EASY),
        max_dimension_mm=90.0,
    )
    open_profile = _resolve(
        _decision(cleaning_profile=CleaningProfile.OPEN),
        max_dimension_mm=90.0,
    )

    assert easy.parameters.lower_transition_radius_mm > standard.parameters.lower_transition_radius_mm
    assert open_profile.parameters.open_handle is True
    assert open_profile.parameters.cleaning_clearance_mm > standard.parameters.cleaning_clearance_mm


def test_grid_structure_preserves_rim_and_warns() -> None:
    from core.engineering_intelligence.structure_models import (
        ReinforcementOrientation,
        StructureDecision,
        StructureStrategy,
    )
    from core.engineering_intelligence.types import ConfidenceLevel
    from core.manufacturing_intelligence import (
        resolve_ergonomics_physical,
        resolve_structure_physical,
    )
    from core.manufacturing_profiles import HandleProfile, ReinforcementProfile

    structure_decision = StructureDecision(
        reinforcement_profile=ReinforcementProfile.INDUSTRIAL,
        handle_profile=HandleProfile.XL,
        orientation=ReinforcementOrientation.GEOMETRY_DRIVEN,
        strategy=StructureStrategy.GRID,
        rule_refs=("R-009",),
        reasons=("grid",),
        confidence=ConfidenceLevel.LOW,
    )
    structure_physical = resolve_structure_physical(structure_decision)

    result = resolve_ergonomics_physical(
        _decision(handle_profile=HandleProfile.XL),
        max_dimension_mm=150.0,
        structure_physical=structure_physical,
        structure_strategy=StructureStrategy.GRID,
    )

    assert result.parameters.handle_width_mm >= structure_physical.rim_thickness_mm
    assert any("GRID" in warning or "nervures" in warning.lower() for warning in result.warnings)


def test_versioning_source_explicit() -> None:
    result = _resolve(_decision(), max_dimension_mm=80.0)

    assert result.parameters.source == "ergonomics_profile_v1"
    assert result.parameters.profile_version == "ergonomics_profile_v1"
    assert result.parameters.assumptions


def test_physical_values_centralized_not_in_mapping_module() -> None:
    mapping_path = ROOT / "core" / "manufacturing_intelligence" / "ergonomics_mapping.py"
    profiles_path = ROOT / "core" / "manufacturing_intelligence" / "ergonomics_profiles_v1.py"
    mapping_source = mapping_path.read_text(encoding="utf-8")
    profiles_source = profiles_path.read_text(encoding="utf-8")

    assert "from .ergonomics_profiles_v1 import" in mapping_source
    assert "HANDLE_WIDTH_BY_PROFILE" in profiles_source
    assert "HANDLE_WIDTH_BY_PROFILE =" not in mapping_source
    assert "UPPER_RADIUS_BY_EDGE_COMFORT =" not in mapping_source
    assert "LOWER_TRANSITION_BY_PROFILE =" not in mapping_source
