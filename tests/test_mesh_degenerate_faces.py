"""Tests faces dégénérées — mesh source et validation externe."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from core.mesh_external_validation import analyze_external_mesh
from core.mesh_parity import load_stl_mesh
from core.mesh_stl_export import export_production_stl_bytes, zero_area_face_count
from core.mesh_surface_quality import verify_central_opening
from cutter_engine import (
    assemble_cutter,
    is_viable_cutter_shape,
    load_polygons,
    mesh_to_stl_bytes,
    scale_shapes_to_max_dimension,
)
from presets import build_cutter_preset

FIXTURES = [
    (ROOT / "fixtures" / "test-star.svg", 80.0),
    (ROOT / "fixtures" / "baseline-b3" / "test-heart.svg", 70.0),
    (ROOT / "fixtures" / "baseline-b3" / "test-concave.svg", 80.0),
]


def _build_mesh(svg_path: Path, width_mm: float):
    params = build_cutter_preset("Standard", "Renforcée", fine_details=True)
    main, islands = load_polygons(str(svg_path), params)
    main, islands, _ = scale_shapes_to_max_dimension(main, islands, width_mm)
    islands = [i for i in islands if is_viable_cutter_shape(i, params) or i.area > 0]
    mesh, _, _, _ = assemble_cutter(main, islands, params)
    return mesh, main


@pytest.mark.parametrize("svg_path,width_mm", FIXTURES)
def test_mesh_has_no_disconnected_stl_islands_after_export(svg_path: Path, width_mm: float) -> None:
    mesh, _ = _build_mesh(svg_path, width_mm)
    stl_mesh = load_stl_mesh(mesh_to_stl_bytes(mesh))
    parts = stl_mesh.split(only_watertight=False)
    significant = [part for part in parts if part.area > 1e-6]
    assert len(significant) == 1


@pytest.mark.parametrize("svg_path,width_mm", FIXTURES)
def test_external_validator_has_no_boundary_or_nonmanifold(svg_path: Path, width_mm: float) -> None:
    mesh, _ = _build_mesh(svg_path, width_mm)
    report = analyze_external_mesh(mesh)
    assert report["external"]["boundaryEdges"] == 0, report["issues"]
    assert report["external"]["nonManifoldEdges"] == 0, report["issues"]
    assert report["external"]["componentCount"] == 1, report["issues"]


@pytest.mark.parametrize("svg_path,width_mm", FIXTURES)
def test_central_opening_preserved(svg_path: Path, width_mm: float) -> None:
    mesh, main = _build_mesh(svg_path, width_mm)
    opening = verify_central_opening(
        mesh,
        center_xy=(float(main.centroid.x), float(main.centroid.y)),
    )
    assert opening["openingOk"], opening["issues"]


def test_star_zero_area_faces_reduced_vs_baseline() -> None:
    """Régression : le nettoyage source doit rester sous le seuil historique (22)."""
    mesh, _ = _build_mesh(ROOT / "fixtures" / "test-star.svg", 80.0)
    assert zero_area_face_count(mesh) <= 22


def test_star_manufacturing_approved_after_collinear_seam_cleanup() -> None:
    """W1 mesh_union cleanup repairs collinear boolean-seam faces on star."""
    mesh, _ = _build_mesh(ROOT / "fixtures" / "test-star.svg", 80.0)
    # Source mesh itself must no longer carry zero-area collinear seam faces.
    assert zero_area_face_count(mesh) == 0
    report = analyze_external_mesh(mesh)
    assert report["external"]["boundaryEdges"] == 0
    assert report["external"]["nonManifoldEdges"] == 0
    assert report["trimesh"]["watertight"] is True
    assert report["manufacturingValidation"]["status"] == "approved"
    assert report["slicerReady"] is True
    # Former contract expected zeroAreaFaces > 0 (manifold_boolean_seams warning).
    # After cleanup the star must be numerically clean, not merely manufacturing-approved.
    assert report["numericalQuality"]["zeroAreaFaces"] == 0
    assert report["numericalQuality"]["status"] == "ok"
    assert report["numericalQuality"]["source"] is None
