"""Modèle drawing_contours — tests purs + contrat API prepare HEAD.

Imports Cutterlab : core.drawing_contours, core.topology_decision, core.hole_matching.
Pas de workshop_import, cutter_engine, raster. Les tests pipeline patchent
image_vectorizer pour verrouiller l'API prepare à 3 arguments.
"""

from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

import pytest
from shapely.errors import GEOSException
from shapely.geometry import Polygon, box

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def test_contour_record_roundtrip_preserves_role_and_metadata() -> None:
    from core.drawing_contours import ContourRecord

    rec = ContourRecord(
        id="c-1",
        role="secondary",
        geometry=box(0, 0, 10, 10),
        active=True,
        intent="cut",
        parent_id="c-outer",
        metadata={"kind": "interior", "note": "keep"},
    )
    restored = ContourRecord.from_dict(rec.to_dict())
    assert restored.id == "c-1"
    assert restored.role == "secondary"
    assert restored.active is True
    assert restored.intent == "cut"
    assert restored.parent_id == "c-outer"
    assert restored.metadata["kind"] == "interior"
    assert restored.metadata["note"] == "keep"
    assert "area" in rec.to_dict()["metadata"]


def test_drawing_outer_returns_exact_record() -> None:
    from core.drawing_contours import ContourRecord, DrawingContours

    outer = ContourRecord(id="c-outer", role="outer", geometry=box(0, 0, 20, 20))
    peer = ContourRecord(id="c-peer", role="orphan", geometry=box(50, 0, 60, 10))
    drawing = DrawingContours(contours=[outer, peer], outer_id="c-outer")
    assert drawing.outer() is outer


def test_drawing_outer_missing_raises_keyerror_no_silent_pick() -> None:
    from core.drawing_contours import ContourRecord, DrawingContours

    peer = ContourRecord(id="c-peer", role="orphan", geometry=box(0, 0, 5, 5))
    drawing = DrawingContours(contours=[peer], outer_id="c-outer")
    with pytest.raises(KeyError, match="c-outer"):
        drawing.outer()


def test_classify_assigns_outer_secondary_orphan_and_interior() -> None:
    from core.drawing_contours import classify_drawing_contours

    outer = box(0, 0, 100, 100)
    inner_path = box(20, 20, 40, 40)
    orphan = box(120, 0, 140, 20)
    donut = Polygon(
        list(box(0, 0, 80, 80).exterior.coords),
        [list(box(30, 30, 50, 50).exterior.coords)],
    )
    drawing = classify_drawing_contours([donut, orphan])
    assert drawing.outer_id == "c-outer"
    assert drawing.by_role("outer")[0].geometry.equals(donut)
    assert any(c.metadata.get("kind") == "interior" for c in drawing.contours)
    assert any(c.role == "orphan" for c in drawing.contours)

    drawing2 = classify_drawing_contours([outer, inner_path, orphan])
    assert len(drawing2.by_role("outer")) == 1
    assert len(drawing2.by_role("orphan")) == 1
    assert any(c.role == "secondary" for c in drawing2.contours)


def test_classify_empty_raises_value_error() -> None:
    from core.drawing_contours import classify_drawing_contours

    with pytest.raises(ValueError, match="Aucun contour"):
        classify_drawing_contours([])


def test_persist_and_load_roundtrip() -> None:
    from core.drawing_contours import (
        classify_drawing_contours,
        load_drawing_contours,
        persist_drawing_contours,
    )

    drawing = classify_drawing_contours([box(0, 0, 30, 30), box(40, 0, 50, 10)])
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp)
        persist_drawing_contours(out, drawing, b"<svg/>")
        loaded = load_drawing_contours(out)
        assert loaded is not None
        assert loaded.outer_id == drawing.outer_id
        assert len(loaded.contours) == len(drawing.contours)
        payload = json.loads((out / "contours.json").read_text(encoding="utf-8"))
        assert payload["version"] == 2


def test_select_active_stamp_activates_outer_and_secondary() -> None:
    from core.drawing_contours import (
        classify_drawing_contours,
        select_active_contours_for_product,
    )

    drawing = classify_drawing_contours([box(0, 0, 100, 100), box(10, 10, 30, 30)])
    select_active_contours_for_product(drawing, "stamp")
    assert drawing.product_type == "stamp"
    assert drawing.outer().active is True
    assert any(c.role == "secondary" and c.active for c in drawing.contours)


