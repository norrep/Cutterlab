"""Test régression — validation externe STL (slicer-ready)."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from core.mesh_external_validation import analyze_external_mesh
from cutter_engine import (
    apply_contour_fidelity_to_shapes,
    assemble_cutter,
    is_viable_cutter_shape,
    load_polygons,
    mesh_to_stl_bytes,
    scale_shapes_to_max_dimension,
)
from presets import build_cutter_preset

FIXTURE = ROOT / "fixtures" / "test-star.svg"


def _build_final_stl_bytes():
    params = build_cutter_preset("Standard", "Renforcée", fine_details=True)
    main, islands = load_polygons(str(FIXTURE), params)
    main, islands, _ = scale_shapes_to_max_dimension(main, islands, 80.0)
    islands = [i for i in islands if is_viable_cutter_shape(i, params) or i.area > 0]
    main, islands = apply_contour_fidelity_to_shapes(main, islands, params, "inside")
    assembled = assemble_cutter(main, islands, params)
    mesh = assembled[0]
    return mesh_to_stl_bytes(mesh)


def test_exported_stl_manufacturing_approved_with_numerical_warning() -> None:
    import trimesh

    stl_bytes = _build_final_stl_bytes()
    mesh = trimesh.load(trimesh.util.wrap_as_stream(stl_bytes), file_type="stl")
    report = analyze_external_mesh(mesh)
    assert report["manufacturingValidation"]["status"] == "approved", report["issues"]
    assert report["slicerReady"] is True
    assert report["external"]["nonManifoldEdges"] == 0
    assert report["external"]["boundaryEdges"] == 0
    assert report["external"]["componentCount"] == 1
    if report["numericalQuality"]["zeroAreaFaces"] > 0:
        assert report["numericalQuality"]["status"] == "warning"
        assert report["numericalQuality"]["source"] == "manifold_boolean_seams"
