"""Cœur mesh multipart — géométrie synthétique, sans Atelier / raster / fabrication 2D.

Lot :
- `_clean_polygon_parts` / `_require_multipart_clean_parts`
- `_canonicalize_multipart_peers` / `_multipart_peer_sort_key`
- `multipart_shared_base_profile` / `build_multipart_shared_base`
- `_assemble_multipart_base_and_blades`
- `assemble_multipart_peer_cutter` (couche ribs : comptage intégré)

Hors lot : load_polygons, geometry_semantics, contour_fabrication,
topology_decision, branche MultiPolygon de assemble_cutter, WIP build_ribs.
"""

from __future__ import annotations

import itertools
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

import numpy as np
import pytest
from shapely.geometry import MultiPolygon, Polygon, box
from shapely.validation import make_valid

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def _params():
    from cutter_engine import CutterParams

    return CutterParams()


def _two_rects():
    return [box(0, 0, 40, 50), box(55, 0, 95, 50)]


def _three_rects():
    return [box(0, 0, 30, 45), box(40, 0, 70, 45), box(80, 0, 110, 45)]


def _rect_with_hole():
    outer = box(0, 0, 50, 50)
    hole = box(15, 15, 35, 35)
    return outer.difference(hole)


def _tiny_non_fabricable():
    return box(0, 0, 0.4, 0.4)


def _bowtie_invalid():
    """Self-intersecting — make_valid → MultiPolygon typique."""
    return Polygon([(0, 0), (10, 10), (10, 0), (0, 10), (0, 0)])


def _mesh_stl_bytes(mesh) -> bytes:
    return mesh.export(file_type="stl")


def _assert_meshes_canonically_equal(a, b, *, volume_atol: float = 1e-6) -> None:
    """Preuve forte : STL identique + volume strict + vertices/faces alignés."""
    assert a.faces.shape == b.faces.shape
    assert a.vertices.shape == b.vertices.shape
    assert abs(float(a.volume) - float(b.volume)) <= volume_atol
    np.testing.assert_allclose(a.vertices, b.vertices, atol=1e-6)
    np.testing.assert_array_equal(a.faces, b.faces)
    assert _mesh_stl_bytes(a) == _mesh_stl_bytes(b)


# ---------------------------------------------------------------------------
# _clean_polygon_parts — fail-closed
# ---------------------------------------------------------------------------


def test_clean_preserves_two_valid_polygons_in_order() -> None:
    from cutter_engine import _clean_polygon_parts

    a, b = _two_rects()
    out = _clean_polygon_parts([a, b])
    assert len(out) == 2
    assert out[0].equals(a)
    assert out[1].equals(b)


def test_clean_rejects_empty_entry() -> None:
    from cutter_engine import _clean_polygon_parts

    with pytest.raises(ValueError, match=r"multipart\[1\].*vide"):
        _clean_polygon_parts([box(0, 0, 10, 10), Polygon()])


def test_clean_accepts_invalid_repaired_to_polygon() -> None:
    from cutter_engine import _clean_polygon_parts

    valid = box(0, 0, 20, 20)
    invalid = _bowtie_invalid()
    assert not invalid.is_valid
    repaired = make_valid(invalid)
    if repaired.geom_type == "Polygon":
        out = _clean_polygon_parts([valid, invalid])
        assert len(out) == 2
        assert out[1].geom_type == "Polygon"
        return

    forced = box(100, 100, 120, 120)
    with patch("shapely.validation.make_valid", return_value=forced):
        out = _clean_polygon_parts([valid, invalid])
    assert len(out) == 2
    assert out[1].equals(forced)


def test_clean_rejects_repaired_multipolygon() -> None:
    from cutter_engine import _clean_polygon_parts

    invalid = _bowtie_invalid()
    assert not invalid.is_valid
    repaired = make_valid(invalid)
    if repaired.geom_type != "MultiPolygon":
        repaired = MultiPolygon([box(0, 0, 5, 5), box(10, 10, 15, 15)])
        with patch("shapely.validation.make_valid", return_value=repaired):
            with pytest.raises(ValueError, match=r"multipart\[0\].*MultiPolygon"):
                _clean_polygon_parts([invalid])
        return

    with pytest.raises(ValueError, match=r"multipart\[0\].*MultiPolygon"):
        _clean_polygon_parts([invalid])


