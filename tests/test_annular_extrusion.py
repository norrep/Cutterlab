"""Tests minimaux — extrusion annulaire indépendante du générateur complet."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest
import trimesh
from shapely.affinity import rotate
from shapely.geometry import Point

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from core.mesh_surface_quality import verify_annular_hollow
from cutter_engine import extrude_shape, make_ring

HEIGHT_MM = 10.0
WALL_MM = 2.0


def _ring_from_outer(outer) -> tuple[object, tuple[float, float]]:
    ring = make_ring(outer, WALL_MM)
    center = (float(outer.centroid.x), float(outer.centroid.y))
    return ring, center


def _extrude_ring(ring, center: tuple[float, float]) -> trimesh.Trimesh:
    mesh = extrude_shape(ring, HEIGHT_MM, z_offset=0.0)
    hollow = verify_annular_hollow(
        mesh,
        ring,
        height=HEIGHT_MM,
        center_xy=center,
    )
    assert hollow["hollowOk"], hollow["issues"]
    assert mesh.is_watertight
    assert len(mesh.split(only_watertight=False)) == 1
    return mesh


def test_circle_annular_extrusion_is_hollow() -> None:
    outer = Point(0, 0).buffer(20.0, resolution=64)
    ring, center = _ring_from_outer(outer)
    mesh = _extrude_ring(ring, center)
    assert mesh.volume == pytest.approx(ring.area * HEIGHT_MM, rel=0.05)


def test_rounded_rectangle_annular_extrusion_is_hollow() -> None:
    outer = Point(0, 0).buffer(18.0, resolution=4).buffer(4.0, join_style=2)
    ring, center = _ring_from_outer(outer)
    _extrude_ring(ring, center)


def test_star_annular_extrusion_is_hollow() -> None:
    outer = Point(0, 0).buffer(22.0, resolution=5)
    outer = rotate(outer, 18.0, origin=(0, 0))
    ring, center = _ring_from_outer(outer)
    _extrude_ring(ring, center)


def test_concave_annular_extrusion_is_hollow() -> None:
    outer = Point(0, 0).buffer(24.0, resolution=6)
    bite = Point(12, 0).buffer(10.0)
    outer = outer.difference(bite)
    ring, _ = _ring_from_outer(outer)
    center = (0.0, 0.0)
    _extrude_ring(ring, center)


@pytest.mark.skip(reason="_loft_polygon_pair retiré — extrude_polygon seul (Baseline 1)")
def test_loft_same_profile_inflates_volume() -> None:
    """Régression documentée — loft profil→profil ne doit pas remplacer extrude_polygon."""
    from cutter_engine import _loft_polygon_pair

    outer = Point(0, 0).buffer(20.0, resolution=64)
    ring, center = _ring_from_outer(outer)
    loft = _loft_polygon_pair(ring, ring, HEIGHT_MM, 0.0)
    hollow = verify_annular_hollow(
        loft,
        ring,
        height=HEIGHT_MM,
        center_xy=center,
    )
    assert not hollow["hollowOk"]
    assert hollow["volumeRatio"] > 5.0

    extruded = extrude_shape(ring, HEIGHT_MM)
    good = verify_annular_hollow(
        extruded,
        ring,
        height=HEIGHT_MM,
        center_xy=center,
    )
    assert good["hollowOk"]
    assert good["volumeRatio"] == pytest.approx(1.0, abs=0.08)


def test_star_cutter_wall_stays_hollow() -> None:
    from cutter_engine import _wall_total_height, build_wall, load_polygons, scale_shapes_to_max_dimension
    from presets import build_cutter_preset

    params = build_cutter_preset("Standard", "Renforcée", fine_details=True)
    fixture = ROOT / "fixtures" / "test-star.svg"
    main, _ = load_polygons(str(fixture), params)
    main, _, _ = scale_shapes_to_max_dimension(main, [], 80.0)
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
