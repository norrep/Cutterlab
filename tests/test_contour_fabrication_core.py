"""CÅ“ur fabrication 2D â€” tests purs de core.contour_fabrication."""

from __future__ import annotations

import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from unittest.mock import patch

import pytest
from shapely.affinity import translate
from shapely.geometry import GeometryCollection, MultiPolygon, Point, Polygon, box
from shapely.ops import unary_union
from shapely.validation import make_valid

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def _donut(cx: float, cy: float, outer: float = 40.0, hole: float = 12.0) -> Polygon:
    return Polygon(
        [
            (cx - outer, cy - outer),
            (cx + outer, cy - outer),
            (cx + outer, cy + outer),
            (cx - outer, cy + outer),
            (cx - outer, cy - outer),
        ],
        [
            [
                (cx - hole, cy - hole),
                (cx + hole, cy - hole),
                (cx + hole, cy + hole),
                (cx - hole, cy + hole),
                (cx - hole, cy - hole),
            ]
        ],
    )


def _hole_at(cx: float, cy: float, half: float = 10.0) -> Polygon:
    return box(cx - half, cy - half, cx + half, cy + half)


def _shell_with_holes(*holes: Polygon, pad: float = 40.0) -> Polygon:
    minx = min(h.bounds[0] for h in holes) - pad
    miny = min(h.bounds[1] for h in holes) - pad
    maxx = max(h.bounds[2] for h in holes) + pad
    maxy = max(h.bounds[3] for h in holes) + pad
    return Polygon(
        [(minx, miny), (maxx, miny), (maxx, maxy), (minx, maxy), (minx, miny)],
        [list(h.exterior.coords) for h in holes],
    )


@dataclass
class _FabContour:
    id: str
    role: str
    geometry: Polygon
    active: bool
    intent: str
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class _FabDrawing:
    contours: list[_FabContour]
    outer_id: str
    product_type: str = "cutter"

    def outer(self) -> _FabContour:
        for record in self.contours:
            if record.id == self.outer_id:
                return record
        raise KeyError(f"outer contour {self.outer_id!r} introuvable")


def _drawing_bridge(main: Polygon, peer: Polygon) -> tuple[_FabDrawing, _FabContour]:
    peer_rec = _FabContour(
        id="c-peer",
        role="orphan",
        geometry=peer,
        active=False,
        intent="cut",
        metadata={
            "kind": "path",
            "fab_role": "bridge_candidate",
            "geometricRole": "separate_component",
        },
    )
    drawing = _FabDrawing(
        contours=[
            _FabContour(
                id="c-outer",
                role="outer",
                geometry=main,
                active=True,
                intent="cut",
                metadata={
                    "kind": "outer",
                    "fab_role": "outer",
                    "geometricRole": "outer",
                },
            ),
            peer_rec,
        ],
        outer_id="c-outer",
    )
    return drawing, peer_rec


def test_should_auto_bridge_person_unit() -> None:
    from core.contour_fabrication import bridge_polygons, should_auto_bridge

    head = Point(100, 173).buffer(28)
    body = Polygon([(70, 40), (130, 40), (145, 160), (55, 160)])
    assert should_auto_bridge(body, head, significant_count=2)
    assert not should_auto_bridge(body, head, significant_count=3)
    letter_b = translate(body, xoff=120)
    assert not should_auto_bridge(body, letter_b, significant_count=2)
    result = bridge_polygons(body, head)
    assert result.accepted and result.code == "ok"
    assert result.geometry is not None
    assert float(result.geometry.area) > float(body.area)


def test_bridge_result_equals_only_a_rejects_operand_b_loss() -> None:
    from core.contour_fabrication import bridge_polygons

    a = box(0, 0, 40, 40)
    b = box(50, 0, 80, 30)
    with patch("core.contour_fabrication.unary_union", return_value=a):
        with patch.object(type(a), "intersects", return_value=True):
            result = bridge_polygons(a, b)
    assert result.accepted is False
    assert result.code == "operand_b_loss"


def test_bridge_result_equals_only_b_rejects_operand_a_loss() -> None:
    from core.contour_fabrication import bridge_polygons

    a = box(0, 0, 40, 40)
    b = box(50, 0, 80, 30)
    with patch("core.contour_fabrication.unary_union", return_value=b):
        with patch.object(type(a), "intersects", return_value=True):
            result = bridge_polygons(a, b)
    assert result.accepted is False
    assert result.code == "operand_a_loss"


def test_bridge_multipolygon_rejects_non_polygon() -> None:
    from core.contour_fabrication import bridge_polygons

    a = box(0, 0, 10, 10)
    b = box(50, 50, 60, 60)
    mp = MultiPolygon([a, b])
    with patch("core.contour_fabrication.unary_union", return_value=mp):
        with patch.object(type(a), "intersects", return_value=True):
            result = bridge_polygons(a, b)
    assert result.accepted is False
    assert result.code == "non_polygon_result"


def test_bridge_geometry_collection_rejects() -> None:
    from core.contour_fabrication import bridge_polygons

    a = box(0, 0, 10, 10)
    b = box(20, 0, 30, 10)
    gc = GeometryCollection([a, b])
    with patch("core.contour_fabrication.unary_union", return_value=gc):
        with patch.object(type(a), "intersects", return_value=True):
            result = bridge_polygons(a, b)
    assert result.accepted is False
    assert result.code == "non_polygon_result"


def test_bridge_empty_rejects() -> None:
    from core.contour_fabrication import bridge_polygons

    a = box(0, 0, 10, 10)
    b = box(20, 0, 30, 10)
    with patch("core.contour_fabrication.unary_union", return_value=Polygon()):
        with patch.object(type(a), "intersects", return_value=True):
            result = bridge_polygons(a, b)
    assert result.accepted is False
    assert result.code == "empty_result"


