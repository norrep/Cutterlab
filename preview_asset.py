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
# Atelier fine_details (1200 samples) — autorise plus de faces avant decimation de secours.
MAX_PREVIEW_FACES_HARD = 45000

PREVIEW_GEOMETRY_PIPELINE_VERSION = "single_mesh_source_v1"
PREVIEW_PRODUCT_MESH_PIPELINE_VERSION = "single_product_mesh_v2"
PREVIEW_PRODUCTION_BASELINE_VERSION = "production_preview_baseline_v1"
PREVIEW_PRODUCTION_MESH_STATIC_VERSION = "production_mesh_static_v1"
FUNCTIONAL_BAND_COLOR = "#c5ef00"

MANUAL_VISUAL_VALIDATION_PENDING: dict[str, Any] = {
    "status": "pending",
    "validatedBy": None,
    "validatedAt": None,
    "notes": [],
}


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


def _prepare_preview_mesh_for_export(mesh: trimesh.Trimesh) -> trimesh.Trimesh:
    """Retourne une copie exportable — sans merge_vertices (preserve l'indexation)."""
    return mesh.copy()


def _translate_to_preview_space(
    mesh: trimesh.Trimesh,
    frame_origin: tuple[float, float, float],
) -> trimesh.Trimesh:
    """Copie + translation vers l'espace preview (sans simplification)."""
    preview = mesh.copy()
    preview.apply_translation(
        [-frame_origin[0], -frame_origin[1], -frame_origin[2]]
    )
    return preview


def build_single_product_mesh_regions(
    production_mesh: trimesh.Trimesh,
    frame_origin: tuple[float, float, float],
) -> dict[str, trimesh.Trimesh | None]:
    """Mesh fabrication unique — copie + translation preview, aucune région Hero."""
    return {"product": _translate_to_preview_space(production_mesh, frame_origin)}


def build_functional_band_descriptor(
    semantic_regions,
    params,
    frame_origin: tuple[float, float, float],
) -> dict[str, Any]:
    """Bande fonctionnelle shader — seuils Z preview depuis la paroi sémantique (sans clip)."""
    from cutter_engine import cutting_zone_height

    if semantic_regions is None or semantic_regions.wall.is_empty:
        return {"enabled": False}

    wall_preview = _translate_to_preview_space(semantic_regions.wall, frame_origin)
    z_max = float(wall_preview.bounds[1][2])
    zone_h = float(cutting_zone_height(params))
    return {
        "enabled": True,
        "heightMm": zone_h,
        "color": FUNCTIONAL_BAND_COLOR,
        "bandTopPreviewZ": z_max,
        "bandBottomPreviewZ": z_max - zone_h,
    }


def build_single_mesh_source_regions(
    production_mesh: trimesh.Trimesh,
    semantic_regions,
    params,
    frame_origin: tuple[float, float, float],
    *,
    prepare_for_preview: Callable[..., trimesh.Trimesh] = prepare_mesh_for_preview,
) -> dict[str, trimesh.Trimesh | None]:
    """
    Régions Hero dérivées du mesh fabrication — provenance pré-union, pas de rebuild 2D.

    - ``wall`` / ``handle`` / ``ribs`` : copies orientées impression depuis assemble_cutter.
    - ``cutting_edge`` / ``cutting_zone`` : clip Z sur la paroi source (pas build_wall).
    - ``product`` : mesh fabrication complet en espace preview.
    """
    from cutter_engine import cutting_zone_height, split_prepared_wall_at_cutting_zone

    if semantic_regions is None:
        raise ValueError("Provenance sémantique absente — impossible single mesh source.")

    to_preview = lambda mesh: _translate_to_preview_space(mesh, frame_origin)

    wall_preview = to_preview(semantic_regions.wall)
    cutting_edge, cutting_zone = split_prepared_wall_at_cutting_zone(
        wall_preview,
        cutting_zone_height(params),
    )
    handle = to_preview(semantic_regions.handle)
    product = to_preview(production_mesh)

    regions: dict[str, trimesh.Trimesh | None] = {
        "cutting_edge": cutting_edge,
        "cutting_zone": cutting_zone,
        "handle": handle,
        "product": product,
    }
    for index, rib in enumerate(semantic_regions.ribs):
        if rib is None or rib.is_empty:
            continue
        regions[f"rib_{index}"] = to_preview(rib)
    return regions


