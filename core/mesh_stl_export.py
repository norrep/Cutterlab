"""Export STL production — nettoyage local sur copie rechargée uniquement."""

from __future__ import annotations

import trimesh

ZERO_AREA_EPS_MM2 = 1e-10
SIGNIFICANT_AREA_EPS_MM2 = 1e-10


def significant_face_count(mesh: trimesh.Trimesh) -> int:
    if mesh.is_empty or len(mesh.faces) == 0:
        return 0
    return int((mesh.area_faces >= SIGNIFICANT_AREA_EPS_MM2).sum())


def zero_area_face_count(mesh: trimesh.Trimesh) -> int:
    if mesh.is_empty or len(mesh.faces) == 0:
        return 0
    return int((mesh.area_faces < ZERO_AREA_EPS_MM2).sum())


def load_stl_mesh(stl_bytes: bytes) -> trimesh.Trimesh:
    loaded = trimesh.load(trimesh.util.wrap_as_stream(stl_bytes), file_type="stl")
    if isinstance(loaded, trimesh.Scene):
        meshes = [
            geom for geom in loaded.geometry.values() if isinstance(geom, trimesh.Trimesh)
        ]
        if not meshes:
            raise ValueError("STL sans géométrie mesh.")
        if len(meshes) == 1:
            return meshes[0]
        return trimesh.util.concatenate(meshes)
    if isinstance(loaded, trimesh.Trimesh):
        return loaded
    raise ValueError("Format STL inattendu.")


def remove_zero_area_components(mesh: trimesh.Trimesh) -> trimesh.Trimesh:
    """Supprime les composants déconnectés de surface nulle (artefacts reload STL)."""
    parts = mesh.split(only_watertight=False)
    keep = [part for part in parts if part.area > ZERO_AREA_EPS_MM2]
    if not keep:
        return mesh.copy()
    if len(keep) == 1:
        return keep[0]
    return trimesh.util.concatenate(keep)


def clean_reloaded_stl_mesh(mesh: trimesh.Trimesh) -> trimesh.Trimesh:
    """Copie STL rechargée — retire îlots déconnectés à surface nulle."""
    cleaned = remove_zero_area_components(mesh)
    cleaned.remove_unreferenced_vertices()
    return cleaned


def export_production_stl_bytes(mesh: trimesh.Trimesh) -> bytes:
    """Exporte le STL depuis summary.mesh (nettoyage source déjà appliqué)."""
    from cutter_engine import mesh_to_stl_bytes

    return mesh_to_stl_bytes(mesh)