def test_bridge_invalid_unrepairable_rejects() -> None:
    from core.contour_fabrication import bridge_polygons

    a = box(0, 0, 10, 10)
    b = box(5, 0, 15, 10)
    invalid = Polygon([(0, 0), (10, 10), (10, 0), (0, 10), (0, 0)])
    assert not invalid.is_valid
    with patch("core.contour_fabrication.unary_union", return_value=invalid):
        with patch.object(type(a), "intersects", return_value=True):
            with patch.object(
                type(invalid),
                "buffer",
                return_value=MultiPolygon([box(0, 0, 1, 1), box(2, 2, 3, 3)]),
            ):
                result = bridge_polygons(a, b)
    assert result.accepted is False
    assert result.code in ("non_polygon_result", "invalid_result")


def test_bridge_nominal_preserves_both_operands() -> None:
    from core.contour_fabrication import (
        BRIDGE_OPERAND_COVERAGE_MIN,
        _operand_coverage_ratio,
        bridge_polygons,
    )

    a = box(0, 0, 40, 40)
    b = box(50, 10, 80, 30)
    result = bridge_polygons(a, b)
    assert result.accepted and result.code == "ok"
    assert result.geometry is not None
    assert result.coverage_a is not None and result.coverage_b is not None
    assert result.coverage_a >= BRIDGE_OPERAND_COVERAGE_MIN
    assert result.coverage_b >= BRIDGE_OPERAND_COVERAGE_MIN
    assert _operand_coverage_ratio(result.geometry, a) == pytest.approx(
        result.coverage_a, abs=1e-12
    )
    assert _operand_coverage_ratio(result.geometry, b) == pytest.approx(
        result.coverage_b, abs=1e-12
    )


def test_bridge_geos_error_returns_rejected() -> None:
    from core.contour_fabrication import GEOM_ERRORS, bridge_polygons

    a = box(0, 0, 10, 10)
    b = box(20, 0, 30, 10)
    geos_exc = GEOM_ERRORS[0] if isinstance(GEOM_ERRORS, tuple) else GEOM_ERRORS
    with patch(
        "core.contour_fabrication.unary_union",
        side_effect=geos_exc("geos boom"),
    ):
        with patch.object(type(a), "intersects", return_value=True):
            result = bridge_polygons(a, b)
    assert result.accepted is False
    assert result.code == "geos_error"


def test_bridge_programming_error_propagates() -> None:
    from core.contour_fabrication import bridge_polygons

    a = box(0, 0, 10, 10)
    b = box(20, 0, 30, 10)
    with patch(
        "core.contour_fabrication.unary_union",
        side_effect=TypeError("boom"),
    ):
        with patch.object(type(a), "intersects", return_value=True):
            with pytest.raises(TypeError, match="boom"):
                bridge_polygons(a, b)


def test_bridge_attribute_error_propagates() -> None:
    from core.contour_fabrication import bridge_polygons

    a = box(0, 0, 10, 10)
    b = box(20, 0, 30, 10)
    with patch(
        "core.contour_fabrication.unary_union",
        side_effect=AttributeError("missing"),
    ):
        with patch.object(type(a), "intersects", return_value=True):
            with pytest.raises(AttributeError, match="missing"):
                bridge_polygons(a, b)


def test_bridge_both_holes_preserved_accepted() -> None:
    from core.contour_fabrication import (
        active_holes_preserved,
        bridge_polygons,
        extract_active_holes,
        preserve_usable_holes,
    )

    main = _shell_with_holes(_hole_at(0, 0, 10), pad=35)
    peer = _shell_with_holes(_hole_at(90, 0, 8), pad=25)
    expected = extract_active_holes(main) + extract_active_holes(peer)
    result = bridge_polygons(main, peer)
    assert result.accepted
    merged = preserve_usable_holes(result.geometry)
    assert active_holes_preserved(expected, merged)


def test_active_holes_main_with_hole_component_solid() -> None:
    from core.contour_fabrication import (
        active_holes_preserved,
        bridge_polygons,
        extract_active_holes,
        preserve_usable_holes,
    )

    main = _donut(0, 0, outer=50, hole=14)
    peer = box(70, -20, 110, 20)
    expected = extract_active_holes(main) + extract_active_holes(peer)
    result = bridge_polygons(main, peer)
    assert result.accepted
    merged = preserve_usable_holes(result.geometry)
    assert active_holes_preserved(expected, merged)


def test_active_holes_main_solid_component_with_hole() -> None:
    from core.contour_fabrication import (
        active_holes_preserved,
        bridge_polygons,
        extract_active_holes,
        preserve_usable_holes,
    )

    main = box(-50, -30, 50, 30)
    peer = _donut(90, 0, outer=25, hole=8)
    expected = extract_active_holes(main) + extract_active_holes(peer)
    result = bridge_polygons(main, peer)
    assert result.accepted
    merged = preserve_usable_holes(result.geometry)
    assert active_holes_preserved(expected, merged)


def test_active_holes_both_operands_have_holes() -> None:
    from core.contour_fabrication import (
        active_holes_preserved,
        bridge_polygons,
        extract_active_holes,
        preserve_usable_holes,
    )

    main = _donut(0, 0, outer=45, hole=12)
    peer = _donut(100, 0, outer=30, hole=9)
    expected = extract_active_holes(main) + extract_active_holes(peer)
    result = bridge_polygons(main, peer)
    assert result.accepted
    merged = preserve_usable_holes(result.geometry)
    assert active_holes_preserved(expected, merged)


def test_bridge_without_hole_loss_accepted() -> None:
    from core.contour_fabrication import (
        active_holes_preserved,
        bridge_polygons,
        extract_active_holes,
        preserve_usable_holes,
    )

    a = box(0, 0, 40, 40)
    b = box(50, 10, 80, 30)
    expected = extract_active_holes(a) + extract_active_holes(b)
    result = bridge_polygons(a, b)
    assert result.accepted
    merged = preserve_usable_holes(result.geometry)
    assert active_holes_preserved(expected, merged)