def test_select_active_cutter_does_not_invent_intent_on_resolved() -> None:
    from core.drawing_contours import ContourRecord, DrawingContours, select_active_contours_for_product

    outer = ContourRecord(
        id="c-outer",
        role="outer",
        geometry=box(0, 0, 10, 10),
        active=True,
        intent="cut",
        metadata={"fab_role": "outer", "geometricRole": "outer"},
    )
    peer = ContourRecord(
        id="c-peer",
        role="orphan",
        geometry=box(20, 0, 30, 10),
        active=False,
        intent="ignore",
        metadata={"fab_role": "pending_user_choice", "geometricRole": "separate_component"},
    )
    drawing = DrawingContours(contours=[outer, peer], outer_id="c-outer")
    select_active_contours_for_product(drawing, "cutter")
    assert peer.active is False
    assert peer.intent == "ignore"
    assert peer.metadata["fab_role"] == "pending_user_choice"


def test_contained_in_geos_error_falls_back_to_centroid() -> None:
    from core.drawing_contours import _contained_in

    outer = box(0, 0, 20, 20)
    inner = box(5, 5, 8, 8)

    def _geos(*_a, **_k):
        raise GEOSException("no representative")

    with patch.object(type(inner), "representative_point", side_effect=_geos):
        assert _contained_in(outer, inner) is True


def test_contained_in_programming_error_propagates() -> None:
    from core.drawing_contours import _contained_in

    outer = box(0, 0, 20, 20)
    inner = box(5, 5, 8, 8)
    with patch.object(
        type(inner), "representative_point", side_effect=AttributeError("geom-bug")
    ):
        with pytest.raises(AttributeError, match="geom-bug"):
            _contained_in(outer, inner)


def test_interior_covered_programming_error_propagates() -> None:
    from core.drawing_contours import _interior_already_covered

    interior = box(0, 0, 5, 5)
    path = box(0, 0, 5, 5)
    with patch.object(
        type(interior), "representative_point", side_effect=TypeError("cover-bug")
    ):
        with pytest.raises(TypeError, match="cover-bug"):
            _interior_already_covered(interior, [path])


def test_topology_assessment_error_propagates_from_assess() -> None:
    from core.drawing_contours import DrawingContours
    from core.topology_decision import TopologyAssessmentError, assess_topology_decision

    drawing = DrawingContours(contours=[], outer_id="c-outer")
    with pytest.raises(TopologyAssessmentError) as excinfo:
        assess_topology_decision(drawing)
    assert excinfo.value.code == "topology_outer_missing"
    assert isinstance(excinfo.value.__cause__, KeyError)


def test_double_geos_containment_fallback_false_without_inventing_cut() -> None:
    """Double échec GEOS → False géométrique, pas d'intent cut inventé sur exception."""
    from core.drawing_contours import _contained_in, classify_drawing_contours

    outer = box(0, 0, 20, 20)
    inner = box(5, 5, 8, 8)

    class _BrokenGeom:
        is_empty = False

        def representative_point(self):
            raise GEOSException("rep-fail")

        @property
        def centroid(self):
            raise GEOSException("centroid-fail")

    assert _contained_in(outer, _BrokenGeom()) is False  # type: ignore[arg-type]

    # Containment False → orphan, intent défaut ignore (pas cut auto)
    with patch("core.drawing_contours._contained_in", return_value=False):
        drawing = classify_drawing_contours([outer, inner])
    peers = [c for c in drawing.contours if c.id != drawing.outer_id]
    assert len(peers) == 1
    assert peers[0].role == "orphan"
    assert peers[0].intent == "ignore"


def test_build_prepare_passes_preserve_counter_holes_for_cutter() -> None:
    """Chemin topology cutter : conserve explicitement les contre-formes."""
    from core.drawing_contours import build_contour_artifacts_from_polygons

    calls: list[dict] = []

    def tracking_prepare(polygons, product_type, cleanup=0, **kwargs):
        calls.append({"product_type": product_type, "cleanup": cleanup, **kwargs})
        return list(polygons)

    with patch("image_vectorizer.prepare_polygons_for_product", side_effect=tracking_prepare):
        with patch("image_vectorizer.polygons_to_svg", return_value="<svg/>"):
            result = build_contour_artifacts_from_polygons(
                [box(0, 0, 20, 20)],
                product_type="cutter",
                cleanup=0,
                max_dimension_mm=80.0,
                source_max_px=200.0,
            )
    assert result.ok
    assert len(calls) == 1
    assert calls[0]["product_type"] == "cutter"
    assert calls[0]["cleanup"] == 0
    assert calls[0].get("preserve_counter_holes") is True


