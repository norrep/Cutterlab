"""Tests Sprint 6.5.2 — Structure Solver."""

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
        context_id="structure-test",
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


def _solve(context: "EngineeringContext") -> "StructureDecision":
    from core.engineering_intelligence import (
        derive_analysis,
        derive_objectives,
        solve_blade,
        solve_structure,
    )

    objectives = derive_objectives(context)
    analysis = derive_analysis(context)
    blade = solve_blade(context, objectives, analysis)
    return solve_structure(context, objectives, analysis, blade)


def test_small_cutter_yields_no_reinforcement() -> None:
    from core.engineering_intelligence.structure_models import (
        ReinforcementOrientation,
        StructureStrategy,
    )
    from core.manufacturing_profiles import ReinforcementProfile

    decision = _solve(_context("clay", max_dimension_mm=60.0))

    assert decision.reinforcement_profile == ReinforcementProfile.NONE
    assert decision.strategy == StructureStrategy.NONE
    assert decision.orientation == ReinforcementOrientation.NONE
    assert decision.rule_refs == ()


def test_large_cutter_yields_light_reinforcement() -> None:
    from core.engineering_intelligence import derive_analysis
    from core.engineering_intelligence.structure_models import StructureStrategy
    from core.manufacturing_profiles import ReinforcementProfile

    context = _context("clay", max_dimension_mm=120.0, width_mm=120.0, height_mm=60.0)
    analysis = derive_analysis(context)

    assert "large_cutter" in analysis.flags
    decision = _solve(context)

    assert decision.reinforcement_profile == ReinforcementProfile.LIGHT
    assert decision.strategy == StructureStrategy.SINGLE_RIB
    assert "R-006" in decision.rule_refs
    assert "R-008" in decision.rule_refs


def test_very_large_cutter_yields_standard_reinforcement() -> None:
    from core.engineering_intelligence.structure_models import StructureStrategy
    from core.manufacturing_profiles import ReinforcementProfile

    decision = _solve(
        _context("clay", max_dimension_mm=140.0, width_mm=140.0, height_mm=70.0)
    )

    assert decision.reinforcement_profile == ReinforcementProfile.STANDARD
    assert decision.strategy == StructureStrategy.MULTI_RIB
    assert "R-007" in decision.rule_refs


def test_high_complexity_bumps_reinforcement() -> None:
    from core.manufacturing_profiles import ReinforcementProfile

    decision = _solve(
        _context(
            "clay",
            max_dimension_mm=70.0,
            feature_density=0.9,
            detail_level="high",
        )
    )

    assert decision.reinforcement_profile in {
        ReinforcementProfile.LIGHT,
        ReinforcementProfile.STANDARD,
    }
    assert decision.reinforcement_profile != ReinforcementProfile.NONE
    assert "R-009" in decision.rule_refs


def test_creative_dough_caps_reinforcement() -> None:
    from core.manufacturing_profiles import ReinforcementProfile

    decision = _solve(
        _context("creative_dough", max_dimension_mm=120.0, width_mm=120.0)
    )

    assert decision.reinforcement_profile == ReinforcementProfile.LIGHT


def test_solver_never_returns_physical_fields() -> None:
    from dataclasses import astuple, fields

    decision = _solve(
        _context("clay", max_dimension_mm=130.0, feature_density=0.9, detail_level="high")
    )

    for field in fields(decision):
        assert "mm" not in field.name.lower()
    for value in astuple(decision):
        if isinstance(value, str):
            assert "mm" not in value.lower()


def test_rule_evidence_is_hypothesis() -> None:
    from core.engineering_intelligence.structure_models import EvidenceLevel

    decision = _solve(_context("clay", max_dimension_mm=120.0, width_mm=120.0))

    assert decision.rule_evidence
    for rule, evidence in decision.rule_evidence:
        assert rule in decision.rule_refs
        assert evidence == EvidenceLevel.HYPOTHESIS


def test_structure_thresholds_are_documented_hypotheses() -> None:
    from core.engineering_intelligence import (
        STRUCTURE_LARGE_MIN_MM,
        STRUCTURE_NONE_MAX_MM,
        STRUCTURE_VERY_LARGE_MIN_MM,
    )

    assert STRUCTURE_NONE_MAX_MM == pytest.approx(80.0)
    assert STRUCTURE_LARGE_MIN_MM == pytest.approx(100.0)
    assert STRUCTURE_VERY_LARGE_MIN_MM == pytest.approx(130.0)