def test_assemble_bridge_losing_secondary_falls_back_multipart() -> None:
    import core.contour_fabrication as cf
    from core.contour_fabrication import (
        BridgeGeometryResult,
        assemble_cutter_fabrication_geometries,
    )

    drawing, peer_rec = _drawing_bridge(box(0, 0, 40, 40), box(50, 10, 80, 30))
    with patch.object(
        cf,
        "bridge_polygons",
        return_value=BridgeGeometryResult(None, False, "operand_b_loss"),
    ):
        geoms, diags = assemble_cutter_fabrication_geometries(drawing)
    assert any("operand_b_loss" in d for d in diags)
    assert len(geoms) == 2
    assert peer_rec.metadata["fab_role"] == "peer_silhouette"
    assert peer_rec.active is True


def test_bridge_losing_peer_hole_falls_back_multipart() -> None:
    import core.contour_fabrication as cf
    from core.contour_fabrication import (
        BridgeGeometryResult,
        assemble_cutter_fabrication_geometries,
    )

    main = _shell_with_holes(_hole_at(0, 0, 10), pad=35)
    peer = _shell_with_holes(_hole_at(95, 0, 8), pad=25)
    drawing, peer_rec = _drawing_bridge(main, peer)

    def _keep_main_hole_only(a, b, **_k):
        holes_a = [list(r.coords) for r in a.interiors]
        united = a.union(b)
        if united.geom_type == "MultiPolygon":
            united = max(united.geoms, key=lambda g: g.area)
        geom = Polygon(united.exterior.coords, holes_a)
        return BridgeGeometryResult(geometry=geom, accepted=True, code="ok")

    with patch.object(cf, "bridge_polygons", side_effect=_keep_main_hole_only):
        geoms, diags = assemble_cutter_fabrication_geometries(drawing)
    assert any("active_hole_loss" in d for d in diags)
    assert len(geoms) == 2
    assert peer_rec.metadata["fab_role"] == "peer_silhouette"


def test_bridge_simulated_hole_loss_falls_back_to_multipart() -> None:
    import core.contour_fabrication as cf
    from core.contour_fabrication import (
        BridgeGeometryResult,
        assemble_cutter_fabrication_geometries,
    )

    drawing, peer_rec = _drawing_bridge(
        _donut(0, 0, outer=50, hole=12),
        _donut(110, 0, outer=28, hole=8),
    )

    def _strip_holes(a, b, **_k):
        united = unary_union([a, b])
        if united.geom_type == "MultiPolygon":
            united = max(united.geoms, key=lambda g: g.area)
        return BridgeGeometryResult(
            geometry=Polygon(united.exterior.coords), accepted=True, code="ok"
        )

    with patch.object(cf, "bridge_polygons", side_effect=_strip_holes):
        geoms, diags = assemble_cutter_fabrication_geometries(drawing)
    assert any("active_hole_loss" in d for d in diags)
    assert len(geoms) == 2
    assert peer_rec.metadata["fab_role"] == "peer_silhouette"


def test_assemble_valid_bridge_integrates_secondary() -> None:
    from core.contour_fabrication import assemble_cutter_fabrication_geometries

    drawing, peer_rec = _drawing_bridge(box(0, 0, 40, 40), box(48, 10, 80, 30))
    geoms, diags = assemble_cutter_fabrication_geometries(drawing)
    assert len(geoms) == 1
    assert peer_rec.metadata["fab_role"] == "bridged_into_silhouette"
    assert peer_rec.active is False
    assert any("silhouette_bridge" in d for d in diags)


def test_assemble_no_duplication_bridged_and_peer() -> None:
    from core.contour_fabrication import assemble_cutter_fabrication_geometries

    drawing, peer_rec = _drawing_bridge(box(0, 0, 40, 40), box(48, 10, 80, 30))
    geoms, _ = assemble_cutter_fabrication_geometries(drawing)
    assert peer_rec.metadata["fab_role"] == "bridged_into_silhouette"
    assert len(geoms) == 1


def test_orphan_active_without_fab_role_raises() -> None:
    from core.contour_fabrication import (
        FabricationStateError,
        assemble_cutter_fabrication_geometries,
    )

    drawing = _FabDrawing(
        contours=[
            _FabContour(
                id="c-outer",
                role="outer",
                geometry=box(0, 0, 50, 50),
                active=True,
                intent="cut",
                metadata={"kind": "outer", "fab_role": "outer", "geometricRole": "outer"},
            ),
            _FabContour(
                id="c-orphan",
                role="orphan",
                geometry=box(70, 0, 100, 30),
                active=True,
                intent="cut",
                metadata={"kind": "path", "geometricRole": "separate_component"},
            ),
        ],
        outer_id="c-outer",
    )
    with pytest.raises(FabricationStateError) as excinfo:
        assemble_cutter_fabrication_geometries(drawing)
    assert excinfo.value.code == "missing_fab_role"
    assert excinfo.value.contour_id == "c-orphan"


def test_orphan_inactive_without_fab_role_raises() -> None:
    from core.contour_fabrication import (
        FabricationStateError,
        assemble_cutter_fabrication_geometries,
    )

    drawing = _FabDrawing(
        contours=[
            _FabContour(
                id="c-outer",
                role="outer",
                geometry=box(0, 0, 50, 50),
                active=True,
                intent="cut",
                metadata={"kind": "outer", "fab_role": "outer", "geometricRole": "outer"},
            ),
            _FabContour(
                id="c-orphan",
                role="orphan",
                geometry=box(70, 0, 100, 30),
                active=False,
                intent="ignore",
                metadata={"kind": "path", "geometricRole": "separate_component"},
            ),
        ],
        outer_id="c-outer",
    )
    with pytest.raises(FabricationStateError) as excinfo:
        assemble_cutter_fabrication_geometries(drawing)
    assert excinfo.value.code == "missing_fab_role"


