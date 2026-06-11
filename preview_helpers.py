"""
Aperçus Plotly 3D : vue produit (mesh fusionné propre) et vue technique (debug).
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import plotly.graph_objects as go
import trimesh

from svg_utils import _2D_COLORS, polygons_to_preview_coords

# Vue produit — rendu « line art » : forme blanche + contour noir sur les arêtes
_CLEAN_FILL = "#FFFFFF"
_EDGE_COLOR = "#141414"
_EDGE_WIDTH = 2.4
# Angle de cassure au-delà duquel une arête est tracée en noir.
_FEATURE_EDGE_ANGLE_DEG = 18.0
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

# Vue produit : caméra 3/4 légèrement plongeante, rendu plus flatteur.
_DEFAULT_CAMERA = dict(
    eye=dict(x=1.45, y=1.45, z=1.05),
    up=dict(x=0, y=0, z=1),
    center=dict(x=0, y=0, z=0),
)
# Blanc parfaitement uniforme (aucun ombrage) : le contour noir seul dessine la forme.
_CLEAN_LIGHTING = dict(
    ambient=1.0,
    diffuse=0.0,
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
    """Infos debug mesh — pour la vue « intérieur de l'outil » uniquement."""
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
    """Remplissage blanc uniforme, sans ombrage — vue produit « line art »."""
    return go.Mesh3d(
        x=preview.vertices[:, 0],
        y=preview.vertices[:, 1],
        z=preview.vertices[:, 2],
        i=preview.faces[:, 0],
        j=preview.faces[:, 1],
        k=preview.faces[:, 2],
        color=_CLEAN_FILL,
        opacity=1.0,
        flatshading=True,
        showscale=False,
        hoverinfo="skip",
        lighting=_CLEAN_LIGHTING,
        showlegend=False,
    )


def _try_union(acc: trimesh.Trimesh, body: trimesh.Trimesh):
    for engine in ("manifold", None):
        try:
            merged = trimesh.boolean.union([acc, body], engine=engine)
            if isinstance(merged, trimesh.Trimesh) and len(merged.faces) > 0:
                return merged
        except Exception:
            continue
    return None


def _safe_pairwise_union(
    acc: trimesh.Trimesh, body: trimesh.Trimesh
) -> trimesh.Trimesh:
    """Union booléenne tolérante de deux corps ; repli sur la concaténation.

    Si l'union directe échoue (corps qui se touchent dans un plan, sans
    recouvrement volumique — cas lame/poignée), on réessaie après un léger
    décalage vertical pour forcer un petit chevauchement et obtenir la soudure.
    Ce décalage n'est utilisé que pour le tracé des arêtes (aperçu), pas le STL.
    """
    merged = _try_union(acc, body)
    if merged is not None:
        return merged

    for dz in (-0.4, 0.4):
        try:
            nudged = body.copy()
            nudged.apply_translation([0.0, 0.0, dz])
        except Exception:
            continue
        merged = _try_union(acc, nudged)
        if merged is not None:
            return merged

    try:
        return trimesh.util.concatenate([acc, body])
    except Exception:
        return acc


def _unioned_for_edges(mesh: trimesh.Trimesh) -> trimesh.Trimesh:
    """Fusionne (union booléenne) les corps qui s'interpénètrent afin que les
    jonctions (nervures/poignée ↔ lame) deviennent de vraies arêtes traçables.

    Les pièces sont concaténées (et non fusionnées) lors de l'assemblage pour
    préserver les îlots ; on refait donc l'union ici, uniquement pour le tracé
    des arêtes.

    L'union est faite de façon *incrémentale et tolérante* : si une paire de
    corps échoue (ex. lame/poignée qui se touchent dans un plan, sans recouvrement
    volumique), on bascule cette paire en concaténation sans perdre les autres
    soudures (les nervures qui pénètrent la lame produisent alors bien leur arête).
    """
    if mesh is None or len(mesh.faces) == 0:
        return mesh
    try:
        bodies = list(mesh.split(only_watertight=False))
    except Exception:
        bodies = []
    if len(bodies) <= 1:
        return mesh

    # On part du plus gros corps (la lame) et on agrège les autres dessus.
    bodies.sort(key=lambda part: len(part.faces), reverse=True)
    accumulator = bodies[0]
    for body in bodies[1:]:
        accumulator = _safe_pairwise_union(accumulator, body)

    if isinstance(accumulator, trimesh.Trimesh) and len(accumulator.faces) > 0:
        return accumulator
    return mesh


