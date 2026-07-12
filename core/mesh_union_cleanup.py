"""Nettoyage mesh post-union booléenne — soudure sommets, sans modifier la forme utile."""

from __future__ import annotations

import numpy as np
import trimesh

VERTEX_WELD_DECIMALS = 4
NEAR_VERTEX_TOLERANCE_MM = 1e-6
ZERO_AREA_EPS_MM2 = 1e-10


def significant_face_count(mesh: trimesh.Trimesh) -> int:
    if mesh.is_empty or len(mesh.faces) == 0:
        return 0
    return int((mesh.area_faces >= ZERO_AREA_EPS_MM2).sum())


def zero_area_face_count(mesh: trimesh.Trimesh) -> int:
    if mesh.is_empty or len(mesh.faces) == 0:
        return 0
    return int((mesh.area_faces < ZERO_AREA_EPS_MM2).sum())


def weld_coincident_vertices(mesh: trimesh.Trimesh, *, decimals: int = VERTEX_WELD_DECIMALS) -> trimesh.Trimesh:
    """Fusionne les sommets de coordonnées identiques (arrondi mm)."""
    m = mesh.copy()
    verts = m.vertices.view(np.ndarray)
    rounded = np.round(verts, decimals)
    canonical: dict[tuple[float, ...], int] = {}
    remap = np.zeros(len(verts), dtype=int)
    new_verts: list[np.ndarray] = []
    for old_i, key in enumerate(map(tuple, rounded)):
        if key not in canonical:
            canonical[key] = len(new_verts)
            new_verts.append(verts[old_i])
        remap[old_i] = canonical[key]
    m.vertices = np.asarray(new_verts, dtype=float)
    m.faces = remap[m.faces]
    m.remove_unreferenced_vertices()
    return m


def collapse_near_duplicate_vertices(
    mesh: trimesh.Trimesh,
    *,
    tolerance_mm: float = NEAR_VERTEX_TOLERANCE_MM,
) -> trimesh.Trimesh:
    """Collapse sommets quasi-dupliqués (artefacts union manifold)."""
    m = mesh.copy()
    verts = m.vertices.view(np.ndarray)
    remap = np.arange(len(verts), dtype=int)
    buckets: dict[tuple[int, int, int], list[int]] = {}
    scale = 1.0 / tolerance_mm
    for idx, v in enumerate(verts):
        key = (
            int(round(float(v[0]) * scale)),
            int(round(float(v[1]) * scale)),
            int(round(float(v[2]) * scale)),
        )
        merged = False
        for candidate in buckets.get(key, []):
            if float(np.linalg.norm(verts[candidate] - v)) <= tolerance_mm:
                remap[idx] = candidate
                merged = True
                break
        if not merged:
            buckets.setdefault(key, []).append(idx)
    for i in range(len(remap)):
        while remap[i] != remap[remap[i]]:
            remap[i] = remap[remap[i]]
    m.faces = remap[m.faces]
    faces = m.faces
    valid = ~(
        (faces[:, 0] == faces[:, 1])
        | (faces[:, 1] == faces[:, 2])
        | (faces[:, 0] == faces[:, 2])
    )
    m.update_faces(valid)
    m.remove_unreferenced_vertices()
    m.fix_normals()
    return m


def remove_collapsed_index_faces(mesh: trimesh.Trimesh) -> trimesh.Trimesh:
    """Retire les triangles dont deux sommets partagent le même index."""
    m = mesh.copy()
    faces = m.faces
    valid = ~(
        (faces[:, 0] == faces[:, 1])
        | (faces[:, 1] == faces[:, 2])
        | (faces[:, 0] == faces[:, 2])
    )
    m.update_faces(valid)
    m.remove_unreferenced_vertices()
    m.fix_normals()
    return m


def clean_boolean_union_mesh(mesh: trimesh.Trimesh) -> trimesh.Trimesh:
    """
    Nettoie une copie post-union :
    1. soudure positions identiques ;
    2. collapse quasi-dupliqués ;
    3. retrait triangles index effondré.
    """
    cleaned = weld_coincident_vertices(mesh)
    cleaned = collapse_near_duplicate_vertices(cleaned)
    cleaned = remove_collapsed_index_faces(cleaned)
    return cleaned