def test_explicit_peer_preserved() -> None:
    from core.contour_fabrication import assemble_cutter_fabrication_geometries

    drawing = _FabDrawing(
        contours=[
            _FabContour(
                id="c-outer",
                role="outer",
                geometry=box(0, 0, 50, 50),
                active=True,
                intent="cut",
                metadata={"kind": "outer", "fab_role": "outer", "geometricRole": "outer"},
            ),
            _FabContour(
                id="c-peer",
                role="orphan",
                geometry=box(70, 0, 100, 30),
                active=True,
                intent="cut",
                metadata={
                    "kind": "path",
                    "fab_role": "peer_silhouette",
                    "geometricRole": "separate_component",
                },
            ),
        ],
        outer_id="c-outer",
    )
    geoms, diags = assemble_cutter_fabrication_geometries(drawing)
    assert len(geoms) == 2
    assert any("multi_part_drawing" in d for d in diags)


def test_explicit_ignored_skipped() -> None:
    from core.contour_fabrication import assemble_cutter_fabrication_geometries

    drawing = _FabDrawing(
        contours=[
            _FabContour(
                id="c-outer",
                role="outer",
                geometry=box(0, 0, 50, 50),
                active=True,
                intent="cut",
                metadata={"kind": "outer", "fab_role": "outer", "geometricRole": "outer"},
            ),
            _FabContour(
                id="c-ign",
                role="orphan",
                geometry=box(70, 0, 100, 30),
                active=False,
                intent="ignore",
                metadata={
                    "kind": "path",
                    "fab_role": "component_ignored_by_user",
                    "geometricRole": "separate_component",
                },
            ),
        ],
        outer_id="c-outer",
    )
    geoms, _ = assemble_cutter_fabrication_geometries(drawing)
    assert len(geoms) == 1


def test_explicit_bridge_candidate_processed() -> None:
    from core.contour_fabrication import assemble_cutter_fabrication_geometries

    drawing, peer_rec = _drawing_bridge(box(0, 0, 40, 40), box(48, 10, 80, 30))
    geoms, diags = assemble_cutter_fabrication_geometries(drawing)
    assert peer_rec.metadata["fab_role"] == "bridged_into_silhouette"
    assert len(geoms) == 1
    assert any("silhouette_bridge" in d for d in diags)


def test_motif_two_polygons_multipart() -> None:
    from core.contour_fabrication import resolve_cutter_geometry_from_motif

    resolved = resolve_cutter_geometry_from_motif(
        [box(0, 0, 10, 10), box(20, 0, 30, 10)]
    )
    assert resolved.mode == "multipart"
    assert len(resolved.main.geoms) == 2


def test_motif_rejects_none_indexed() -> None:
    from core.contour_fabrication import resolve_cutter_geometry_from_motif

    with pytest.raises(ValueError, match=r"polygon\[1\].*None"):
        resolve_cutter_geometry_from_motif([box(0, 0, 10, 10), None])


def test_motif_rejects_empty_indexed() -> None:
    from core.contour_fabrication import resolve_cutter_geometry_from_motif

    with pytest.raises(ValueError, match=r"polygon\[0\].*vide"):
        resolve_cutter_geometry_from_motif([Polygon(), box(0, 0, 10, 10)])


def test_motif_invalid_repaired_to_polygon_accepted() -> None:
    from core.contour_fabrication import resolve_cutter_geometry_from_motif

    invalid = Polygon([(0, 0), (10, 10), (10, 0), (0, 10), (0, 0)])
    repaired = make_valid(invalid)
    if repaired.geom_type == "Polygon":
        resolved = resolve_cutter_geometry_from_motif([invalid, box(20, 0, 30, 10)])
        assert len(resolved.main.geoms) == 2
        return
    forced = box(0, 0, 5, 5)
    with patch("core.contour_fabrication.make_valid", return_value=forced):
        resolved = resolve_cutter_geometry_from_motif([invalid, box(20, 0, 30, 10)])
    assert len(resolved.main.geoms) == 2


def test_motif_repaired_multipolygon_rejected() -> None:
    from core.contour_fabrication import resolve_cutter_geometry_from_motif

    invalid = Polygon([(0, 0), (10, 10), (10, 0), (0, 10), (0, 0)])
    repaired = make_valid(invalid)
    if repaired.geom_type != "MultiPolygon":
        repaired = MultiPolygon([box(0, 0, 5, 5), box(10, 10, 15, 15)])
        with patch("core.contour_fabrication.make_valid", return_value=repaired):
            with pytest.raises(ValueError, match=r"polygon\[0\].*MultiPolygon"):
                resolve_cutter_geometry_from_motif([invalid])
        return
    with pytest.raises(ValueError, match=r"polygon\[0\].*MultiPolygon"):
        resolve_cutter_geometry_from_motif([invalid])


def test_motif_cardinality_preserved() -> None:
    from core.contour_fabrication import resolve_cutter_geometry_from_motif

    polys = [box(0, 0, 10, 10), box(20, 0, 30, 10), box(40, 0, 50, 10)]
    resolved = resolve_cutter_geometry_from_motif(polys)
    assert len(resolved.main.geoms) == 3


def test_legacy_still_filters_none_empty() -> None:
    from core.contour_fabrication import load_legacy_cutter_geometry

    resolved = load_legacy_cutter_geometry(
        [box(0, 0, 10, 10), None, Polygon(), box(20, 0, 25, 5)]
    )
    assert resolved.semantics == "legacy_svg"
    assert resolved.mode == "single"
    assert len(resolved.functional_islands) == 1


