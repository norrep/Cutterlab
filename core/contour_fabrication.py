"""Assemblage fabrication cutter — trous utilisables + silhouettes multi-composants."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Literal

from shapely.geometry import GeometryCollection, LineString, MultiPolygon, Polygon
from shapely.ops import nearest_points, unary_union
from shapely.validation import make_valid

from core.hole_matching import (
    GEOM_ERRORS,
    active_holes_preserved,
    interiors_as_polygons,
    match_holes_one_to_one,
)

# Contours intérieurs — garde-fou relatif (secondaire)
USABLE_INTERIOR_AREA_RATIO = 0.015
# Seuils physiques (mm) — cohérents Ã  30 mm et 95 mm quand l'échelle est connue
MIN_HOLE_AREA_MM2 = 1.5
MIN_HOLE_MIN_SIDE_MM = 1.2
MIN_HOLE_FABRICABLE_WIDTH_MM = 0.9
# Garde-fou relatif bas (ne pas garder un micro-trou même si mm OK Ã  grande taille)
USABLE_INTERIOR_AREA_RATIO_FLOOR = 0.002

# Orphan / peer : aire min. relative Ã  l'outer pour entrer en fabrication
PEER_AREA_RATIO_MIN = 0.08
# Pont auto : gap max relatif Ã  la taille caractéristique du plus petit
BRIDGE_GAP_RATIO_MAX = 0.25
# Pont auto : gap physique max (mm) si échelle fournie
BRIDGE_GAP_MAX_MM = 8.0
# Pont auto : largeur corridor fabricable (mm) bornée
BRIDGE_WIDTH_MIN_MM = 1.2
BRIDGE_WIDTH_MAX_MM = 4.0
# Alignement horizontal (fraction de la largeur du principal)
BRIDGE_HORIZONTAL_ALIGN_RATIO = 0.45
# Le secondaire doit être majoritairement au-dessus du principal
BRIDGE_ABOVE_OVERLAP_RATIO = 0.55

# Conservation d'un opérande dans le résultat de bridge :
# intersection(result, operand).area / operand.area â‰¥ ce seuil.
BRIDGE_OPERAND_COVERAGE_MIN = 0.999

# fab_role acceptés pour un separate_component / orphan candidat
SUPPORTED_SEPARATE_FAB_ROLES = frozenset(
    {
        "bridge_candidate",
        "peer_silhouette",
        "pending_user_choice",
        "orphan_ignored_small",
        "orphan_counter_duplicate",
        "component_ignored_by_user",
        "insignificant_noise",
        "bridged_into_silhouette",
    }
)

GeometrySemantics = Literal["resolved_motif", "legacy_svg"]
BridgeGeometryCode = Literal[
    "ok",
    "empty_result",
    "non_polygon_result",
    "invalid_result",
    "operand_a_loss",
    "operand_b_loss",
    "geos_error",
]


class FabricationStateError(ValueError):
    """Contrat fabrication violé (rôles manquants / incohérents)."""

    def __init__(self, message: str, *, code: str, contour_id: str | None = None) -> None:
        super().__init__(message)
        self.code = code
        self.contour_id = contour_id


class HolePreservationError(ValueError):
    """Trous « kept » perdus ou non matchés après reconstruction / réparation."""

    def __init__(self, message: str, *, code: str = "kept_hole_loss") -> None:
        super().__init__(message)
        self.code = code


@dataclass(frozen=True)
class BridgeGeometryResult:
    """Résultat explicite d'une tentative de pont géométrique."""

    geometry: Polygon | None
    accepted: bool
    code: BridgeGeometryCode
    coverage_a: float | None = None
    coverage_b: float | None = None


@dataclass(frozen=True)
class ResolvedCutterGeometry:
    """
    Entrée déjÃ  résolue pour le moteur 3D — aucune reclassification d'intention.
    ``functional_islands`` : îlots Ã  soustraire de la cavité (SVG legacy / rare).
    ``mode`` : single = une lame ; multipart = plusieurs lames / base commune.
    ``semantics`` : contrat d'entrée ayant produit cette géométrie.
    """

    main: Polygon | MultiPolygon
    functional_islands: list[Polygon]
    mode: Literal["single", "multipart"]
    semantics: GeometrySemantics = "resolved_motif"


