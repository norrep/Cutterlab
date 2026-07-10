"""Tests Sprint 6.5.3 P0 — Ergonomics Solver."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def _context(
    material: str,
    *,
    max_dimension_mm: float = 80.0,
    width_mm: float | None = None,
    height_mm: float | None = None,
    detail_level: str = "standard",
    feature_density: float = 0.5,
    aspect_ratio: float = 1.0,
    kid_safe: bool = False,
) -> "EngineeringContext":
    from core.engineering_intelligence import (
        EngineeringContext,
        EngineeringDrawingContext,
        EngineeringMaterialContext,
        EngineeringSizeContext,
        EngineeringToolContext,
        EngineeringUserContext,
    )
    from core.material_intent import MaterialIntent

    width = width_mm if width_mm is not None else max_dimension_mm
    height = height_mm if height_mm is not None else max_dimension_mm * 0.6

    return EngineeringContext(
        context_id="ergonomics-test",
        drawing=EngineeringDrawingContext(
            detail_level=detail_level,
            feature_density=feature_density,
            aspect_ratio=aspect_ratio,
        ),
        material=EngineeringMaterialContext(intent=MaterialIntent(material)),
        tool=EngineeringToolContext(width_mm=width, height_mm=height),
        size=EngineeringSizeContext(
            max_dimension_mm=max_dimension_mm,
            width_mm=width,
            height_mm=height,
            size_class="MEDIUM",
            aspect_ratio=aspect_ratio,
        ),
        user=EngineeringUserContext(kid_safe=kid_safe),
    )


def _solve(context: "EngineeringContext") -> "ErgonomicsDecision":
    from core.engineering_intelligence import (
        derive_analysis,
        derive_objectives,
        solve_blade,
        solve_ergonomics,
        solve_structure,
    )

    objectives = derive_objectives(context)
    analysis = derive_analysis(context)
    blade = solve_blade(context, objectives, analysis)
    structure = solve_structure(context, objectives, analysis, blade)
    return solve_ergonomics(context, objectives, analysis, blade, structure)


def test_polymer_clay_20mm_pinch_minimal_visibility() -> None:
    from core.engineering_intelligence.ergonomics_models import (
        GripIntent,
        VisibilityPriority,
    )
    from core.manufacturing_profiles import HandleProfile

    decision = _solve(
        _context(
            "polymer_clay",
            max_dimension_mm=20.0,
            feature_density=0.8,
            detail_level="fine",
        )
    )

    assert decision.grip_intent == GripIntent.PINCH
    assert decision.handle_profile == HandleProfile.MINIMAL
    assert decision.visibility_priority == VisibilityPriority.PRESERVE


def test_clay_50mm_fingertips_light_comfort() -> None:
    from core.engineering_intelligence.ergonomics_models import EdgeComfort, GripIntent
    from core.manufacturing_profiles import HandleProfile

    decision = _solve(_context("clay", max_dimension_mm=50.0))

    assert decision.grip_intent == GripIntent.FINGERTIPS
    assert decision.handle_profile == HandleProfile.STANDARD
    assert decision.edge_comfort in {EdgeComfort.SOFTENED, EdgeComfort.COMFORT}


def test_clay_90mm_hand_ergonomic_balanced_pressure() -> None:
    from core.engineering_intelligence.ergonomics_models import (
        GripIntent,
        PressureDistribution,
    )
    from core.manufacturing_profiles import HandleProfile

    decision = _solve(_context("clay", max_dimension_mm=90.0))

    assert decision.grip_intent == GripIntent.HAND
    assert decision.handle_profile == HandleProfile.ERGONOMIC
    assert decision.pressure_distribution == PressureDistribution.BALANCED


def test_clay_150mm_palm_spread_pressure() -> None:
    from core.engineering_intelligence.ergonomics_models import (
        GripIntent,
        PressureDistribution,
    )
    from core.manufacturing_profiles import HandleProfile

    decision = _solve(_context("clay", max_dimension_mm=150.0))

    assert decision.grip_intent == GripIntent.PALM
    assert decision.handle_profile in {HandleProfile.COMFORT, HandleProfile.XL}
    assert decision.pressure_distribution == PressureDistribution.PALM_SPREAD


def test_clay_220mm_two_hands_or_justified() -> None:
    from core.engineering_intelligence.ergonomics_models import GripIntent

    decision = _solve(_context("clay", max_dimension_mm=220.0))

    assert decision.grip_intent in {GripIntent.TWO_HANDS, GripIntent.PALM}
    if decision.grip_intent == GripIntent.PALM:
        assert any("paume" in reason.lower() for reason in decision.reasons)


def test_creative_dough_medium_enhanced_comfort() -> None:
    from core.engineering_intelligence.ergonomics_models import EdgeComfort
    from core.manufacturing_profiles import HandleProfile

    decision = _solve(
        _context("creative_dough", max_dimension_mm=90.0, kid_safe=True)
    )

    assert decision.handle_profile == HandleProfile.KID_SAFE
    assert decision.edge_comfort == EdgeComfort.MAX_COMFORT


def test_polymer_clay_small_detailed_does_not_oversize_handle() -> None:
    from core.manufacturing_profiles import HandleProfile

    decision = _solve(
        _context(
            "polymer_clay",
            max_dimension_mm=30.0,
            feature_density=0.85,
            detail_level="fine",
        )
    )

    assert decision.handle_profile in {
        HandleProfile.MINIMAL,
        HandleProfile.STANDARD,
    }
    assert decision.handle_profile not in {
        HandleProfile.COMFORT,
        HandleProfile.XL,
    }


def test_grid_structure_compatible_with_documented_conflict() -> None:
    from core.engineering_intelligence import (
        derive_analysis,
        derive_objectives,
        solve_blade,
        solve_ergonomics,
        solve_structure,
    )
    from core.engineering_intelligence.structure_models import StructureStrategy
    from core.manufacturing_profiles import HandleProfile

    context = _context(
        "clay",
        max_dimension_mm=150.0,
        feature_density=0.9,
        detail_level="high",
    )
    objectives = derive_objectives(context)
    analysis = derive_analysis(context)
    blade = solve_blade(context, objectives, analysis)
    structure = solve_structure(context, objectives, analysis, blade)

    assert structure.strategy == StructureStrategy.GRID
    decision = solve_ergonomics(context, objectives, analysis, blade, structure)

    assert decision.handle_profile != HandleProfile.XL
    assert decision.warnings
    assert any("traverse" in warning.lower() for warning in decision.warnings)


def test_same_input_is_deterministic() -> None:
    context = _context("clay", max_dimension_mm=90.0)
    first = _solve(context)
    second = _solve(context)

    assert first == second


def test_solver_never_returns_physical_fields() -> None:
    from dataclasses import astuple, fields

    decision = _solve(_context("clay", max_dimension_mm=120.0))

    for field in fields(decision):
        assert "mm" not in field.name.lower()
        assert "radius" not in field.name.lower()
        assert "angle" not in field.name.lower()
        assert "thickness" not in field.name.lower()
        assert "height" not in field.name.lower()
    for value in astuple(decision):
        if isinstance(value, str):
            lowered = value.lower()
            assert " mm" not in lowered
            assert "rayon" not in lowered


def test_rule_evidence_is_hypothesis() -> None:
    from core.engineering_intelligence.structure_models import EvidenceLevel

    decision = _solve(_context("clay", max_dimension_mm=90.0))

    assert decision.rule_refs
    assert "R-010" in decision.rule_refs
    assert "R-013" in decision.rule_refs
    for rule, evidence in decision.rule_evidence:
        assert rule in decision.rule_refs
        assert evidence == EvidenceLevel.HYPOTHESIS


def test_ergonomics_thresholds_are_documented_hypotheses() -> None:
    from core.engineering_intelligence import (
        ERGONOMICS_FINGERTIPS_MAX_MM,
        ERGONOMICS_HAND_MAX_MM,
        ERGONOMICS_PALM_MAX_MM,
        ERGONOMICS_PINCH_MAX_MM,
        ERGONOMICS_TWO_HANDS_MIN_MM,
    )

    assert ERGONOMICS_PINCH_MAX_MM == pytest.approx(35.0)
    assert ERGONOMICS_FINGERTIPS_MAX_MM == pytest.approx(70.0)
    assert ERGONOMICS_HAND_MAX_MM == pytest.approx(120.0)
    assert ERGONOMICS_PALM_MAX_MM == pytest.approx(180.0)
    assert ERGONOMICS_TWO_HANDS_MIN_MM == pytest.approx(180.0)
