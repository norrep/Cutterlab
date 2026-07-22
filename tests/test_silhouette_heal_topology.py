"""Heal pur de silhouette — topologie, diagnostics, GEOS et propagation.

Lot pur :
- `_topology_snapshot`
- `SilhouetteHealError`
- `HealTopologyDecision`
- `_validate_healed_topology`
- `_silhouette_heal_mm`
- `_heal_silhouette`

Hors lot :
- `_try_reunify_ring_fragments`
- `make_ring`
- `build_wall`
- multipart assembly
- gate fabrication
"""

from __future__ import annotations

import sys
from pathlib import Path
from unittest.mock import patch

import pytest
from shapely.geometry import MultiPolygon, Polygon, box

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


def _hole_at_heal(cx: float, cy: float, half: float = 10.0) -> Polygon:
    return box(cx - half, cy - half, cx + half, cy + half)


def _shell_with_holes_heal(*holes: Polygon, pad: float = 40.0) -> Polygon:
    minx = min(h.bounds[0] for h in holes) - pad
    miny = min(h.bounds[1] for h in holes) - pad
    maxx = max(h.bounds[2] for h in holes) + pad
    maxy = max(h.bounds[3] for h in holes) + pad
    return Polygon(
        [(minx, miny), (maxx, miny), (maxx, maxy), (minx, maxy), (minx, miny)],
        [list(h.exterior.coords) for h in holes],
    )


def _multipolygon_two_donuts_heal():
    a = _shell_with_holes_heal(_hole_at_heal(0, 0, 8), pad=25)
    b = _shell_with_holes_heal(_hole_at_heal(80, 0, 7), pad=22)
    return MultiPolygon([a, b]), a, b


def test_validate_healed_topology_accepts_same_holes() -> None:
    from cutter_engine import _validate_healed_topology

    original = _donut(0, 0)
    decision = _validate_healed_topology(original, original)
    assert decision.code == "ok"
    assert decision.kept_original is False


def test_validate_healed_topology_hole_loss_keeps_original() -> None:
    from cutter_engine import _validate_healed_topology

    original = _donut(0, 0)
    candidate = box(-40, -40, 40, 40)
    decision = _validate_healed_topology(original, candidate)
    assert decision.code == "hole_loss_rejected"
    assert decision.kept_original is True
    assert decision.geometry is original


def test_validate_healed_topology_component_merge_keeps_original() -> None:
    from cutter_engine import _validate_healed_topology

    original = MultiPolygon([box(0, 0, 10, 10), box(20, 0, 30, 10)])
    candidate = box(0, 0, 30, 10)
    decision = _validate_healed_topology(original, candidate)
    assert decision.code == "component_merge_rejected"
    assert decision.kept_original is True


def test_validate_healed_topology_component_split_keeps_original() -> None:
    from cutter_engine import _validate_healed_topology

    original = box(0, 0, 30, 10)
    candidate = MultiPolygon([box(0, 0, 10, 10), box(20, 0, 30, 10)])
    decision = _validate_healed_topology(original, candidate)
    assert decision.code == "component_split_rejected"
    assert decision.kept_original is True
    assert decision.geometry is original


def test_validate_healed_topology_area_collapse_keeps_original() -> None:
    from cutter_engine import _validate_healed_topology

    original = box(0, 0, 100, 100)
    candidate = box(0, 0, 10, 10)
    decision = _validate_healed_topology(original, candidate)
    assert decision.code == "area_collapse_rejected"
    assert decision.kept_original is True


def test_validate_healed_topology_empty_original_raises() -> None:
    from cutter_engine import SilhouetteHealError, _validate_healed_topology

    with pytest.raises(SilhouetteHealError) as excinfo:
        _validate_healed_topology(Polygon(), box(0, 0, 1, 1))
    assert excinfo.value.code == "heal_empty_input"


def test_validate_healed_topology_empty_candidate_keeps_original() -> None:
    from cutter_engine import _validate_healed_topology

    original = box(0, 0, 20, 20)
    decision = _validate_healed_topology(original, Polygon())
    assert decision.code == "empty_after_close"
    assert decision.kept_original is True


def test_validate_healed_topology_new_hole_from_solid_rejected() -> None:
    from cutter_engine import _validate_healed_topology

    original = box(0, 0, 40, 40)
    candidate = _shell_with_holes_heal(_hole_at_heal(0, 0, 8), pad=20)
    decision = _validate_healed_topology(original, candidate)
    assert decision.code == "extra_hole_rejected"
    assert decision.kept_original is True
    assert decision.geometry is original


def test_validate_healed_topology_extra_hole_rejected() -> None:
    from cutter_engine import _validate_healed_topology

    keep = _hole_at_heal(0, 0, 12)
    parasite = _hole_at_heal(30, 0, 8)
    original = _shell_with_holes_heal(keep, pad=50)
    candidate = _shell_with_holes_heal(keep, parasite, pad=50)
    decision = _validate_healed_topology(original, candidate)
    assert decision.code == "extra_hole_rejected"
    assert decision.kept_original is True
    assert decision.geometry is original


def test_heal_preserves_holes() -> None:
    from cutter_engine import _heal_silhouette, _topology_snapshot

    outer = _donut(50, 50, outer=50, hole=15)
    before = _topology_snapshot(outer)
    healed, diags = _heal_silhouette(outer, blade_thickness=1.2)
    after = _topology_snapshot(healed)
    assert after["holes"] >= before["holes"]
    assert after["empty"] is False
    assert any("silhouette_heal:code=" in d for d in diags)