def preview_pipeline_mode() -> str:
    """Mode pipeline preview — legacy, single_source_regions, single_product_mesh, production_mesh_static."""
    import config

    mode = getattr(config, "PREVIEW_PIPELINE_MODE", "legacy")
    if mode in (
        "legacy",
        "single_source_regions",
        "single_product_mesh",
        "production_mesh_static",
    ):
        return mode
    if config.PREVIEW_SINGLE_MESH_SOURCE:
        return "single_source_regions"
    return "legacy"


def build_preview_presentation_regions(
    production_mesh: trimesh.Trimesh,
    main,
    params,
    frame_origin: tuple[float, float, float],
    *,
    semantic_regions=None,
    prepare_for_preview: Callable[..., trimesh.Trimesh] = prepare_mesh_for_preview,
) -> dict[str, trimesh.Trimesh | None]:
    """Dispatch legacy / single_source_regions / single_product_mesh / production_mesh_static."""
    mode = preview_pipeline_mode()
    if mode == "production_mesh_static":
        return {"product": _translate_to_preview_space(production_mesh, frame_origin)}
    if mode == "single_product_mesh":
        return build_single_product_mesh_regions(production_mesh, frame_origin)
    if mode == "single_source_regions" and semantic_regions is not None:
        return build_single_mesh_source_regions(
            production_mesh,
            semantic_regions,
            params,
            frame_origin,
            prepare_for_preview=prepare_for_preview,
        )
    return build_hero_presentation_regions(
        production_mesh,
        main,
        params,
        frame_origin,
        prepare_for_preview=prepare_for_preview,
    )


def build_hero_presentation_regions(
    assembled_mesh: trimesh.Trimesh,
    main,
    params,
    frame_origin: tuple[float, float, float],
    *,
    prepare_for_preview: Callable[..., trimesh.Trimesh] = prepare_mesh_for_preview,
) -> dict[str, trimesh.Trimesh | None]:
    """
    Découpe présentation Hero Moment — sans regénérer les renforts.

    - ``ribs`` : extraits du mesh assemblé (``assemble_cutter``) via split.
    - ``cutting_edge`` / ``cutting_zone`` / ``handle`` : coques séparées pour l'animation.
    """
    from brand_badge import attach_cutter_handle_badge
    from cutter_engine import (
        HANDLE_Z_OVERLAP_MM,
        build_handle,
        build_wall_presentation_parts,
        flip_for_printing,
        rim_z_start,
    )
    from preview_helpers import _is_preview_rib

    preview = prepare_for_preview(
        assembled_mesh.copy(),
        frame_origin,
        simplify=False,
    )
    split_parts = preview.split(only_watertight=False)
    rib_parts = [part for part in split_parts if _is_preview_rib(part)]

    wall_body, cutting_zone = build_wall_presentation_parts(
        main,
        params,
        frame_origin,
        prepare_for_preview=prepare_for_preview,
    )
    handle = build_handle(main, params)
    handle_z_bottom = rim_z_start(params) - HANDLE_Z_OVERLAP_MM
    handle_z_top = rim_z_start(params) + params.rim_height
    handle = attach_cutter_handle_badge(
        handle,
        main,
        rim_thickness=params.rim_thickness,
        handle_z_bottom=handle_z_bottom,
        handle_z_top=handle_z_top,
    )
    handle = flip_for_printing(handle, params)

    regions: dict[str, trimesh.Trimesh | None] = {
        "cutting_edge": wall_body,
        "cutting_zone": cutting_zone,
        "handle": handle,
    }
    for index, part in enumerate(rib_parts):
        regions[f"rib_{index}"] = part.copy()

    return regions


