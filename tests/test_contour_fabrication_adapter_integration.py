"""B1 complementary adapter / motif_svg_bytes integration (W1-W3 precommit addendum).

Only the three complementary B1 tests (no B2 atelier, no B3 raster).
"""

from __future__ import annotations

from pathlib import Path

import pytest
from shapely.geometry import Polygon, box

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"


def _holes(poly) -> int:
    return len(poly.interiors)


def _analyze(name: str, product_type: str = "cutter"):
    from core.drawing_contours import build_contour_artifacts_from_polygons
    from svg_utils import load_polygons_from_svg_bytes

    raw = load_polygons_from_svg_bytes((FIXTURES / name).read_bytes())
    return build_contour_artifacts_from_polygons(
        raw, product_type=product_type, cleanup=0
    )


def test_interior_hole_fixture_keeps_hole_in_motif() -> None:
    from svg_utils import load_polygons_from_svg_bytes

    result = _analyze("test-interior-hole.svg")
    assert result.ok, result.error
    motif = load_polygons_from_svg_bytes(result.motif_svg_bytes)
    assert len(motif) == 1
    assert _holes(motif[0]) >= 1


def test_outer_with_hole_auto_decision_keeps_hole() -> None:
    """Outer seul avec trou : decision auto, pas de confirmation requise."""
    from core.drawing_contours import build_contour_artifacts_from_polygons
    from svg_utils import load_polygons_from_svg_bytes

    outer = Polygon(
        list(box(0, 0, 100, 100).exterior.coords),
        [list(box(30, 30, 55, 55).exterior.coords)],
    )
    result = build_contour_artifacts_from_polygons([outer], product_type="cutter", cleanup=0)
    assert result.ok, result.error
    assert result.drawing.topology_decision["decision"] == "auto"
    motif = load_polygons_from_svg_bytes(result.motif_svg_bytes)
    assert len(motif) == 1
    assert _holes(motif[0]) == 1


def test_cut_hole_owner_not_kept_raises_typed_error() -> None:
    """interiorIntents=cut sur un trou dont le proprietaire n est pas conserve -> rejet type."""
    from core.drawing_contours import build_contour_artifacts_from_polygons

    outer = Polygon(
        list(box(0, 0, 100, 60).exterior.coords),
        [list(box(10, 10, 30, 30).exterior.coords)],
    )
    peer = Polygon(
        list(box(150, 0, 220, 60).exterior.coords),
        [list(box(160, 10, 180, 30).exterior.coords)],
    )
    pending = build_contour_artifacts_from_polygons([outer, peer], product_type="cutter", cleanup=0)
    topo = pending.drawing.topology_decision
    outer_id = [p["contourId"] for p in topo["proposals"] if p["geometricRole"] == "outer"][0]
    peer_id = [p["contourId"] for p in topo["proposals"] if p["geometricRole"] == "separate_component"][0]
    owners = {p["contourId"]: p["ownerComponentId"] for p in topo["proposals"] if p["geometricRole"] == "interior"}
    peer_hole_id = [cid for cid, owner in owners.items() if owner == peer_id][0]

    choices = {
        "componentMode": "multiple_shapes",
        "keptComponentIds": [outer_id],
        "interiorIntents": {peer_hole_id: "cut"},
        "connectionGroup": None,
        "sourceFingerprint": topo["sourceFingerprint"],
    }
    result = build_contour_artifacts_from_polygons(
        [outer, peer], product_type="cutter", cleanup=0, user_topology_choices=choices
    )
    assert not result.ok
    assert result.error_code == "topology_interior_owner_not_kept"