def test_clean_rejects_none() -> None:
    from cutter_engine import _clean_polygon_parts

    with pytest.raises(ValueError, match=r"multipart\[0\].*None"):
        _clean_polygon_parts([None, box(0, 0, 10, 10)])


def test_clean_cardinality_matches_input() -> None:
    from cutter_engine import _clean_polygon_parts

    parts = _three_rects()
    out = _clean_polygon_parts(parts)
    assert len(out) == len(parts)


# ---------------------------------------------------------------------------
# Helpers directs fail-closed
# ---------------------------------------------------------------------------


def test_profile_direct_rejects_empty_indexed() -> None:
    from cutter_engine import multipart_shared_base_profile

    with pytest.raises(ValueError, match=r"multipart\[1\].*vide"):
        multipart_shared_base_profile(
            [box(0, 0, 20, 20), Polygon()], _params()
        )


def test_profile_direct_rejects_none_indexed() -> None:
    from cutter_engine import multipart_shared_base_profile

    with pytest.raises(ValueError, match=r"multipart\[0\].*None"):
        multipart_shared_base_profile([None, box(0, 0, 20, 20)], _params())


def test_profile_direct_rejects_single_component() -> None:
    from cutter_engine import multipart_shared_base_profile

    with pytest.raises(ValueError, match=r"au moins 2"):
        multipart_shared_base_profile([box(0, 0, 20, 20)], _params())


def test_profile_direct_two_components_valid() -> None:
    from cutter_engine import multipart_shared_base_profile

    profile = multipart_shared_base_profile(_two_rects(), _params())
    assert profile.geom_type == "Polygon"
    assert profile.is_valid and not profile.is_empty


def test_profile_direct_cardinality_unchanged() -> None:
    from cutter_engine import _clean_polygon_parts, multipart_shared_base_profile

    parts = _three_rects()
    assert len(_clean_polygon_parts(parts)) == 3
    profile = multipart_shared_base_profile(parts, _params())
    assert profile.geom_type == "Polygon"


def test_build_base_direct_rejects_none() -> None:
    from cutter_engine import build_multipart_shared_base

    with pytest.raises(ValueError, match=r"multipart\[1\].*None"):
        build_multipart_shared_base([box(0, 0, 30, 30), None], _params())


# ---------------------------------------------------------------------------
# Base commune / convex_hull (politique documentée, non neutre)
# ---------------------------------------------------------------------------


def test_shared_base_profile_covers_each_exterior() -> None:
    from cutter_engine import multipart_shared_base_profile

    parts = _two_rects()
    params = _params()
    profile = multipart_shared_base_profile(parts, params)
    assert profile.geom_type == "Polygon"
    assert not profile.is_empty
    assert profile.is_valid
    for part in parts:
        exterior = Polygon(part.exterior.coords)
        assert profile.covers(exterior) or profile.contains(exterior.buffer(-1e-6))


def test_shared_base_profile_identical_under_permutation() -> None:
    from cutter_engine import multipart_shared_base_profile

    parts = _three_rects()
    params = _params()
    ref = multipart_shared_base_profile(parts, params)
    for perm in itertools.permutations(parts):
        got = multipart_shared_base_profile(list(perm), params)
        assert got.equals(ref)
        assert abs(got.area - ref.area) < 1e-12


def test_shared_base_profile_applies_rim_thickness_buffer() -> None:
    from cutter_engine import multipart_shared_base_profile
    from shapely.ops import unary_union

    parts = _two_rects()
    params = _params()
    exteriors = [Polygon(p.exterior.coords) for p in parts]
    hull = unary_union(exteriors)
    if hull.geom_type == "MultiPolygon":
        hull = hull.convex_hull
    expected = hull.buffer(params.rim_thickness)
    profile = multipart_shared_base_profile(parts, params)
    assert profile.equals(expected)


