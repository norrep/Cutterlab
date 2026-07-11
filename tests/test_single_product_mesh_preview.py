"""Single Product Mesh Phase 2 — mesh fabrication unique, shader reveal."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

import numpy as np
import pytest
import trimesh

import config
from order_system import generate_preview_tool
from presets import build_cutter_preset
from preview_asset import (
    PREVIEW_PRODUCT_MESH_PIPELINE_VERSION,
    build_functional_band_descriptor,
    build_preview_asset_from_product,
    build_preview_presentation_regions,
    build_single_product_mesh_regions,
    preview_pipeline_mode,
)
from svg_utils import load_scaled_polygons_from_bytes

ROOT = Path(__file__).resolve().parent.parent
FIXTURE_STAR = ROOT / "fixtures" / "test-star.svg"

BBOX_SIZE_TOLERANCE_MM = 0.1
VOLUME_TOLERANCE_RATIO = 0.01


def _generate_summary(svg_path: Path, *, width_mm: float = 80.0):
    params = build_cutter_preset("Standard", "Renforcée", fine_details=True)
    return generate_preview_tool(
        product_type="cutter",
        svg_bytes=svg_path.read_bytes(),
        params=params,
        width_mm=width_mm,
        fine_details=True,
        source_type="svg",
        file_name=svg_path.name,
        depth="Standard",
        solidity="Renforcée",
        contour_fidelity="inside",
        workshop_fast=True,
    )


def _bbox_size(mesh: trimesh.Trimesh) -> np.ndarray:
    return mesh.bounds[1] - mesh.bounds[0]


def _print_space_from_preview(
    preview_mesh: trimesh.Trimesh,
    frame_origin: tuple[float, float, float],
) -> trimesh.Trimesh:
    restored = preview_mesh.copy()
    restored.apply_translation(frame_origin)
    return restored


@pytest.fixture
def star_summary():
    return _generate_summary(FIXTURE_STAR)


def test_single_product_regions_only_product_node(star_summary) -> None:
    summary = star_summary
    frame_origin = tuple(float(v) for v in summary.info.cutting_frame_origin)

    regions = build_single_product_mesh_regions(summary.mesh, frame_origin)
    assert set(regions.keys()) == {"product"}
    assert regions["product"] is not None
    assert len(regions["product"].faces) == len(summary.mesh.faces)


def test_single_product_does_not_call_clip_or_rebuild(star_summary) -> None:
    summary = star_summary
    frame_origin = tuple(float(v) for v in summary.info.cutting_frame_origin)
    params = build_cutter_preset("Standard", "Renforcée", fine_details=True)

    with (
        patch("cutter_engine.split_prepared_wall_at_cutting_zone") as mock_clip,
        patch("cutter_engine.build_handle") as mock_handle,
        patch("cutter_engine.build_wall_presentation_parts") as mock_wall_parts,
    ):
        with patch.object(config, "PREVIEW_PIPELINE_MODE", "single_product_mesh"):
            regions = build_preview_presentation_regions(
                summary.mesh,
                None,
                params,
                frame_origin,
                semantic_regions=summary.info.semantic_regions,
            )
        mock_clip.assert_not_called()
        mock_handle.assert_not_called()
        mock_wall_parts.assert_not_called()

    assert "product" in regions
    assert "cutting_edge" not in regions


def test_glb_contains_single_product_mesh(star_summary) -> None:
    summary = star_summary
    frame_origin = tuple(float(v) for v in summary.info.cutting_frame_origin)
    params = build_cutter_preset("Standard", "Renforcée", fine_details=True)
    semantic = summary.info.semantic_regions

    regions = build_single_product_mesh_regions(summary.mesh, frame_origin)
    functional_band = build_functional_band_descriptor(semantic, params, frame_origin)
    result = build_preview_asset_from_product(
        regions["product"],
        frame_origin,
        "cutter",
        fixture_id="test-product",
        model_url="/preview/test-product.glb",
        functional_band=functional_band,
        preview_geometry={
            "source": "production_mesh",
            "pipelineVersion": PREVIEW_PRODUCT_MESH_PIPELINE_VERSION,
            "regionStrategy": "shader",
            "faceCount": len(regions["product"].faces),
        },
        enforce_face_budget=False,
    )

    assert result.manifest["previewGeometry"]["regionStrategy"] == "shader"
    assert result.manifest["functionalBand"]["enabled"] is True
    assert set(result.manifest["geometryRegions"].keys()) == {"product"}
    assert result.manifest["metrics"]["faceCount"] == len(summary.mesh.faces)

    loaded = trimesh.load(trimesh.util.wrap_as_stream(result.glb_bytes), file_type="glb")
    assert len(loaded.geometry) == 1


def test_product_fidelity_matches_production(star_summary) -> None:
    summary = star_summary
    frame_origin = tuple(float(v) for v in summary.info.cutting_frame_origin)

    product_preview = build_single_product_mesh_regions(summary.mesh, frame_origin)["product"]
    restored = _print_space_from_preview(product_preview, frame_origin)

    assert np.allclose(
        _bbox_size(summary.mesh),
        _bbox_size(restored),
        atol=BBOX_SIZE_TOLERANCE_MM,
    )
    if summary.mesh.is_watertight and restored.is_watertight:
        vol_delta = abs(restored.volume - summary.mesh.volume)
        assert vol_delta <= summary.mesh.volume * VOLUME_TOLERANCE_RATIO


def test_functional_band_descriptor_without_clip(star_summary) -> None:
    summary = star_summary
    frame_origin = tuple(float(v) for v in summary.info.cutting_frame_origin)
    params = build_cutter_preset("Standard", "Renforcée", fine_details=True)

    with patch("cutter_engine.split_prepared_wall_at_cutting_zone") as mock_clip:
        band = build_functional_band_descriptor(
            summary.info.semantic_regions,
            params,
            frame_origin,
        )
        mock_clip.assert_not_called()

    assert band["enabled"] is True
    assert band["bandTopPreviewZ"] > band["bandBottomPreviewZ"]
    assert band["heightMm"] > 0


def test_single_product_export_deterministic(star_summary) -> None:
    summary = star_summary
    frame_origin = tuple(float(v) for v in summary.info.cutting_frame_origin)
    params = build_cutter_preset("Standard", "Renforcée", fine_details=True)

    def _export_once() -> bytes:
        regions = build_single_product_mesh_regions(summary.mesh, frame_origin)
        result = build_preview_asset_from_product(
            regions["product"],
            frame_origin,
            "cutter",
            fixture_id="det",
            model_url="/preview/det.glb",
            functional_band=build_functional_band_descriptor(
                summary.info.semantic_regions,
                params,
                frame_origin,
            ),
            enforce_face_budget=False,
        )
        return result.glb_bytes

    assert _export_once() == _export_once()


def test_legacy_path_still_available(star_summary) -> None:
    summary = star_summary
    frame_origin = tuple(float(v) for v in summary.info.cutting_frame_origin)
    polygons = load_scaled_polygons_from_bytes(
        FIXTURE_STAR.read_bytes(), 80.0, "cutter"
    )
    main = polygons[0]
    params = build_cutter_preset("Standard", "Renforcée", fine_details=True)

    with patch.object(config, "PREVIEW_PIPELINE_MODE", "legacy"):
        legacy = build_preview_presentation_regions(
            summary.mesh,
            main,
            params,
            frame_origin,
            semantic_regions=summary.info.semantic_regions,
        )
    assert legacy["cutting_edge"] is not None


def test_pipeline_mode_default_is_single_product() -> None:
    assert preview_pipeline_mode() == "single_product_mesh"
