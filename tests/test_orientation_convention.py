"""Tests convention d'orientation CDS / CMS."""

from __future__ import annotations

import re
import sys
from pathlib import Path

from shapely.geometry import Polygon

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from core.orientation_convention import (
    cds_y_to_cms,
    cms_y_to_cds,
    cms_y_to_pixel,
    hero_points_cds_from_polygon,
    pixel_y_to_cms,
    polygon_path_d_cds,
)
from image_vectorizer import polygons_to_svg
from svg_utils import load_all_closed_polygons


def test_pixel_cms_roundtrip() -> None:
    height = 480.0
    for y_px in (0.0, 120.5, 479.0):
        y_cms = pixel_y_to_cms(y_px, height)
        assert abs(cms_y_to_pixel(y_cms, height) - y_px) < 1e-6


def test_cms_cds_roundtrip_within_bbox() -> None:
    miny, maxy = 10.0, 110.0
    for y_cms in (miny, 60.0, maxy):
        y_cds = cms_y_to_cds(y_cms, maxy)
        assert abs(cds_y_to_cms(y_cds, maxy) - y_cms) < 1e-6


def test_cms_polygon_svg_roundtrip_preserves_cds(tmp_path: Path) -> None:
    """CMS → motif.svg (CDS) → relecture CMS : même bbox Y."""
    poly = Polygon([(0, 0), (40, 0), (40, 20), (0, 20)])
    svg_text = polygons_to_svg([poly])
    svg_path = tmp_path / "motif.svg"
    svg_path.write_text(svg_text, encoding="utf-8")

    reloaded = load_all_closed_polygons(str(svg_path), samples=80, min_area=0.01)[0]
    assert abs(reloaded.area - poly.area) < 1.0
    minx_a, miny_a, maxx_a, maxy_a = poly.bounds
    minx_b, miny_b, maxx_b, maxy_b = reloaded.bounds
    assert abs((maxx_a - minx_a) - (maxx_b - minx_b)) < 0.05
    assert abs((maxy_a - miny_a) - (maxy_b - miny_b)) < 0.05


def test_contour_svg_top_has_smaller_y_than_bottom() -> None:
    """En CDS, le haut du dessin a un Y SVG plus petit que le bas."""
    poly = Polygon([(0, 0), (50, 0), (50, 30), (0, 30)])
    path = polygon_path_d_cds(poly, 0.0, 0.0, 30.0)
    assert path is not None
    ys = [float(y) for _, y in re.findall(r"([\d.]+),([\d.]+)", path)]
    assert min(ys) < max(ys)
    assert min(ys) < 1.0
    assert max(ys) > 29.0


def test_hero_points_use_cds_not_cms() -> None:
    poly = Polygon([(0, 0), (40, 0), (40, 20), (0, 20)])
    desc = hero_points_cds_from_polygon(poly, view_size=200)
    ys = [float(p.split(",")[1]) for p in desc["points"].split()]
    assert min(ys) < max(ys)
