"""Tests Sprint 6.5.1 bis — Blade Solver intégration Atelier."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


@pytest.fixture
def star_svg() -> bytes:
    return (ROOT / "fixtures" / "test-star.svg").read_bytes()


def test_integrate_blade_overrides_material_blade_thickness() -> None:
    from core.engineering_intelligence.workshop_bridge import integrate_blade_solver
    from core.manufacturing_intelligence import resolve_blade_physical
    from core.manufacturing_profiles import BladeProfile
    from core.material_intent import MaterialIntelligence

    material = MaterialIntelligence.resolve("clay", tool_type="cutter")
    base_thickness = material.cutter_params.blade_thickness

    result = integrate_blade_solver(
        material,
        context_id="test",
        product_type="cutter",
        width_mm=80.0,
        fine_details=True,
    )

    expected = resolve_blade_physical(BladeProfile(result.decision.profile_id))
    assert result.cutter_params.blade_height == expected.blade_height_mm
    assert result.cutter_params.blade_thickness == expected.blade_thickness_mm
    assert result.cutter_params.blade_thickness != base_thickness or expected.blade_thickness_mm != base_thickness
    assert result.manifest_fragment["blade"]["profile"] == result.decision.profile_id
    assert result.manifest_fragment["blade"]["physical"]["source"] == "manufacturing_profile_v1"


@pytest.mark.skipif(
    __import__("importlib").util.find_spec("PIL") is None,
    reason="PIL requis pour le pipeline preview complet",
)
def test_workshop_preview_manifest_includes_engineering_intelligence(
    star_svg, tmp_path: Path
) -> None:
    from core.workshop_import_service import WorkshopCleanRequest, generate_workshop_preview

    session_id = "blade-integration-test"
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
            width_mm=80.0,
            product_type="cutter",
            material_intent="clay",
        )
    )

    assert result.ok, result.error
    ei = result.manifest.get("engineeringIntelligence")
    assert ei is not None
    assert result.manifest.get("companionMessages")
    assert result.manifest.get("companionIntro")
    blade = ei["blade"]
    assert blade["profile"]
    assert isinstance(blade["ruleRefs"], list)
    assert blade["reason"]
    assert blade["physical"]["source"] == "manufacturing_profile_v1"
    assert result.manifest.get("materialIntelligence")
    structure = ei.get("structure")
    assert structure is not None
    assert structure.get("fallbackUsed") is False
