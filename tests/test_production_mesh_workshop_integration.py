"""Sprint Preview V1 — production_mesh_static Workshop integration."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from unittest.mock import patch

import pytest
import trimesh

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from core.mesh_parity import build_parity_report, load_glb_product_mesh, load_stl_mesh
from core.mesh_stl_export import export_production_stl_bytes
from order_system import generate_preview_tool
from presets import build_cutter_preset
from preview_asset import (
    PREVIEW_PRODUCTION_MESH_STATIC_VERSION,
    build_preview_presentation_regions,
    build_production_mesh_static_preview_asset,
    preview_pipeline_mode,
)

FIXTURE = ROOT / "fixtures" / "test-star.svg"


@pytest.fixture
def star_svg() -> bytes:
    return FIXTURE.read_bytes()


def _generate_summary(width_mm: float = 80.0):
    params = build_cutter_preset("Standard", "Renforcée", fine_details=True)
    return generate_preview_tool(
        product_type="cutter",
        svg_bytes=FIXTURE.read_bytes(),
        params=params,
        width_mm=width_mm,
        fine_details=True,
        source_type="svg",
        file_name=FIXTURE.name,
        depth="Standard",
        solidity="Renforcée",
        contour_fidelity="inside",
        workshop_fast=True,
    )


def test_preview_pipeline_mode_accepts_production_mesh_static() -> None:
    import config

    with patch.object(config, "PREVIEW_PIPELINE_MODE", "production_mesh_static"):
        assert preview_pipeline_mode() == "production_mesh_static"


def test_workshop_static_export_single_product_node() -> None:
    summary = _generate_summary()
    frame_origin = tuple(float(v) for v in summary.info.cutting_frame_origin)
    result = build_production_mesh_static_preview_asset(
        summary.mesh,
        frame_origin,
        fixture_id="static-node",
        model_url="/preview/static.glb",
    )
    loaded = trimesh.load(
        trimesh.util.wrap_as_stream(result.glb_bytes),
        file_type="glb",
    )
    scene = loaded if isinstance(loaded, trimesh.Scene) else trimesh.Scene(loaded)
    names = [g for g in scene.geometry.keys()]
    assert names == ["product"]
    pg = result.manifest["previewGeometry"]
    assert pg["pipelineVersion"] == PREVIEW_PRODUCTION_MESH_STATIC_VERSION
    assert pg["regionStrategy"] == "none"
    assert pg["reconstructed"] is False
    assert pg["decimated"] is False
    assert pg["faceCount"] == len(summary.mesh.faces)
    assert "functionalBand" not in result.manifest


def test_workshop_static_glb_from_same_summary_mesh() -> None:
    summary = _generate_summary()
    frame_origin = tuple(float(v) for v in summary.info.cutting_frame_origin)
    result = build_production_mesh_static_preview_asset(
        summary.mesh,
        frame_origin,
        fixture_id="parity",
        model_url="/preview/parity.glb",
    )
    stl_mesh = load_stl_mesh(export_production_stl_bytes(summary.mesh))
    glb_mesh = load_glb_product_mesh(result.glb_bytes)
    report = build_parity_report(summary.mesh, stl_mesh, glb_mesh, frame_origin)
    assert report["allIdentical"] is True
    assert report["meshSourceProof"]["stlFromSameMesh"] is True


def test_workshop_static_no_hero_rebuild_called() -> None:
    summary = _generate_summary()
    frame_origin = tuple(float(v) for v in summary.info.cutting_frame_origin)
    with patch(
        "preview_asset.build_hero_presentation_regions",
        side_effect=AssertionError("hero rebuild must not run"),
    ):
        build_production_mesh_static_preview_asset(
            summary.mesh,
            frame_origin,
            fixture_id="no-hero",
            model_url="/preview/no-hero.glb",
        )


def test_workshop_import_uses_static_asset_when_mode_set(star_svg, tmp_path: Path) -> None:
    import config
    from core.workshop_import_service import WorkshopImportRequest, import_workshop_drawing
    from preview_asset import PREVIEW_PRODUCTION_BASELINE_VERSION

    with patch.object(config, "PREVIEW_PIPELINE_MODE", "production_mesh_static"):
        result = import_workshop_drawing(
            WorkshopImportRequest(
                file_name="test-star.svg",
                file_bytes=star_svg,
                output_dir=tmp_path,
                session_id="static-import",
                width_mm=80.0,
            )
        )

    assert result.ok, result.error
    pg = result.manifest.get("previewGeometry", {})
    assert pg.get("pipelineVersion") == PREVIEW_PRODUCTION_MESH_STATIC_VERSION
    assert pg.get("reconstructed") is False
    assert pg.get("decimated") is False
    assert result.manifest.get("workshopPreview", {}).get("productionMeshStatic") is True
    assert "functionalBand" not in result.manifest
    assert (tmp_path / "model.glb").is_file()
    assert pg.get("pipelineVersion") != PREVIEW_PRODUCTION_BASELINE_VERSION


def test_workshop_import_legacy_still_available(star_svg, tmp_path: Path) -> None:
    import config
    from core.workshop_import_service import WorkshopImportRequest, import_workshop_drawing

    with patch.object(config, "PREVIEW_PIPELINE_MODE", "legacy"):
        result = import_workshop_drawing(
            WorkshopImportRequest(
                file_name="test-star.svg",
                file_bytes=star_svg,
                output_dir=tmp_path,
                session_id="legacy-import",
                width_mm=80.0,
            )
        )

    assert result.ok, result.error
    regions = result.manifest.get("geometryRegions", {})
    assert "cutting_edge" in regions or "product" in regions


def test_workshop_static_manifest_workshop_size_matches_mesh(star_svg, tmp_path: Path) -> None:
    import config
    from core.workshop_import_service import WorkshopImportRequest, import_workshop_drawing

    with patch.object(config, "PREVIEW_PIPELINE_MODE", "production_mesh_static"):
        result = import_workshop_drawing(
            WorkshopImportRequest(
                file_name="test-star.svg",
                file_bytes=star_svg,
                output_dir=tmp_path,
                session_id="size-check",
                width_mm=80.0,
            )
        )

    assert result.ok, result.error
    ws = result.manifest["workshopSize"]
    bounds = result.manifest["bounds"]["size"]
    assert ws["maxDimensionMm"] == pytest.approx(80.0, rel=0.02)
    max_bbox = max(bounds)
    assert max_bbox > 0


def test_workshop_static_export_deterministic() -> None:
    summary = _generate_summary()
    frame_origin = tuple(float(v) for v in summary.info.cutting_frame_origin)

    def _export() -> bytes:
        return build_production_mesh_static_preview_asset(
            summary.mesh,
            frame_origin,
            fixture_id="det",
            model_url="/preview/det.glb",
        ).glb_bytes

    assert _export() == _export()


def test_size_change_produces_different_mesh_dimensions() -> None:
    summary_80 = _generate_summary(80.0)
    summary_70 = _generate_summary(70.0)
    size_80 = summary_80.mesh.bounds[1] - summary_80.mesh.bounds[0]
    size_70 = summary_70.mesh.bounds[1] - summary_70.mesh.bounds[0]
    assert max(size_80) > max(size_70)


def test_presentation_regions_static_returns_product_only() -> None:
    import config
    from cutter_engine import load_polygons, scale_shapes_to_max_dimension

    summary = _generate_summary()
    frame_origin = tuple(float(v) for v in summary.info.cutting_frame_origin)
    params = build_cutter_preset("Standard", "Renforcée", fine_details=True)
    main, islands, _ = scale_shapes_to_max_dimension(
        *load_polygons(str(FIXTURE), params)[:2],
        80.0,
    )
    with patch.object(config, "PREVIEW_PIPELINE_MODE", "production_mesh_static"):
        regions = build_preview_presentation_regions(
            summary.mesh,
            main,
            params,
            frame_origin,
        )
    assert set(regions.keys()) == {"product"}
    assert len(regions["product"].faces) == len(summary.mesh.faces)


def test_legacy_hero_rebuild_not_called_in_static_workshop_path(star_svg, tmp_path: Path) -> None:
    import config
    from core.workshop_import_service import WorkshopImportRequest, import_workshop_drawing

    with (
        patch.object(config, "PREVIEW_PIPELINE_MODE", "production_mesh_static"),
        patch(
            "core.workshop_import_service.build_preview_presentation_regions",
            side_effect=AssertionError("regions rebuild must not run"),
        ),
    ):
        result = import_workshop_drawing(
            WorkshopImportRequest(
                file_name="test-star.svg",
                file_bytes=star_svg,
                output_dir=tmp_path,
                session_id="no-regions",
                width_mm=80.0,
            )
        )
    assert result.ok, result.error