def _concat_prepared_product(prepared: dict[str, trimesh.Trimesh]) -> trimesh.Trimesh:
    """Produit manipulable = concat des régions Hero (même géométrie que l'animation au repos)."""
    parts: list[trimesh.Trimesh] = []
    for key in ("cutting_edge", "cutting_zone", "handle"):
        if key in prepared:
            parts.append(prepared[key])
    for key in sorted(k for k in prepared if k.startswith("rib_")):
        parts.append(prepared[key])
    if not parts:
        raise ValueError("Impossible de construire le produit — régions vides.")
    if len(parts) == 1:
        return parts[0].copy()
    return trimesh.util.concatenate(parts)


def _enforce_preview_face_budget(mesh: trimesh.Trimesh) -> trimesh.Trimesh:
    """Décimation de secours si le mesh dépasse la limite export GLB."""
    face_count = len(mesh.faces)
    if face_count <= MAX_PREVIEW_FACES_HARD:
        return mesh
    return simplify_mesh_for_preview(mesh.copy(), MAX_PREVIEW_FACES_HARD)


def build_preview_asset_from_product(
    product_mesh: trimesh.Trimesh,
    frame_origin: tuple[float, float, float],
    tool_type: str,
    *,
    fixture_id: str,
    model_url: str,
    functional_band: dict[str, Any] | None = None,
    preview_geometry: dict[str, Any] | None = None,
    enforce_face_budget: bool = True,
) -> PreviewAssetBuildResult:
    """GLB minimal — un seul nœud ``product`` (mesh fabrication)."""
    prepared = product_mesh.copy()
    if enforce_face_budget:
        prepared = _enforce_preview_face_budget(prepared)

    face_count = len(prepared.faces)
    scene = trimesh.Scene()
    scene.add_geometry(prepared, node_name="product", geom_name="product")

    glb_bytes = scene.export(file_type="glb")
    if not glb_bytes or len(glb_bytes) < 100:
        raise ValueError("Export GLB product unique vide ou invalide")

    bounds = _bounds_payload(prepared)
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
        "geometryRegions": {
            "product": {"nodeName": "product", "faceCount": int(face_count)},
        },
        "metrics": {
            "faceCount": int(face_count),
            "fileSizeBytes": int(len(glb_bytes)),
            "engineVersion": PREVIEW_ASSET_ENGINE_VERSION,
        },
        "cameraHints": get_camera_hints(tool_type),
    }
    if functional_band is not None:
        manifest["functionalBand"] = functional_band
        manifest["manualVisualValidation"] = dict(MANUAL_VISUAL_VALIDATION_PENDING)
    if preview_geometry is not None:
        manifest["previewGeometry"] = preview_geometry

    return PreviewAssetBuildResult(
        glb_bytes=glb_bytes,
        manifest=manifest,
        preview_mesh=prepared,
    )


def build_production_preview_asset(
    production_mesh: trimesh.Trimesh,
    frame_origin: tuple[float, float, float],
    *,
    fixture_id: str,
    model_url: str,
    tool_type: str = "cutter",
) -> PreviewAssetBuildResult:
    """
    Baseline Preview production — copie B3, translation preview, export GLB minimal.

    Aucun shader, clip, split, rebuild, decimation ni functionalBand.
    """
    return build_production_mesh_static_preview_asset(
        production_mesh,
        frame_origin,
        fixture_id=fixture_id,
        model_url=model_url,
        tool_type=tool_type,
        pipeline_version=PREVIEW_PRODUCTION_BASELINE_VERSION,
    )


def build_production_mesh_static_preview_asset(
    production_mesh: trimesh.Trimesh,
    frame_origin: tuple[float, float, float],
    *,
    fixture_id: str,
    model_url: str,
    tool_type: str = "cutter",
    pipeline_version: str = PREVIEW_PRODUCTION_MESH_STATIC_VERSION,
) -> PreviewAssetBuildResult:
    """
    Workshop production_mesh_static — mesh B3 fidèle, nœud product unique.

    Aucun shader, clip, split, rebuild, decimation ni functionalBand.
    """
    product_preview = _translate_to_preview_space(production_mesh, frame_origin)
    return build_preview_asset_from_product(
        product_preview,
        frame_origin,
        tool_type,
        fixture_id=fixture_id,
        model_url=model_url,
        functional_band=None,
        preview_geometry={
            "source": "production_mesh",
            "pipelineVersion": pipeline_version,
            "regionStrategy": "none",
            "faceCount": int(len(production_mesh.faces)),
            "reconstructed": False,
            "decimated": False,
        },
        enforce_face_budget=False,
    )


