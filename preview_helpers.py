"""
Aperçus Plotly 3D : vue produit (mesh fusionné propre) et vue technique (debug).
"""

from __future__ import annotations

from dataclasses import dataclass

import plotly.graph_objects as go
import trimesh

from svg_utils import _2D_COLORS, polygons_to_preview_coords

# Vue produit — céramique claire
_CLEAN_CERAMIC = "#F2EDE6"
_TRANSPARENT_BG = "rgba(0,0,0,0)"
PREVIEW_FIGURE_HEIGHT = 440
PREVIEW_FIGURE_HEIGHT_MOBILE = 280

# Vue technique — composants colorés
_DEBUG_COLORS = (
    "#4FC3F7",
    "#FFB74D",
    "#81C784",
    "#E57373",
    "#BA68C8",
    "#FFD54F",
    "#4DB6AC",
    "#FF8A65",
    "#9575CD",
    "#AED581",
)

_DEFAULT_CAMERA = dict(eye=dict(x=1.35, y=1.35, z=0.82))
_CERAMIC_LIGHTING = dict(
    ambient=0.8,
    diffuse=0.55,
    specular=0.0,
    roughness=1.0,
    fresnel=0.0,
)

_PREVIEW_RIB_MAX_FACES = 64


@dataclass
class PreviewMeshStats:
    """Statistiques mesh — affichées uniquement en vue structure."""

    faces_before: int = 0
    faces_after: int = 0
    components_before: int = 0
    components_after: int = 0
    watertight: bool = False
    merged: bool = False
    ribs_excluded: int = 0
    method: str = "raw"


def _is_preview_rib(part: trimesh.Trimesh) -> bool:
    """Nervures / ponts fins — exclus de la vue produit, visibles en vue structure."""
    if part.is_empty or len(part.faces) == 0:
        return True
    return len(part.faces) <= _PREVIEW_RIB_MAX_FACES


def build_cutter_visual_preview_mesh(polygons: list, params) -> trimesh.Trimesh:
    """
    Maillage visuel pour la preview emporte-pièce :
    coques (lame + poignée) et nervures de rigidité (réglage Résistance).
    N'affecte pas le STL exporté (généré séparément par assemble_cutter).
    """
    from cutter_engine import (
        build_cutter_parts,
        build_island_parts,
        build_ribs,
        concatenate_meshes,
        flip_for_printing,
        is_viable_cutter_shape,
    )

    if not polygons:
        raise ValueError("Aucun contour pour la preview visuelle.")

    main = polygons[0]
    islands = polygons[1:]
    parts: list[trimesh.Trimesh] = []
    parts.extend(build_cutter_parts(main, params))

    used_islands = []
    for island in islands:
        island_parts = build_island_parts(island, params)
        if not island_parts:
            continue
        parts.extend(island_parts)
        used_islands.append(island)

    ribs, *_ = build_ribs(main, params, used_islands)
    parts.extend(ribs)

    mesh = concatenate_meshes(parts)
    return flip_for_printing(mesh, params)


def prepare_user_preview_mesh(
    mesh: trimesh.Trimesh,
) -> tuple[trimesh.Trimesh, PreviewMeshStats]:
    """
    Fallback preview : retire les nervures et concatène les coques.
    Pas d'union booléenne globale (évite les artefacts d'affichage).
    """
    stats = PreviewMeshStats(faces_before=len(mesh.faces))
    parts = mesh.split(only_watertight=False)
    if not parts:
        parts = [mesh]
    stats.components_before = len(parts)

    shell_parts = [part for part in parts if not _is_preview_rib(part)]
    stats.ribs_excluded = len(parts) - len(shell_parts)
    if not shell_parts:
        shell_parts = [max(parts, key=lambda part: len(part.faces))]

    if len(shell_parts) == 1:
        preview = shell_parts[0].copy()
    else:
        preview = trimesh.util.concatenate(shell_parts)

    try:
        preview.fix_normals()
    except Exception:
        pass

    stats.method = "concat_coques"
    stats.merged = False
    split_after = preview.split(only_watertight=False)
    stats.components_after = len(split_after) if split_after else 1
    stats.faces_after = len(preview.faces)
    stats.watertight = bool(preview.is_watertight)
    return preview, stats


