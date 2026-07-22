"""Matching géométrique strict des trous — contrat pur (core.hole_matching uniquement)."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest
from shapely.affinity import scale, translate
from shapely.geometry import MultiPolygon, Polygon, box

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def _hole_at(cx: float, cy: float, half: float = 10.0) -> Polygon:
    return box(cx - half, cy - half, cx + half, cy + half)


def _shell_with_holes(*holes: Polygon, pad: float = 40.0) -> Polygon:
    """Enveloppe unique contenant les trous donnés."""
    minx = min(h.bounds[0] for h in holes) - pad
    miny = min(h.bounds[1] for h in holes) - pad
    maxx = max(h.bounds[2] for h in holes) + pad
    maxy = max(h.bounds[3] for h in holes) + pad
    return Polygon(
        [(minx, miny), (maxx, miny), (maxx, maxy), (minx, maxy), (minx, miny)],
        [list(h.exterior.coords) for h in holes],
    )


def _multipolygon_two_donuts():
    a = _shell_with_holes(_hole_at(0, 0, 8), pad=25)
    b = _shell_with_holes(_hole_at(80, 0, 7), pad=22)
    return MultiPolygon([a, b]), a, b


def test_thresholds_are_documented_constants() -> None:
    from core.hole_matching import (
        HOLE_AREA_RATIO_MAX,
        HOLE_AREA_RATIO_MIN,
        HOLE_CENTROID_DIST_FACTOR,
        HOLE_INTERSECTION_MIN,
    )

    assert HOLE_INTERSECTION_MIN == 0.70
    assert HOLE_AREA_RATIO_MIN == 0.65
    assert HOLE_AREA_RATIO_MAX == 1.35
    assert HOLE_CENTROID_DIST_FACTOR == 0.25


def test_identical_hole_accepted() -> None:
    from core.hole_matching import hole_pair_match_score, match_holes_one_to_one

    hole = _hole_at(0, 0, 12)
    assert hole_pair_match_score(hole, hole) is not None
    assert match_holes_one_to_one([hole], [hole])


def test_slightly_displaced_resized_within_tolerance_accepted() -> None:
    from core.hole_matching import hole_pair_match_score, match_holes_one_to_one

    expected = _hole_at(0, 0, 12)
    # ~10 % d'échelle linéaire → aire ×1.21, dans [0.65, 1.35]
    candidate = scale(expected, xfact=1.1, yfact=1.1, origin="centroid")
    candidate = translate(candidate, xoff=1.5, yoff=-1.0)
    assert hole_pair_match_score(expected, candidate) is not None
    assert match_holes_one_to_one([expected], [candidate])


def test_hole_shrunk_to_10_percent_rejected() -> None:
    from core.hole_matching import hole_pair_match_score

    expected = _hole_at(0, 0, 20)
    # Aire ×0.10 → ratio 0.10 < 0.65
    candidate = scale(expected, xfact=0.316, yfact=0.316, origin="centroid")
    assert float(candidate.area) / float(expected.area) < 0.65
    assert hole_pair_match_score(expected, candidate) is None


def test_hole_grown_excessively_rejected() -> None:
    from core.hole_matching import hole_pair_match_score

    expected = _hole_at(0, 0, 10)
    # Aire ×1.96 → ratio 1.96 > 1.35
    candidate = scale(expected, xfact=1.4, yfact=1.4, origin="centroid")
    assert float(candidate.area) / float(expected.area) > 1.35
    assert hole_pair_match_score(expected, candidate) is None


def test_deleted_hole_with_parasite_elsewhere_rejected() -> None:
    from core.hole_matching import match_holes_one_to_one

    expected = _hole_at(0, 0, 10)
    parasite = _hole_at(100, 100, 10)
    assert match_holes_one_to_one([expected], [parasite]) is False


def test_two_expected_one_result_rejected() -> None:
    from core.hole_matching import match_holes_one_to_one

    a = _hole_at(0, 0, 8)
    b = _hole_at(40, 0, 8)
    assert match_holes_one_to_one([a, b], [a]) is False


def test_same_candidate_cannot_validate_two_expected() -> None:
    from core.hole_matching import match_holes_one_to_one

    left = _hole_at(-5, 0, 10)
    right = _hole_at(5, 0, 10)
    # Un seul candidat proche du centre — ne peut valider qu'un des deux
    shared = _hole_at(0, 0, 10)
    assert match_holes_one_to_one([left, right], [shared]) is False


def test_multipolygon_interiors_extracted_and_accepted() -> None:
    from core.hole_matching import (
        active_holes_preserved,
        interiors_as_polygons,
        match_holes_one_to_one,
    )

    mp, _a, _b = _multipolygon_two_donuts()
    holes = interiors_as_polygons(mp)
    assert len(holes) == 2
    assert match_holes_one_to_one(holes, holes)
    assert active_holes_preserved(holes, mp)


def test_multipolygon_one_hole_missing_rejected() -> None:
    from core.hole_matching import interiors_as_polygons, match_holes_one_to_one

    mp, a, b = _multipolygon_two_donuts()
    expected = interiors_as_polygons(mp)
    b_solid = Polygon(list(b.exterior.coords))
    degraded = MultiPolygon([a, b_solid])
    assert match_holes_one_to_one(expected, interiors_as_polygons(degraded)) is False


def test_multipolygon_parasite_replacing_hole_rejected() -> None:
    from core.hole_matching import interiors_as_polygons, match_holes_one_to_one

    mp, a, _b = _multipolygon_two_donuts()
    expected = interiors_as_polygons(mp)
    parasite = _hole_at(200, 200, 8)
    b_parasite = _shell_with_holes(parasite, pad=30)
    degraded = MultiPolygon([a, b_parasite])
    assert match_holes_one_to_one(expected, interiors_as_polygons(degraded)) is False


def test_bipartite_adversarial_greedy_would_fail_but_complete_exists() -> None:
    """
    Graphe où le glouton (meilleur score local) échoue, mais une affectation
    complète existe — testé via la matrice de compatibilité bipartite.
    """
    from core.hole_matching import bipartite_complete_left_matching

    adjacency = [
        [1],
        [0, 1],
    ]
    assert bipartite_complete_left_matching(2, 2, adjacency) is True

    adjacency_perm = [
        [0, 1],
        [0],
    ]
    assert bipartite_complete_left_matching(2, 2, adjacency_perm) is True


def test_bipartite_no_complete_assignment() -> None:
    from core.hole_matching import bipartite_complete_left_matching

    adjacency = [
        [0],
        [0],
    ]
    assert bipartite_complete_left_matching(2, 1, adjacency) is False
    assert bipartite_complete_left_matching(2, 2, [[0], [0]]) is False


def test_bipartite_permutation_invariant_on_real_holes() -> None:
    from core.hole_matching import match_holes_one_to_one

    a = _hole_at(0, 0, 9)
    b = _hole_at(40, 0, 8)
    c = _hole_at(80, 0, 7)
    expected = [a, b, c]
    candidates = [c, a, b]
    assert match_holes_one_to_one(expected, candidates)
    assert match_holes_one_to_one(list(reversed(expected)), list(reversed(candidates)))


def test_candidate_never_validates_two_expected_via_bipartite() -> None:
    from core.hole_matching import bipartite_complete_left_matching, match_holes_one_to_one

    left = _hole_at(-8, 0, 10)
    right = _hole_at(8, 0, 10)
    shared = _hole_at(0, 0, 10)
    assert match_holes_one_to_one([left, right], [shared]) is False
    assert bipartite_complete_left_matching(2, 1, [[0], [0]]) is False


def test_bipartite_rejects_negative_counts() -> None:
    from core.hole_matching import bipartite_complete_left_matching

    with pytest.raises(ValueError, match="non-negative"):
        bipartite_complete_left_matching(-1, 1, [])
    with pytest.raises(ValueError, match="non-negative"):
        bipartite_complete_left_matching(1, -1, [[0]])


def test_bipartite_rejects_out_of_range_adjacency_indices() -> None:
    from core.hole_matching import bipartite_complete_left_matching

    with pytest.raises(ValueError, match="out of range"):
        bipartite_complete_left_matching(1, 2, [[-1]])
    with pytest.raises(ValueError, match="out of range"):
        bipartite_complete_left_matching(1, 2, [[2]])
    with pytest.raises(ValueError, match="must be int"):
        bipartite_complete_left_matching(1, 2, [[True]])  # type: ignore[list-item]


def test_bipartite_empty_left_with_empty_adjacency() -> None:
    from core.hole_matching import bipartite_complete_left_matching

    assert bipartite_complete_left_matching(0, 0, []) is True
    assert bipartite_complete_left_matching(0, 3, []) is True


def test_bipartite_empty_left_rejects_nonempty_adjacency() -> None:
    from core.hole_matching import bipartite_complete_left_matching

    with pytest.raises(ValueError, match="adjacency length"):
        bipartite_complete_left_matching(0, 1, [[0]])


def test_bipartite_n_right_lt_n_left_structurally_valid_is_false() -> None:
    from core.hole_matching import bipartite_complete_left_matching

    assert bipartite_complete_left_matching(2, 1, [[0], [0]]) is False


def test_bipartite_n_right_lt_n_left_out_of_range_raises() -> None:
    from core.hole_matching import bipartite_complete_left_matching

    with pytest.raises(ValueError, match="out of range"):
        bipartite_complete_left_matching(2, 1, [[0], [1]])


def test_bipartite_rejects_boolean_counts() -> None:
    from core.hole_matching import bipartite_complete_left_matching

    with pytest.raises(ValueError, match="n_left must be int"):
        bipartite_complete_left_matching(True, 1, [[0]])  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="n_right must be int"):
        bipartite_complete_left_matching(1, False, [[0]])  # type: ignore[arg-type]
