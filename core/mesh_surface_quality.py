"""Contrôles qualité surface — plans horizontaux, dégénérescences, doublons, creux."""

from __future__ import annotations

from typing import Any

import numpy as np
import trimesh
from shapely.geometry import Point, Polygon as ShapelyPolygon


def _triangle_areas(mesh: trimesh.Trimesh) -> np.ndarray:
    return mesh.area_faces


def _face_normals(mesh: trimesh.Trimesh) -> np.ndarray:
    mesh.fix_normals()
    return mesh.face_normals


def analyze_degenerate_faces(
    mesh: trimesh.Trimesh,
    *,
    area_eps: float = 1e-10,
) -> dict[str, Any]:
    areas = _triangle_areas(mesh)
    degenerate = int(np.sum(areas < area_eps))
    tiny = int(np.sum((areas >= area_eps) & (areas < 1e-6)))
    return {
        "degenerateFaceCount": degenerate,
        "tinyAreaFaceCount": tiny,
        "minTriangleArea": float(np.min(areas)) if len(areas) else 0.0,
        "maxTriangleArea": float(np.max(areas)) if len(areas) else 0.0,
    }


def _quantize_plane_key(normal: np.ndarray, z: float, *, z_tol: float = 0.02) -> tuple[int, int, int, int]:
    n = normal / (np.linalg.norm(normal) + 1e-12)
    return (
        int(round(float(n[0]) * 100)),
        int(round(float(n[1]) * 100)),
        int(round(float(n[2]) * 100)),
        int(round(z / z_tol)),
    )


def analyze_horizontal_surfaces(
    mesh: trimesh.Trimesh,
    *,
    normal_z_threshold: float = 0.92,
    z_group_tol: float = 0.02,
) -> dict[str, Any]:
    """Regroupe les faces quasi horizontales et mesure la planéité (écart Z)."""
    if mesh.is_empty or len(mesh.faces) == 0:
        return {"horizontalGroups": [], "worstZSpreadMm": 0.0}

    normals = _face_normals(mesh)
    verts = mesh.vertices
    areas = _triangle_areas(mesh)

    groups: dict[tuple[int, int, int, int], dict[str, Any]] = {}

    for face_idx, face in enumerate(mesh.faces):
        n = normals[face_idx]
        if abs(float(n[2])) < normal_z_threshold:
            continue
        tri = verts[face[0:3]]
        z_mean = float(np.mean(tri[:, 2]))
        key = _quantize_plane_key(n, z_mean, z_tol=z_group_tol)
        bucket = groups.setdefault(
            key,
            {
                "zValues": [],
                "areas": [],
                "faceCount": 0,
                "normal": [float(n[0]), float(n[1]), float(n[2])],
            },
        )
        bucket["zValues"].extend(float(v) for v in tri[:, 2])
        bucket["areas"].append(float(areas[face_idx]))
        bucket["faceCount"] += 1

    horizontal_groups: list[dict[str, Any]] = []
    worst_spread = 0.0

    for bucket in groups.values():
        z_vals = bucket["zValues"]
        z_min = float(np.min(z_vals))
        z_max = float(np.max(z_vals))
        spread = z_max - z_min
        worst_spread = max(worst_spread, spread)
        horizontal_groups.append(
            {
                "faceCount": bucket["faceCount"],
                "zMin": round(z_min, 6),
                "zMax": round(z_max, 6),
                "zSpreadMm": round(spread, 6),
                "normal": bucket["normal"],
                "totalAreaMm2": round(float(np.sum(bucket["areas"])), 4),
                "planarWithinTol": spread <= z_group_tol,
            }
        )

    horizontal_groups.sort(key=lambda g: g["totalAreaMm2"], reverse=True)
    return {
        "horizontalGroups": horizontal_groups[:12],
        "worstZSpreadMm": round(worst_spread, 6),
        "largeNonPlanarGroups": [
            g for g in horizontal_groups if g["totalAreaMm2"] > 10.0 and not g["planarWithinTol"]
        ],
    }


def _boundary_edge_count(mesh: trimesh.Trimesh) -> int:
    """Arêtes frontière — une seule face adjacente."""
    if mesh.is_empty or len(mesh.faces) == 0:
        return 0
    edges = mesh.edges_sorted
    _, counts = np.unique(edges, axis=0, return_counts=True)
    return int(np.sum(counts == 1))


