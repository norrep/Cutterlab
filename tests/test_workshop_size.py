"""Tests Sprint 6.5.2 — taille max & boîte d'encombrement."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def test_horizontal_ratio_2_to_1_max_100() -> None:
    from core.workshop_size import compute_scaled_dimensions

    width, height, aspect = compute_scaled_dimensions(200, 100, 100)
    assert width == pytest.approx(100)
    assert height == pytest.approx(50)
    assert aspect == pytest.approx(2.0)


def test_vertical_ratio_1_to_2_max_100() -> None:
    from core.workshop_size import compute_scaled_dimensions

    width, height, aspect = compute_scaled_dimensions(100, 200, 100)
    assert width == pytest.approx(50)
    assert height == pytest.approx(100)
    assert aspect == pytest.approx(0.5)


def test_square_ratio_1_to_1_max_100() -> None:
    from core.workshop_size import compute_scaled_dimensions

    width, height, aspect = compute_scaled_dimensions(80, 80, 100)
    assert width == pytest.approx(100)
    assert height == pytest.approx(100)
    assert aspect == pytest.approx(1.0)


def test_resolve_size_class_thresholds() -> None:
    from core.workshop_size import SizeClass, resolve_size_class

    assert resolve_size_class(40) == SizeClass.SMALL
    assert resolve_size_class(59.9) == SizeClass.SMALL
    assert resolve_size_class(60) == SizeClass.MEDIUM
    assert resolve_size_class(119.9) == SizeClass.MEDIUM
    assert resolve_size_class(120) == SizeClass.LARGE
    assert resolve_size_class(179.9) == SizeClass.LARGE
    assert resolve_size_class(180) == SizeClass.XL


def test_engineering_context_contains_size_class() -> None:
    from core.engineering_intelligence import build_engineering_context
    from core.material_intent import MaterialIntelligence

    material = MaterialIntelligence.resolve("clay", tool_type="cutter")
    context = build_engineering_context(
        material,
        context_id="size-test",
        product_type="cutter",
        width_mm=100,
        height_mm=50,
        max_dimension_mm=100,
        aspect_ratio=2.0,
        size_class="MEDIUM",
    )

    assert context.size is not None
    assert context.size.size_class == "MEDIUM"
    assert context.size.max_dimension_mm == 100
    assert context.size.width_mm == 100
    assert context.size.height_mm == 50


def test_blade_solver_receives_size_class_via_analysis() -> None:
    from core.engineering_intelligence import (
        EngineeringContext,
        EngineeringDrawingContext,
        EngineeringMaterialContext,
        EngineeringSizeContext,
        EngineeringToolContext,
        EngineeringUserContext,
        derive_analysis,
        derive_objectives,
        solve_blade,
    )
    from core.manufacturing_profiles import BladeProfile
    from core.material_intent.types import MaterialIntent

    context = EngineeringContext(
        context_id="size-class-test",
        drawing=EngineeringDrawingContext(),
        material=EngineeringMaterialContext(intent=MaterialIntent.FOOD_DOUGH),
        tool=EngineeringToolContext(width_mm=130, height_mm=65),
        size=EngineeringSizeContext(
            max_dimension_mm=130,
            width_mm=130,
            height_mm=65,
            size_class="LARGE",
            aspect_ratio=2.0,
        ),
        user=EngineeringUserContext(),
    )
    analysis = derive_analysis(context)
    assert "large_cutter" in analysis.flags

    decision = solve_blade(context, derive_objectives(context), analysis)
    assert decision.profile_id == BladeProfile.REINFORCED.value


def test_workshop_size_manifest_fragment_fields() -> None:
    from core.workshop_size import resolve_workshop_size, workshop_size_manifest_fragment

    spec = resolve_workshop_size(200, 100, 100)
    ws = workshop_size_manifest_fragment(spec)

    assert ws["maxDimensionMm"] == 100
    assert ws["computedWidthMm"] == 100
    assert ws["computedHeightMm"] == 50
    assert ws["aspectRatio"] == 2.0
    assert ws["sizeClass"] == "MEDIUM"


def test_cutter_scale_shapes_to_max_dimension() -> None:
    from shapely.geometry import box

    from cutter_engine import bounding_cutting_dimensions, scale_shapes_to_max_dimension

    main = box(0, 0, 200, 100)
    scaled_main, _, _ = scale_shapes_to_max_dimension(main, [], 100)
    width, height = bounding_cutting_dimensions(scaled_main)
    assert width == pytest.approx(100)
    assert height == pytest.approx(50)


def test_cutter_max_dimension_bounds() -> None:
    from core.workshop_size import clamp_max_dimension_mm, cutter_size_bounds_hint, validate_max_dimension_mm

    assert clamp_max_dimension_mm(5, "cutter") == 10.0
    assert clamp_max_dimension_mm(300, "cutter") == 250.0
    assert clamp_max_dimension_mm(100, "cutter") == 100.0

    ok = validate_max_dimension_mm(100, "cutter")
    assert ok.ok

    too_small = validate_max_dimension_mm(9, "cutter")
    assert not too_small.ok
    assert too_small.issues[0].code == "width_below_min"

    too_large = validate_max_dimension_mm(251, "cutter")
    assert not too_large.ok
    assert too_large.issues[0].code == "width_above_max"

    assert cutter_size_bounds_hint() == "Les emporte-pièces peuvent mesurer entre 1 cm et 25 cm."


@pytest.fixture
def star_svg() -> bytes:
    return (ROOT / "fixtures" / "test-star.svg").read_bytes()


@pytest.mark.skipif(
    __import__("importlib").util.find_spec("PIL") is None,
    reason="PIL requis pour le pipeline import complet",
)
def test_preview_manifest_includes_workshop_size(star_svg, tmp_path: Path) -> None:
    from core.workshop_import_service import WorkshopImportRequest, import_workshop_drawing

    result = import_workshop_drawing(
        WorkshopImportRequest(
            file_name="test-star.svg",
            file_bytes=star_svg,
            mime_type="image/svg+xml",
            output_dir=tmp_path,
            session_id="size-manifest-test",
            width_mm=100.0,
        )
    )

    assert result.ok, result.error
    assert result.manifest is not None
    ws = result.manifest.get("workshopSize")
    assert ws is not None
    assert ws["maxDimensionMm"] == pytest.approx(100, rel=0.01)
    assert ws["computedWidthMm"] > 0
    assert ws["computedHeightMm"] > 0
    assert ws["aspectRatio"] > 0
    assert ws["sizeClass"] in {"SMALL", "MEDIUM", "LARGE", "XL"}