def test_shared_base_z_above_cutting_zone_with_documented_margin() -> None:
    from cutter_engine import (
        MULTIPART_BASE_CUTTING_CLEARANCE_MM,
        build_multipart_shared_base,
        multipart_shared_base_z_bounds,
    )

    params = _params()
    z_bottom, _z_top, cutting_top = multipart_shared_base_z_bounds(params)
    margin = z_bottom - cutting_top
    assert margin >= MULTIPART_BASE_CUTTING_CLEARANCE_MM
    base = build_multipart_shared_base(_two_rects(), params)
    assert float(base.bounds[0][2]) == pytest.approx(z_bottom, abs=1e-6)
    assert float(base.bounds[0][2]) > cutting_top


def test_shared_base_volumetric_overlap_each_blade() -> None:
    from core.mesh_boolean_union import _has_positive_overlap
    from cutter_engine import build_multipart_shared_base, build_wall

    parts = _two_rects()
    params = _params()
    base = build_multipart_shared_base(parts, params)
    for part in parts:
        wall = build_wall(part, params)
        ok, overlap = _has_positive_overlap(base, wall)
        assert ok, f"overlap insuffisant: {overlap}"


def test_blade_hole_open_in_cutting_zone_despite_solid_top_base() -> None:
    """La plaque supérieure pleine ne bouche pas le trou dans la zone de coupe."""
    from core.mesh_surface_quality import _horizontal_section_material_polygons
    from cutter_engine import (
        _assemble_multipart_base_and_blades,
        cutting_zone_height,
    )
    from shapely.geometry import Point

    holed = _rect_with_hole()
    companion = box(70, 0, 110, 50)
    params = _params()
    shell, _ = _assemble_multipart_base_and_blades([holed, companion], params)
    cut_mid_z = float(params.base_height) + 0.5 * float(cutting_zone_height(params))
    center = (float(holed.centroid.x), float(holed.centroid.y))
    _outer, inner = _horizontal_section_material_polygons(
        shell, z=cut_mid_z, origin_xy=center
    )
    assert inner is not None
    assert bool(inner.contains(Point(center)))


# ---------------------------------------------------------------------------
# Canonicalisation / indépendance à l'ordre
# ---------------------------------------------------------------------------


def test_canonicalize_preserves_source_index_mapping() -> None:
    from cutter_engine import _canonicalize_multipart_peers, _clean_polygon_parts

    parts = _three_rects()
    clean = _clean_polygon_parts(parts)
    peers = _canonicalize_multipart_peers(clean)
    assert len(peers) == 3
    sources = [src for src, _ in peers]
    assert sorted(sources) == [0, 1, 2]
    # Plus à gauche en X → premier en ordre canonique (bornes)
    assert peers[0][0] == 0
    assert peers[0][1].equals(parts[0])


def test_near_bounds_tie_break_by_area_centroid_wkb() -> None:
    from cutter_engine import _canonicalize_multipart_peers, _multipart_peer_sort_key

    # Bornes quasi-identiques après quantification 6 décimales.
    a = box(0.0, 0.0, 10.0, 10.0)
    b = box(1e-9, 0.0, 10.0 + 1e-9, 10.0)
    key_a = _multipart_peer_sort_key(a)
    key_b = _multipart_peer_sort_key(b)
    assert key_a[0] == key_b[0]  # bornes quantifiées égales
    assert key_a != key_b  # départage aire/centroïde/WKB
    peers = _canonicalize_multipart_peers([b, a])
    assert [src for src, _ in peers] == (
        [0, 1] if key_b < key_a else [1, 0]
    )
    # Stable sur rejoueurs
    assert _canonicalize_multipart_peers([b, a]) == peers
    assert _canonicalize_multipart_peers([a, b])[0][1].equals(peers[0][1])


def test_assemble_two_permutations_identical_mesh() -> None:
    from cutter_engine import _assemble_multipart_base_and_blades, make_watertight

    params = _params()
    parts = _two_rects()
    a, peers_a = _assemble_multipart_base_and_blades(parts, params)
    b, peers_b = _assemble_multipart_base_and_blades(list(reversed(parts)), params)
    a = make_watertight(a)
    b = make_watertight(b)
    # Même ordre canonique de géométries
    assert [g.wkb for _s, g in peers_a] == [g.wkb for _s, g in peers_b]
    _assert_meshes_canonically_equal(a, b)