def test_preserve_usable_holes_rejects_repair_losing_kept_hole() -> None:
    from core.contour_fabrication import HolePreservationError, preserve_usable_holes

    poly = _donut(0, 0, outer=40, hole=12)
    solid = Polygon(poly.exterior.coords)
    real_Poly = Polygon

    class _InvalidProxy:
        geom_type = "Polygon"
        is_empty = False
        exterior = poly.exterior
        interiors = poly.interiors
        area = poly.area

        @property
        def is_valid(self):
            return False

        def buffer(self, *_a, **_k):
            return solid

    def _selective_poly(*args, **kwargs):
        p = real_Poly(*args, **kwargs)
        if len(args) >= 2 and args[1]:
            return _InvalidProxy()
        return p

    with patch("core.contour_fabrication.Polygon", side_effect=_selective_poly):
        with pytest.raises(HolePreservationError) as excinfo:
            preserve_usable_holes(poly)
    assert excinfo.value.code in (
        "kept_hole_loss",
        "kept_hole_repair_empty",
        "kept_hole_repair_non_polygon",
        "kept_hole_invalid",
    )


def test_preserve_usable_holes_accepts_valid_kept() -> None:
    from core.contour_fabrication import preserve_usable_holes

    poly = _donut(0, 0, outer=40, hole=12)
    out = preserve_usable_holes(poly)
    assert isinstance(out, Polygon)
    assert len(out.interiors) == 1


def test_public_helpers_exported() -> None:
    from core import contour_fabrication as cf

    assert callable(cf.characteristic_size)
    assert callable(cf.orphan_in_outer_hole)
    assert cf._characteristic_size is cf.characteristic_size
    assert cf._orphan_in_outer_hole is cf.orphan_in_outer_hole
    assert cf.characteristic_size(box(0, 0, 4, 4)) == pytest.approx(4.0)
    outer = _donut(0, 0, outer=40, hole=12)
    orphan = box(-5, -5, 5, 5)
    assert cf.orphan_in_outer_hole(orphan, outer) is True


# ---------------------------------------------------------------------------
# Seuil 0.999 â€” couvertures mesurÃ©es (gÃ©omÃ©tries / mocks rÃ©els)
# ---------------------------------------------------------------------------


def test_bridge_9995_coverage_accepted() -> None:
    """Couverture rÃ©elle â‰ˆ 0.9995 â‰¥ 0.999 â†’ acceptÃ©."""
    from core.contour_fabrication import (
        BRIDGE_OPERAND_COVERAGE_MIN,
        _operand_coverage_ratio,
        bridge_polygons,
    )

    a = box(0, 0, 100, 100)  # area 10000
    b = box(10, 10, 20, 20)  # fully covered by candidate
    # Manque 0.05Ã—100 = 5 â†’ coverage_a = 9995/10000 = 0.9995
    candidate = box(0, 0, 99.95, 100)
    cov_a = _operand_coverage_ratio(candidate, a)
    cov_b = _operand_coverage_ratio(candidate, b)
    assert cov_a == pytest.approx(0.9995, abs=1e-9)
    assert cov_b == pytest.approx(1.0, abs=1e-9)
    assert cov_a >= BRIDGE_OPERAND_COVERAGE_MIN

    with patch("core.contour_fabrication.unary_union", return_value=candidate):
        with patch.object(type(a), "intersects", return_value=True):
            result = bridge_polygons(a, b)
    assert result.accepted is True
    assert result.code == "ok"
    assert result.coverage_a == pytest.approx(0.9995, abs=1e-9)
    assert result.coverage_b == pytest.approx(1.0, abs=1e-9)


def test_bridge_998_coverage_rejected() -> None:
    """Couverture rÃ©elle â‰ˆ 0.998 < 0.999 â†’ operand_a_loss."""
    from core.contour_fabrication import (
        BRIDGE_OPERAND_COVERAGE_MIN,
        _operand_coverage_ratio,
        bridge_polygons,
    )

    a = box(0, 0, 100, 100)
    b = box(10, 10, 20, 20)
    candidate = box(0, 0, 99.8, 100)  # 9980/10000 = 0.998
    cov_a = _operand_coverage_ratio(candidate, a)
    assert cov_a == pytest.approx(0.998, abs=1e-9)
    assert cov_a < BRIDGE_OPERAND_COVERAGE_MIN

    with patch("core.contour_fabrication.unary_union", return_value=candidate):
        with patch.object(type(a), "intersects", return_value=True):
            result = bridge_polygons(a, b)
    assert result.accepted is False
    assert result.code == "operand_a_loss"
    assert result.coverage_a == pytest.approx(0.998, abs=1e-9)
    assert result.coverage_b == pytest.approx(1.0, abs=1e-9)


def test_bridge_96_percent_coverage_rejected() -> None:
    """0.96 passait l'ancien seuil 0.95 â€” rejetÃ© avec 0.999."""
    from core.contour_fabrication import (
        BRIDGE_OPERAND_COVERAGE_MIN,
        _operand_coverage_ratio,
        bridge_polygons,
    )

    a = box(0, 0, 100, 100)
    b = box(10, 10, 20, 20)
    candidate = box(0, 0, 96, 100)  # 9600/10000 = 0.96
    cov_a = _operand_coverage_ratio(candidate, a)
    assert cov_a == pytest.approx(0.96, abs=1e-9)
    assert cov_a < BRIDGE_OPERAND_COVERAGE_MIN
    assert cov_a >= 0.95  # aurait passÃ© l'ancien seuil

    with patch("core.contour_fabrication.unary_union", return_value=candidate):
        with patch.object(type(a), "intersects", return_value=True):
            result = bridge_polygons(a, b)
    assert result.accepted is False
    assert result.code == "operand_a_loss"
    assert result.coverage_a == pytest.approx(0.96, abs=1e-9)