def _horizontal_section_material_polygons(
    mesh: trimesh.Trimesh,
    *,
    z: float,
    origin_xy: tuple[float, float],
) -> tuple[ShapelyPolygon | None, ShapelyPolygon | None]:
    """Découpe horizontale — retourne (polygone extérieur, polygone intérieur) du matériau."""
    section = mesh.section(
        plane_origin=[origin_xy[0], origin_xy[1], z],
        plane_normal=[0.0, 0.0, 1.0],
    )
    if section is None:
        return None, None
    polys = [
        ShapelyPolygon(path[:, :2])
        for path in section.discrete
        if len(path) >= 3
    ]
    if not polys:
        return None, None
    polys.sort(key=lambda poly: poly.area, reverse=True)
    if len(polys) == 1:
        return polys[0], None
    return polys[0], polys[1]


def verify_annular_hollow(
    mesh: trimesh.Trimesh,
    profile: ShapelyPolygon,
    *,
    height: float,
    center_xy: tuple[float, float],
    volume_ratio_tol: float = 0.08,
    area_ratio_tol: float = 0.08,
    check_volume: bool = True,
) -> dict[str, Any]:
    """Vérifie qu'un mesh extrudé reste annulaire — pas un bloc plein."""
    expected_area = float(profile.area)
    expected_volume = expected_area * height
    actual_volume = float(mesh.volume) if mesh.is_volume else 0.0
    volume_ratio = actual_volume / max(expected_volume, 1e-9)

    z_mid = float(min(height * 0.5, mesh.bounds[1][2] * 0.5 + mesh.bounds[0][2] * 0.5))
    if mesh.bounds[1][2] - mesh.bounds[0][2] > 1e-6:
        z_mid = float(mesh.bounds[0][2] + (mesh.bounds[1][2] - mesh.bounds[0][2]) * 0.5)

    outer_poly, inner_poly = _horizontal_section_material_polygons(
        mesh,
        z=z_mid,
        origin_xy=center_xy,
    )
    center_pt = Point(center_xy)
    center_in_material = False
    center_in_cavity = False
    section_material_area = 0.0
    if outer_poly is not None and inner_poly is not None:
        material = outer_poly.difference(inner_poly)
        section_material_area = float(material.area)
        center_in_material = bool(material.contains(center_pt))
        center_in_cavity = bool(inner_poly.contains(center_pt))
    elif outer_poly is not None:
        center_in_material = bool(outer_poly.contains(center_pt))

    area_ratio = (
        section_material_area / max(expected_area, 1e-9)
        if section_material_area > 0
        else 0.0
    )
    outer_only_area = float(outer_poly.area) if outer_poly is not None else 0.0
    cap_is_solid_disk = (
        inner_poly is None
        and outer_poly is not None
        and outer_only_area > expected_area * 1.5
    )

    issues: list[str] = []
    if center_in_material:
        issues.append("le centre du motif appartient au matériau — ouverture bouchée")
    if inner_poly is None and cap_is_solid_disk:
        issues.append("coupe horizontale sans contour intérieur — profil plein")
    if check_volume and abs(volume_ratio - 1.0) > volume_ratio_tol:
        issues.append(
            f"volume incohérent — ratio {volume_ratio:.3f} (attendu ~1.0, "
            f"volume={actual_volume:.2f} mm³, attendu={expected_volume:.2f} mm³)"
        )
    if (
        check_volume
        and section_material_area > 0
        and abs(area_ratio - 1.0) > area_ratio_tol
        and abs(volume_ratio - 1.0) > volume_ratio_tol
    ):
        issues.append(
            f"aire de section incohérente — ratio {area_ratio:.3f} "
            f"(attendu ~1.0, section={section_material_area:.2f} mm²)"
        )

    return {
        "hollowOk": len(issues) == 0,
        "issues": issues,
        "expectedAreaMm2": round(expected_area, 4),
        "expectedVolumeMm3": round(expected_volume, 4),
        "actualVolumeMm3": round(actual_volume, 4),
        "volumeRatio": round(volume_ratio, 4),
        "sectionMaterialAreaMm2": round(section_material_area, 4),
        "sectionAreaRatio": round(area_ratio, 4),
        "centerInMaterial": center_in_material,
        "centerInCavity": center_in_cavity,
        "hasInteriorContour": inner_poly is not None,
        "openingOk": not center_in_material and inner_poly is not None,
    }


