"""Tests Sprint 6.5.2 bis — Structure Solver intégration Atelier."""

from __future__ import annotations

import sys
from pathlib import Path
from unittest.mock import patch

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def _engineering_resolve(max_dimension_mm: float, *, aspect_ratio: float = 1.0):
    from core.engineering_intelligence.workshop_bridge import integrate_blade_solver
    from core.engineering_intelligence.structure_bridge import (
        integrate_structure_solver_from_material,
    )
    from core.material_intent import MaterialIntelligence

    material = MaterialIntelligence.resolve("clay", tool_type="cutter")
    if aspect_ratio >= 1.0:
        width = max_dimension_mm
        height = max_dimension_mm / aspect_ratio
    else:
        height = max_dimension_mm
        width = max_dimension_mm * aspect_ratio

    blade = integrate_blade_solver(
        material,
        context_id="structure-integration",
        product_type="cutter",
        width_mm=width,
        height_mm=height,
        max_dimension_mm=max_dimension_mm,
        aspect_ratio=aspect_ratio,
        size_class="MEDIUM",
    )
    structure = integrate_structure_solver_from_material(
        material,
        blade.cutter_params,
        blade.decision,
        context_id="structure-integration",
        product_type="cutter",
        width_mm=width,
        height_mm=height,
        max_dimension_mm=max_dimension_mm,
        aspect_ratio=aspect_ratio,
        size_class="MEDIUM",
    )
    manifest = dict(blade.manifest_fragment)
    manifest.update(structure.manifest_fragment)
    return material, blade, structure, manifest


def test_small_cutter_structure_none_no_ribs() -> None:
    from core.engineering_intelligence.structure_models import StructureStrategy
    from core.manufacturing_profiles import ReinforcementProfile

    _, blade, structure, manifest = _engineering_resolve(60.0)

    assert structure.decision is not None
    assert structure.decision.reinforcement_profile == ReinforcementProfile.NONE
    assert structure.decision.strategy == StructureStrategy.NONE
    assert structure.cutter_params.main_ribs_max == 0
    assert structure.cutter_params.blade_thickness == blade.cutter_params.blade_thickness
    assert manifest["structure"]["fallbackUsed"] is False
    assert manifest["structure"]["source"] == "engineering"


def test_large_cutter_single_rib_strategy() -> None:
    from core.engineering_intelligence.structure_models import StructureStrategy

    _, _, structure, manifest = _engineering_resolve(120.0, aspect_ratio=2.0)

    assert structure.decision is not None
    assert structure.decision.strategy == StructureStrategy.SINGLE_RIB
    assert structure.cutter_params.main_ribs_max == 1
    assert manifest["structure"]["physical"]["source"] == "structure_profile_v1"


def test_very_large_cutter_multi_rib() -> None:
    from core.engineering_intelligence.structure_models import StructureStrategy

    _, _, structure, _ = _engineering_resolve(140.0)

    assert structure.decision is not None
    assert structure.decision.strategy == StructureStrategy.MULTI_RIB
    assert structure.cutter_params.main_ribs_max == 2


def test_size_change_produces_different_structure() -> None:
    _, _, small, _ = _engineering_resolve(60.0)
    _, _, large, _ = _engineering_resolve(120.0)

    assert small.decision is not None and large.decision is not None
    assert small.cutter_params.main_ribs_max != large.cutter_params.main_ribs_max


def test_blade_params_preserved_after_structure() -> None:
    from core.manufacturing_intelligence import resolve_blade_physical
    from core.manufacturing_profiles import BladeProfile

    _, blade, structure, _ = _engineering_resolve(120.0)
    expected = resolve_blade_physical(BladeProfile(blade.decision.profile_id))

    assert structure.cutter_params.blade_height == expected.blade_height_mm
    assert structure.cutter_params.blade_thickness == expected.blade_thickness_mm