def test_assemble_three_all_permutations_identical() -> None:
    from cutter_engine import _assemble_multipart_base_and_blades, make_watertight

    params = _params()
    parts = _three_rects()
    ref, ref_peers = _assemble_multipart_base_and_blades(parts, params)
    ref = make_watertight(ref)
    ref_geoms = [g.wkb for _s, g in ref_peers]
    for perm in itertools.permutations(parts):
        mesh, peers = _assemble_multipart_base_and_blades(list(perm), params)
        mesh = make_watertight(mesh)
        assert [g.wkb for _s, g in peers] == ref_geoms
        _assert_meshes_canonically_equal(ref, mesh)


def test_error_diagnostics_include_source_and_canonical_indices() -> None:
    from cutter_engine import _assemble_multipart_base_and_blades

    params = _params()
    with pytest.raises(ValueError, match=r"source_index=1") as excinfo:
        _assemble_multipart_base_and_blades(
            [box(0, 0, 40, 50), _tiny_non_fabricable()], params
        )
    msg = str(excinfo.value)
    assert "canonical_index=" in msg
    assert "source_index=1" in msg


# ---------------------------------------------------------------------------
# Assembly base+lames / ribs counting
# ---------------------------------------------------------------------------


def test_assemble_base_and_blades_two_components_connected() -> None:
    from cutter_engine import _assemble_multipart_base_and_blades, make_watertight

    params = _params()
    shell, peers = _assemble_multipart_base_and_blades(_two_rects(), params)
    assert len(peers) == 2
    shell = make_watertight(shell)
    assert shell.is_watertight
    assert shell.is_volume
    assert len(shell.split(only_watertight=False)) == 1


def test_assemble_base_and_blades_three_components() -> None:
    from cutter_engine import _assemble_multipart_base_and_blades, make_watertight

    params = _params()
    shell, peers = _assemble_multipart_base_and_blades(_three_rects(), params)
    assert len(peers) == 3
    shell = make_watertight(shell)
    assert shell.is_watertight and shell.is_volume
    assert len(shell.split(only_watertight=False)) == 1


def test_assemble_with_holed_component() -> None:
    from cutter_engine import assemble_multipart_peer_cutter

    params = _params()
    with patch("cutter_engine.build_ribs", return_value=([], 0, 0, [])):
        mesh, ribs_n, bridges, messages = assemble_multipart_peer_cutter(
            [_rect_with_hole(), box(70, 0, 110, 50)], params
        )
    assert bridges == 0
    assert ribs_n == 0
    assert mesh.is_watertight and mesh.is_volume
    assert len(mesh.split(only_watertight=False)) == 1
    assert any("multipart_peers" in m for m in messages)


def test_base_blade_union_failure_is_fatal() -> None:
    from core.mesh_boolean_union import MeshBooleanDiagnostic, MeshBooleanUnionError
    from cutter_engine import _assemble_multipart_base_and_blades

    params = _params()
    diag = MeshBooleanDiagnostic(
        operation="multipart_base_plus_blade",
        left_label="shared_base_or_shell",
        right_label="blade",
        engine="manifold",
        left_faces=1,
        right_faces=1,
        result_faces=None,
        left_volume=1.0,
        right_volume=1.0,
        result_volume=None,
        left_components=1,
        right_components=1,
        result_components=None,
        bbox_overlap=False,
        overlap_volume_mm3=0.0,
    )

    def _boom(*_a, **_k):
        raise MeshBooleanUnionError("overlap mock", diag)

    with patch("cutter_engine.union_two_meshes_strict", side_effect=_boom):
        with pytest.raises(MeshBooleanUnionError):
            _assemble_multipart_base_and_blades(_two_rects(), params)


def test_full_assemble_watertight_volume_connected() -> None:
    from cutter_engine import assemble_multipart_peer_cutter

    with patch("cutter_engine.build_ribs", return_value=([], 0, 0, [])):
        mesh, ribs_n, _b, _m = assemble_multipart_peer_cutter(_two_rects(), _params())
    assert ribs_n == 0
    assert mesh.is_watertight
    assert mesh.is_volume
    assert len(mesh.split(only_watertight=False)) == 1


