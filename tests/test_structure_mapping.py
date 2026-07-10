"""Tests mapping Structure → physique Sprint 6.5.2 bis."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def _decision(**overrides):
    from dataclasses import replace

    from core.engineering_intelligence.structure_models import (
        ReinforcementOrientation,
        StructureDecision,
        StructureStrategy,
    )
    from core.engineering_intelligence.types import ConfidenceLevel
    from core.manufacturing_profiles import HandleProfile, ReinforcementProfile

    base = StructureDecision(
        reinforcement_profile=ReinforcementProfile.LIGHT,
        handle_profile=HandleProfile.STANDARD,
        orientation=ReinforcementOrientation.HORIZONTAL,
        strategy=StructureStrategy.SINGLE_RIB,
        rule_refs=("R-006",),
        reasons=("test",),
        confidence=ConfidenceLevel.MEDIUM,
    )
    return replace(base, **overrides)


def test_none_strategy_disables_ribs() -> None:
    from core.engineering_intelligence.structure_models import StructureStrategy
    from core.manufacturing_intelligence import resolve_structure_physical
    from core.manufacturing_profiles import ReinforcementProfile

    physical = resolve_structure_physical(
        _decision(
            reinforcement_profile=ReinforcementProfile.NONE,
            strategy=StructureStrategy.NONE,
        )
    )
    assert physical.main_ribs_max == 0
    assert physical.rib_orientation_mode == "none"


def test_grid_strategy_enables_both_orientations() -> None:
    from core.engineering_intelligence.structure_models import (
        ReinforcementOrientation,
        StructureStrategy,
    )
    from core.manufacturing_intelligence import resolve_structure_physical

    physical = resolve_structure_physical(
        _decision(
            strategy=StructureStrategy.GRID,
            orientation=ReinforcementOrientation.BOTH,
        )
    )
    assert physical.main_ribs_max == 2
    assert physical.rib_orientation_mode == "both"


def test_handle_only_boosts_rim_without_ribs() -> None:
    from core.engineering_intelligence.structure_models import StructureStrategy
    from core.manufacturing_intelligence import resolve_structure_physical
    from cutter_engine import SOLIDITY_PRESETS

    physical = resolve_structure_physical(
        _decision(strategy=StructureStrategy.HANDLE_ONLY)
    )
    fine = SOLIDITY_PRESETS["Fine"]
    assert physical.main_ribs_max == 0
    assert physical.rim_thickness_mm > fine["rim_thickness"]
