"""A0 explicite — preserve_counter_holes (intention appelant, pas heuristique)."""

from __future__ import annotations

import inspect
import sys
from pathlib import Path
from unittest.mock import patch

import pytest
from shapely.geometry import Polygon, box

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def _counter_example_two_holes() -> Polygon:
    """Contre-exemple : _is_stroke_annulus True mais forme pleine a contre-formes."""
    outer = box(0, 0, 100, 100)
    hole_a = box(10, 5, 50, 45)
    hole_b = box(10, 55, 50, 95)
    return Polygon(
        outer.exterior.coords,
        [list(hole_a.exterior.coords), list(hole_b.exterior.coords)],
    )


def _letter_b() -> Polygon:
    """B synthetique : deux boucles."""
    outer = box(0, 0, 60, 100)
    top = box(18, 55, 48, 88)
    bottom = box(18, 12, 48, 45)
    return Polygon(
        outer.exterior.coords,
        [list(top.exterior.coords), list(bottom.exterior.coords)],
    )


def _donut(outer: float = 100.0, hole: float = 60.0) -> Polygon:
    o = box(0, 0, outer, outer)
    inset = (outer - hole) / 2.0
    h = box(inset, inset, inset + hole, inset + hole)
    return Polygon(o.exterior.coords, [list(h.exterior.coords)])


def _stroke_annulus() -> Polygon:
    o = box(0, 0, 100, 100)
    h = box(10, 10, 90, 90)
    return Polygon(o.exterior.coords, [list(h.exterior.coords)])


def test_api_default_preserve_counter_holes_is_false() -> None:
    from image_vectorizer import prepare_polygons_for_product

    sig = inspect.signature(prepare_polygons_for_product)
    assert sig.parameters["preserve_counter_holes"].default is False
    assert sig.parameters["preserve_counter_holes"].kind is inspect.Parameter.KEYWORD_ONLY


def test_counter_example_two_holes_preserved_when_explicit() -> None:
    from image_vectorizer import prepare_polygons_for_product, _is_stroke_annulus

    poly = _counter_example_two_holes()
    assert _is_stroke_annulus(poly) is True
    out = prepare_polygons_for_product(
        [poly], "cutter", 0, preserve_counter_holes=True
    )
    assert len(out) == 1
    assert len(out[0].interiors) == 2


def test_counter_example_legacy_strips_holes_like_head() -> None:
    from image_vectorizer import prepare_polygons_for_product, _is_stroke_annulus

    poly = _counter_example_two_holes()
    assert _is_stroke_annulus(poly) is True
    out = prepare_polygons_for_product([poly], "cutter", 0)
    assert len(out) == 1
    assert len(out[0].interiors) == 0


def test_letter_b_two_holes_explicit() -> None:
    from image_vectorizer import prepare_polygons_for_product

    out = prepare_polygons_for_product(
        [_letter_b()], "cutter", 0, preserve_counter_holes=True
    )
    assert len(out) == 1
    assert len(out[0].interiors) == 2


def test_donut_large_hole_preserved_explicit() -> None:
    from image_vectorizer import prepare_polygons_for_product

    out = prepare_polygons_for_product(
        [_donut()], "cutter", 0, preserve_counter_holes=True
    )
    assert len(out) == 1
    assert len(out[0].interiors) == 1


def test_donut_legacy_matches_head_centerline_strip() -> None:
    from image_vectorizer import (
        prepare_polygons_for_product,
        _exterior_only,
        _polygon_to_centerline,
        _filter_tiny_holes,
        _merge_nested_polygons,
    )

    src = _donut()
    out = prepare_polygons_for_product([src], "cutter", 0)
    merged = [_filter_tiny_holes(p) for p in _merge_nested_polygons([src])]
    expected = _exterior_only(_polygon_to_centerline(merged[0]))
    assert len(out) == 1
    assert len(out[0].interiors) == 0
    assert abs(out[0].area - expected.area) < 1e-6


def test_stroke_annulus_legacy_centerline_no_holes() -> None:
    from image_vectorizer import prepare_polygons_for_product, _is_stroke_annulus

    ring = _stroke_annulus()
    assert _is_stroke_annulus(ring)
    out = prepare_polygons_for_product([ring], "cutter", 0)
    assert len(out) == 1
    assert len(out[0].interiors) == 0


def test_solid_historical() -> None:
    from image_vectorizer import prepare_polygons_for_product, _exterior_only, _polygon_to_centerline

    solid = box(0, 0, 50, 40)
    out_legacy = prepare_polygons_for_product([solid], "cutter", 0)
    out_explicit = prepare_polygons_for_product(
        [solid], "cutter", 0, preserve_counter_holes=True
    )
    expected = _exterior_only(_polygon_to_centerline(solid))
    assert len(out_legacy) == 1 and not out_legacy[0].interiors
    assert abs(out_legacy[0].area - expected.area) < 1e-6
    assert len(out_explicit) == 1 and not out_explicit[0].interiors


def test_stamp_unchanged_with_holes() -> None:
    from image_vectorizer import prepare_polygons_for_product

    src = _donut()
    out = prepare_polygons_for_product([src], "stamp", 0)
    assert len(out) == 1
    assert len(out[0].interiors) == 1
    # flag ignore for stamp path (holes always kept)
    out2 = prepare_polygons_for_product(
        [src], "stamp", 0, preserve_counter_holes=True
    )
    assert len(out2[0].interiors) == 1


def test_cleanup_positive_with_explicit_preserve() -> None:
    from image_vectorizer import prepare_polygons_for_product

    out = prepare_polygons_for_product(
        [_letter_b()], "cutter", 2, preserve_counter_holes=True
    )
    assert len(out) == 1
    assert len(out[0].interiors) == 2


def test_preserve_usable_holes_error_propagates_when_explicit() -> None:
    from core.contour_fabrication import HolePreservationError
    from image_vectorizer import prepare_polygons_for_product

    def boom(poly, **_k):
        raise HolePreservationError("forced", code="kept_hole_loss")

    with patch("core.contour_fabrication.preserve_usable_holes", side_effect=boom):
        with pytest.raises(HolePreservationError) as exc:
            prepare_polygons_for_product(
                [_donut()], "cutter", 0, preserve_counter_holes=True
            )
    assert exc.value.code == "kept_hole_loss"


def test_legacy_does_not_call_preserve_usable_holes() -> None:
    from image_vectorizer import prepare_polygons_for_product

    with patch(
        "core.contour_fabrication.preserve_usable_holes",
        side_effect=AssertionError("legacy must not call preserve_usable_holes"),
    ):
        out = prepare_polygons_for_product([_donut()], "cutter", 0)
    assert len(out[0].interiors) == 0