def _clean_motif_polygon(part, index: int) -> Polygon:
    """Fail-closed : une entrée motif = un Polygon unique (pas d'éclatement)."""
    if part is None:
        raise ValueError(f"Motif polygon[{index}] refusé : None.")
    if getattr(part, "is_empty", True):
        raise ValueError(f"Motif polygon[{index}] refusé : géométrie vide.")
    geom = part if part.is_valid else make_valid(part)
    if geom.is_empty:
        raise ValueError(
            f"Motif polygon[{index}] refusé : réparation vide "
            f"(type d'entrée={getattr(part, 'geom_type', type(part).__name__)})."
        )
    if geom.geom_type != "Polygon":
        raise ValueError(
            f"Motif polygon[{index}] refusé : type final {geom.geom_type!r} "
            "(attendu Polygon unique, pas d'éclatement)."
        )
    return geom


def resolve_cutter_geometry_from_motif(
    polygons: list,
) -> ResolvedCutterGeometry:
    """
    Contrat motif.svg Atelier (resolved_motif) — fail-closed.

    Chaque entrée top-level est une silhouette déjÃ  décidée :
    refuse None / vide / non-Polygon / réparation MultiPolygon ;
    préserve exactement la cardinalité.
    """
    if not polygons:
        raise ValueError("Aucun contour fermé dans le SVG.")
    cleaned = [_clean_motif_polygon(p, i) for i, p in enumerate(polygons)]
    if len(cleaned) != len(polygons):
        raise ValueError(
            "Cardinalité motif altérée "
            f"({len(polygons)} → {len(cleaned)})."
        )
    if len(cleaned) == 1:
        return ResolvedCutterGeometry(
            main=cleaned[0],
            functional_islands=[],
            mode="single",
            semantics="resolved_motif",
        )
    return ResolvedCutterGeometry(
        main=MultiPolygon(cleaned),
        functional_islands=[],
        mode="multipart",
        semantics="resolved_motif",
    )


def load_legacy_cutter_geometry(
    polygons: list,
) -> ResolvedCutterGeometry:
    """
    Convention historique isolée (legacy_svg) pour ``generate_cutter`` / SVG directs.

    - 1er path fermé → silhouette principale ;
    - paths suivants → islands fonctionnels (soustraction de cavité / ponts).

    Compatibilité historique : ignore ``None`` / vides (filtre, pas d'erreur indexée).
    Ne doit pas être utilisé pour un motif.svg Atelier.
    """
    cleaned = [p for p in polygons if p is not None and not getattr(p, "is_empty", True)]
    if not cleaned:
        raise ValueError("Aucun contour fermé dans le SVG.")
    if len(cleaned) == 1:
        return ResolvedCutterGeometry(
            main=cleaned[0],
            functional_islands=[],
            mode="single",
            semantics="legacy_svg",
        )
    return ResolvedCutterGeometry(
        main=cleaned[0],
        functional_islands=list(cleaned[1:]),
        mode="single",
        semantics="legacy_svg",
    )


def resolve_cutter_geometry_from_polygons(
    polygons: list,
    *,
    geometry_semantics: GeometrySemantics,
) -> ResolvedCutterGeometry:
    """Dispatch explicite — jamais de sémantique silencieuse."""
    if geometry_semantics == "resolved_motif":
        return resolve_cutter_geometry_from_motif(polygons)
    if geometry_semantics == "legacy_svg":
        return load_legacy_cutter_geometry(polygons)
    raise ValueError(f"geometry_semantics inconnu : {geometry_semantics!r}")


def resolve_cutter_geometry_from_svg(
    svg_path: str,
    *,
    samples: int,
    min_area: float,
    geometry_semantics: GeometrySemantics,
) -> ResolvedCutterGeometry:
    from svg_utils import load_all_closed_polygons

    polygons = load_all_closed_polygons(svg_path, samples, min_area)
    return resolve_cutter_geometry_from_polygons(
        polygons, geometry_semantics=geometry_semantics
    )


def _px_per_mm(max_dimension_mm: float | None, source_max_px: float | None) -> float | None:
    if not max_dimension_mm or not source_max_px:
        return None
    if max_dimension_mm <= 0 or source_max_px <= 0:
        return None
    return float(source_max_px) / float(max_dimension_mm)


