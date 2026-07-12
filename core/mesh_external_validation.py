"""Validation mesh externe — critères plus stricts que trimesh.is_watertight."""

from __future__ import annotations

from typing import Any

import numpy as np
import trimesh


def _edge_face_incidence(mesh: trimesh.Trimesh) -> tuple[np.ndarray, int, int]:
    """Compte l'incidence face→arête via indices sommets fusionnés."""
    from collections import Counter

    if mesh.is_empty or len(mesh.faces) == 0:
        return np.array([], dtype=int), 0, 0

    edges: list[tuple[int, int]] = []
    for face in mesh.faces:
        for i in range(3):
            edge = tuple(sorted((int(face[i]), int(face[(i + 1) % 3]))))
            edges.append(edge)
    counter = Counter(edges)
    counts = np.asarray(list(counter.values()), dtype=int)
    return counts, len(counter), int(np.sum(counts > 2))


def analyze_external_mesh(mesh: trimesh.Trimesh) -> dict[str, Any]:
    """Rapport indépendant — non-manifold, boundary, doublons, dégénérés."""
    if mesh.is_empty:
        return {"valid": False, "issues": ["mesh vide"]}

    mesh = mesh.copy()
    mesh.merge_vertices()
    mesh.update_faces(mesh.nondegenerate_faces())
    mesh.remove_unreferenced_vertices()

    counts, unique_edge_count, _ = _edge_face_incidence(mesh)
    non_manifold_edges = int(np.sum(counts > 2)) if len(counts) else 0
    boundary_edges = int(np.sum(counts == 1)) if len(counts) else 0
    manifold_interior_edges = int(np.sum(counts == 2)) if len(counts) else 0

    areas = mesh.area_faces
    zero_area_faces = int(np.sum(areas < 1e-10))
    tiny_area_faces = int(np.sum((areas >= 1e-10) & (areas < 1e-6)))

    sorted_faces = np.sort(mesh.faces, axis=1)
    _, dup_counts = np.unique(sorted_faces, axis=0, return_counts=True)
    duplicate_face_count = int(np.sum(dup_counts[dup_counts > 1]))

    parts = mesh.split(only_watertight=False)
    component_count = len(parts) if parts else 1
    component_faces = [len(part.faces) for part in parts] if parts else [len(mesh.faces)]

    winding: bool | None = None
    try:
        winding = bool(mesh.is_winding_consistent)
    except Exception:
        winding = None

    watertight = bool(mesh.is_watertight)

    self_intersections = 0
    try:
        hits = trimesh.intersections.mesh_mesh_intersection(mesh, mesh)
        self_intersections = int(len(hits)) if hits is not None else 0
    except Exception:
        self_intersections = -1

    issues: list[str] = []
    if non_manifold_edges > 0:
        issues.append(f"{non_manifold_edges} arête(s) non-manifold")
    if boundary_edges > 0:
        issues.append(f"{boundary_edges} arête(s) frontière")
    if duplicate_face_count > 0:
        issues.append(f"{duplicate_face_count} face(s) dupliquée(s)")
    if zero_area_faces > 0:
        issues.append(f"{zero_area_faces} face(s) aire nulle")
    if component_count > 1:
        issues.append(f"{component_count} composants ({component_faces})")
    if winding is False:
        issues.append("normales incohérentes (winding)")
    if self_intersections > 0:
        issues.append(f"{self_intersections} auto-intersection(s)")

    slicer_ready = (
        non_manifold_edges == 0
        and boundary_edges == 0
        and duplicate_face_count == 0
        and zero_area_faces == 0
        and component_count == 1
        and winding is not False
    )

    return {
        "valid": slicer_ready,
        "slicerReady": slicer_ready,
        "issues": issues,
        "trimesh": {
            "watertight": watertight,
            "windingConsistent": winding,
            "isVolume": bool(mesh.is_volume),
            "volumeMm3": round(float(mesh.volume), 4) if mesh.is_volume else None,
        },
        "external": {
            "uniqueEdgeCount": unique_edge_count,
            "nonManifoldEdges": non_manifold_edges,
            "boundaryEdges": boundary_edges,
            "manifoldInteriorEdges": manifold_interior_edges,
            "zeroAreaFaces": zero_area_faces,
            "tinyAreaFaces": tiny_area_faces,
            "duplicateFaces": duplicate_face_count,
            "componentCount": component_count,
            "componentFaceCounts": component_faces,
            "selfIntersections": self_intersections,
        },
    }


def compare_trimesh_vs_external(mesh: trimesh.Trimesh) -> dict[str, Any]:
    """Expose le désaccord entre watertight trimesh et critères slicer."""
    report = analyze_external_mesh(mesh)
    disagree = bool(report["trimesh"]["watertight"] and not report["slicerReady"])
    report["trimeshWatertightButNotSlicerReady"] = disagree
    return report
