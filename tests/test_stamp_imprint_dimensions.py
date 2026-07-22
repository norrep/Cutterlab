"""Tests for imprint_dimensions and scale_svg_to_max_dimension helpers."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest
from shapely.geometry import box

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from stamp_engine import (
    imprint_dimensions,
    scale_svg_to_max_dimension,
    scale_svg_to_target_width,
)
from svg_utils import load_scaled_polygons_from_bytes


def test_imprint_dimensions_known_box() -> None:
    polys = [box(0.0, 0.0, 40.0, 25.0)]
    width, height = imprint_dimensions(polys)
    assert width == pytest.approx(40.0)
    assert height == pytest.approx(25.0)


def test_scale_svg_to_max_dimension_scales_max_side() -> None:
    # Tall rectangle: max side is height 60
    polys = [box(0.0, 0.0, 30.0, 60.0)]
    scaled, factor = scale_svg_to_max_dimension(polys, 45.0)
    assert factor == pytest.approx(0.75)
    w, h = imprint_dimensions(scaled)
    assert max(w, h) == pytest.approx(45.0)
    assert min(w, h) == pytest.approx(22.5)


def test_scale_svg_to_target_width_still_width_only() -> None:
    # Historical behavior: scale so width matches target, height follows
    polys = [box(0.0, 0.0, 20.0, 50.0)]
    scaled, factor = scale_svg_to_target_width(polys, 40.0)
    assert factor == pytest.approx(2.0)
    w, h = imprint_dimensions(scaled)
    assert w == pytest.approx(40.0)
    assert h == pytest.approx(100.0)


def test_load_scaled_polygons_from_bytes_stamp_resolves() -> None:
    # 40x20 rect in user units; stamp path uses scale_svg_to_max_dimension
    svg = b"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="40" height="20" viewBox="0 0 40 20">
  <rect x="0" y="0" width="40" height="20"/>
</svg>
"""
    target = 50.0
    scaled = load_scaled_polygons_from_bytes(svg, target, "stamp")
    assert scaled
    w, h = imprint_dimensions(scaled)
    assert max(w, h) == pytest.approx(target, rel=1e-3, abs=0.05)