def is_usable_interior_hole(
    hole: Polygon,
    outer: Polygon,
    *,
    px_per_mm: float | None = None,
) -> bool:
    if hole.is_empty or outer.is_empty:
        return False
    outer_area = max(float(outer.area), 1e-9)
    ratio = float(hole.area) / outer_area
    if ratio >= 0.85:
        return False
    if ratio < USABLE_INTERIOR_AREA_RATIO_FLOOR:
        return False

    if px_per_mm and px_per_mm > 0:
        area_mm2 = float(hole.area) / (px_per_mm * px_per_mm)
        minx, miny, maxx, maxy = hole.bounds
        min_side_mm = min(maxx - minx, maxy - miny) / px_per_mm
        if area_mm2 < MIN_HOLE_AREA_MM2:
            return False
        if min_side_mm < MIN_HOLE_MIN_SIDE_MM:
            return False
        if min_side_mm < MIN_HOLE_FABRICABLE_WIDTH_MM:
            return False
        return True

    return ratio >= USABLE_INTERIOR_AREA_RATIO


def preserve_usable_holes(
    polygon: Polygon,
    *,
    px_per_mm: float | None = None,
) -> Polygon:
    """
    Retire uniquement les micro-trous ; conserve les contre-formes utiles (A/B/O).

    Si la reconstruction est invalide et réparée, tous les trous « kept » doivent
    survivre via ``match_holes_one_to_one``. Un ``buffer(0)`` qui perd un trou
    ou introduit un parasite lève ``HolePreservationError``.
    """
    if not polygon.interiors or polygon.is_empty:
        return polygon
    outer = Polygon(polygon.exterior.coords)
    kept_holes: list[Polygon] = []
    kept_rings: list[list[tuple[float, float]]] = []
    for ring in polygon.interiors:
        hole = Polygon(ring)
        if is_usable_interior_hole(hole, outer, px_per_mm=px_per_mm):
            kept_holes.append(hole)
            kept_rings.append(list(ring.coords))
    if not kept_holes:
        return Polygon(polygon.exterior.coords)

    result = Polygon(polygon.exterior.coords, kept_rings)
    if result.is_valid and isinstance(result, Polygon) and not result.is_empty:
        return result

    repaired = result.buffer(0) if not result.is_valid else result
    if repaired.is_empty:
        raise HolePreservationError(
            "Réparation des trous utilisables : résultat vide.",
            code="kept_hole_repair_empty",
        )
    if repaired.geom_type != "Polygon":
        raise HolePreservationError(
            f"Réparation des trous utilisables : type {repaired.geom_type!r} "
            "(attendu Polygon).",
            code="kept_hole_repair_non_polygon",
        )
    if not repaired.is_valid:
        repaired = make_valid(repaired)
        if repaired.geom_type != "Polygon" or repaired.is_empty or not repaired.is_valid:
            raise HolePreservationError(
                "Réparation des trous utilisables : Polygon invalide non réparable.",
                code="kept_hole_invalid",
            )

    surviving = interiors_as_polygons(repaired)
    if len(surviving) != len(kept_holes):
        raise HolePreservationError(
            "Réparation des trous utilisables : cardinalité des trous altérée "
            f"({len(kept_holes)} → {len(surviving)}).",
            code="kept_hole_loss",
        )
    if kept_holes and not match_holes_one_to_one(kept_holes, surviving):
        raise HolePreservationError(
            "Réparation des trous utilisables : matching un-Ã -un échoué "
            "(trou perdu ou parasite).",
            code="kept_hole_loss",
        )
    return repaired


def extract_active_holes(
    polygon: Polygon,
    *,
    px_per_mm: float | None = None,
) -> list[Polygon]:
    """Trous fabricables d'un polygone (après filtre usable)."""
    preserved = preserve_usable_holes(polygon, px_per_mm=px_per_mm)
    if preserved.is_empty or not preserved.interiors:
        return []
    return [Polygon(ring) for ring in preserved.interiors]


def characteristic_size(poly: Polygon) -> float:
    """Taille caractéristique (âˆšaire) — helper public pour topology / pont."""
    return max(float(poly.area) ** 0.5, 1e-6)


# Alias temporaire : topology_decision importe encore le nom privé.
_characteristic_size = characteristic_size