def test_heal_programming_error_is_not_masked() -> None:
    from cutter_engine import _heal_silhouette
    from shapely.geometry import box as shp_box

    original = shp_box(0, 0, 40, 40)
    with patch.object(type(original), "buffer", side_effect=AttributeError("bug")):
        with pytest.raises(AttributeError, match="bug"):
            _heal_silhouette(original, blade_thickness=1.2)


def test_heal_validator_value_error_propagates() -> None:
    from cutter_engine import _heal_silhouette
    from shapely.geometry import box as shp_box

    original = shp_box(0, 0, 40, 40)
    with patch(
        "cutter_engine._validate_healed_topology",
        side_effect=ValueError("validator-bug"),
    ):
        with pytest.raises(ValueError, match="validator-bug") as excinfo:
            _heal_silhouette(original, blade_thickness=1.2)
    assert str(excinfo.value) == "validator-bug"


def test_heal_validator_type_error_propagates() -> None:
    from cutter_engine import _heal_silhouette
    from shapely.geometry import box as shp_box

    original = shp_box(0, 0, 40, 40)
    with patch(
        "cutter_engine._validate_healed_topology",
        side_effect=TypeError("validator-type-bug"),
    ):
        with pytest.raises(TypeError, match="validator-type-bug"):
            _heal_silhouette(original, blade_thickness=1.2)


def test_heal_geos_error_on_valid_keeps_original() -> None:
    from cutter_engine import _heal_silhouette
    from shapely.errors import GEOSException
    from shapely.geometry import box as shp_box

    original = shp_box(0, 0, 40, 40)
    with patch.object(type(original), "buffer", side_effect=GEOSException("geos boom")):
        healed, diags = _heal_silhouette(original, blade_thickness=1.2)
    assert healed is original or healed.equals(original)
    assert any("exception_kept_original" in d for d in diags)


def test_heal_geos_error_on_invalid_raises_heal_failed() -> None:
    from cutter_engine import SilhouetteHealError, _heal_silhouette
    from shapely.errors import GEOSException
    from shapely.geometry import box as shp_box

    original = shp_box(0, 0, 40, 40)
    invalid_snap = {
        "components": 1,
        "holes": 0,
        "area": 1600.0,
        "valid": False,
        "empty": False,
    }
    with patch("cutter_engine._topology_snapshot", return_value=invalid_snap):
        with patch.object(
            type(original), "buffer", side_effect=GEOSException("geos boom")
        ):
            with pytest.raises(SilhouetteHealError) as excinfo:
                _heal_silhouette(original, blade_thickness=1.2)
    assert excinfo.value.code == "heal_failed"
    assert isinstance(excinfo.value.__cause__, GEOSException)


def test_heal_parasite_hole_keeps_original() -> None:
    from cutter_engine import _validate_healed_topology

    original = _shell_with_holes_heal(_hole_at_heal(0, 0, 12), pad=50)
    parasite = _hole_at_heal(30, 0, 12)
    candidate = Polygon(
        list(original.exterior.coords),
        [list(parasite.exterior.coords)],
    )
    assert candidate.is_valid
    decision = _validate_healed_topology(original, candidate)
    assert decision.code == "hole_loss_rejected"
    assert decision.kept_original is True
    assert decision.geometry is original


def test_heal_multipolygon_identical_accepted() -> None:
    from cutter_engine import _validate_healed_topology

    mp, _a, _b = _multipolygon_two_donuts_heal()
    assert mp.is_valid
    decision = _validate_healed_topology(mp, mp)
    assert decision.code == "ok"
    assert decision.kept_original is False
    assert decision.geometry is mp


def test_heal_multipolygon_one_hole_missing_keeps_original() -> None:
    from cutter_engine import _validate_healed_topology

    mp, a, b = _multipolygon_two_donuts_heal()
    assert mp.is_valid
    b_solid = Polygon(list(b.exterior.coords))
    assert b_solid.is_valid
    candidate = MultiPolygon([a, b_solid])
    assert candidate.is_valid
    decision = _validate_healed_topology(mp, candidate)
    assert decision.code == "hole_loss_rejected"
    assert decision.kept_original is True
    assert decision.geometry is mp


def test_heal_multipolygon_extra_component_rejected() -> None:
    from cutter_engine import _validate_healed_topology

    mp, a, b = _multipolygon_two_donuts_heal()
    extra = box(200, 0, 230, 30)
    candidate = MultiPolygon([a, b, extra])
    assert candidate.is_valid
    decision = _validate_healed_topology(mp, candidate)
    assert decision.code == "component_split_rejected"
    assert decision.kept_original is True
    assert decision.geometry is mp


def test_heal_multipolygon_parasite_hole_keeps_original() -> None:
    from cutter_engine import _validate_healed_topology

    mp, a, _b = _multipolygon_two_donuts_heal()
    assert mp.is_valid
    parasite = _hole_at_heal(200, 200, 8)
    b_parasite = _shell_with_holes_heal(parasite, pad=30)
    assert b_parasite.is_valid
    candidate = MultiPolygon([a, b_parasite])
    assert candidate.is_valid
    assert a.disjoint(b_parasite)
    decision = _validate_healed_topology(mp, candidate)
    assert decision.code == "hole_loss_rejected"
    assert decision.kept_original is True
    assert decision.geometry is mp


def test_heal_multipolygon_component_order_swapped_accepted() -> None:
    from cutter_engine import _validate_healed_topology

    mp, a, b = _multipolygon_two_donuts_heal()
    assert mp.is_valid
    assert a.disjoint(b)
    swapped = MultiPolygon([b, a])
    assert swapped.is_valid
    decision = _validate_healed_topology(mp, swapped)
    assert decision.code == "ok"
    assert decision.kept_original is False
    assert decision.geometry is swapped
