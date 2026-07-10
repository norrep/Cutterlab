"""Validation génération — rib counts vs taille (Sprint 6.5.2 bis)."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def test_rib_counts_increase_with_workshop_size() -> None:
    from core.engineering_intelligence.workshop_bridge import integrate_blade_solver
    from core.engineering_intelligence.structure_bridge import (
        integrate_structure_solver_from_material,
    )
    from core.material_intent import MaterialIntelligence
    from cutter_engine import generate_cutter

    fixture = ROOT / "fixtures" / "test-star.svg"
    material = MaterialIntelligence.resolve("clay", tool_type="cutter")
    counts: dict[float, int] = {}

    for size_mm in (40.0, 90.0, 120.0, 150.0):
        blade = integrate_blade_solver(
            material,
            context_id=f"rib-scale-{size_mm}",
            product_type="cutter",
            width_mm=size_mm,
            max_dimension_mm=size_mm,
            size_class="MEDIUM",
        )
        structure = integrate_structure_solver_from_material(
            material,
            blade.cutter_params,
            blade.decision,
            context_id=f"rib-scale-{size_mm}",
            product_type="cutter",
            width_mm=size_mm,
            max_dimension_mm=size_mm,
            size_class="MEDIUM",
        )
        _, info = generate_cutter(
            str(fixture),
            structure.cutter_params,
            target_max_dimension_mm=size_mm,
            solidity_label=structure.solidity_label,
        )
        counts[size_mm] = info.main_ribs_count

    assert counts[40.0] <= counts[90.0]
    assert counts[90.0] <= counts[120.0]
    assert counts[120.0] <= counts[150.0]
