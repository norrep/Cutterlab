"""Chargement SVG — polylignes motif sans sur-échantillonnage (lot svg_utils)."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from svg_utils import load_polygons_from_svg_bytes, path_to_polygon
from svgpathtools import Path, QuadraticBezier

# Carré fermé : uniquement des segments Line (M/L/Z) — hors image_vectorizer.
_SQUARE_POLYLINE_SVG = b"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10">
  <path d="M0,0 L10,0 L10,10 L0,10 Z"/>
</svg>
"""


def test_polyline_path_uses_vertices_not_samples() -> None:
    """Polyline fermée → exactment ses sommets, même si samples=1200."""
    loaded = load_polygons_from_svg_bytes(_SQUARE_POLYLINE_SVG, samples=1200)[0]
    assert len(loaded.exterior.coords) - 1 == 4


def test_bezier_path_still_respects_samples() -> None:
    """Chemin courbe Bézier → conserve l'échantillonnage demandé."""
    curve = Path(
        QuadraticBezier(start=0 + 0j, control=5 + 10j, end=10 + 0j),
    )
    poly = path_to_polygon(curve, samples=32)
    assert len(poly.exterior.coords) - 1 == 32