def verify_central_opening(
    mesh: trimesh.Trimesh,
    *,
    center_xy: tuple[float, float],
) -> dict[str, Any]:
    """Vérifie que l'ouverture centrale est conservée — indépendant du volume total."""
    z_mid = float(mesh.bounds[0][2] + (mesh.bounds[1][2] - mesh.bounds[0][2]) * 0.5)
    outer_poly, inner_poly = _horizontal_section_material_polygons(
        mesh,
        z=z_mid,
        origin_xy=center_xy,
    )
    center_pt = Point(center_xy)
    center_in_material = False
    center_in_cavity = False
    if outer_poly is not None and inner_poly is not None:
        material = outer_poly.difference(inner_poly)
        center_in_material = bool(material.contains(center_pt))
        center_in_cavity = bool(inner_poly.contains(center_pt))
    elif outer_poly is not None:
        center_in_material = bool(outer_poly.contains(center_pt))

    issues: list[str] = []
    if center_in_material:
        issues.append("le centre du motif appartient au matériau — ouverture bouchée")
    if inner_poly is None:
        issues.append("coupe horizontale sans contour intérieur")

    return {
        "openingOk": len(issues) == 0,
        "issues": issues,
        "centerInMaterial": center_in_material,
        "centerInCavity": center_in_cavity,
        "hasInteriorContour": inner_poly is not None,
    }


def analyze_coplanar_duplicates(
    mesh: trimesh.Trimesh,
    *,
    z_tol: float = 0.01,
    normal_tol: float = 0.02,
) -> dict[str, Any]:
    """Détecte des paires de faces coplanaires quasi superposées (même plan, aires proches)."""
    if mesh.is_empty:
        return {"suspectCoplanarPairs": 0}

    normals = _face_normals(mesh)
    verts = mesh.vertices
    centroids: list[np.ndarray] = []
    for face in mesh.faces:
        tri = verts[face]
        centroids.append(np.mean(tri, axis=0))
    centroids_arr = np.asarray(centroids)

    suspects = 0
    n_faces = len(mesh.faces)
    # Échantillon limité pour perf
    max_check = min(n_faces, 4000)
    indices = np.linspace(0, n_faces - 1, max_check, dtype=int) if n_faces else []

    for i, fi in enumerate(indices):
        ni = normals[fi]
        ci = centroids_arr[fi]
        for fj in indices[i + 1 : i + 80]:
            nj = normals[fj]
            if float(np.dot(ni, nj)) < 1.0 - normal_tol:
                continue
            if abs(float(ci[2] - centroids_arr[fj][2])) > z_tol:
                continue
            if float(np.linalg.norm(ci[:2] - centroids_arr[fj][:2])) > 2.0:
                continue
            suspects += 1

    return {"suspectCoplanarPairs": suspects}


def analyze_mesh_surface_quality(mesh: trimesh.Trimesh) -> dict[str, Any]:
    """Rapport agrégé pour un maillage intermédiaire ou final."""
    from core.mesh_connectivity import analyze_mesh_connectivity

    connectivity = analyze_mesh_connectivity(mesh)
    degenerate = analyze_degenerate_faces(mesh)
    horizontal = analyze_horizontal_surfaces(mesh)
    coplanar = analyze_coplanar_duplicates(mesh)
    boundary_edges = _boundary_edge_count(mesh)

    issues: list[str] = []
    if degenerate["degenerateFaceCount"] > 0:
        issues.append(f"{degenerate['degenerateFaceCount']} triangle(s) dégénéré(s)")
    if horizontal["worstZSpreadMm"] > 0.05:
        issues.append(
            f"plan horizontal non plat — écart Z max {horizontal['worstZSpreadMm']:.4f} mm"
        )
    for group in horizontal.get("largeNonPlanarGroups", []):
        issues.append(
            f"surface horizontale {group['totalAreaMm2']:.1f} mm² — spread Z {group['zSpreadMm']:.4f} mm"
        )
    if coplanar["suspectCoplanarPairs"] > 50000:
        issues.append(
            f"{coplanar['suspectCoplanarPairs']} paires coplanaires suspectes"
        )
    if not connectivity["watertight"]:
        issues.append("mesh non watertight")

    return {
        "faceCount": int(len(mesh.faces)),
        "vertexCount": int(len(mesh.vertices)),
        "boundsSize": [round(float(v), 4) for v in (mesh.bounds[1] - mesh.bounds[0])],
        "volumeMm3": round(float(mesh.volume), 4) if mesh.is_volume else 0.0,
        "boundaryEdgeCount": boundary_edges,
        "watertight": connectivity["watertight"],
        "componentCount": connectivity["componentCount"],
        "degenerate": degenerate,
        "horizontal": horizontal,
        "coplanar": coplanar,
        "issues": issues,
        "surfaceOk": len(issues) == 0,
    }