def build_preview_asset_from_regions(
    regions: dict[str, trimesh.Trimesh | None],
    frame_origin: tuple[float, float, float],
    tool_type: str,
    *,
    fixture_id: str,
    model_url: str,
    prepare_for_preview: Callable[..., trimesh.Trimesh] = prepare_mesh_for_preview,
    preview_geometry: dict[str, Any] | None = None,
    enforce_face_budget: bool = True,
) -> PreviewAssetBuildResult:
    """GLB multi-régions (cutting_edge, handle, rib_*) pour Hero Moment."""
    prepared: dict[str, trimesh.Trimesh] = {}
    for name, mesh in regions.items():
        if mesh is None or mesh.is_empty:
            continue
        if name.startswith("rib_"):
            # Déjà en espace preview (split du mesh assemblé).
            prepared[name] = mesh.copy()
        elif name in ("cutting_edge", "cutting_zone"):
            # Déjà préparés (flip + frame_origin + split) dans build_wall_presentation_parts.
            prepared[name] = mesh.copy()
        elif name == "product":
            prepared[name] = mesh.copy()
        else:
            prepared[name] = prepare_for_preview(
                mesh.copy(),
                frame_origin,
                simplify=False,
            )

    if "cutting_edge" not in prepared:
        raise ValueError("Région cutting_edge manquante ou vide.")

    if "product" not in prepared:
        prepared["product"] = _concat_prepared_product(prepared)

    combined = prepared["product"]
    if enforce_face_budget:
        combined = _enforce_preview_face_budget(combined)
    prepared["product"] = combined
    face_count = len(combined.faces)

    scene = trimesh.Scene()
    for name, mesh in prepared.items():
        scene.add_geometry(mesh, node_name=name, geom_name=name)

    glb_bytes = scene.export(file_type="glb")
    if not glb_bytes or len(glb_bytes) < 100:
        raise ValueError("Export GLB multi-régions vide ou invalide")

    bounds = _bounds_payload(combined)
    for key in ("min", "max", "center", "size"):
        if any(not np.isfinite(v) for v in bounds[key]):
            raise ValueError(f"Bounds invalides (NaN/Inf) : {key}")

    geometry_regions = {
        name: {"nodeName": name, "faceCount": int(len(mesh.faces))}
        for name, mesh in prepared.items()
    }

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
        "geometryRegions": geometry_regions,
        "metrics": {
            "faceCount": int(face_count),
            "fileSizeBytes": int(len(glb_bytes)),
            "engineVersion": PREVIEW_ASSET_ENGINE_VERSION,
        },
        "cameraHints": get_camera_hints(tool_type),
    }
    if preview_geometry is not None:
        manifest["previewGeometry"] = preview_geometry

    return PreviewAssetBuildResult(
        glb_bytes=glb_bytes,
        manifest=manifest,
        preview_mesh=combined,
    )


def build_preview_asset(
    mesh: trimesh.Trimesh,
    frame_origin: tuple[float, float, float],
    tool_type: str,
    *,
    fixture_id: str,
    model_url: str,
    prepare_for_preview: Callable[..., trimesh.Trimesh] = prepare_mesh_for_preview,
    simplify: bool = False,
    max_faces: int = MAX_PREVIEW_FACES,
) -> PreviewAssetBuildResult:
    """
    Produit un GLB preview et son manifest JSON.

    Le mesh fabrication n'est jamais modifie — copie + prepare_mesh_for_preview.
    Par defaut sans simplification (MVP) : topologie preservee, GLB plus lourd.
    """
    preview = prepare_for_preview(
        mesh,
        frame_origin,
        simplify=simplify,
        max_faces=max_faces,
    )
    preview = _prepare_preview_mesh_for_export(preview)

    face_count = len(preview.faces)
    if face_count > MAX_PREVIEW_FACES_HARD:
        preview = simplify_mesh_for_preview(preview, MAX_PREVIEW_FACES_HARD)
        face_count = len(preview.faces)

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
