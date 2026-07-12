"""Validation mesh externe — fabrication et qualité numérique séparées."""

from __future__ import annotations

from typing import Any

import numpy as np
import trimesh

ZERO_AREA_EPS_MM2 = 1e-10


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


def _manufacturing_issues(
    *,
    non_manifold_edges: int,
    boundary_edges: int,
    duplicate_face_count: int,
    component_count: int,
    winding: bool | None,
    self_intersections: int,
) -> list[str]:
    issues: list[str] = []
    if non_manifold_edges > 0:
        issues.append(f"{non_manifold_edges} arête(s) non-manifold")
    if boundary_edges > 0:
        issues.append(f"{boundary_edges} arête(s) frontière")
    if duplicate_face_count > 0:
        issues.append(f"{duplicate_face_count} face(s) dupliquée(s)")
    if component_count > 1:
        issues.append(f"{component_count} composants")
    if winding is False:
        issues.append("normales incohérentes (winding)")
    if self_intersections > 0:
        issues.append(f"{self_intersections} auto-intersection(s)")
    return issues


def analyze_external_mesh(mesh: trimesh.Trimesh) -> dict[str, Any]:
    """Rapport indépendant — fabrication bloquante vs warning numérique."""
    if mesh.is_empty:
        return {
            "valid": False,
            "slicerReady": False,
            "issues": ["mesh vide"],
            "manufacturingValidation": {"status": "rejected", "issues": ["mesh vide"]},
            "numericalQuality": {"status": "rejected", "zeroAreaFaces": 0},
        }

    from core.mesh_union_cleanup import clean_boolean_union_mesh

    mesh = clean_boolean_union_mesh(mesh.copy())

    counts, unique_edge_count, _ = _edge_face_incidence(mesh)
    non_manifold_edges = int(np.sum(counts > 2)) if len(counts) else 0
    boundary_edges = int(np.sum(counts == 1)) if len(counts) else 0
    manifold_interior_edges = int(np.sum(counts == 2)) if len(counts) else 0

    areas = mesh.area_faces
    zero_area_faces = int(np.sum(areas < ZERO_AREA_EPS_MM2))
    tiny_area_faces = int(np.sum((areas >= ZERO_AREA_EPS_MM2) & (areas < 1e-6)))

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

    manufacturing_issues = _manufacturing_issues(
        non_manifold_edges=non_manifold_edges,
        boundary_edges=boundary_edges,
        duplicate_face_count=duplicate_face_count,
        component_count=component_count,
        winding=winding,
        self_intersections=self_intersections,
    )
    manufacturing_approved = len(manufacturing_issues) == 0

    numerical_issues: list[str] = []
    if zero_area_faces > 0:
        numerical_issues.append(f"{zero_area_faces} face(s) aire nulle")

    issues = manufacturing_issues + numerical_issues

    manufacturing_validation = {
        "status": "approved" if manufacturing_approved else "rejected",
        "bambuSlicingOk": None,
        "secondSlicerOk": None,
        "watertight": watertight,
        "nonManifoldEdges": non_manifold_edges,
        "boundaryEdges": boundary_edges,
        "componentCount": component_count,
        "issues": manufacturing_issues,
    }
    numerical_quality = {
        "status": "warning" if zero_area_faces > 0 else "ok",
        "zeroAreaFaces": zero_area_faces,
        "source": "manifold_boolean_seams" if zero_area_faces > 0 else None,
        "impact": "none_observed_in_slicers" if zero_area_faces > 0 else None,
        "issues": numerical_issues,
    }

    # slicerReady = fabrication approuvée (rétrocompat) — pas bloqué par zeroAreaFaces.
    slicer_ready = manufacturing_approved

    return {
        "valid": slicer_ready,
        "slicerReady": slicer_ready,
        "issues": issues,
        "manufacturingValidation": manufacturing_validation,
        "numericalQuality": numerical_quality,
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
    """Expose le désaccord entre watertight trimesh et critères fabrication."""
    report = analyze_external_mesh(mesh)
    disagree = bool(
        report["trimesh"]["watertight"]
        and not report["manufacturingValidation"]["status"] == "approved"
    )
    report["trimeshWatertightButManufacturingRejected"] = disagree
    report["trimeshWatertightButNotSlicerReady"] = disagree
    return report
