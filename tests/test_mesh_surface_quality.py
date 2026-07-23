"""Tests qualité surface mesh fabrication — pas de validation visuelle."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from core.mesh_surface_quality import analyze_mesh_surface_quality, verify_annular_hollow, verify_central_opening
from cutter_engine import _wall_total_height, build_handle, build_wall, load_polygons, make_ring, scale_shapes_to_max_dimension
from order_system import generate_preview_tool
from presets import build_cutter_preset

FIXTURE = ROOT / "fixtures" / "test-star.svg"

_SKIP_MESH_CONNECTIVITY = pytest.mark.skipif(
    importlib.util.find_spec("core.mesh_connectivity") is None,
    reason="FE4: mesh_connectivity module absent — deferred",
)


def _params():
    return build_cutter_preset("Standard", "Renforcée", fine_details=True)


def _main_polygon():
    params = _params()
    main, islands = load_polygons(str(FIXTURE), params)
    main, islands, _ = scale_shapes_to_max_dimension(main, islands, 80.0)
    return main, params


@_SKIP_MESH_CONNECTIVITY
def test_wall_extrusion_horizontal_caps_are_planar() -> None:
    main, params = _main_polygon()
    wall = build_wall(main, params)
    report = analyze_mesh_surface_quality(wall)
    assert report["horizontal"]["worstZSpreadMm"] <= 0.02


def test_wall_extrusion_stays_hollow() -> None:
    main, params = _main_polygon()
    wall = build_wall(main, params)
    ring = make_ring(main, params.blade_thickness)
    center = (float(main.centroid.x), float(main.centroid.y))
    hollow = verify_annular_hollow(
        wall,
        ring,
        height=_wall_total_height(params),
        center_xy=center,
    )
    assert hollow["hollowOk"], hollow["issues"]
    assert hollow["volumeRatio"] == pytest.approx(1.0, abs=0.08)


@_SKIP_MESH_CONNECTIVITY
def test_handle_extrusion_horizontal_caps_are_planar() -> None:
    main, params = _main_polygon()
    handle = build_handle(main, params)
    report = analyze_mesh_surface_quality(handle)
    for group in report["horizontal"]["horizontalGroups"]:
        if group["totalAreaMm2"] > 100.0:
            assert group["planarWithinTol"] is True


def test_final_production_mesh_stays_hollow() -> None:
    params = _params()
    main, _ = _main_polygon()
    summary = generate_preview_tool(
        product_type="cutter",
        svg_bytes=FIXTURE.read_bytes(),
        params=params,
        width_mm=80.0,
        fine_details=True,
        source_type="svg",
        file_name=FIXTURE.name,
        depth="Standard",
        solidity="Renforcée",
        contour_fidelity="inside",
        workshop_fast=True,
    )
    center = (float(main.centroid.x), float(main.centroid.y))
    opening = verify_central_opening(summary.mesh, center_xy=center)
    assert opening["openingOk"], opening["issues"]
    assert opening["centerInMaterial"] is False
    assert opening["hasInteriorContour"] is True

    areas = summary.mesh.area_faces
    tiny = int(np.sum(areas < 1e-6))
    assert summary.mesh.is_watertight
    assert tiny < 600, f"{tiny} triangles dégénérés sur mesh final (cible < 600)"

    areas = summary.mesh.area_faces
    tiny = int(np.sum(areas < 1e-6))
    assert summary.mesh.is_watertight
    assert tiny < 600, f"{tiny} triangles dégénérés sur mesh final (cible < 600)"


def test_stl_and_glb_share_face_count() -> None:
    from preview_asset import build_preview_asset_from_product, build_single_product_mesh_regions

    params = _params()
    summary = generate_preview_tool(
        product_type="cutter",
        svg_bytes=FIXTURE.read_bytes(),
        params=params,
        width_mm=80.0,
        fine_details=True,
        source_type="svg",
        file_name=FIXTURE.name,
        depth="Standard",
        solidity="Renforcée",
        contour_fidelity="inside",
        workshop_fast=True,
    )
    frame_origin = tuple(float(v) for v in summary.info.cutting_frame_origin)
    product = build_single_product_mesh_regions(summary.mesh, frame_origin)["product"]
    result = build_preview_asset_from_product(
        product,
        frame_origin,
        "cutter",
        fixture_id="surface-test",
        model_url="/preview/surface-test.glb",
        enforce_face_budget=False,
    )
    import trimesh

    loaded = trimesh.load(trimesh.util.wrap_as_stream(result.glb_bytes), file_type="glb")
    glb_faces = sum(len(g.faces) for g in loaded.geometry.values())
    assert glb_faces == len(summary.mesh.faces)
