"""Réparation des faces d'aire nulle post-union (slivers booléens) — tests purs."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import trimesh

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def _xy_span(mesh: trimesh.Trimesh) -> float:
    bounds = mesh.bounds
    return max(
        float(bounds[1][0] - bounds[0][0]),
        float(bounds[1][1] - bounds[0][1]),
        float(bounds[1][2] - bounds[0][2]),
    )


def test_micro_sliver_collapsed_watertight_volume() -> None:
    """Micro-sliver (arête ~0.005 mm) → réparé, étanche, volumique, zéro dégénéré."""
    from core.mesh_union_cleanup import (
        collapse_zero_area_face_edges,
        zero_area_face_count,
    )

    box = trimesh.creation.box(extents=[10.0, 10.0, 10.0])
    face = box.faces[0]
    v0, v1 = box.vertices[face[0]], box.vertices[face[1]]
    edge = v1 - v0
    tip = v0 + edge * (0.005 / (float(np.linalg.norm(edge)) + 1e-15))
    verts = np.vstack([box.vertices, tip])
    faces = np.vstack([box.faces, [int(face[0]), int(face[1]), len(verts) - 1]])
    mesh = trimesh.Trimesh(vertices=verts, faces=faces, process=False)
    assert zero_area_face_count(mesh) >= 1

    fixed = collapse_zero_area_face_edges(mesh)
    assert zero_area_face_count(fixed) == 0
    assert fixed.is_watertight
    assert fixed.is_volume


def test_long_edge_collinear_not_collapsed() -> None:
    """Triangle colinéaire à longues arêtes : pas de collapse ; dégénérescence reste."""
    from core.mesh_union_cleanup import (
        ZERO_AREA_SLIVER_EDGE_MAX_MM,
        collapse_zero_area_face_edges,
        zero_area_face_count,
    )

    verts = np.array([[0.0, 0.0, 0.0], [10.0, 0.0, 0.0], [20.0, 0.0, 0.0]], dtype=float)
    faces = np.array([[0, 1, 2]], dtype=int)
    mesh = trimesh.Trimesh(vertices=verts, faces=faces, process=False)
    assert zero_area_face_count(mesh) == 1
    edge_lens = [
        float(np.linalg.norm(verts[0] - verts[1])),
        float(np.linalg.norm(verts[1] - verts[2])),
        float(np.linalg.norm(verts[2] - verts[0])),
    ]
    assert min(edge_lens) > ZERO_AREA_SLIVER_EDGE_MAX_MM

    before_verts = mesh.vertices.copy()
    after = collapse_zero_area_face_edges(mesh)
    assert zero_area_face_count(after) > 0
    assert len(after.vertices) == len(before_verts)
    assert np.allclose(after.vertices, before_verts)
    assert np.array_equal(after.faces, mesh.faces)


def test_shared_vertex_slivers_deterministic_order() -> None:
    """Plusieurs slivers partageant des sommets → résultat déterministe."""
    from collections import defaultdict

    from core.mesh_union_cleanup import (
        collapse_zero_area_face_edges,
        zero_area_face_count,
    )

    box = trimesh.creation.box(extents=[10.0, 10.0, 10.0])
    v0_idx = int(box.faces[0][0])
    adj: dict[int, set[int]] = defaultdict(set)
    for face in box.faces:
        a, b, c = (int(x) for x in face)
        for i, j in ((a, b), (b, c), (c, a)):
            adj[i].add(j)
            adj[j].add(i)
    e1, e2 = sorted(adj[v0_idx])[:2]
    p0, p1, p2 = box.vertices[[v0_idx, e1, e2]]
    tip1 = p0 + (p1 - p0) * (0.005 / (float(np.linalg.norm(p1 - p0)) + 1e-15))
    tip2 = p0 + (p2 - p0) * (0.005 / (float(np.linalg.norm(p2 - p0)) + 1e-15))
    verts = np.vstack([box.vertices, tip1, tip2])
    t1_i, t2_i = len(verts) - 2, len(verts) - 1
    faces_a = np.vstack([box.faces, [v0_idx, e1, t1_i], [v0_idx, e2, t2_i]])
    faces_b = np.vstack([box.faces, [v0_idx, e2, t2_i], [v0_idx, e1, t1_i]])
    mesh_a = trimesh.Trimesh(vertices=verts.copy(), faces=faces_a, process=False)
    mesh_b = trimesh.Trimesh(vertices=verts.copy(), faces=faces_b, process=False)
    assert zero_area_face_count(mesh_a) == 2

    vol_before = float(mesh_a.volume)
    out_a = collapse_zero_area_face_edges(mesh_a)
    out_b = collapse_zero_area_face_edges(mesh_b)
    assert zero_area_face_count(out_a) == 0
    assert zero_area_face_count(out_b) == 0
    assert out_a.is_volume and out_b.is_volume

    faces_a_out = out_a.faces
    assert len(faces_a_out) > 0
    assert not np.any(faces_a_out[:, 0] == faces_a_out[:, 1])
    assert not np.any(faces_a_out[:, 1] == faces_a_out[:, 2])
    assert not np.any(faces_a_out[:, 0] == faces_a_out[:, 2])
    assert int(faces_a_out.max()) < len(out_a.vertices)

    assert abs(_xy_span(out_a) - _xy_span(mesh_a)) < 1e-6
    assert abs(_xy_span(out_b) - _xy_span(mesh_b)) < 1e-6
    assert abs(float(out_a.volume) - vol_before) < 1e-6
    assert abs(float(out_b.volume) - vol_before) < 1e-6
    key_a = {tuple(np.round(v, 9)) for v in out_a.vertices}
    key_b = {tuple(np.round(v, 9)) for v in out_b.vertices}
    assert key_a == key_b


def test_transitive_micro_edge_chain_not_fully_collapsed() -> None:
    """
    Chaîne de ≥5 micro-arêtes (chacune < 0.05 mm, étendue totale > 0.05 mm) :
    pas de collapse global ; déplacement borné ; dégénérescences restantes.
    """
    from core.mesh_union_cleanup import (
        ZERO_AREA_SLIVER_COMPONENT_MAX_MM,
        ZERO_AREA_SLIVER_EDGE_MAX_MM,
        _BoundedUnionFind,
        collapse_zero_area_face_edges,
        zero_area_face_count,
    )

    step = 0.04
    n_seg = 5
    assert step < ZERO_AREA_SLIVER_EDGE_MAX_MM
    assert n_seg * step > ZERO_AREA_SLIVER_COMPONENT_MAX_MM

    chain = np.array([[i * step, 0.0, 0.0] for i in range(n_seg + 1)], dtype=float)
    long_edge = np.array(
        [[100.0, 0.0, 0.0], [110.0, 0.0, 0.0], [120.0, 0.0, 0.0]],
        dtype=float,
    )
    anchor = np.array([[0.0, 1.0, 0.0]], dtype=float)
    verts = np.vstack([chain, long_edge, anchor])
    chain_faces = np.array([[i, i + 1, i + 2] for i in range(n_seg - 1)], dtype=int)
    long_i0 = n_seg + 1
    long_face = np.array([[long_i0, long_i0 + 1, long_i0 + 2]], dtype=int)
    anchor_i = len(verts) - 1
    span_face = np.array([[0, n_seg, anchor_i]], dtype=int)
    faces = np.vstack([chain_faces, long_face, span_face])
    mesh = trimesh.Trimesh(vertices=verts.copy(), faces=faces, process=False)
    assert zero_area_face_count(mesh) >= n_seg - 1 + 1
    span_before = float(chain[-1, 0] - chain[0, 0])

    prov = [{i} for i in range(len(chain))]
    uf = _BoundedUnionFind(
        chain,
        original_positions=chain,
        provenance=prov,
        max_component_mm=ZERO_AREA_SLIVER_COMPONENT_MAX_MM,
    )
    for lo, hi in [(i, i + 1) for i in range(n_seg)]:
        uf.union(lo, hi)
    assert uf.max_cumulative_displacement_mm() <= ZERO_AREA_SLIVER_COMPONENT_MAX_MM + 1e-12
    roots = {uf.find(i) for i in range(n_seg + 1)}
    assert len(roots) > 1, "la chaîne entière ne doit pas coalescer en un sommet"

    after = collapse_zero_area_face_edges(mesh)
    chain_xs_after = after.vertices[after.vertices[:, 0] < 50.0][:, 0]
    assert len(chain_xs_after) > 1
    span_after = float(chain_xs_after.max() - chain_xs_after.min())
    assert span_after >= span_before - ZERO_AREA_SLIVER_COMPONENT_MAX_MM - 1e-9
    assert zero_area_face_count(after) > 0


def _multipass_corner_meshes() -> tuple[trimesh.Trimesh, trimesh.Trimesh, dict[str, np.ndarray]]:
    """
    Géométrie où la passe 1 fusionne deux micro-arêtes disjointes, puis la
    passe 2 voit une nouvelle arête courte (A–C) dont le merge cumulé depuis
    l'origine dépasserait 0.05 mm.
    """
    a = np.array([0.0, 0.0, 0.0])
    b = np.array([0.03, 0.0, 0.0])
    c = np.array([0.03, 0.03, 0.0])
    d = np.array([0.03, 0.06, 0.0])
    m_ab = np.array([0.06, 0.0, 0.0])
    m_cd = np.array([0.03, 0.09, 0.0])
    e = np.array([-0.05, -0.05, 0.0])
    long_edge = np.array(
        [[100.0, 0.0, 0.0], [110.0, 0.0, 0.0], [120.0, 0.0, 0.0]],
        dtype=float,
    )
    anchor = np.array([0.0, 1.0, 0.0])
    verts = np.vstack([a, b, c, d, m_ab, m_cd, e, long_edge, anchor])
    face_ab = [0, 1, 4]
    face_cd = [2, 3, 5]
    face_bridge = [1, 3, 6]
    face_long = [7, 8, 9]
    face_span = [0, 2, 10]
    faces_a = np.array([face_ab, face_cd, face_bridge, face_long, face_span], dtype=int)
    faces_b = np.array([face_cd, face_bridge, face_ab, face_span, face_long], dtype=int)
    mesh_a = trimesh.Trimesh(vertices=verts.copy(), faces=faces_a, process=False)
    mesh_b = trimesh.Trimesh(vertices=verts.copy(), faces=faces_b, process=False)
    pts = {"a": a, "b": b, "c": c, "d": d, "e": e}
    return mesh_a, mesh_b, pts


def test_multipass_two_examined_one_applies_unions() -> None:
    """
    Deux passes examinées : passe 1 applique A←B et C←D ; passe 2 examine
    A←C mais refuse (borne cumulée) — aucune troisième modification.
    """
    from core.mesh_union_cleanup import (
        ZERO_AREA_EPS_MM2,
        ZERO_AREA_SLIVER_COMPONENT_MAX_MM,
        ZERO_AREA_SLIVER_EDGE_MAX_MM,
        collapse_zero_area_face_edges,
        zero_area_face_count,
    )

    mesh_a, mesh_b, pts = _multipass_corner_meshes()
    assert float(np.linalg.norm(pts["b"] - pts["a"])) < ZERO_AREA_SLIVER_EDGE_MAX_MM
    assert float(np.linalg.norm(pts["d"] - pts["c"])) < ZERO_AREA_SLIVER_EDGE_MAX_MM
    assert float(np.linalg.norm(pts["d"] - pts["b"])) > ZERO_AREA_SLIVER_EDGE_MAX_MM
    ac = float(np.linalg.norm(pts["c"] - pts["a"]))
    ad = float(np.linalg.norm(pts["d"] - pts["a"]))
    assert ac <= ZERO_AREA_SLIVER_COMPONENT_MAX_MM
    assert ad > ZERO_AREA_SLIVER_COMPONENT_MAX_MM

    assert float(mesh_a.area_faces[2]) >= ZERO_AREA_EPS_MM2

    results_one: list[bool] = []
    after_one = collapse_zero_area_face_edges(
        mesh_a, max_passes=1, pass_results=results_one
    )
    assert results_one == [True]
    assert zero_area_face_count(after_one) > 0

    results_full: list[bool] = []
    after_a = collapse_zero_area_face_edges(
        mesh_a, max_passes=8, pass_results=results_full
    )
    assert results_full[:2] == [True, False], results_full
    assert results_full == [True, False], (
        f"aucune passe supplémentaire attendue, obtenu {results_full}"
    )

    after_b = collapse_zero_area_face_edges(mesh_b, max_passes=8)
    key_a = {tuple(np.round(v, 9)) for v in after_a.vertices}
    key_b = {tuple(np.round(v, 9)) for v in after_b.vertices}
    assert key_a == key_b

    near_a = after_a.vertices[
        np.linalg.norm(after_a.vertices - pts["a"], axis=1) < 1e-9
    ]
    near_c = after_a.vertices[
        np.linalg.norm(after_a.vertices - pts["c"], axis=1) < 1e-9
    ]
    assert len(near_a) >= 1 and len(near_c) >= 1

    max_disp = max(
        float(np.linalg.norm(pts["b"] - pts["a"])),
        float(np.linalg.norm(pts["d"] - pts["c"])),
    )
    assert max_disp <= ZERO_AREA_SLIVER_COMPONENT_MAX_MM + 1e-12
    assert ad > ZERO_AREA_SLIVER_COMPONENT_MAX_MM

    assert abs(_xy_span(after_a) - _xy_span(mesh_a)) < 1e-6
    assert zero_area_face_count(after_a) > 0