def _centroid_xy(poly: Polygon) -> tuple[float, float]:
    c = poly.centroid
    return float(c.x), float(c.y)


def _nothing_between(a: Polygon, b: Polygon, others: list[Polygon]) -> bool:
    """True s'il n'y a pas d'autre contour significatif entre a et b."""
    if not others:
        return True
    p1, p2 = nearest_points(a.boundary, b.boundary)
    corridor = LineString([p1, p2]).buffer(
        max(float(p1.distance(p2)) * 0.35, 1.0),
        cap_style=2,
        join_style=2,
    )
    for other in others:
        if other.is_empty:
            continue
        if other.equals(a) or other.equals(b):
            continue
        try:
            if corridor.intersects(other) and float(corridor.intersection(other).area) > 1.0:
                return False
        except GEOM_ERRORS:
            return False
    return True


def should_auto_bridge(
    primary: Polygon,
    secondary: Polygon,
    *,
    significant_count: int,
    others: list[Polygon] | None = None,
    px_per_mm: float | None = None,
) -> bool:
    """
    Pont silhouette autorisé seulement si :
    - exactement 2 composants significatifs ;
    - secondaire principalement au-dessus du principal ;
    - alignement horizontal compatible ;
    - gap sous limite (relative + mm si connu) ;
    - aucun autre contour entre les deux.
    """
    if primary.is_empty or secondary.is_empty:
        return False
    if significant_count != 2:
        return False

    gap = float(primary.distance(secondary))
    scale = min(characteristic_size(primary), characteristic_size(secondary))
    if gap > scale * BRIDGE_GAP_RATIO_MAX:
        return False
    if px_per_mm and px_per_mm > 0:
        gap_mm = gap / px_per_mm
        if gap_mm > BRIDGE_GAP_MAX_MM:
            return False

    area_ratio = min(float(primary.area), float(secondary.area)) / max(
        float(primary.area), float(secondary.area), 1e-9
    )
    if area_ratio < 0.05:
        return False

    _px, py = _centroid_xy(primary)
    _sx, sy = _centroid_xy(secondary)
    pminx, pminy, pmaxx, pmaxy = primary.bounds
    sminx, sminy, smaxx, smaxy = secondary.bounds
    if sy <= py:
        return False
    primary_top = pmaxy
    secondary_height = max(smaxy - sminy, 1e-6)
    above_span = max(0.0, smaxy - max(sminy, primary_top))
    if above_span / secondary_height < BRIDGE_ABOVE_OVERLAP_RATIO and sminy < primary_top:
        if sminy < primary_top - secondary_height * 0.15:
            return False

    primary_width = max(pmaxx - pminx, 1e-6)
    cx_p = 0.5 * (pminx + pmaxx)
    cx_s = 0.5 * (sminx + smaxx)
    if abs(cx_p - cx_s) > primary_width * BRIDGE_HORIZONTAL_ALIGN_RATIO:
        return False

    if not _nothing_between(primary, secondary, others or []):
        return False

    return True


def _operand_coverage_ratio(result: Polygon, operand: Polygon) -> float:
    """intersection(result, operand).area / operand.area."""
    op_area = float(operand.area)
    if op_area <= 0.0:
        return 0.0
    return float(result.intersection(operand).area) / op_area


def _reject_bridge(
    code: BridgeGeometryCode,
    *,
    coverage_a: float | None = None,
    coverage_b: float | None = None,
) -> BridgeGeometryResult:
    return BridgeGeometryResult(
        geometry=None,
        accepted=False,
        code=code,
        coverage_a=coverage_a,
        coverage_b=coverage_b,
    )


def _bridge_abort_diagnostic(bridge_result: BridgeGeometryResult) -> str:
    """Diagnostic structuré de fallback multipart après échec de bridge."""
    parts = [f"bridge_confirmed_aborted:code={bridge_result.code}"]
    if bridge_result.coverage_a is not None:
        parts.append(f"coverage_a={bridge_result.coverage_a:.6f}")
    if bridge_result.coverage_b is not None:
        parts.append(f"coverage_b={bridge_result.coverage_b:.6f}")
    parts.append("equivalent=multi_part_shared_base")
    return " ".join(parts)


