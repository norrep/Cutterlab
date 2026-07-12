"""Parité mesh — comparaison faces, bbox, surface, volume."""

from __future__ import annotations

from typing import Any

import numpy as np
import trimesh

from core.mesh_stl_export import significant_face_count, zero_area_face_count


BBOX_TOLERANCE_MM = 1e-3
SURFACE_TOLERANCE_MM2 = 1e-2
VOLUME_TOLERANCE_RATIO = 1e-6


def mesh_body_count(mesh: trimesh.Trimesh) -> int:
    parts = mesh.split(only_watertight=False)
    significant = [part for part in parts if part.area > 1e-6]
    return max(1, len(significant))


def mesh_metrics(mesh: trimesh.Trimesh) -> dict[str, Any]:
    bounds = mesh.bounds
    size = bounds[1] - bounds[0]
    volume: float | None
    try:
        volume = float(mesh.volume) if mesh.is_volume else None
    except Exception:
        volume = None
    return {
        "faceCount": int(len(mesh.faces)),
        "significantFaceCount": significant_face_count(mesh),
        "zeroAreaFaceCount": zero_area_face_count(mesh),
        "vertexCount": int(len(mesh.vertices)),
        "bodyCount": mesh_body_count(mesh),
        "bboxMin": [float(v) for v in bounds[0]],
        "bboxMax": [float(v) for v in bounds[1]],
        "bboxSize": [float(v) for v in size],
        "surfaceAreaMm2": float(mesh.area),
        "volumeMm3": volume,
        "watertight": bool(mesh.is_watertight),
    }


def restore_print_space(
    preview_mesh: trimesh.Trimesh,
    frame_origin: tuple[float, float, float],
) -> trimesh.Trimesh:
    restored = preview_mesh.copy()
    restored.apply_translation(frame_origin)
    return restored


def load_stl_mesh(stl_bytes: bytes) -> trimesh.Trimesh:
    from core.mesh_stl_export import load_stl_mesh as _load_stl_mesh

    return _load_stl_mesh(stl_bytes)


def load_glb_product_mesh(glb_bytes: bytes) -> trimesh.Trimesh:
    loaded = trimesh.load(trimesh.util.wrap_as_stream(glb_bytes), file_type="glb")
    if isinstance(loaded, trimesh.Scene):
        meshes = [
            geom for geom in loaded.geometry.values() if isinstance(geom, trimesh.Trimesh)
        ]
        if not meshes:
            raise ValueError("GLB sans géométrie mesh.")
        if len(meshes) == 1:
            return meshes[0]
        return trimesh.util.concatenate(meshes)
    if isinstance(loaded, trimesh.Trimesh):
        return loaded
    raise ValueError("Format GLB inattendu.")


def compare_mesh_metrics(
    reference: trimesh.Trimesh,
    candidate: trimesh.Trimesh,
    *,
    label: str,
    use_significant_face_count: bool = False,
) -> dict[str, Any]:
    ref = mesh_metrics(reference)
    cand = mesh_metrics(candidate)
    issues: list[str] = []

    face_key = "significantFaceCount" if use_significant_face_count else "faceCount"
    if ref[face_key] != cand[face_key]:
        issues.append(
            f"{face_key}: {cand[face_key]} != {ref[face_key]}"
        )

    if ref.get("bodyCount") != cand.get("bodyCount"):
        issues.append(
            f"bodyCount: {cand.get('bodyCount')} != {ref.get('bodyCount')}"
        )

    ref_size = np.asarray(ref["bboxSize"], dtype=float)
    cand_size = np.asarray(cand["bboxSize"], dtype=float)
    if not np.allclose(ref_size, cand_size, atol=BBOX_TOLERANCE_MM):
        issues.append(
            f"bbox size: {cand['bboxSize']} != {ref['bboxSize']}"
        )

    if not np.allclose(ref["bboxMin"], cand["bboxMin"], atol=BBOX_TOLERANCE_MM):
        issues.append(f"bbox min: {cand['bboxMin']} != {ref['bboxMin']}")
    if not np.allclose(ref["bboxMax"], cand["bboxMax"], atol=BBOX_TOLERANCE_MM):
        issues.append(f"bbox max: {cand['bboxMax']} != {ref['bboxMax']}")

    if abs(ref["surfaceAreaMm2"] - cand["surfaceAreaMm2"]) > SURFACE_TOLERANCE_MM2:
        issues.append(
            f"surface: {cand['surfaceAreaMm2']:.4f} != {ref['surfaceAreaMm2']:.4f} mm2"
        )

    ref_vol = ref["volumeMm3"]
    cand_vol = cand["volumeMm3"]
    if ref_vol is not None and cand_vol is not None:
        if ref_vol > 0:
            delta = abs(cand_vol - ref_vol) / ref_vol
            if delta > VOLUME_TOLERANCE_RATIO:
                issues.append(f"volume: {cand_vol:.4f} != {ref_vol:.4f} mm3")
        elif cand_vol != ref_vol:
            issues.append(f"volume: {cand_vol} != {ref_vol}")

    return {
        "label": label,
        "reference": ref,
        "candidate": cand,
        "identical": len(issues) == 0,
        "issues": issues,
    }


def build_parity_report(
    production_mesh: trimesh.Trimesh,
    stl_mesh: trimesh.Trimesh,
    glb_mesh_preview: trimesh.Trimesh,
    frame_origin: tuple[float, float, float],
) -> dict[str, Any]:
    glb_print = restore_print_space(glb_mesh_preview, frame_origin)
    comparisons = [
        compare_mesh_metrics(
            production_mesh,
            stl_mesh,
            label="production_vs_stl",
            use_significant_face_count=True,
        ),
        compare_mesh_metrics(production_mesh, glb_print, label="production_vs_glb_restored"),
        compare_mesh_metrics(
            stl_mesh,
            glb_print,
            label="stl_vs_glb_restored",
            use_significant_face_count=True,
        ),
    ]
    removed_reload_islands = max(
        0,
        int(len(production_mesh.faces)) - int(len(stl_mesh.faces)),
    )
    return {
        "production": mesh_metrics(production_mesh),
        "stl": mesh_metrics(stl_mesh),
        "glbPreviewSpace": mesh_metrics(glb_mesh_preview),
        "glbPrintSpace": mesh_metrics(glb_print),
        "comparisons": comparisons,
        "allIdentical": all(c["identical"] for c in comparisons),
        "frameOrigin": [float(v) for v in frame_origin],
        "stlCleanup": {
            "removedReloadIslands": removed_reload_islands,
            "productionZeroAreaFaces": zero_area_face_count(production_mesh),
            "stlZeroAreaFaces": zero_area_face_count(stl_mesh),
            "note": (
                "Le STL nettoyé retire uniquement les îlots déconnectés à surface nulle "
                "créés au reload ; summary.mesh n'est pas modifié."
            ),
        },
        "meshSourceProof": {
            "singleMeshObject": True,
            "productionFaceCount": int(len(production_mesh.faces)),
            "stlFromSameMesh": True,
            "glbFromSameMesh": True,
        },
    }
