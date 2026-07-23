"""
Convention d'orientation Cutterlab — une seule chaîne bout en bout.

CDS (Cutterlab Display Space)
    Repère photo / SVG / miniature / Hero overlay 2D.
    Origine : coin haut-gauche de la bbox. Y croît vers le bas.

CMS (Cutterlab Manufacturing Space)
    Repère Shapely interne — extrusion, GLB, fidélité contour.
    Y croît vers le haut (mathématique).

Invariant produit : le haut du dessin importé = le haut du cutter affiché.
"""

from __future__ import annotations

from typing import Iterable


def pixel_y_to_cms(y_px: float, image_height: float) -> float:
    """OpenCV / pixel (Y↓) → CMS (Y↑)."""
    return float(image_height) - float(y_px)


def cms_y_to_pixel(y_cms: float, image_height: float) -> float:
    """CMS (Y↑) → pixel OpenCV (Y↓)."""
    return float(image_height) - float(y_cms)


def cms_y_to_cds(y_cms: float, bbox_maxy_cms: float) -> float:
    """CMS → coordonnée Y relative CDS dans la bbox (0 = haut visuel)."""
    return float(bbox_maxy_cms) - float(y_cms)


def cds_y_to_cms(y_cds: float, bbox_maxy_cms: float) -> float:
    """CDS relatif → CMS."""
    return float(bbox_maxy_cms) - float(y_cds)


def polygon_path_d_cds(
    polygon,
    minx: float,
    miny: float,
    maxy: float,
) -> str | None:
    """Path SVG fermé — polygone CMS → coordonnées CDS relatives."""
    from shapely.geometry import Polygon

    if polygon.is_empty:
        return None

    def ring_d(coords: Iterable[tuple[float, float]]) -> str:
        pts = list(coords)
        if len(pts) < 3:
            return ""
        return (
            "M "
            + " ".join(
                f"{x - minx:.3f},{cms_y_to_cds(y, maxy):.3f}" for x, y in pts
            )
            + " Z"
        )

    parts = [ring_d(polygon.exterior.coords)]
    for interior in polygon.interiors:
        part = ring_d(interior.coords)
        if part:
            parts.append(part)
    joined = " ".join(p for p in parts if p)
    return joined or None


def hero_points_cds_from_polygon(polygon, *, view_size: int = 200, max_points: int = 120) -> dict:
    """Points Hero + viewBox — même repère CDS que contour-detected.svg."""
    if polygon is None or polygon.is_empty:
        return {
            "points": "",
            "viewBoxSize": view_size,
            "viewBoxWidth": float(view_size),
            "viewBoxHeight": float(view_size),
        }

    minx, miny, maxx, maxy = polygon.bounds
    width = max(maxx - minx, 1e-6)
    height = max(maxy - miny, 1e-6)
    scale = view_size / max(width, height)
    vb_w = width * scale
    vb_h = height * scale

    coords = list(polygon.exterior.coords)[:-1]
    if len(coords) > max_points:
        step = len(coords) / max_points
        indices = [min(len(coords) - 1, int(i * step)) for i in range(max_points)]
        coords = [coords[i] for i in indices]

    parts: list[str] = []
    for x, y in coords:
        nx = (x - minx) * scale
        ny = cms_y_to_cds(y, maxy) * scale
        parts.append(f"{nx:.2f},{ny:.2f}")

    return {
        "points": " ".join(parts),
        "viewBoxSize": view_size,
        "viewBoxWidth": round(vb_w, 3),
        "viewBoxHeight": round(vb_h, 3),
    }
