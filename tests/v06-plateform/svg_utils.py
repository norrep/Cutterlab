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


def path_to_polygon(path, samples: int) -> Polygon:
    """Convertit un chemin SVG fermé en polygone Shapely."""
    import numpy as np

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
    polygons = []
    for path in iter_closed_svg_paths(svg_path):
        poly = path_to_polygon(path, samples)
        if not poly.is_empty and poly.area >= min_area:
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
    width_mm: float,
    product_type: str,
    samples: int = 150,
) -> list:
    """Polygones SVG mis à l'échelle comme pour la génération STL."""
    from shapely.affinity import scale as scale_shape

    path = _svg_bytes_to_temp_path(svg_bytes)
    try:
        polygons = load_all_closed_polygons(path, samples, min_area=0.01)
        if product_type == "cutter":
            from cutter_engine import CutterParams, cutting_width, load_polygons

            params = CutterParams(samples=samples)
            main, _ = load_polygons(path, params)
            factor = width_mm / cutting_width(main)
            origin = (main.centroid.x, main.centroid.y)
            return [scale_shape(p, factor, factor, origin=origin) for p in polygons]

        from stamp_engine import scale_svg_to_target_width

        return scale_svg_to_target_width(polygons, width_mm)[0]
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
