"""
Lecture SVG partagée — extrait tous les contours fermés (y compris sous-chemins).
"""

from __future__ import annotations

import os
import tempfile

from shapely.geometry import Polygon
from svgpathtools import svg2paths

# Couleurs pour les vues 2D / contours 3D
_2D_COLORS = (
    "#1565C0",
    "#E65100",
    "#2E7D32",
    "#C62828",
    "#6A1B9A",
    "#F9A825",
    "#00838F",
    "#AD1457",
)

__all__ = [
    "count_shapes_in_svg_bytes",
    "load_all_closed_polygons",
    "load_scaled_polygons_from_bytes",
    "polygons_to_preview_coords",
]


def iter_closed_svg_paths(svg_path: str):
    """Parcourt chaque chemin SVG et ses sous-chemins (paths composés Illustrator)."""
    paths, _ = svg2paths(svg_path)
    for path in paths:
        subpaths = path.continuous_subpaths()
        if not subpaths:
            subpaths = [path]
        for sub in subpaths:
            if sub.isclosed() and sub.length() > 1e-6:
                yield sub


def _path_subpaths_to_polygon(subpaths, samples: int) -> Polygon | None:
    """Regroupe les sous-chemins d'un path SVG (trous via fill-rule evenodd)."""
    closed = [
        sub for sub in subpaths if sub.isclosed() and sub.length() > 1e-6
    ]
    if not closed:
        return None
    if len(closed) == 1:
        return path_to_polygon(closed[0], samples)

    ring_polys = [path_to_polygon(sub, samples) for sub in closed]
    ring_polys = [poly for poly in ring_polys if not poly.is_empty and poly.area > 1e-6]
    if not ring_polys:
        return None

    ring_polys.sort(key=lambda shape: shape.area, reverse=True)
    shell_poly = ring_polys[0]
    shell = list(shell_poly.exterior.coords)
    holes: list[list[tuple[float, float]]] = []
    for candidate in ring_polys[1:]:
        if shell_poly.contains(candidate.centroid):
            holes.append(list(candidate.exterior.coords))

    polygon = Polygon(shell, holes)
    if not polygon.is_valid:
        polygon = polygon.buffer(0)
    return None if polygon.is_empty else polygon


def _is_polyline_path(path) -> bool:
    from svgpathtools import Line

    if not path:
        return False
    return all(isinstance(segment, Line) for segment in path)


def _polyline_path_vertices(path) -> list[tuple[float, float]]:
    points: list[tuple[float, float]] = [(path[0].start.real, -path[0].start.imag)]
    for segment in path:
        points.append((segment.end.real, -segment.end.imag))
    if len(points) > 1 and points[0] == points[-1]:
        points.pop()
    return points


def path_to_polygon(path, samples: int) -> Polygon:
    """Convertit un chemin SVG fermé en polygone Shapely."""
    import numpy as np

    if _is_polyline_path(path):
        points = _polyline_path_vertices(path)
        if len(points) >= 3:
            poly = Polygon(np.array(points))
            if not poly.is_valid:
                poly = poly.buffer(0)
            return poly

    points = []
    for i in range(samples):
        t = i / samples
        p = path.point(t)
        points.append((p.real, -p.imag))

    poly = Polygon(np.array(points))
    if not poly.is_valid:
        poly = poly.buffer(0)
    return poly


def load_all_closed_polygons(svg_path: str, samples: int, min_area: float = 0.01) -> list:
    """Retourne tous les polygones fermés du SVG, triés par aire décroissante."""
    paths, _ = svg2paths(svg_path)
    polygons = []
    for path in paths:
        subpaths = path.continuous_subpaths()
        if not subpaths:
            subpaths = [path]
        poly = _path_subpaths_to_polygon(subpaths, samples)
        if poly is not None and not poly.is_empty and poly.area >= min_area:
            polygons.append(poly)

    if not polygons:
        raise ValueError("Aucun contour fermé exploitable dans le SVG.")

    polygons.sort(key=lambda shape: shape.area, reverse=True)
    return polygons


def _svg_bytes_to_temp_path(svg_bytes: bytes) -> str:
    from config import TEMP_DIR

    TEMP_DIR.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(delete=False, suffix=".svg", dir=TEMP_DIR) as tmp:
        tmp.write(svg_bytes)
        return tmp.name


def load_polygons_from_svg_bytes(
    svg_bytes: bytes,
    samples: int = 150,
    min_area: float = 0.01,
) -> list:
    """Polygones fermés depuis bytes SVG — sans préparation produit."""
    path = _svg_bytes_to_temp_path(svg_bytes)
    try:
        return load_all_closed_polygons(path, samples, min_area=min_area)
    finally:
        if os.path.exists(path):
            os.remove(path)


def count_shapes_in_svg_bytes(svg_bytes: bytes, samples: int = 150) -> int:
    """Compte les formes fermées dans un SVG (depuis bytes uploadés)."""
    path = _svg_bytes_to_temp_path(svg_bytes)
    try:
        return len(load_all_closed_polygons(path, samples, min_area=0.01))
    finally:
        if os.path.exists(path):
            os.remove(path)


def load_scaled_polygons_from_bytes(
    svg_bytes: bytes,
    max_dimension_mm: float,
    product_type: str,
    samples: int = 150,
    *,
    geometry_semantics: str = "legacy_svg",
) -> list:
    """
    Polygones SVG mis à l'échelle (plus grande dimension = max_dimension_mm).

    ``geometry_semantics`` (branche cutter uniquement — ignoré pour stamp) :
    même contrat que ``cutter_engine.load_polygons`` :
    - ``legacy_svg`` (défaut) : convention historique 1er path = main, protège
      les appels existants (SVG legacy hors Atelier) ;
    - ``resolved_motif`` : à passer explicitement par les appelants Atelier
      (motif.svg) — sinon le facteur d'échelle est calculé sur le seul 1er
      path au lieu de l'étendue réelle multipart (collapse silencieux).
    """
    from shapely.affinity import scale as scale_shape

    path = _svg_bytes_to_temp_path(svg_bytes)
    try:
        polygons = load_all_closed_polygons(path, samples, min_area=0.01)
        if product_type == "cutter":
            from cutter_engine import CutterParams, bounding_cutting_dimensions, load_polygons
            from core.workshop_size import scale_factor_for_max_dimension

            params = CutterParams(samples=samples)
            main, _ = load_polygons(
                path, params, geometry_semantics=geometry_semantics
            )
            width, height = bounding_cutting_dimensions(main)
            factor = scale_factor_for_max_dimension(width, height, max_dimension_mm)
            origin = (main.centroid.x, main.centroid.y)
            return [scale_shape(p, factor, factor, origin=origin) for p in polygons]

        from stamp_engine import imprint_dimensions, scale_svg_to_max_dimension

        scaled, _ = scale_svg_to_max_dimension(polygons, max_dimension_mm)
        return scaled
    finally:
        if os.path.exists(path):
            os.remove(path)

def polygons_to_preview_coords(
    polygon: Polygon,
    frame_origin: tuple[float, float, float],
    flip_y: bool = True,
) -> tuple[list[float], list[float]]:
    """Convertit un polygone Shapely en coordonnées de l'aperçu 3D."""
    xs, ys = polygon.exterior.xy
    px = [float(x - frame_origin[0]) for x in xs]
    if flip_y:
        py = [float((-y) - frame_origin[1]) for y in ys]
    else:
        py = [float(y - frame_origin[1]) for y in ys]
    return px, py
