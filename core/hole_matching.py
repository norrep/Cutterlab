"""Matching géométrique strict des trous (bridge + heal).

Module neutre — pas d'import cutter_engine / contour_fabrication
pour éviter les cycles.

Contrat d'un trou attendu « conservé » (tous les critères simultanés) :

- zone centrale : ``representative_point`` dans le candidat, ou recouvrement
  significatif avec un disque central (0.15 × diamètre caractéristique) ;
- ``intersection_area / expected_area >= HOLE_INTERSECTION_MIN`` (0.70) ;
- ``candidate_area / expected_area`` ∈ [HOLE_AREA_RATIO_MIN, HOLE_AREA_RATIO_MAX]
  (0.65 … 1.35) ;
- distance des centroïdes ≤ ``HOLE_CENTROID_DIST_FACTOR`` × diamètre attendu (0.25) ;
- correspondance **un-à-un** via matching biparti complet (chemins augmentants).

Un trou parasite supplémentaire n'est pas fatal ; un trou attendu sans
correspondant l'est (fail-closed).
"""

from __future__ import annotations

from shapely.errors import GEOSException, ShapelyError, TopologicalError
from shapely.geometry import MultiPolygon, Point, Polygon

# Seuils centralisés — ajuster ici uniquement (tests verrouillent les valeurs).
HOLE_INTERSECTION_MIN = 0.70
HOLE_AREA_RATIO_MIN = 0.65
HOLE_AREA_RATIO_MAX = 1.35
HOLE_CENTROID_DIST_FACTOR = 0.25
HOLE_CENTRAL_DISK_FACTOR = 0.15

# Erreurs géométriques Shapely/GEOS attendues — pas les bugs de programmation.
# Exposé pour les appelants du même chemin (bridge / peer) — éviter les catches globaux.
GEOM_ERRORS = (GEOSException, TopologicalError, ShapelyError)
_GEOM_ERRORS = GEOM_ERRORS


def characteristic_diameter(poly: Polygon) -> float:
    minx, miny, maxx, maxy = poly.bounds
    return max(float(maxx - minx), float(maxy - miny), 1e-9)


def interiors_as_polygons(geom) -> list[Polygon]:
    """
    Extrait tous les interiors de ``Polygon`` ou de chaque composant
    ``Polygon`` d'un ``MultiPolygon``. Autres types → liste vide.
    """
    if geom is None or getattr(geom, "is_empty", True):
        return []
    kind = getattr(geom, "geom_type", None)
    if kind == "Polygon":
        return [Polygon(ring) for ring in geom.interiors if ring is not None]
    if kind == "MultiPolygon":
        holes: list[Polygon] = []
        for part in geom.geoms:
            if part is None or part.is_empty or part.geom_type != "Polygon":
                continue
            holes.extend(
                Polygon(ring) for ring in part.interiors if ring is not None
            )
        return holes
    return []


def _central_zone_ok(expected: Polygon, candidate: Polygon) -> bool:
    try:
        pt = expected.representative_point()
    except _GEOM_ERRORS:
        try:
            pt = expected.centroid
        except _GEOM_ERRORS:
            return False
    try:
        if candidate.contains(pt) or candidate.covers(pt):
            return True
    except _GEOM_ERRORS:
        pass

    try:
        diam = characteristic_diameter(expected)
        disk = Point(expected.centroid.x, expected.centroid.y).buffer(
            HOLE_CENTRAL_DISK_FACTOR * diam
        )
        inter = candidate.intersection(disk)
        if inter.is_empty:
            return False
        return float(inter.area) >= 0.25 * float(disk.area)
    except _GEOM_ERRORS:
        return False


def hole_pair_match_score(expected: Polygon, candidate: Polygon) -> float | None:
    """
    Score de matching (intersection/expected) si tous les critères passent ;
    ``None`` sinon (fail-closed sur erreur géométrique).
    """
    if (
        expected is None
        or candidate is None
        or expected.is_empty
        or candidate.is_empty
    ):
        return None
    try:
        expected_area = float(expected.area)
        candidate_area = float(candidate.area)
    except _GEOM_ERRORS:
        return None
    if expected_area <= 1e-18 or candidate_area <= 1e-18:
        return None

    area_ratio = candidate_area / expected_area
    if area_ratio < HOLE_AREA_RATIO_MIN or area_ratio > HOLE_AREA_RATIO_MAX:
        return None

    try:
        inter = expected.intersection(candidate)
        inter_area = float(inter.area) if not inter.is_empty else 0.0
    except _GEOM_ERRORS:
        return None
    coverage = inter_area / expected_area
    if coverage < HOLE_INTERSECTION_MIN:
        return None

    if not _central_zone_ok(expected, candidate):
        return None

    try:
        dist = float(expected.centroid.distance(candidate.centroid))
        diam = characteristic_diameter(expected)
    except _GEOM_ERRORS:
        return None
    if dist > HOLE_CENTROID_DIST_FACTOR * diam:
        return None

    return coverage