def collect_preview_mesh_debug(
    mesh: trimesh.Trimesh,
    frame_origin: tuple[float, float, float],
    prepare_fn,
) -> PreviewMeshStats:
    """Infos debug mesh — pour la vue « Voir la structure » uniquement."""
    positioned = prepare_fn(mesh.copy(), frame_origin)
    raw_parts = positioned.split(only_watertight=False)
    raw_stats = PreviewMeshStats(
        faces_before=len(positioned.faces),
        components_before=len(raw_parts) if raw_parts else 1,
        watertight=bool(positioned.is_watertight),
    )
    _, user_stats = prepare_user_preview_mesh(positioned)
    user_stats.faces_before = raw_stats.faces_before
    user_stats.components_before = raw_stats.components_before
    return user_stats


def _bounds_and_pad(preview: trimesh.Trimesh) -> tuple:
    vmin = preview.bounds[0]
    vmax = preview.bounds[1]
    span = vmax - vmin
    pad = max(float(span.max()), 1.0) * 0.05 + 0.5
    return vmin, vmax, pad


def _axis_ranges(vmin, vmax, pad) -> tuple[dict, dict, dict]:
    """Plages d'axes identiques pour les deux modes de preview."""
    return (
        dict(range=[float(vmin[0]) - pad, float(vmax[0]) + pad]),
        dict(range=[float(vmin[1]) - pad, float(vmax[1]) + pad]),
        dict(range=[float(vmin[2]) - pad, float(vmax[2]) + pad]),
    )


def _hidden_scene(vmin, vmax, pad) -> dict:
    """Scène sans axes ni grille — rendu objet produit."""
    xr, yr, zr = _axis_ranges(vmin, vmax, pad)
    return dict(
        xaxis=dict(visible=False, showbackground=False, **xr),
        yaxis=dict(visible=False, showbackground=False, **yr),
        zaxis=dict(visible=False, showbackground=False, **zr),
        aspectmode="data",
        camera=_DEFAULT_CAMERA,
        bgcolor=_TRANSPARENT_BG,
    )


def _debug_scene(vmin, vmax, pad) -> dict:
    """Scène technique — mêmes limites que la vue produit."""
    xr, yr, zr = _axis_ranges(vmin, vmax, pad)
    hidden = dict(
        visible=True,
        showbackground=False,
        showgrid=False,
        showticklabels=False,
        showspikes=False,
        zeroline=False,
        title="",
    )
    return dict(
        xaxis={**hidden, **xr},
        yaxis={**hidden, **yr},
        zaxis={**hidden, **zr},
        aspectmode="data",
        camera=_DEFAULT_CAMERA,
        bgcolor=_TRANSPARENT_BG,
    )


def _apply_preview_layout(
    fig: go.Figure, scene: dict, height: int, *, uirevision: str = "preview"
) -> go.Figure:
    fig.update_layout(
        scene=scene,
        paper_bgcolor=_TRANSPARENT_BG,
        margin=dict(l=0, r=0, t=0, b=0),
        height=height,
        showlegend=False,
        uirevision=uirevision,
    )
    return fig


def _prepare_positioned_mesh(
    mesh: trimesh.Trimesh,
    frame_origin: tuple[float, float, float],
    prepare_fn,
) -> trimesh.Trimesh:
    """Repositionnement par le moteur (simplification + origine cadre)."""
    return prepare_fn(mesh.copy(), frame_origin)


def _clean_mesh3d_trace(preview: trimesh.Trimesh) -> go.Mesh3d:
    """Un seul Mesh3d mat — vue produit."""
    return go.Mesh3d(
        x=preview.vertices[:, 0],
        y=preview.vertices[:, 1],
        z=preview.vertices[:, 2],
        i=preview.faces[:, 0],
        j=preview.faces[:, 1],
        k=preview.faces[:, 2],
        color=_CLEAN_CERAMIC,
        opacity=1.0,
        flatshading=True,
        showscale=False,
        hoverinfo="skip",
        lighting=_CERAMIC_LIGHTING,
        showlegend=False,
    )


