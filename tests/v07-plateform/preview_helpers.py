"""
Aperçus Plotly 3D : vue produit (blanc céramique) et vue technique (debug).
"""

from __future__ import annotations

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
    ambient=0.62,
    diffuse=0.85,
    specular=0.28,
    roughness=0.82,
    fresnel=0.08,
)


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


def _apply_preview_layout(fig: go.Figure, scene: dict, height: int) -> go.Figure:
    fig.update_layout(
        scene=scene,
        paper_bgcolor=_TRANSPARENT_BG,
        margin=dict(l=0, r=0, t=0, b=0),
        height=height,
        showlegend=False,
        uirevision="preview",
    )
    return fig


def _add_footprint_overlays(
    fig: go.Figure,
    overlay_polygons: list,
    frame_origin: tuple[float, float, float],
    z_level: float,
    flip_y: bool = True,
) -> None:
    """Contours SVG superposés (vue technique)."""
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
            )
        )


def build_clean_preview_figure(
    mesh: trimesh.Trimesh,
    frame_origin: tuple[float, float, float],
    prepare_fn,
    height: int = PREVIEW_FIGURE_HEIGHT,
) -> go.Figure:
    """
    Aperçu produit : outil entier en une seule matière blanc cassé.
    """
    preview = prepare_fn(mesh.copy(), frame_origin)
    vmin, vmax, pad = _bounds_and_pad(preview)

    trace = go.Mesh3d(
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
        lighting=_CERAMIC_LIGHTING,
        showlegend=False,
    )

    fig = go.Figure(data=[trace])
    return _apply_preview_layout(fig, _hidden_scene(vmin, vmax, pad), height)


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
    Aperçu technique : volumes séparés par couleur + contours SVG.
    """
    preview = prepare_fn(mesh.copy(), frame_origin)
    parts = preview.split(only_watertight=False)
    if not parts:
        parts = [preview]

    traces = []
    for i, part in enumerate(parts):
        if part.is_empty or len(part.faces) == 0:
            continue
        traces.append(
            go.Mesh3d(
                x=part.vertices[:, 0],
                y=part.vertices[:, 1],
                z=part.vertices[:, 2],
                i=part.faces[:, 0],
                j=part.faces[:, 1],
                k=part.faces[:, 2],
                color=_DEBUG_COLORS[i % len(_DEBUG_COLORS)],
                opacity=0.55,
                flatshading=True,
                showlegend=False,
            )
        )

    if not traces:
        traces = [
            go.Mesh3d(
                x=preview.vertices[:, 0],
                y=preview.vertices[:, 1],
                z=preview.vertices[:, 2],
                i=preview.faces[:, 0],
                j=preview.faces[:, 1],
                k=preview.faces[:, 2],
                color="#4FC3F7",
                opacity=0.55,
                flatshading=True,
                showlegend=False,
            )
        ]

    vmin, vmax, pad = _bounds_and_pad(preview)
    z_cut = float(vmax[2]) * 0.92

    fig = go.Figure(data=traces)
    if overlay_polygons:
        _add_footprint_overlays(
            fig, overlay_polygons, frame_origin, z_cut, flip_y=flip_y
        )

    return _apply_preview_layout(fig, _debug_scene(vmin, vmax, pad), height)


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