def test_bridge_thin_appendage_loss_rejected() -> None:
    """Perte d'un appendice mince â†’ couverture < 0.999."""
    from core.contour_fabrication import (
        BRIDGE_OPERAND_COVERAGE_MIN,
        _operand_coverage_ratio,
        bridge_polygons,
    )
    from shapely.ops import unary_union as shapely_union

    body = box(0, 0, 100, 100)
    appendage = box(100, 0, 111, 1)  # area 11
    a = shapely_union([body, appendage])
    assert a.geom_type == "Polygon"
    b = box(20, 20, 30, 30)
    candidate = body  # sans appendice
    cov_a = _operand_coverage_ratio(candidate, a)
    assert cov_a == pytest.approx(10000.0 / 10011.0, abs=1e-9)
    assert cov_a < BRIDGE_OPERAND_COVERAGE_MIN

    with patch("core.contour_fabrication.unary_union", return_value=candidate):
        with patch.object(type(a), "intersects", return_value=True):
            result = bridge_polygons(a, b)
    assert result.accepted is False
    assert result.code == "operand_a_loss"
    assert result.coverage_a == pytest.approx(cov_a, abs=1e-12)
    assert result.coverage_b == pytest.approx(1.0, abs=1e-9)


def test_bridge_nominal_reports_coverages() -> None:
    from core.contour_fabrication import BRIDGE_OPERAND_COVERAGE_MIN, bridge_polygons

    a = box(0, 0, 40, 40)
    b = box(50, 10, 80, 30)
    result = bridge_polygons(a, b)
    assert result.accepted
    assert result.coverage_a is not None
    assert result.coverage_b is not None
    assert result.coverage_a >= BRIDGE_OPERAND_COVERAGE_MIN
    assert result.coverage_b >= BRIDGE_OPERAND_COVERAGE_MIN


def test_bridge_fallback_diagnostic_reports_coverages() -> None:
    import core.contour_fabrication as cf
    from core.contour_fabrication import (
        BridgeGeometryResult,
        assemble_cutter_fabrication_geometries,
    )

    drawing, peer_rec = _drawing_bridge(box(0, 0, 40, 40), box(50, 10, 80, 30))
    with patch.object(
        cf,
        "bridge_polygons",
        return_value=BridgeGeometryResult(
            geometry=None,
            accepted=False,
            code="operand_b_loss",
            coverage_a=1.0,
            coverage_b=0.42,
        ),
    ):
        _geoms, diags = assemble_cutter_fabrication_geometries(drawing)
    abort = next(d for d in diags if "bridge_confirmed_aborted" in d)
    assert "coverage_a=1.000000" in abort
    assert "coverage_b=0.420000" in abort
    assert peer_rec.metadata["fab_role"] == "peer_silhouette"


def test_bridge_unmeasurable_failures_have_none_coverages() -> None:
    from core.contour_fabrication import GEOM_ERRORS, bridge_polygons

    a = box(0, 0, 10, 10)
    b = box(20, 0, 30, 10)

    with patch("core.contour_fabrication.unary_union", return_value=Polygon()):
        with patch.object(type(a), "intersects", return_value=True):
            empty = bridge_polygons(a, b)
    assert empty.code == "empty_result"
    assert empty.coverage_a is None and empty.coverage_b is None

    with patch(
        "core.contour_fabrication.unary_union",
        return_value=MultiPolygon([a, b]),
    ):
        with patch.object(type(a), "intersects", return_value=True):
            multi = bridge_polygons(a, b)
    assert multi.code == "non_polygon_result"
    assert multi.coverage_a is None and multi.coverage_b is None

    geos_exc = GEOM_ERRORS[0] if isinstance(GEOM_ERRORS, tuple) else GEOM_ERRORS
    with patch(
        "core.contour_fabrication.unary_union",
        side_effect=geos_exc("geos boom"),
    ):
        with patch.object(type(a), "intersects", return_value=True):
            geos = bridge_polygons(a, b)
    assert geos.code == "geos_error"
    assert geos.coverage_a is None and geos.coverage_b is None


# ---------------------------------------------------------------------------
# Assemblage par ownerComponentId
# ---------------------------------------------------------------------------


def _interior_rec(
    cid: str,
    geom: Polygon,
    *,
    owner: str,
    active: bool = True,
) -> _FabContour:
    return _FabContour(
        id=cid,
        role="secondary",
        geometry=geom,
        active=active,
        intent="cut" if active else "ignore",
        metadata={
            "kind": "interior",
            "geometricRole": "interior",
            "fab_role": "interior_usable" if active else "interior_ignored",
            "ownerComponentId": owner,
        },
    )


def test_assemble_outer_and_peer_keep_own_holes() -> None:
    from core.contour_fabrication import assemble_cutter_fabrication_geometries
    from core.hole_matching import interiors_as_polygons, match_holes_one_to_one

    outer_shell = box(0, 0, 80, 80)
    peer_shell = box(100, 0, 160, 60)
    hole_outer = box(20, 20, 40, 40)
    hole_peer = box(115, 15, 135, 35)
    drawing = _FabDrawing(
        contours=[
            _FabContour(
                id="c-outer",
                role="outer",
                geometry=Polygon(
                    outer_shell.exterior.coords, [list(hole_outer.exterior.coords)]
                ),
                active=True,
                intent="cut",
                metadata={
                    "kind": "outer",
                    "fab_role": "outer",
                    "geometricRole": "outer",
                },
            ),
            _FabContour(
                id="c-peer",
                role="orphan",
                geometry=Polygon(
                    peer_shell.exterior.coords, [list(hole_peer.exterior.coords)]
                ),
                active=True,
                intent="cut",
                metadata={
                    "kind": "path",
                    "fab_role": "peer_silhouette",
                    "geometricRole": "separate_component",
                },
            ),
            _interior_rec("c-hole-o", hole_outer, owner="c-outer"),
            _interior_rec("c-hole-p", hole_peer, owner="c-peer"),
        ],
        outer_id="c-outer",
    )
    geoms, _ = assemble_cutter_fabrication_geometries(drawing)
    assert len(geoms) == 2
    assert match_holes_one_to_one(interiors_as_polygons(geoms[0]), [hole_outer])
    assert match_holes_one_to_one(interiors_as_polygons(geoms[1]), [hole_peer])
    assert not match_holes_one_to_one(interiors_as_polygons(geoms[0]), [hole_peer])


