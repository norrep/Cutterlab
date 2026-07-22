"""Tests Baseline 3 — nervures ancrées traversant la lame."""

from __future__ import annotations

import inspect
import sys
from dataclasses import replace
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from core.mesh_external_validation import analyze_external_mesh
from core.mesh_rib_anchor_validation import RibAnchorValidationError
from core.mesh_surface_quality import verify_central_opening
from cutter_engine import (
    HANDLE_Z_OVERLAP_MM,
    RIB_ANCHOR_OVERLAP_MM,
    RIB_CUTTING_ZONE_CLEARANCE_MM,
    _rib_anchor_overlap,
    _rib_half_width,
    assemble_cutter,
    build_connected_rib,
    build_ribs,
    evaluate_rib_anchor_reports,
    is_viable_cutter_shape,
    load_polygons,
    mesh_to_stl_bytes,
    rib_effective_width,
    rib_height_bounds,
    rim_z_start,
    scale_shapes_to_max_dimension,
)
import cutter_engine as ce
from presets import build_cutter_preset

FIXTURE = ROOT / "fixtures" / "test-star.svg"
WIDTH_MM = 80.0


def _load_bundle(width_mm: float = WIDTH_MM, *, main_ribs_max: int = 2):
    params = build_cutter_preset("Standard", "Renforcée", fine_details=True)
    params = replace(params, main_ribs_max=main_ribs_max)
    main, islands = load_polygons(str(FIXTURE), params)
    main, islands, _ = scale_shapes_to_max_dimension(main, islands, width_mm)
    islands = [i for i in islands if is_viable_cutter_shape(i, params) or i.area > 0]
    return main, islands, params


def _build_final_mesh(**kwargs):
    main, islands, params = _load_bundle(**kwargs)
    mesh, _, _, _ = assemble_cutter(main, islands, params)
    return mesh, main, params


def test_rib_width_equals_rim_thickness():
    _, _, params = _load_bundle()
    assert rib_effective_width(params) == pytest.approx(params.rim_thickness)
    assert _rib_half_width(params) == pytest.approx(params.rim_thickness / 2.0)


def test_rib_height_and_z_bottom_match_handle_zone():
    _, _, params = _load_bundle()
    z0, z1 = rib_height_bounds(params)
    # Preset défaut : rib_extend_below ≥ HANDLE_Z → pénétration = rib_extend_below.
    assert z0 == pytest.approx(rim_z_start(params) - params.rib_extend_below)
    assert z1 == pytest.approx(rim_z_start(params) + params.rim_height)
    assert z1 - z0 == pytest.approx(params.rim_height + params.rib_extend_below)


def test_positive_anchor_overlap_both_ends():
    main, islands, params = _load_bundle()
    reports = evaluate_rib_anchor_reports(main, params, islands)
    assert reports, "aucune nervure évaluée"
    anchor = _rib_anchor_overlap(params)
    for report in reports:
        assert report["leftAnchorOverlapMm"] >= RIB_ANCHOR_OVERLAP_MM - 0.15
        assert report["rightAnchorOverlapMm"] >= RIB_ANCHOR_OVERLAP_MM - 0.15
        assert report["connectedAtBothEnds"] is True


def test_no_comfort_handle_functions():
    forbidden = (
        "_loft_polygon_pair",
        "handle_top_chamfer",
        "handle_transition_chamfer",
        "_assemble_main_shell",
    )
    source = inspect.getsource(ce)
    for name in forbidden:
        assert name not in source


def test_handle_legacy_unchanged():
    assert HANDLE_Z_OVERLAP_MM == 0.3
    source = inspect.getsource(ce.build_handle)
    assert "extrude_shape" in source
    assert "loft" not in source.lower()


def test_b2_assembly_order_preserved():
    source = inspect.getsource(ce._assemble_baseline2_shell)
    assert "wall_plus_rib" in source
    assert "shell_plus_handle" in source
    assert "concatenate" not in source


def test_anchor_failure_raises_explicit_error(monkeypatch):
    main, islands, params = _load_bundle(main_ribs_max=1)

    def _fail(*_args, **_kwargs):
        raise RibAnchorValidationError("anchor mock failure")

    monkeypatch.setattr(
        "core.mesh_rib_anchor_validation.validate_rib_2d_anchors",
        _fail,
    )
    z0, z1 = rib_height_bounds(params)
    with pytest.raises(RibAnchorValidationError):
        build_connected_rib(main, 0.0, z0, z1, params, islands, rib_index=0)


def test_union_single_main_component():
    mesh, _, _ = _build_final_mesh()
    parts = mesh.split(only_watertight=False)
    face_counts = sorted((len(p.faces) for p in parts), reverse=True)
    assert face_counts[0] > 1000


def test_central_opening_preserved():
    mesh, main, _ = _build_final_mesh()
    center = (float(main.centroid.x), float(main.centroid.y))
    opening = verify_central_opening(mesh, center_xy=center)
    assert opening["openingOk"], opening["issues"]


def test_external_validator_no_non_manifold():
    mesh, _, _ = _build_final_mesh()
    report = analyze_external_mesh(mesh)
    assert report["external"]["nonManifoldEdges"] == 0, report["issues"]
    assert report["external"]["duplicateFaces"] == 0, report["issues"]
    assert report["manufacturingValidation"]["status"] == "approved"


def test_same_input_same_mesh():
    mesh_a, _, _ = _build_final_mesh()
    mesh_b, _, _ = _build_final_mesh()
    assert mesh_to_stl_bytes(mesh_a) == mesh_to_stl_bytes(mesh_b)


def test_rib_span_functions_present():
    assert hasattr(ce, "rib_span_through_blade")
    assert hasattr(ce, "rib_clip_envelope")
    assert RIB_ANCHOR_OVERLAP_MM >= 1.0


def test_b3_ribs_wider_than_b2_legacy_width():
    """B3 section = rim_thickness > preset rib_width legacy."""
    _, _, params = _load_bundle()
    assert rib_effective_width(params) > params.rib_width


def test_ribs_do_not_reach_cutting_zone():
    """Les renforts restent dans la zone poignée — pas dans la bande de coupe."""
    from cutter_engine import cutting_zone_height

    _, _, params = _load_bundle()
    z0, z1 = rib_height_bounds(params)
    cutting_top = params.base_height + cutting_zone_height(params)
    assert z0 >= cutting_top + RIB_CUTTING_ZONE_CLEARANCE_MM
    assert z1 == pytest.approx(rim_z_start(params) + params.rim_height)


def test_no_concat_fallback_in_assembly():
    source = inspect.getsource(assemble_cutter)
    assert "parts.extend(ribs)" not in source
    assert "concatenate_meshes(parts)" not in source or "island_parts" in source


def test_anchor_overlap_constant_documented():
    assert RIB_ANCHOR_OVERLAP_MM == 1.2
    assert _rib_anchor_overlap(build_cutter_preset("Standard", "Renforcée", fine_details=True)) > RIB_ANCHOR_OVERLAP_MM


def test_build_connected_rib_produces_mesh():
    main, islands, params = _load_bundle()
    ribs, main_count, _, _ = build_ribs(main, params, islands)
    assert main_count >= 1
    assert len(ribs) == main_count
    assert all(len(r.faces) > 0 for r in ribs)