def bipartite_complete_left_matching(
    n_left: int,
    n_right: int,
    adjacency: list[list[int]],
) -> bool:
    """
    Matching biparti : existe-t-il une affectation injective couvrant
    **tous** les sommets gauches ?

    Algorithme de Kuhn (DFS + chemins augmentants), déterministe :
    - sommets gauches traités dans l'ordre ``0 .. n_left-1`` ;
    - voisins parcourus dans l'ordre croissant des indices droits
      (``adjacency[u]`` doit déjà être triée).

    Validation des entrées **avant** tout résultat mathématique :
    1. ``n_left`` / ``n_right`` entiers véritables (pas booléens) ;
    2. non négatifs ;
    3. ``len(adjacency) == n_left`` ;
    4. chaque voisin est un entier véritable dans ``[0, n_right)``.

    Ensuite seulement : ``n_left == 0`` → True ; ``n_right < n_left`` → False ;
    sinon exécution de Kuhn.
    """
    if not isinstance(n_left, int) or isinstance(n_left, bool):
        raise ValueError(f"n_left must be int, got {type(n_left).__name__}")
    if not isinstance(n_right, int) or isinstance(n_right, bool):
        raise ValueError(f"n_right must be int, got {type(n_right).__name__}")
    if n_left < 0 or n_right < 0:
        raise ValueError("n_left and n_right must be non-negative")
    if len(adjacency) != n_left:
        raise ValueError("adjacency length must equal n_left")

    for neighbors in adjacency:
        for v in neighbors:
            if not isinstance(v, int) or isinstance(v, bool):
                raise ValueError(f"adjacency index must be int, got {type(v).__name__}")
            if v < 0 or v >= n_right:
                raise ValueError(
                    f"adjacency index out of range: {v} (n_right={n_right})"
                )

    if n_left == 0:
        return True
    if n_right < n_left:
        return False

    match_to_left = [-1] * n_right

    def _dfs(u: int, seen: list[bool]) -> bool:
        for v in adjacency[u]:
            if seen[v]:
                continue
            seen[v] = True
            if match_to_left[v] == -1 or _dfs(match_to_left[v], seen):
                match_to_left[v] = u
                return True
        return False

    for u in range(n_left):
        seen = [False] * n_right
        if not _dfs(u, seen):
            return False
    return True


def match_holes_one_to_one(
    expected_holes: list[Polygon],
    result_holes: list[Polygon],
) -> bool:
    """
    Affectation un-à-un via matching biparti complet.

    Refuse uniquement s'il n'existe **aucune** injection couvrant tous les
    trous attendus (pas un échec glouton local).
    """
    if not expected_holes:
        return True
    if not result_holes:
        return False

    n_left = len(expected_holes)
    n_right = len(result_holes)
    adjacency: list[list[int]] = []
    for expected in expected_holes:
        neighbors: list[int] = []
        for j, candidate in enumerate(result_holes):
            if hole_pair_match_score(expected, candidate) is not None:
                neighbors.append(j)
        neighbors.sort()
        adjacency.append(neighbors)

    return bipartite_complete_left_matching(n_left, n_right, adjacency)


def hole_survives_in_result(hole: Polygon, merged) -> bool:
    """Un trou attendu a-t-il un correspondant 1:1 parmi les interiors de ``merged`` ?"""
    if hole is None or hole.is_empty or merged is None or getattr(merged, "is_empty", True):
        return False
    return match_holes_one_to_one([hole], interiors_as_polygons(merged))


def active_holes_preserved(
    expected_holes: list[Polygon],
    merged,
) -> bool:
    """True si chaque trou actif attendu a un correspondant un-à-un dans ``merged``."""
    if not expected_holes:
        return True
    if merged is None or getattr(merged, "is_empty", True):
        return False
    kind = getattr(merged, "geom_type", None)
    if kind not in ("Polygon", "MultiPolygon"):
        return False
    return match_holes_one_to_one(expected_holes, interiors_as_polygons(merged))
