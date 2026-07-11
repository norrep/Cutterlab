"""Single Mesh Source Phase 1 — fidélité STL ↔ GLB preview."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

import numpy as np
import pytest
import trimesh

import config
from cutter_engine import mesh_to_stl_bytes, prepare_mesh_for_preview
from order_system import generate_preview_tool
from presets import build_cutter_preset
from preview_asset import (
    PREVIEW_GEOMETRY_PIPELINE_VERSION,
    build_hero_presentation_regions,
    build_preview_asset_from_regions,
    build_preview_presentation_regions,
    build_single_mesh_source_regions,
)
from svg_utils import load_scaled_polygons_from_bytes

ROOT = Path(__file__).resolve().parent.parent
FIXTURE_STAR = ROOT / "fixtures" / "test-star.svg"
FIXTURE_COEUR = ROOT / "examples" / "coeur.svg"

BBOX_SIZE_TOLERANCE_MM = 0.1
VOLUME_TOLERANCE_RATIO = 0.01
MIN_RIB_FACES = 50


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


def test_semantic_regions_populated_on_generation(star_summary) -> None:
    assert star_summary.info is not None
    semantic = star_summary.info.semantic_regions
    assert semantic is not None
    assert not semantic.wall.is_empty
    assert not semantic.handle.is_empty
    assert len(semantic.ribs) >= 1
    for rib in semantic.ribs:
        assert len(rib.faces) >= MIN_RIB_FACES


def test_single_source_does_not_call_rebuild_helpers(star_summary) -> None:
    summary = star_summary
    frame_origin = tuple(float(v) for v in summary.info.cutting_frame_origin)
    polygons = load_scaled_polygons_from_bytes(
        FIXTURE_STAR.read_bytes(), 80.0, "cutter"
    )
    main = polygons[0]
    params = build_cutter_preset("Standard", "Renforcée", fine_details=True)

    with (
        patch("cutter_engine.build_handle") as mock_handle,
        patch("cutter_engine.build_wall_presentation_parts") as mock_wall_parts,
    ):
        regions = build_single_mesh_source_regions(
            summary.mesh,
            summary.info.semantic_regions,
            params,
            frame_origin,
        )
        mock_handle.assert_not_called()
        mock_wall_parts.assert_not_called()

    assert regions["product"] is not None
    assert regions["handle"] is not None
    assert any(k.startswith("rib_") for k in regions)


def test_glb_product_matches_production_mesh_fidelity(star_summary) -> None:
    summary = star_summary
    frame_origin = tuple(float(v) for v in summary.info.cutting_frame_origin)
    params = build_cutter_preset("Standard", "Renforcée", fine_details=True)

    regions = build_single_mesh_source_regions(
        summary.mesh,
        summary.info.semantic_regions,
        params,
        frame_origin,
    )
    product_preview = regions["product"]
    assert product_preview is not None

    restored = _print_space_from_preview(product_preview, frame_origin)
    prod_size = _bbox_size(summary.mesh)
    preview_size = _bbox_size(restored)
    assert np.allclose(prod_size, preview_size, atol=BBOX_SIZE_TOLERANCE_MM)

    if summary.mesh.is_watertight and restored.is_watertight:
        vol_delta = abs(restored.volume - summary.mesh.volume)
        assert vol_delta <= summary.mesh.volume * VOLUME_TOLERANCE_RATIO


def test_rib_not_fragmented_in_single_source(star_summary) -> None:
    summary = star_summary
    frame_origin = tuple(float(v) for v in summary.info.cutting_frame_origin)
    params = build_cutter_preset("Standard", "Renforcée", fine_details=True)

    regions = build_single_mesh_source_regions(
        summary.mesh,
        summary.info.semantic_regions,
        params,
        frame_origin,
    )
    rib_faces = [
        len(mesh.faces)
        for key, mesh in regions.items()
        if key.startswith("rib_") and mesh is not None
    ]
    assert rib_faces
    assert max(rib_faces) >= MIN_RIB_FACES


def test_glb_stl_same_face_count_on_product(star_summary) -> None:
    summary = star_summary
    frame_origin = tuple(float(v) for v in summary.info.cutting_frame_origin)
    params = build_cutter_preset("Standard", "Renforcée", fine_details=True)

    regions = build_single_mesh_source_regions(
        summary.mesh,
        summary.info.semantic_regions,
        params,
        frame_origin,
    )
    result = build_preview_asset_from_regions(
        regions,
        frame_origin,
        "cutter",
        fixture_id="test",
        model_url="/preview/test.glb",
        preview_geometry={
            "source": "production_mesh",
            "pipelineVersion": PREVIEW_GEOMETRY_PIPELINE_VERSION,
            "optimized": False,
            "faceCount": len(regions["product"].faces),
        },
        enforce_face_budget=False,
    )

    assert result.manifest["previewGeometry"]["source"] == "production_mesh"
    assert result.manifest["metrics"]["faceCount"] == len(summary.mesh.faces)
    assert len(result.glb_bytes) > 500

    loaded = trimesh.load(trimesh.util.wrap_as_stream(result.glb_bytes), file_type="glb")
    assert loaded is not None


def test_legacy_path_still_available_behind_flag(star_summary) -> None:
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
    assert legacy["handle"] is not None


def test_single_source_deterministic_export(star_summary) -> None:
    summary = star_summary
    frame_origin = tuple(float(v) for v in summary.info.cutting_frame_origin)
    params = build_cutter_preset("Standard", "Renforcée", fine_details=True)

    def _export_once() -> bytes:
        regions = build_single_mesh_source_regions(
            summary.mesh,
            summary.info.semantic_regions,
            params,
            frame_origin,
        )
        result = build_preview_asset_from_regions(
            regions,
            frame_origin,
            "cutter",
            fixture_id="det",
            model_url="/preview/det.glb",
            enforce_face_budget=False,
        )
        return result.glb_bytes

    assert _export_once() == _export_once()


def test_legacy_vs_single_source_divergence_documented(star_summary) -> None:
    """Démontre l'écart legacy (rebuild) vs single source sur les nervures."""
    summary = star_summary
    frame_origin = tuple(float(v) for v in summary.info.cutting_frame_origin)
    polygons = load_scaled_polygons_from_bytes(
        FIXTURE_STAR.read_bytes(), 80.0, "cutter"
    )
    main = polygons[0]
    params = build_cutter_preset("Standard", "Renforcée", fine_details=True)

    single = build_single_mesh_source_regions(
        summary.mesh,
        summary.info.semantic_regions,
        params,
        frame_origin,
    )
    legacy = build_hero_presentation_regions(
        summary.mesh,
        main,
        params,
        frame_origin,
    )

    single_rib_faces = max(
        (len(m.faces) for k, m in single.items() if k.startswith("rib_") and m),
        default=0,
    )
    legacy_rib_faces = max(
        (len(m.faces) for k, m in legacy.items() if k.startswith("rib_") and m),
        default=0,
    )
    assert single_rib_faces >= MIN_RIB_FACES
    # Legacy split heuristique — souvent 0 nervure après fusion monobloc.
    assert single_rib_faces > legacy_rib_faces or legacy_rib_faces == 0


@pytest.mark.skipif(not FIXTURE_COEUR.is_file(), reason="coeur.svg absent")
def test_coeur_fixture_fidelity() -> None:
    summary = _generate_summary(FIXTURE_COEUR, width_mm=70.0)
    frame_origin = tuple(float(v) for v in summary.info.cutting_frame_origin)
    params = build_cutter_preset("Standard", "Renforcée", fine_details=True)

    regions = build_single_mesh_source_regions(
        summary.mesh,
        summary.info.semantic_regions,
        params,
        frame_origin,
    )
    restored = _print_space_from_preview(regions["product"], frame_origin)
    assert np.allclose(
        _bbox_size(summary.mesh),
        _bbox_size(restored),
        atol=BBOX_SIZE_TOLERANCE_MM,
    )
    stl_bytes = mesh_to_stl_bytes(summary.mesh)
    assert len(stl_bytes) > 500