def test_deterministic_same_input_same_order() -> None:
    from cutter_engine import _assemble_multipart_base_and_blades, make_watertight

    params = _params()
    parts = _two_rects()
    a, _ = _assemble_multipart_base_and_blades(parts, params)
    b, _ = _assemble_multipart_base_and_blades(parts, params)
    a = make_watertight(a)
    b = make_watertight(b)
    _assert_meshes_canonically_equal(a, b)


def _fake_rib_mesh(seed: int = 0):
    """Petit cube pour mocks d'union ribs."""
    import trimesh

    return trimesh.creation.box(extents=[4.0, 4.0, 4.0]).apply_translation(
        [20.0 + seed, 20.0, 10.0]
    )


def test_rib_count_two_unions_success() -> None:
    from cutter_engine import assemble_multipart_peer_cutter, union_two_meshes_strict

    params = _params()
    call_n = {"ribs": 0}

    def _fake_build_ribs(*_a, **_k):
        call_n["ribs"] += 1
        if call_n["ribs"] == 1:
            return ([_fake_rib_mesh(0), _fake_rib_mesh(1)], 2, 0, [])
        return ([], 0, 0, [])

    def _tracking(left, right, **kwargs):
        op = kwargs.get("operation", "")
        if "rib" in op:
            rib = right
            if not hasattr(rib, "bounds"):
                rib = _fake_rib_mesh(0)
            mid = (left.bounds[0] + left.bounds[1]) * 0.5
            rib = rib.copy()
            rib.apply_translation(mid - rib.centroid)
            return union_two_meshes_strict(left, rib, **kwargs)
        return union_two_meshes_strict(left, right, **kwargs)

    with patch("cutter_engine.build_ribs", side_effect=_fake_build_ribs):
        with patch("cutter_engine.union_two_meshes_strict", side_effect=_tracking):
            _mesh, count, _b, messages = assemble_multipart_peer_cutter(
                _two_rects(), params
            )
    assert count == 2
    assert any("generated=2" in m and "integrated=2" in m for m in messages)


def test_rib_count_one_success_one_skip() -> None:
    from core.mesh_boolean_union import MeshBooleanDiagnostic, MeshBooleanUnionError
    from cutter_engine import assemble_multipart_peer_cutter, union_two_meshes_strict

    params = _params()
    call_n = {"ribs": 0, "rib_unions": 0}

    def _fake_build_ribs(*_a, **_k):
        call_n["ribs"] += 1
        if call_n["ribs"] == 1:
            return ([MagicMock(), MagicMock()], 2, 0, [])
        return ([], 0, 0, [])

    def _selective(left, right, **kwargs):
        op = kwargs.get("operation", "")
        if "rib" in op:
            idx = call_n["rib_unions"]
            call_n["rib_unions"] += 1
            if idx == 0:
                rib = _fake_rib_mesh(0)
                mid = (left.bounds[0] + left.bounds[1]) * 0.5
                rib.apply_translation(mid - rib.centroid)
                return union_two_meshes_strict(left, rib, **kwargs)
            diag = MeshBooleanDiagnostic(
                operation=op,
                left_label="shell",
                right_label="rib",
                engine="manifold",
                left_faces=1,
                right_faces=1,
                result_faces=None,
                left_volume=1.0,
                right_volume=1.0,
                result_volume=None,
                left_components=1,
                right_components=1,
                result_components=None,
                bbox_overlap=False,
                overlap_volume_mm3=0.0,
            )
            raise MeshBooleanUnionError("rib fail mock", diag)
        return union_two_meshes_strict(left, right, **kwargs)

    with patch("cutter_engine.build_ribs", side_effect=_fake_build_ribs):
        with patch("cutter_engine.union_two_meshes_strict", side_effect=_selective):
            mesh, count, _b, messages = assemble_multipart_peer_cutter(
                _two_rects(), params
            )
    assert count == 1
    assert any("optional_rib_skipped" in m for m in messages)
    assert any(
        "source_index=" in m and "canonical_index=" in m and "rib=1" in m
        for m in messages
    )
    assert any("generated=2" in m and "integrated=1" in m for m in messages)
    assert mesh.is_watertight and mesh.is_volume


