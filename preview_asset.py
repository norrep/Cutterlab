"""
Construction du Preview Asset local — GLB + manifest JSON.

Voir ADR-017 / PREVIEW_ASSET_SPEC.md.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any, Callable

import numpy as np
import trimesh

from cutter_engine import prepare_mesh_for_preview, simplify_mesh_for_preview
from presentation_profiles import PRESENTATION_SCHEMA_VERSION, get_camera_hints

PREVIEW_ASSET_ENGINE_VERSION = "cutterlab-preview-asset-1"
MAX_PREVIEW_FACES = 8000
MAX_PREVIEW_FACES_HARD = 17000


@dataclass(frozen=True)
class PreviewAssetBuildResult:
    glb_bytes: bytes
    manifest: dict[str, Any]
    preview_mesh: trimesh.Trimesh


def _bounds_payload(mesh: trimesh.Trimesh) -> dict[str, Any]:
    min_b, max_b = mesh.bounds
    min_list = [float(v) for v in min_b]
    max_list = [float(v) for v in max_b]
    center = [(a + b) / 2.0 for a, b in zip(min_list, max_list)]
    size = [b - a for a, b in zip(min_list, max_list)]
    volume = float(size[0] * size[1] * size[2])
    if not np.isfinite(volume):
        volume = 0.0
    return {
        "min": min_list,
        "max": max_list,
        "center": center,
        "size": size,
        "volume": volume,
    }


def _smooth_preview_mesh(mesh: trimesh.Trimesh) -> trimesh.Trimesh:
    preview = mesh.copy()
    preview.merge_vertices()
    _ = preview.vertex_normals
    return preview


def build_preview_asset(
    mesh: trimesh.Trimesh,
    frame_origin: tuple[float, float, float],
    tool_type: str,
    *,
    fixture_id: str,
    model_url: str,
    prepare_for_preview: Callable[
        [trimesh.Trimesh, tuple[float, float, float]], trimesh.Trimesh
    ] = prepare_mesh_for_preview,
    max_faces: int = MAX_PREVIEW_FACES,
) -> PreviewAssetBuildResult:
    """
    Produit un GLB preview et son manifest JSON.

    Le mesh fabrication n'est jamais modifie — copie + prepare_mesh_for_preview.
    """
    preview = prepare_for_preview(mesh, frame_origin)
    preview = simplify_mesh_for_preview(preview, max_faces)
    preview = _smooth_preview_mesh(preview)

    face_count = len(preview.faces)
    if face_count > MAX_PREVIEW_FACES_HARD:
        raise ValueError(
            f"Preview mesh trop dense : {face_count} faces (max {MAX_PREVIEW_FACES_HARD})"
        )

    glb_bytes = preview.export(file_type="glb")
    if not glb_bytes or len(glb_bytes) < 100:
        raise ValueError("Export GLB vide ou invalide")

    bounds = _bounds_payload(preview)
    for key in ("min", "max", "center", "size"):
        if any(not np.isfinite(v) for v in bounds[key]):
            raise ValueError(f"Bounds invalides (NaN/Inf) : {key}")

    manifest: dict[str, Any] = {
        "fixtureId": fixture_id,
        "schemaVersion": PRESENTATION_SCHEMA_VERSION,
        "toolType": tool_type,
        "modelUrl": model_url,
        "bounds": bounds,
        "orientation": {
            "upAxis": "Z",
            "groundPlane": "xy",
            "frameOrigin": [float(v) for v in frame_origin],
        },
        "metrics": {
            "faceCount": int(len(preview.faces)),
            "fileSizeBytes": int(len(glb_bytes)),
            "engineVersion": PREVIEW_ASSET_ENGINE_VERSION,
        },
        "cameraHints": get_camera_hints(tool_type),
    }

    return PreviewAssetBuildResult(
        glb_bytes=glb_bytes,
        manifest=manifest,
        preview_mesh=preview,
    )


def write_preview_asset_files(
    result: PreviewAssetBuildResult,
    glb_path: str | Any,
    manifest_path: str | Any,
) -> None:
    """Ecrit le GLB et le manifest JSON sur disque."""
    from pathlib import Path

    glb_out = Path(glb_path)
    manifest_out = Path(manifest_path)
    glb_out.parent.mkdir(parents=True, exist_ok=True)
    glb_out.write_bytes(result.glb_bytes)
    manifest_out.write_text(
        json.dumps(result.manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
