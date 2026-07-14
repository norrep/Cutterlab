"""Tests fidélité du contour — offset lame."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest
from shapely.geometry import Polygon

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def test_apply_contour_fidelity_offset_modes() -> None:
    from cutter_engine import (
        CutterParams,
        apply_contour_fidelity_offset,
        apply_contour_fidelity_to_shapes,
    )

    square = Polygon([(0, 0), (20, 0), (20, 20), (0, 20)])
    blade = 2.0

    outside = apply_contour_fidelity_offset(square, blade, "outside")
    center = apply_contour_fidelity_offset(square, blade, "center")
    inside = apply_contour_fidelity_offset(square, blade, "inside")

    assert outside.area == pytest.approx(square.area)
    assert center.area > square.area
    assert inside.area > center.area

    params = CutterParams(blade_thickness=blade)
    main_out, _ = apply_contour_fidelity_to_shapes(square, [], params, "inside")
    assert main_out.area > square.area


def test_contour_fidelity_invalid_mode_falls_back_to_outside() -> None:
    from cutter_engine import apply_contour_fidelity_offset
    from shapely.geometry import Polygon

    square = Polygon([(0, 0), (10, 0), (10, 10), (0, 10)])
    result = apply_contour_fidelity_offset(square, 1.0, "unknown")
    assert result.area == pytest.approx(square.area)