def test_rib_counters_stable_under_permutation() -> None:
    from core.mesh_boolean_union import MeshBooleanDiagnostic, MeshBooleanUnionError
    from cutter_engine import assemble_multipart_peer_cutter, union_two_meshes_strict

    params = _params()

    def _fake_build_ribs(*_a, **_k):
        return ([MagicMock()], 1, 0, [])

    def _fail_ribs_only(left, right, **kwargs):
        op = kwargs.get("operation", "")
        if "rib" in op:
            diag = MeshBooleanDiagnostic(
                operation=op,
                left_label="shell",
                right_label="rib",
                engine="manifold",
                left_faces=1,
                right_faces=1,
                result_faces=None,
                left_volume=1.0,
                right_volume=1.0,
                result_volume=None,
                left_components=1,
                right_components=1,
                result_components=None,
                bbox_overlap=False,
                overlap_volume_mm3=0.0,
            )
            raise MeshBooleanUnionError("rib fail", diag)
        return union_two_meshes_strict(left, right, **kwargs)

    counts = []
    gens = []
    with patch("cutter_engine.build_ribs", side_effect=_fake_build_ribs):
        with patch("cutter_engine.union_two_meshes_strict", side_effect=_fail_ribs_only):
            for perm in (_two_rects(), list(reversed(_two_rects()))):
                _mesh, count, _b, messages = assemble_multipart_peer_cutter(
                    perm, params
                )
                counts.append(count)
                gen_msg = next(m for m in messages if "multipart_ribs:" in m)
                gens.append(gen_msg)
                assert "source_index=" in " ".join(messages)
                assert "canonical_index=" in " ".join(messages)
    assert counts == [0, 0]
    assert gens[0] == gens[1]
    assert "generated=2" in gens[0] and "integrated=0" in gens[0]


def test_rib_all_unions_fail_blades_still_connected() -> None:
    from core.mesh_boolean_union import MeshBooleanDiagnostic, MeshBooleanUnionError
    from cutter_engine import assemble_multipart_peer_cutter, union_two_meshes_strict

    params = _params()

    def _fake_build_ribs(*_a, **_k):
        return ([MagicMock(), MagicMock()], 2, 0, [])

    def _fail_ribs_only(left, right, **kwargs):
        op = kwargs.get("operation", "")
        if "rib" in op:
            diag = MeshBooleanDiagnostic(
                operation=op,
                left_label="shell",
                right_label="rib",
                engine="manifold",
                left_faces=1,
                right_faces=1,
                result_faces=None,
                left_volume=1.0,
                right_volume=1.0,
                result_volume=None,
                left_components=1,
                right_components=1,
                result_components=None,
                bbox_overlap=False,
                overlap_volume_mm3=0.0,
            )
            raise MeshBooleanUnionError("all ribs fail", diag)
        return union_two_meshes_strict(left, right, **kwargs)

    with patch("cutter_engine.build_ribs", side_effect=_fake_build_ribs):
        with patch("cutter_engine.union_two_meshes_strict", side_effect=_fail_ribs_only):
            mesh, count, _b, messages = assemble_multipart_peer_cutter(
                _two_rects(), params
            )
    assert count == 0
    assert any("optional_rib_skipped" in m for m in messages)
    assert any("source_index=" in m and "canonical_index=" in m for m in messages)
    assert mesh.is_watertight and mesh.is_volume
    assert len(mesh.split(only_watertight=False)) == 1


def test_build_ribs_error_propagates_not_swallowed() -> None:
    from cutter_engine import assemble_multipart_peer_cutter

    def _boom(*_a, **_k):
        raise RuntimeError("build_ribs boom")

    with patch("cutter_engine.build_ribs", side_effect=_boom):
        with pytest.raises(RuntimeError, match="build_ribs boom"):
            assemble_multipart_peer_cutter(_two_rects(), _params())