def test_assemble_two_peers_distinct_holes() -> None:
    from core.contour_fabrication import assemble_cutter_fabrication_geometries
    from core.hole_matching import interiors_as_polygons, match_holes_one_to_one

    hole_a = box(10, 10, 25, 25)
    hole_b = box(85, 10, 100, 25)
    drawing = _FabDrawing(
        contours=[
            _FabContour(
                id="c-outer",
                role="outer",
                geometry=box(0, 0, 50, 50),
                active=True,
                intent="cut",
                metadata={
                    "kind": "outer",
                    "fab_role": "outer",
                    "geometricRole": "outer",
                },
            ),
            _FabContour(
                id="c-peer",
                role="orphan",
                geometry=box(70, 0, 120, 50),
                active=True,
                intent="cut",
                metadata={
                    "kind": "path",
                    "fab_role": "peer_silhouette",
                    "geometricRole": "separate_component",
                },
            ),
            _interior_rec("c-hole-a", hole_a, owner="c-outer"),
            _interior_rec("c-hole-b", hole_b, owner="c-peer"),
        ],
        outer_id="c-outer",
    )
    geoms, _ = assemble_cutter_fabrication_geometries(drawing)
    assert len(geoms) == 2
    assert match_holes_one_to_one(interiors_as_polygons(geoms[0]), [hole_a])
    assert match_holes_one_to_one(interiors_as_polygons(geoms[1]), [hole_b])


def test_assemble_ignored_peer_blocks_active_owned_hole() -> None:
    from core.contour_fabrication import (
        FabricationStateError,
        assemble_cutter_fabrication_geometries,
    )

    hole_peer = box(115, 15, 135, 35)
    drawing = _FabDrawing(
        contours=[
            _FabContour(
                id="c-outer",
                role="outer",
                geometry=box(0, 0, 80, 80),
                active=True,
                intent="cut",
                metadata={
                    "kind": "outer",
                    "fab_role": "outer",
                    "geometricRole": "outer",
                },
            ),
            _FabContour(
                id="c-peer",
                role="orphan",
                geometry=box(100, 0, 160, 60),
                active=False,
                intent="ignore",
                metadata={
                    "kind": "path",
                    "fab_role": "component_ignored_by_user",
                    "geometricRole": "separate_component",
                },
            ),
            _interior_rec("c-hole-p", hole_peer, owner="c-peer", active=True),
        ],
        outer_id="c-outer",
    )
    with pytest.raises(FabricationStateError) as excinfo:
        assemble_cutter_fabrication_geometries(drawing)
    assert excinfo.value.code == "topology_interior_owner_not_kept"


def test_assemble_active_hole_without_owner_refused() -> None:
    from core.contour_fabrication import (
        FabricationStateError,
        assemble_cutter_fabrication_geometries,
    )

    hole = box(20, 20, 40, 40)
    drawing = _FabDrawing(
        contours=[
            _FabContour(
                id="c-outer",
                role="outer",
                geometry=box(0, 0, 80, 80),
                active=True,
                intent="cut",
                metadata={
                    "kind": "outer",
                    "fab_role": "outer",
                    "geometricRole": "outer",
                },
            ),
            _FabContour(
                id="c-hole",
                role="secondary",
                geometry=hole,
                active=True,
                intent="cut",
                metadata={
                    "kind": "interior",
                    "geometricRole": "interior",
                    "fab_role": "interior_usable",
                },
            ),
        ],
        outer_id="c-outer",
    )
    with pytest.raises(FabricationStateError) as excinfo:
        assemble_cutter_fabrication_geometries(drawing)
    assert excinfo.value.code == "topology_interior_owner_missing"
    assert excinfo.value.contour_id == "c-hole"


def test_assemble_multipart_holes_stay_on_owner_blades() -> None:
    from core.contour_fabrication import assemble_cutter_fabrication_geometries
    from core.hole_matching import interiors_as_polygons, match_holes_one_to_one

    hole_o = box(15, 15, 30, 30)
    hole_p = box(95, 15, 110, 30)
    drawing = _FabDrawing(
        contours=[
            _FabContour(
                id="c-outer",
                role="outer",
                geometry=box(0, 0, 60, 60),
                active=True,
                intent="cut",
                metadata={
                    "kind": "outer",
                    "fab_role": "outer",
                    "geometricRole": "outer",
                },
            ),
            _FabContour(
                id="c-peer",
                role="orphan",
                geometry=box(80, 0, 140, 50),
                active=True,
                intent="cut",
                metadata={
                    "kind": "path",
                    "fab_role": "peer_silhouette",
                    "geometricRole": "separate_component",
                },
            ),
            _interior_rec("h-o", hole_o, owner="c-outer"),
            _interior_rec("h-p", hole_p, owner="c-peer"),
        ],
        outer_id="c-outer",
    )
    geoms, diags = assemble_cutter_fabrication_geometries(drawing)
    assert len(geoms) == 2
    assert any("multi_part_drawing" in d for d in diags)
    assert match_holes_one_to_one(interiors_as_polygons(geoms[0]), [hole_o])
    assert match_holes_one_to_one(interiors_as_polygons(geoms[1]), [hole_p])