def _debug_mesh3d_trace(part: trimesh.Trimesh, color: str) -> go.Mesh3d:
    """Trace technique — volumes séparés, semi-transparents."""
    return go.Mesh3d(
        x=part.vertices[:, 0],
        y=part.vertices[:, 1],
        z=part.vertices[:, 2],
        i=part.faces[:, 0],
        j=part.faces[:, 1],
        k=part.faces[:, 2],
        color=color,
        opacity=0.55,
        flatshading=True,
        showscale=False,
        hoverinfo="skip",
        showlegend=False,
    )


def _add_footprint_overlays(
    fig: go.Figure,
    overlay_polygons: list,
    frame_origin: tuple[float, float, float],
    z_level: float,
    flip_y: bool = True,
) -> None:
    """Contours SVG superposés (vue technique uniquement)."""
    for i, poly in enumerate(overlay_polygons):
        px, py = polygons_to_preview_coords(poly, frame_origin, flip_y=flip_y)
        if len(px) < 2:
            continue
        color = _2D_COLORS[i % len(_2D_COLORS)]
        fig.add_trace(
            go.Scatter3d(
                x=px,
                y=py,
                z=[z_level] * len(px),
                mode="lines",
                line=dict(color=color, width=6),
                showlegend=False,
                hoverinfo="skip",
            )
        )


def build_clean_preview_figure(
    mesh: trimesh.Trimesh,
    frame_origin: tuple[float, float, float],
    prepare_fn,
    height: int = PREVIEW_FIGURE_HEIGHT,
    *,
    visual_mesh: trimesh.Trimesh | None = None,
) -> go.Figure:
    """
    Vue produit interactive : un seul Mesh3d blanc cassé, sans nervures.
    """
    if visual_mesh is not None:
        preview = visual_mesh.copy()
        preview.apply_translation(
            [-frame_origin[0], -frame_origin[1], -frame_origin[2]]
        )
    else:
        positioned = _prepare_positioned_mesh(mesh, frame_origin, prepare_fn)
        preview, _ = prepare_user_preview_mesh(positioned)

    vmin, vmax, pad = _bounds_and_pad(preview)
    fig = go.Figure(data=[_clean_mesh3d_trace(preview)])
    return _apply_preview_layout(
        fig, _hidden_scene(vmin, vmax, pad), height, uirevision="preview_clean"
    )


def build_debug_preview_figure(
    mesh: trimesh.Trimesh,
    frame_origin: tuple[float, float, float],
    prepare_fn,
    axis_fn=None,
    overlay_polygons: list | None = None,
    flip_y: bool = True,
    height: int = PREVIEW_FIGURE_HEIGHT,
) -> go.Figure:
    """
    Aperçu technique (« Voir la structure ») : composants bruts + contours SVG.
    """
    preview = _prepare_positioned_mesh(mesh, frame_origin, prepare_fn)
    parts = preview.split(only_watertight=False)
    if not parts:
        parts = [preview]

    traces = []
    for i, part in enumerate(parts):
        if part.is_empty or len(part.faces) == 0:
            continue
        traces.append(
            _debug_mesh3d_trace(part, _DEBUG_COLORS[i % len(_DEBUG_COLORS)])
        )

    if not traces:
        traces = [_debug_mesh3d_trace(preview, "#4FC3F7")]

    vmin, vmax, pad = _bounds_and_pad(preview)
    z_cut = float(vmax[2]) * 0.92

    fig = go.Figure(data=traces)
    if overlay_polygons:
        _add_footprint_overlays(
            fig, overlay_polygons, frame_origin, z_cut, flip_y=flip_y
        )

    return _apply_preview_layout(
        fig, _debug_scene(vmin, vmax, pad), height, uirevision="preview_debug"
    )


def build_multibody_preview_figure(
    mesh: trimesh.Trimesh,
    frame_origin: tuple[float, float, float],
    prepare_fn,
    axis_fn=None,
    overlay_polygons: list | None = None,
    flip_y: bool = True,
    height: int = PREVIEW_FIGURE_HEIGHT,
) -> go.Figure:
    """Alias rétrocompatibilité — vue technique."""
    return build_debug_preview_figure(
        mesh,
        frame_origin,
        prepare_fn,
        axis_fn=axis_fn,
        overlay_polygons=overlay_polygons,
        flip_y=flip_y,
        height=height,
    )
