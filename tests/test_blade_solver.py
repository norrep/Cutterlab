"""Tests Sprint 6.5.1 — Blade Solver."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def _context(
    material: str,
    *,
    detail_level: str = "standard",
    feature_density: float = 0.5,
    width_mm: float = 80.0,
    kid_safe: bool = False,
) -> "EngineeringContext":
    from core.engineering_intelligence import (
        EngineeringContext,
        EngineeringDrawingContext,
        EngineeringMaterialContext,
        EngineeringToolContext,
        EngineeringUserContext,
    )
    from core.material_intent import MaterialIntent

    return EngineeringContext(
        context_id="test",
        drawing=EngineeringDrawingContext(
            detail_level=detail_level,
            feature_density=feature_density,
        ),
        material=EngineeringMaterialContext(intent=MaterialIntent(material)),
        tool=EngineeringToolContext(width_mm=width_mm),
        user=EngineeringUserContext(kid_safe=kid_safe),
    )


def test_clay_high_detail_yields_fine_profile() -> None:
    from core.engineering_intelligence import derive_analysis, derive_objectives, solve_blade
    from core.manufacturing_profiles import BladeProfile

    context = _context("clay", detail_level="high", feature_density=0.8)
    objectives = derive_objectives(context)
    analysis = derive_analysis(context)

    decision = solve_blade(context, objectives, analysis)

    assert decision.profile_id == BladeProfile.FINE.value
    assert "R-005" in decision.rule_refs
    assert decision.reasons
    assert "fidelity" in decision.objectives_used or "robustness" in decision.objectives_used


def test_food_large_cutter_yields_reinforced_profile() -> None:
    from core.engineering_intelligence import derive_analysis, derive_objectives, solve_blade
    from core.manufacturing_profiles import BladeProfile

    context = _context("food_dough", width_mm=120.0)
    objectives = derive_objectives(context)
    analysis = derive_analysis(context)

    assert "large_cutter" in analysis.flags
    decision = solve_blade(context, objectives, analysis)

    assert decision.profile_id == BladeProfile.REINFORCED.value
    assert "R-002" in decision.rule_refs
    assert "robustness" in decision.objectives_used


def test_creative_kids_yields_heavy_duty_profile() -> None:
    from core.engineering_intelligence import derive_analysis, derive_objectives, solve_blade
    from core.manufacturing_profiles import BladeProfile

    context = _context("creative_dough", kid_safe=True)
    objectives = derive_objectives(context)
    analysis = derive_analysis(context)

    assert "kid_safe" in analysis.flags
    decision = solve_blade(context, objectives, analysis)

    assert decision.profile_id == BladeProfile.HEAVY_DUTY.value
    assert "R-006" in decision.rule_refs
    assert "safety" in decision.objectives_used


def test_solver_never_returns_physical_fields() -> None:
    from dataclasses import astuple, fields

    from core.engineering_intelligence import derive_analysis, derive_objectives, solve_blade

    context = _context("clay", detail_level="high", feature_density=0.9)
    decision = solve_blade(
        context,
        derive_objectives(context),
        derive_analysis(context),
    )

    for field in fields(decision):
        assert "mm" not in field.name.lower()
    for value in astuple(decision):
        if isinstance(value, str):
            assert "mm" not in value.lower()


def test_manufacturing_intelligence_maps_profile_to_physics() -> None:
    from core.manufacturing_intelligence import resolve_blade_physical
    from core.manufacturing_profiles import BladeProfile

    physical = resolve_blade_physical(BladeProfile.FINE)

    assert physical.blade_height_mm > 0
    assert physical.blade_thickness_mm > 0
    assert physical.profile_version == "v1"


def test_pipeline_solver_then_manufacturing() -> None:
    from core.engineering_intelligence import derive_analysis, derive_objectives, solve_blade
    from core.manufacturing_intelligence import resolve_blade_physical
    from core.manufacturing_profiles import BladeProfile

    context = _context("clay", detail_level="high", feature_density=0.85)
    decision = solve_blade(context, derive_objectives(context), derive_analysis(context))
    physical = resolve_blade_physical(BladeProfile(decision.profile_id))

    assert decision.profile_id == BladeProfile.FINE.value
    assert physical.profile_version == "v1"
    assert physical.blade_thickness_mm > 0