def test_assemble_bridge_preserves_holes_of_both_operands() -> None:
    from core.contour_fabrication import (
        active_holes_preserved,
        assemble_cutter_fabrication_geometries,
    )
    from core.hole_matching import interiors_as_polygons

    hole_o = box(10, 10, 25, 25)
    hole_p = box(70, 15, 85, 30)
    drawing = _FabDrawing(
        contours=[
            _FabContour(
                id="c-outer",
                role="outer",
                geometry=box(0, 0, 50, 50),
                active=True,
                intent="cut",
                metadata={
                    "kind": "outer",
                    "fab_role": "outer",
                    "geometricRole": "outer",
                },
            ),
            _FabContour(
                id="c-peer",
                role="orphan",
                geometry=box(58, 10, 100, 40),
                active=False,
                intent="cut",
                metadata={
                    "kind": "path",
                    "fab_role": "bridge_candidate",
                    "geometricRole": "separate_component",
                },
            ),
            _interior_rec("h-o", hole_o, owner="c-outer"),
            _interior_rec("h-p", hole_p, owner="c-peer"),
        ],
        outer_id="c-outer",
    )
    geoms, diags = assemble_cutter_fabrication_geometries(drawing)
    assert len(geoms) == 1
    assert any("silhouette_bridge" in d for d in diags)
    assert active_holes_preserved([hole_o, hole_p], geoms[0])
    assert len(interiors_as_polygons(geoms[0])) == 2


def test_assemble_bridge_reject_multipart_without_hole_migration() -> None:
    import core.contour_fabrication as cf
    from core.contour_fabrication import (
        BridgeGeometryResult,
        assemble_cutter_fabrication_geometries,
    )
    from core.hole_matching import interiors_as_polygons, match_holes_one_to_one

    hole_o = box(10, 10, 25, 25)
    hole_p = box(70, 15, 85, 30)
    drawing = _FabDrawing(
        contours=[
            _FabContour(
                id="c-outer",
                role="outer",
                geometry=box(0, 0, 50, 50),
                active=True,
                intent="cut",
                metadata={
                    "kind": "outer",
                    "fab_role": "outer",
                    "geometricRole": "outer",
                },
            ),
            _FabContour(
                id="c-peer",
                role="orphan",
                geometry=box(58, 10, 100, 40),
                active=False,
                intent="cut",
                metadata={
                    "kind": "path",
                    "fab_role": "bridge_candidate",
                    "geometricRole": "separate_component",
                },
            ),
            _interior_rec("h-o", hole_o, owner="c-outer"),
            _interior_rec("h-p", hole_p, owner="c-peer"),
        ],
        outer_id="c-outer",
    )
    with patch.object(
        cf,
        "bridge_polygons",
        return_value=BridgeGeometryResult(None, False, "operand_b_loss"),
    ):
        geoms, diags = assemble_cutter_fabrication_geometries(drawing)
    assert len(geoms) == 2
    assert any("operand_b_loss" in d for d in diags)
    assert match_holes_one_to_one(interiors_as_polygons(geoms[0]), [hole_o])
    assert match_holes_one_to_one(interiors_as_polygons(geoms[1]), [hole_p])


def test_assemble_owner_holes_order_independent() -> None:
    from core.contour_fabrication import assemble_cutter_fabrication_geometries
    from core.hole_matching import interiors_as_polygons, match_holes_one_to_one

    hole_o = box(15, 15, 30, 30)
    hole_p = box(95, 15, 110, 30)
    base = [
        _FabContour(
            id="c-outer",
            role="outer",
            geometry=box(0, 0, 60, 60),
            active=True,
            intent="cut",
            metadata={"kind": "outer", "fab_role": "outer", "geometricRole": "outer"},
        ),
        _FabContour(
            id="c-peer",
            role="orphan",
            geometry=box(80, 0, 140, 50),
            active=True,
            intent="cut",
            metadata={
                "kind": "path",
                "fab_role": "peer_silhouette",
                "geometricRole": "separate_component",
            },
        ),
        _interior_rec("h-o", hole_o, owner="c-outer"),
        _interior_rec("h-p", hole_p, owner="c-peer"),
    ]
    d1 = _FabDrawing(contours=list(base), outer_id="c-outer")
    d2 = _FabDrawing(contours=list(reversed(base)), outer_id="c-outer")
    g1, _ = assemble_cutter_fabrication_geometries(d1)
    g2, _ = assemble_cutter_fabrication_geometries(d2)
    assert match_holes_one_to_one(interiors_as_polygons(g1[0]), [hole_o])
    assert match_holes_one_to_one(interiors_as_polygons(g2[0]), [hole_o])
    assert match_holes_one_to_one(interiors_as_polygons(g1[1]), [hole_p])
    assert match_holes_one_to_one(interiors_as_polygons(g2[1]), [hole_p])


def test_assemble_legacy_embedded_holes_without_interior_records() -> None:
    """Branche legacy : trous embarquÃ©s, aucun enregistrement interior topologique."""
    from core.contour_fabrication import assemble_cutter_fabrication_geometries
    from core.hole_matching import interiors_as_polygons, match_holes_one_to_one

    hole = box(20, 20, 40, 40)
    donut = Polygon(
        list(box(0, 0, 80, 80).exterior.coords),
        [list(hole.exterior.coords)],
    )
    drawing = _FabDrawing(
        contours=[
            _FabContour(
                id="c-outer",
                role="outer",
                geometry=donut,
                active=True,
                intent="cut",
                metadata={
                    "kind": "outer",
                    "fab_role": "outer",
                    "geometricRole": "outer",
                },
            ),
        ],
        outer_id="c-outer",
    )
    geoms, diags = assemble_cutter_fabrication_geometries(drawing)
    assert len(geoms) == 1
    assert any("legacy_embedded_holes" in d for d in diags)
    assert match_holes_one_to_one(interiors_as_polygons(geoms[0]), [hole])
