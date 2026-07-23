"""FE4 — normals / surface orientation / visual mesh contract (proof tests).

Proves measurable subsets of the fabrication + export contract without inventing
``core.mesh_connectivity``. Viewer-only normal recompute (``DoubleSide``) is
documented, not expanded.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pytest
import trimesh

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from core.mesh_external_validation import analyze_external_mesh
from core.mesh_parity import build_parity_report, load_glb_product_mesh, load_stl_mesh
from core.mesh_stl_export import export_production_stl_bytes, zero_area_face_count
from core.mesh_surface_quality import (
    analyze_horizontal_surfaces,
    verify_annular_hollow,
    verify_central_opening,
)
from cutter_engine import (
    _wall_total_height,
    assemble_cutter,
    build_wall,
    is_viable_cutter_shape,
    load_polygons,
    make_ring,
    make_watertight,
    mesh_to_stl_bytes,
    scale_shapes_to_max_dimension,
)
from order_system import generate_preview_tool
from presets import build_cutter_preset
from preview_asset import build_production_preview_asset

FIXTURE_STAR = ROOT / "fixtures" / "test-star.svg"
FIXTURE_PERSON = ROOT / "fixtures" / "test-person-silhouette.svg"
FIXTURE_ABC = ROOT / "fixtures" / "test-abc-letters.svg"
FIXTURE_HOLE = ROOT / "fixtures" / "test-interior-hole.svg"

_MESH_CONNECTIVITY_AVAILABLE = importlib.util.find_spec("core.mesh_connectivity") is not None
_SKIP_MESH_CONNECTIVITY = pytest.mark.skipif(
    not _MESH_CONNECTIVITY_AVAILABLE,
    reason="FE4: mesh_connectivity module absent — deferred",
)


def _params():
    return build_cutter_preset("Standard", "Renforcée", fine_details=True)


def _load_star(width_mm: float = 80.0):
    params = _params()
    main, islands = load_polygons(str(FIXTURE_STAR), params)
    main, islands, _ = scale_shapes_to_max_dimension(main, islands, width_mm)
    islands = [i for i in islands if is_viable_cutter_shape(i, params) or i.area > 0]
    return main, islands, params


def _assert_orientation_contract(mesh: trimesh.Trimesh, *, label: str) -> None:
    """Winding / watertight / volume — sans exiger composant unique."""
    assert not mesh.is_empty, f"{label}: mesh vide"
    assert mesh.is_watertight, f"{label}: non watertight"
    assert mesh.is_volume, f"{label}: volume non positif"
    assert float(mesh.volume) > 0.0, f"{label}: volume nul"
    assert zero_area_face_count(mesh) == 0, f"{label}: faces aire nulle"
    assert bool(mesh.is_winding_consistent), f"{label}: winding incohérent"
    report = analyze_external_mesh(mesh)
    assert report["trimesh"]["windingConsistent"] is True, f"{label}: winding externe"


def _assert_fabrication_surface_contract(mesh: trimesh.Trimesh, *, label: str) -> None:
    _assert_orientation_contract(mesh, label=label)
    report = analyze_external_mesh(mesh)
    assert report["manufacturingValidation"]["status"] == "approved", report["issues"]
    assert report["external"]["boundaryEdges"] == 0, report["issues"]
    assert report["external"]["nonManifoldEdges"] == 0, report["issues"]


def test_fe4_primitive_box_oriented_after_make_watertight() -> None:
    from cutter_engine import make_watertight

    mesh = trimesh.creation.box(extents=[12.0, 8.0, 6.0])
    out = make_watertight(mesh, require_watertight=True, context="fe4-primitive")
    _assert_fabrication_surface_contract(out, label="box")


def test_fe4_annular_ring_hollow_and_watertight() -> None:
    from cutter_engine import extrude_shape
    from shapely.geometry import Point

    poly = Point(0, 0).buffer(20.0, resolution=48)
    ring = make_ring(poly, 2.0)
    mesh = extrude_shape(ring, 10.0, z_offset=0.0)
    hollow = verify_annular_hollow(
        mesh,
        ring,
        height=10.0,
        center_xy=(float(poly.centroid.x), float(poly.centroid.y)),
    )
    assert hollow["hollowOk"], hollow["issues"]
    assert mesh.is_watertight
    assert mesh.is_volume
    assert bool(mesh.is_winding_consistent)


def test_fe4_wall_extrusion_hollow_and_horizontal_caps_planar() -> None:
    main, _, params = _load_star()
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

    horizontal = analyze_horizontal_surfaces(wall)
    assert horizontal["worstZSpreadMm"] <= 0.02

    report = analyze_external_mesh(wall)
    assert report["trimesh"]["windingConsistent"] is True


def test_fe4_b3_assembly_winding_and_manufacturing() -> None:
    main, islands, params = _load_star()
    mesh, _, _, _ = assemble_cutter(main, islands, params)
    _assert_fabrication_surface_contract(mesh, label="b3-star")


def test_fe4_make_watertight_preserves_winding_consistency() -> None:
    main, islands, params = _load_star()
    mesh, _, _, _ = assemble_cutter(main, islands, params)
    out = make_watertight(mesh.copy(), require_watertight=True, context="fe4-winding")
    report = analyze_external_mesh(out)
    assert report["trimesh"]["windingConsistent"] is True
    assert bool(out.is_winding_consistent)


def test_fe4_stl_glb_face_parity_single_product() -> None:
    params = _params()
    summary = generate_preview_tool(
        product_type="cutter",
        svg_bytes=FIXTURE_STAR.read_bytes(),
        params=params,
        width_mm=80.0,
        fine_details=True,
        source_type="svg",
        file_name=FIXTURE_STAR.name,
        depth="Standard",
        solidity="Renforcée",
        contour_fidelity="inside",
        workshop_fast=True,
    )
    frame_origin = tuple(float(v) for v in summary.info.cutting_frame_origin)
    result = build_production_preview_asset(
        summary.mesh,
        frame_origin,
        fixture_id="fe4-star",
        model_url="/preview/fe4-star.glb",
    )
    stl_mesh = load_stl_mesh(export_production_stl_bytes(summary.mesh))
    glb_mesh = load_glb_product_mesh(result.glb_bytes)
    report = build_parity_report(summary.mesh, stl_mesh, glb_mesh, frame_origin)
    assert report["allIdentical"] is True
    assert report["production"]["faceCount"] == report["glbPrintSpace"]["faceCount"]
    for comp in report["comparisons"]:
        assert comp["identical"] is True, comp["issues"]


def _two_rects():
    from shapely.geometry import box

    return [box(0, 0, 40, 50), box(55, 0, 95, 50)]


def test_fe4_multipart_make_watertight_winding() -> None:
    from cutter_engine import CutterParams, _assemble_multipart_base_and_blades

    params = CutterParams()
    shell, _ = _assemble_multipart_base_and_blades(_two_rects(), params)
    out = make_watertight(shell, require_watertight=True, context="fe4-multipart")
    _assert_fabrication_surface_contract(out, label="multipart-two-rects")


def test_fe4_interior_hole_opening_preserved() -> None:
    params = _params()
    main, islands = load_polygons(str(FIXTURE_HOLE), params)
    main, islands, _ = scale_shapes_to_max_dimension(main, islands, 70.0)
    islands = [i for i in islands if is_viable_cutter_shape(i, params) or i.area > 0]
    mesh, _, _, _ = assemble_cutter(main, islands, params)
    opening = verify_central_opening(
        mesh,
        center_xy=(float(main.centroid.x), float(main.centroid.y)),
    )
    assert opening["openingOk"], opening["issues"]
    assert opening["hasInteriorContour"] is True


@_SKIP_MESH_CONNECTIVITY
def test_fe4_analyze_mesh_surface_quality_deferred_without_connectivity() -> None:
    """Gate documents deferred subset — full surface report needs mesh_connectivity."""
    from core.mesh_surface_quality import analyze_mesh_surface_quality

    main, _, params = _load_star()
    wall = build_wall(main, params)
    report = analyze_mesh_surface_quality(wall)
    assert report["surfaceOk"] is True


@pytest.mark.parametrize(
    "fixture_path,width_mm,label,mode",
    [
        (FIXTURE_STAR, 80.0, "star", "full"),
        (FIXTURE_PERSON, 80.0, "person", "orientation"),
    ],
)
def test_fe4_smoke_export_contract(
    fixture_path: Path, width_mm: float, label: str, mode: str
) -> None:
    params = _params()
    summary = generate_preview_tool(
        product_type="cutter",
        svg_bytes=fixture_path.read_bytes(),
        params=params,
        width_mm=width_mm,
        fine_details=True,
        source_type="svg",
        file_name=fixture_path.name,
        depth="Standard",
        solidity="Renforcée",
        contour_fidelity="inside",
        workshop_fast=True,
    )
    mesh = summary.mesh
    if mode == "full":
        _assert_fabrication_surface_contract(mesh, label=f"smoke-{label}")
    else:
        _assert_orientation_contract(mesh, label=f"smoke-{label}")

    stl_bytes = mesh_to_stl_bytes(mesh)
    assert len(stl_bytes) > 100
    reloaded = trimesh.load(trimesh.util.wrap_as_stream(stl_bytes), file_type="stl")
    assert len(reloaded.faces) == len(mesh.faces)


def test_fe4_smoke_abc_multipart_orientation_and_export() -> None:
    from svg_utils import load_polygons_from_svg_bytes
    from cutter_engine import assemble_multipart_peer_cutter

    params = _params()
    parts = load_polygons_from_svg_bytes(FIXTURE_ABC.read_bytes())[:2]
    with patch("cutter_engine.build_ribs", return_value=([], 0, 0, [])):
        mesh, *_ = assemble_multipart_peer_cutter(parts, params)
    _assert_fabrication_surface_contract(mesh, label="smoke-abc-multipart")

    stl_bytes = mesh_to_stl_bytes(mesh)
    assert len(stl_bytes) > 100


def test_fe4_multipart_stl_glb_same_topology() -> None:
    from cutter_engine import CutterParams, assemble_multipart_peer_cutter
    from preview_asset import build_production_mesh_static_preview_asset

    with patch("cutter_engine.build_ribs", return_value=([], 0, 0, [])):
        mesh, *_ = assemble_multipart_peer_cutter(_two_rects(), CutterParams())

    preview = build_production_mesh_static_preview_asset(
        mesh,
        (0.0, 0.0, 0.0),
        fixture_id="fe4-multipart-stl-glb",
        model_url="/preview/fe4-multipart.glb",
        tool_type="cutter",
    )
    assert preview.preview_mesh.faces.shape == mesh.faces.shape
    assert abs(float(preview.preview_mesh.volume) - float(mesh.volume)) <= 1e-6

    import trimesh as tm

    glb = tm.load(tm.util.wrap_as_stream(preview.glb_bytes), file_type="glb")
    glb_faces = sum(len(g.faces) for g in glb.geometry.values())
    assert glb_faces == len(mesh.faces)