def test_structure_fallback_on_mapping_error() -> None:
    from core.engineering_intelligence.structure_bridge import (
        integrate_structure_solver_from_material,
    )
    from core.engineering_intelligence.workshop_bridge import integrate_blade_solver
    from core.material_intent import MaterialIntelligence

    material = MaterialIntelligence.resolve("clay", tool_type="cutter")
    blade = integrate_blade_solver(
        material,
        context_id="fallback-test",
        product_type="cutter",
        width_mm=120.0,
        max_dimension_mm=120.0,
    )
    with patch(
        "core.engineering_intelligence.structure_bridge.resolve_structure_physical",
        side_effect=KeyError("mapping failure"),
    ):
        result = integrate_structure_solver_from_material(
            material,
            blade.cutter_params,
            blade.decision,
            context_id="fallback-test",
            product_type="cutter",
            width_mm=120.0,
            max_dimension_mm=120.0,
        )

    assert result.fallback_used is True
    assert result.decision is None
    assert result.manifest_fragment["structure"]["source"] == "legacy_fallback"
    assert "warning" in result.manifest_fragment["structure"]


def test_companion_structure_message_only_when_reinforced() -> None:
    from core.companion.messages import build_companion_messages
    from core.engineering_intelligence.structure_models import StructureStrategy
    from core.manufacturing_profiles import HandleProfile, ReinforcementProfile
    from core.engineering_intelligence.structure_models import (
        ReinforcementOrientation,
        StructureDecision,
    )
    from core.engineering_intelligence.types import ConfidenceLevel

    material, blade, structure, _ = _engineering_resolve(120.0)
    messages_none, _ = build_companion_messages(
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
    assert not any("traverse" in msg.lower() for msg in messages_none)

    messages_rib, _ = build_companion_messages(
        material,
        blade.decision,
        structure.decision,
    )
    assert any("traverse" in msg.lower() or "renfort" in msg.lower() for msg in messages_rib)


def test_build_ribs_respects_main_ribs_max_zero() -> None:
    from shapely.geometry import box

    from cutter_engine import CutterParams, build_ribs

    outer = box(0, 0, 100, 60)
    params = CutterParams(main_ribs_max=0)
    ribs, main_count, _, messages = build_ribs(outer, params)

    assert ribs == []
    assert main_count == 0
    assert any("désactivées" in msg for msg in messages)


def test_horizontal_orientation_uses_long_span_angle() -> None:
    from dataclasses import replace

    from cutter_engine import build_ribs, load_polygons, principal_angles, scale_shapes_to_max_dimension

    from presets import build_cutter_preset

    fixture = ROOT / "fixtures" / "test-star.svg"
    params = build_cutter_preset("Standard", "Renforcée", fine_details=True)
    main, islands = load_polygons(str(fixture), params)
    main, islands, _ = scale_shapes_to_max_dimension(main, islands, 120.0)

    from cutter_engine import effective_cavity

    cavity = effective_cavity(main, islands, params)
    angle_long, angle_perp = principal_angles(cavity)

    params_h = replace(params, main_ribs_max=1, rib_orientation_mode="horizontal")
    _, main_count, _, _ = build_ribs(main, params_h, islands)
    assert main_count == 1

    params_v = replace(params, main_ribs_max=1, rib_orientation_mode="vertical")
    _, main_count_v, _, _ = build_ribs(main, params_v, islands)
    assert main_count_v == 1
    assert angle_long != angle_perp


@pytest.mark.skipif(
    __import__("importlib").util.find_spec("PIL") is None,
    reason="PIL requis pour le pipeline preview complet",
)
def test_workshop_preview_manifest_includes_structure(
    tmp_path: Path,
) -> None:
    from core.workshop_import_service import WorkshopCleanRequest, generate_workshop_preview

    star_svg = (ROOT / "fixtures" / "test-star.svg").read_bytes()
    session_id = "structure-integration-preview"
    output_dir = tmp_path / session_id
    source_dir = output_dir / "source"
    source_dir.mkdir(parents=True)
    (source_dir / "original.svg").write_bytes(star_svg)
    (output_dir / "session.json").write_text(
        '{"fileName":"test-star.svg","sourceType":"svg","cleaning":{"denoise":0,"smooth":0,"invert":false}}',
        encoding="utf-8",
    )
    (output_dir / "motif.svg").write_bytes(star_svg)

    result = generate_workshop_preview(
        WorkshopCleanRequest(
            session_id=session_id,
            output_dir=output_dir,
            width_mm=120.0,
            product_type="cutter",
            material_intent="clay",
        )
    )

    assert result.ok, result.error
    ei = result.manifest.get("engineeringIntelligence")
    assert ei is not None
    structure = ei.get("structure")
    assert structure is not None
    assert "blade" in ei
    assert structure.get("strategy")
    assert structure.get("fallbackUsed") is False