def _feature_edge_trace(
    mesh: trimesh.Trimesh, angle_deg: float = _FEATURE_EDGE_ANGLE_DEG
) -> go.Scatter3d | None:
    """Trace les arêtes vives (cassures > angle) et les bords ouverts en noir.

    C'est ce contour noir qui « dessine » la forme par-dessus le remplissage
    blanc — comme un dessin au trait des seules arêtes du modèle.
    """
    if mesh is None or len(mesh.faces) == 0:
        return None

    vertices = np.asarray(mesh.vertices)
    edge_groups: list[np.ndarray] = []

    # Arêtes de cassure : deux faces adjacentes formant un angle marqué.
    try:
        angles = np.asarray(mesh.face_adjacency_angles)
        adjacency_edges = np.asarray(mesh.face_adjacency_edges)
        if angles.size and adjacency_edges.size:
            sharp = adjacency_edges[angles > np.radians(angle_deg)]
            if len(sharp):
                edge_groups.append(sharp)
    except Exception:
        pass

    # Bords ouverts (arêtes n'appartenant qu'à une seule face).
    try:
        sorted_edges = np.sort(np.asarray(mesh.edges), axis=1)
        unique_edges, counts = np.unique(
            sorted_edges, axis=0, return_counts=True
        )
        boundary = unique_edges[counts == 1]
        if len(boundary):
            edge_groups.append(boundary)
    except Exception:
        pass

    if not edge_groups:
        return None

    segments = np.vstack(edge_groups)
    if len(segments) == 0:
        return None

    # Anti-occlusion : on décolle légèrement les lignes de la surface le long des
    # normales aux sommets. Sans ce décalage, une arête posée à plat sur une
    # facette (ex. le ressaut poignée→lame) est masquée par le remplissage blanc
    # (le test de profondeur Plotly fait gagner le maillage).
    draw_vertices = vertices
    try:
        vmin = vertices.min(axis=0)
        vmax = vertices.max(axis=0)
        diag = float(np.linalg.norm(vmax - vmin))
        offset = max(diag * 0.004, 0.12)
        vertex_normals = np.asarray(mesh.vertex_normals)
        if vertex_normals.shape == vertices.shape:
            draw_vertices = vertices + vertex_normals * offset
    except Exception:
        draw_vertices = vertices

    starts = draw_vertices[segments[:, 0]]
    ends = draw_vertices[segments[:, 1]]
    nan_col = np.full((len(segments), 1), np.nan)

    xs = np.column_stack([starts[:, 0], ends[:, 0], nan_col[:, 0]]).ravel()
    ys = np.column_stack([starts[:, 1], ends[:, 1], nan_col[:, 0]]).ravel()
    zs = np.column_stack([starts[:, 2], ends[:, 2], nan_col[:, 0]]).ravel()

    return go.Scatter3d(
        x=xs,
        y=ys,
        z=zs,
        mode="lines",
        line=dict(color=_EDGE_COLOR, width=_EDGE_WIDTH),
        hoverinfo="skip",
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
        # On NE décime PAS ici (contrairement à prepare_fn) : la décimation
        # quadrique dégrade les arêtes vives (ex. jonction poignée→col du tampon)
        # en une suite de micro-angles sous le seuil, et le tracé au trait ne les
        # détecte plus. On repositionne donc le maillage complet.
        positioned = mesh.copy()
        positioned.apply_translation(
            [-frame_origin[0], -frame_origin[1], -frame_origin[2]]
        )
        preview, _ = prepare_user_preview_mesh(positioned)

    # Le remplissage ET les arêtes utilisent le MÊME maillage fusionné : ainsi
    # toute arête de jonction (poignée/nervures ↔ lame) repose exactement sur la
    # surface affichée, sans z-fighting ni occlusion par un corps qui chevauche.
    render_mesh = _unioned_for_edges(preview)

    vmin, vmax, pad = _bounds_and_pad(render_mesh)
    traces = [_clean_mesh3d_trace(render_mesh)]
    edge_trace = _feature_edge_trace(render_mesh)
    if edge_trace is not None:
        traces.append(edge_trace)
    fig = go.Figure(data=traces)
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
    Aperçu technique (intérieur de l'outil) : composants bruts + contours SVG.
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