def test_build_prepare_stamp_does_not_force_preserve_counter_holes() -> None:
    """Stamp : pas de politique cutter silencieuse."""
    from core.drawing_contours import build_contour_artifacts_from_polygons

    calls: list[dict] = []

    def tracking_prepare(polygons, product_type, cleanup=0, **kwargs):
        calls.append({"product_type": product_type, **kwargs})
        return list(polygons)

    with patch("image_vectorizer.prepare_polygons_for_product", side_effect=tracking_prepare):
        with patch("image_vectorizer.polygons_to_svg", return_value="<svg/>"):
            result = build_contour_artifacts_from_polygons(
                [box(0, 0, 15, 15)],
                product_type="stamp",
                cleanup=1,
            )
    assert result.ok
    assert len(calls) == 1
    assert calls[0]["product_type"] == "stamp"
    assert "preserve_counter_holes" not in calls[0]


def test_product_geometry_prepare_bypass_does_not_call_default_prepare() -> None:
    """Hook raster/felt : pas de changement silencieux de la prepare par défaut."""
    from core.drawing_contours import build_contour_artifacts_from_polygons

    order: list[str] = []

    def enriched_prepare(polygons, product_type, cleanup):
        order.append("prepare")
        assert product_type == "cutter"
        return list(polygons)

    with patch(
        "image_vectorizer.prepare_polygons_for_product",
        side_effect=AssertionError("default prepare must not run"),
    ):
        with patch("image_vectorizer.polygons_to_svg", return_value="<svg/>"):
            result = build_contour_artifacts_from_polygons(
                [box(0, 0, 25, 25)],
                product_type="cutter",
                cleanup=0,
                product_geometry_prepare=enriched_prepare,
            )
    assert result.ok
    assert order == ["prepare"]


def test_product_geometry_prepare_called_once_then_transform() -> None:
    from core.drawing_contours import build_contour_artifacts_from_polygons

    order: list[str] = []

    def enriched_prepare(polygons, product_type, cleanup):
        order.append("prepare")
        assert product_type == "cutter"
        return list(polygons)

    def raster_transform(polygons):
        order.append("transform")
        return list(polygons), ["raster_ok"]

    with patch(
        "image_vectorizer.prepare_polygons_for_product",
        side_effect=AssertionError("default prepare must not run"),
    ):
        with patch("image_vectorizer.polygons_to_svg", return_value="<svg/>"):
            result = build_contour_artifacts_from_polygons(
                [box(0, 0, 25, 25)],
                product_type="cutter",
                cleanup=0,
                product_geometry_prepare=enriched_prepare,
                prepared_geometry_transform=raster_transform,
            )
    assert result.ok
    assert order == ["prepare", "transform"]
    assert "raster_ok" in result.drawing.diagnostics


def test_product_geometry_prepare_programming_error_propagates() -> None:
    from core.drawing_contours import build_contour_artifacts_from_polygons

    def boom_prepare(polygons, product_type, cleanup):
        raise TypeError("prepare-bug")

    with patch("image_vectorizer.polygons_to_svg", return_value="<svg/>"):
        with pytest.raises(TypeError, match="prepare-bug"):
            build_contour_artifacts_from_polygons(
                [box(0, 0, 12, 12)],
                product_type="cutter",
                cleanup=0,
                product_geometry_prepare=boom_prepare,
            )


def test_prepared_geometry_transform_programming_error_propagates() -> None:
    from core.drawing_contours import build_contour_artifacts_from_polygons

    def boom_transform(polygons):
        raise AttributeError("transform-bug")

    with patch(
        "image_vectorizer.prepare_polygons_for_product",
        side_effect=lambda polys, pt, cleanup=0, **_kwargs: list(polys),
    ):
        with patch("image_vectorizer.polygons_to_svg", return_value="<svg/>"):
            with pytest.raises(AttributeError, match="transform-bug"):
                build_contour_artifacts_from_polygons(
                    [box(0, 0, 12, 12)],
                    product_type="cutter",
                    cleanup=0,
                    prepared_geometry_transform=boom_transform,
                )