def bridge_polygons(
    a: Polygon,
    b: Polygon,
    *,
    px_per_mm: float | None = None,
) -> BridgeGeometryResult:
    """
    Pont minimal entre deux polygones disjoints (union + corridor).

    Retourne un ``BridgeGeometryResult`` explicite. Aucun choix arbitraire
    de sous-composant (pas de ``max(area)``, pas de ``return a`` silencieux).
    Les ``GEOM_ERRORS`` → ``code=geos_error`` ; AttributeError / TypeError
    et autres erreurs de programmation se propagent.

    Couvertures ``coverage_a`` / ``coverage_b`` : mesurées une seule fois dès
    qu'un Polygon candidat est disponible ; ``None`` si échec avant mesure.
    """
    try:
        if a.intersects(b):
            merged = unary_union([a, b])
        else:
            p1, p2 = nearest_points(a.boundary, b.boundary)
            gap = float(p1.distance(p2))
            width = max(
                gap * 0.35,
                min(characteristic_size(a), characteristic_size(b)) * 0.04,
            )
            width = max(width, 0.5)
            if px_per_mm and px_per_mm > 0:
                width_mm = width / px_per_mm
                width_mm = min(max(width_mm, BRIDGE_WIDTH_MIN_MM), BRIDGE_WIDTH_MAX_MM)
                width = width_mm * px_per_mm
            corridor = LineString([p1, p2]).buffer(width / 2.0, cap_style=2, join_style=2)
            merged = unary_union([a, b, corridor])
    except GEOM_ERRORS:
        return _reject_bridge("geos_error")

    if merged is None or getattr(merged, "is_empty", True):
        return _reject_bridge("empty_result")

    if isinstance(merged, (MultiPolygon, GeometryCollection)):
        return _reject_bridge("non_polygon_result")
    if not isinstance(merged, Polygon):
        return _reject_bridge("non_polygon_result")

    geom = merged
    if not geom.is_valid:
        try:
            repaired = geom.buffer(0)
        except GEOM_ERRORS:
            return _reject_bridge("geos_error")
        if repaired is None or getattr(repaired, "is_empty", True):
            return _reject_bridge("invalid_result")
        if not isinstance(repaired, Polygon):
            return _reject_bridge("non_polygon_result")
        if not repaired.is_valid:
            return _reject_bridge("invalid_result")
        geom = repaired

    try:
        coverage_a = _operand_coverage_ratio(geom, a)
        coverage_b = _operand_coverage_ratio(geom, b)
    except GEOM_ERRORS:
        return _reject_bridge("geos_error")

    if coverage_a < BRIDGE_OPERAND_COVERAGE_MIN:
        return _reject_bridge(
            "operand_a_loss",
            coverage_a=coverage_a,
            coverage_b=coverage_b,
        )
    if coverage_b < BRIDGE_OPERAND_COVERAGE_MIN:
        return _reject_bridge(
            "operand_b_loss",
            coverage_a=coverage_a,
            coverage_b=coverage_b,
        )

    return BridgeGeometryResult(
        geometry=geom,
        accepted=True,
        code="ok",
        coverage_a=coverage_a,
        coverage_b=coverage_b,
    )


def peer_silhouettes(polygons: list[Polygon]) -> bool:
    """True si les polygones sont des parties disjointes (pas d'îlots imbriqués)."""
    if len(polygons) < 2:
        return False
    for i, a in enumerate(polygons):
        for b in polygons[i + 1 :]:
            try:
                if a.contains(b.representative_point()) or b.contains(
                    a.representative_point()
                ):
                    return False
            except GEOM_ERRORS:
                return False
    return True


def orphan_in_outer_hole(orphan: Polygon, outer: Polygon) -> bool:
    """
    Orphan dont le centroïde / l'aire tombe dans un trou de l'outer
    → doublon de contre-forme. Helper public pour topology_decision.
    """
    if not outer.interiors or orphan.is_empty:
        return False
    try:
        pt = orphan.representative_point()
    except GEOM_ERRORS:
        return False
    for ring in outer.interiors:
        hole = Polygon(ring)
        try:
            if hole.contains(pt) or (
                hole.intersects(orphan)
                and float(hole.intersection(orphan).area) > 0.25 * float(orphan.area)
            ):
                return True
        except GEOM_ERRORS:
            continue
    return False


# Alias temporaire : topology_decision importe encore le nom privé.
_orphan_in_outer_hole = orphan_in_outer_hole


def assemble_cutter_fabrication_geometries(
    drawing: Any,
    *,
    max_dimension_mm: float | None = None,
    source_max_px: float | None = None,
) -> tuple[list[Polygon], list[str]]:
    """
    Construit les polygones motif.svg (cutter) Ã  partir des rôles / intents déjÃ 
    posés sur ``drawing`` (topologyDecision + choix utilisateur).

    Prérequis : ``resolve_fabrication_state`` a posé un ``fab_role`` explicite
    pour chaque separate_component / orphan candidat. ``fab_role=None`` lève
    ``FabricationStateError(code="missing_fab_role")``.

    Pas de pont silencieux : un pont n'est créé que si ``fab_role=bridge_candidate``
    et que ``bridge_polygons`` retourne ``accepted=True`` avec conservation des
    trous attendus.

    Trous (contrat ``ownerComponentId``) :
    - chaque trou utilisable est regroupé par propriétaire ;
    - chaque composant est reconstruit avec **ses seuls** trous ;
    - un trou actif sans propriétaire exploitable est refusé (pas de rattachement
      silencieux Ã  l'outer) ;
    - branche legacy : si aucun enregistrement interior topologique n'existe,
      les trous déjÃ  embarqués dans la géométrie composant sont conservés
      (données historiques hors décision topologique).
    """
    diagnostics: list[str] = []
    px_per_mm = _px_per_mm(max_dimension_mm, source_max_px)
    outer_rec = drawing.outer()

    holes_by_owner: dict[str, list] = {}
    has_topology_interior_records = False

    for rec in drawing.contours:
        meta = rec.metadata or {}
        if meta.get("kind") != "interior" and meta.get("geometricRole") != "interior":
            continue
        has_topology_interior_records = True
        usable = rec.intent == "cut" or (
            rec.active and meta.get("fab_role") == "interior_usable"
        )
        if not usable:
            rec.metadata["fab_role"] = "interior_ignored"
            rec.active = False
            continue

        owner_id = meta.get("ownerComponentId")
        if not owner_id or not isinstance(owner_id, str):
            raise FabricationStateError(
                f"Trou actif {rec.id!r} sans ownerComponentId exploitable.",
                code="topology_interior_owner_missing",
                contour_id=rec.id,
            )
        holes_by_owner.setdefault(owner_id, []).append(rec.geometry.exterior.coords)
        rec.metadata["fab_role"] = "interior_usable"
        rec.intent = "cut"

    def _rebuild_component(shell_poly: Polygon, owner_id: str) -> Polygon:
        """Exterior + trous assignés au propriétaire (chemin topologique)."""
        hole_rings = holes_by_owner.pop(owner_id, [])
        if hole_rings:
            rebuilt = Polygon(shell_poly.exterior.coords, hole_rings)
        else:
            rebuilt = Polygon(shell_poly.exterior.coords)
        return preserve_usable_holes(rebuilt, px_per_mm=px_per_mm)

    if has_topology_interior_records:
        outer = _rebuild_component(outer_rec.geometry, outer_rec.id)
        if outer.interiors:
            diagnostics.append(
                f"interior_usable: {len(outer.interiors)} contre-forme(s) "
                f"conservée(s) sur {outer_rec.id}"
            )
    else:
        # Legacy : données historiques sans enregistrements interior topologiques.
        # Les trous déjÃ  présents dans la géométrie composant sont préservés ;
        # aucun ownerComponentId n'est exigé ni inventé.
        outer = Polygon(outer_rec.geometry.exterior.coords)
        if outer_rec.geometry.interiors:
            outer = preserve_usable_holes(outer_rec.geometry, px_per_mm=px_per_mm)
            if outer.interiors:
                diagnostics.append(
                    f"interior_usable: {len(outer.interiors)} contre-forme(s) "
                    "conservée(s) sur l'outer (legacy embarqué)"
                )
            diagnostics.append("interior_path=legacy_embedded_holes")

    fab = outer
    bridged = 0
    peer_parts: list[Polygon] = []
    pending = False

    separates = [
        rec
        for rec in drawing.contours
        if rec.id != outer_rec.id
        and (rec.metadata or {}).get("kind") != "interior"
        and (rec.metadata or {}).get("geometricRole")
        in ("separate_component", None)
        and rec.role == "orphan"
    ]
    by_fab = {
        rec.id: rec
        for rec in drawing.contours
        if rec.metadata.get("fab_role")
        in ("bridge_candidate", "peer_silhouette", "pending_user_choice")
    }

    candidates = list({rec.id: rec for rec in [*separates, *by_fab.values()]}.values())
    candidates = sorted(candidates, key=lambda r: r.geometry.area, reverse=True)

    skip_without_assemble = frozenset(
        {
            "pending_user_choice",
            "orphan_ignored_small",
            "orphan_counter_duplicate",
            "component_ignored_by_user",
            "insignificant_noise",
            "bridged_into_silhouette",
        }
    )

    for rec in candidates:
        fab_role = (rec.metadata or {}).get("fab_role")
        if fab_role is None:
            raise FabricationStateError(
                f"Contour {rec.id!r} : fab_role manquant "
                "(resolve_fabrication_state doit précéder assemble).",
                code="missing_fab_role",
                contour_id=rec.id,
            )
        if fab_role not in SUPPORTED_SEPARATE_FAB_ROLES:
            raise FabricationStateError(
                f"Contour {rec.id!r} : fab_role non supporté {fab_role!r}.",
                code="unsupported_fab_role",
                contour_id=rec.id,
            )

        # Ne pas consommer les trous d'un composant non assemblé : le reste
        # déclenche topology_interior_owner_not_kept en fin de passe.
        if fab_role in skip_without_assemble:
            if fab_role == "pending_user_choice":
                pending = True
            continue

        if has_topology_interior_records:
            poly = _rebuild_component(rec.geometry, rec.id)
        else:
            poly = preserve_usable_holes(rec.geometry, px_per_mm=px_per_mm)

        if fab_role == "bridge_candidate":
            expected_holes = [
                *extract_active_holes(fab, px_per_mm=px_per_mm),
                *extract_active_holes(poly, px_per_mm=px_per_mm),
            ]
            bridge_result = bridge_polygons(fab, poly, px_per_mm=px_per_mm)
            if not bridge_result.accepted or bridge_result.geometry is None:
                peer_parts.append(poly)
                rec.metadata["fab_role"] = "peer_silhouette"
                rec.active = True
                diagnostics.append(_bridge_abort_diagnostic(bridge_result))
                continue
            try:
                merged = preserve_usable_holes(
                    bridge_result.geometry, px_per_mm=px_per_mm
                )
            except HolePreservationError as exc:
                peer_parts.append(poly)
                rec.metadata["fab_role"] = "peer_silhouette"
                rec.active = True
                diagnostics.append(
                    f"bridge_confirmed_aborted:code={exc.code} "
                    "equivalent=multi_part_shared_base"
                )
                continue
            if not active_holes_preserved(expected_holes, merged):
                peer_parts.append(poly)
                rec.metadata["fab_role"] = "peer_silhouette"
                rec.active = True
                diagnostics.append(
                    "bridge_confirmed_aborted:code=active_hole_loss "
                    "equivalent=multi_part_shared_base"
                )
                continue
            fab = merged
            bridged += 1
            rec.metadata["fab_role"] = "bridged_into_silhouette"
            rec.active = False
            continue

        if fab_role == "peer_silhouette":
            peer_parts.append(poly)
            rec.metadata["fab_role"] = "peer_silhouette"
            rec.active = True

    # Trous actifs dont le propriétaire n'a pas été assemblé (ignoré / inconnu).
    if holes_by_owner:
        leftover_owners = sorted(holes_by_owner.keys())
        raise FabricationStateError(
            "Trous actifs rattachés Ã  des propriétaires non assemblés : "
            f"{leftover_owners}",
            code="topology_interior_owner_not_kept",
            contour_id=leftover_owners[0],
        )

    if bridged:
        diagnostics.append(
            f"silhouette_bridge: {bridged} composant(s) relié(s) Ã  la forme principale"
        )
    if peer_parts:
        diagnostics.append(
            f"multi_part_drawing: {len(peer_parts)} composant(s) distinct(s) "
            "conservé(s) comme co-silhouette (pas de pont)"
        )
    if pending:
        diagnostics.append("topology_pending_user_confirmation")

    outer_rec.geometry = fab
    outer_rec.active = True

    result = [fab, *peer_parts]
    return result, diagnostics
