"""
Moteur geometrique du cutter ceramique (FDM / Bambu Studio).
Toute la logique 3D est ici — sans interface graphique.
"""

from dataclasses import dataclass, field

import numpy as np
import trimesh
from shapely.affinity import scale as scale_shape
from shapely.geometry import LineString, Polygon
from shapely.ops import nearest_points, unary_union
from svg_utils import load_all_closed_polygons

from brand_badge import attach_cutter_handle_badge
from core.mesh_boolean_union import union_meshes_strict, union_two_meshes_strict


# ---------------------------------------------------------------------------
# Presets pour l'interface simplifiee
# ---------------------------------------------------------------------------

DEPTH_PRESETS = {
    "Faible": 6.0,
    "Standard": 9.0,
    "Profonde": 16.0,
}

SOLIDITY_PRESETS = {
    "Fine": {
        "blade_thickness": 0.8,
        "rim_thickness": 3.0,
        "rim_height": 3.0,
        "rib_width": 1.5,
    },
    "Standard": {
        "blade_thickness": 1.0,
        "rim_thickness": 4.0,
        "rim_height": 4.0,
        "rib_width": 2.0,
    },
    "Renforcée": {
        "blade_thickness": 1.3,
        "rim_thickness": 5.0,
        "rim_height": 5.0,
        "rib_width": 2.5,
    },
}

SAMPLES_FINE = 1200
SAMPLES_DEFAULT = 150

# Poignée : chevauche la paroi en Z pour une jonction solide (union volumique).
HANDLE_Z_OVERLAP_MM = 0.3

# Nervure / bande de coupe : marge technique positive (mm) entre rib_z_bottom et
# cutting_top. Évite une comparaison flottante « plans confondus » et laisse un
# jeu fabrication entre bande fonctionnelle et ancrage nervure. Pas un clamp :
# dépassement → ValueError explicite dans rib_height_bounds.
RIB_CUTTING_ZONE_CLEARANCE_MM = 0.05

# B3 — pénétration minimale dans chaque paroi de lame (hypothèse V1, voir Field Notes).
# Construction : rib_penetration + RIB_ANCHOR_OVERLAP_MM le long de la portée.
# Validation : chaque extrémité ≥ RIB_ANCHOR_OVERLAP_MM dans la lame (tolérance 0,15 mm).


# B3 — pénétration minimale dans chaque paroi de lame (hypothèse V1, voir Field Notes).
# Construction : rib_penetration + RIB_ANCHOR_OVERLAP_MM le long de la portée.
# Validation : chaque extrémité ≥ RIB_ANCHOR_OVERLAP_MM dans la lame (tolérance 0,15 mm).
RIB_ANCHOR_OVERLAP_MM = 1.2


@dataclass
class CutterParams:
    """Parametres reglables du cutter (unites : mm)."""

    blade_thickness: float = 1.0
    blade_height: float = 9.0
    rim_thickness: float = 4.0
    rim_height: float = 4.0
    base_height: float = 3.0
    rib_width: float = 2.0
    rib_penetration: float = 0.5
    rib_extend_below: float = 3.0
    min_cavity_area: float = 300.0
    min_cavity_width: float = 8.0
    min_island_area: float = 10.0
    samples: int = SAMPLES_DEFAULT
    # Structure Solver (Sprint 6.5.2 bis) — contrôle des nervures sans décision métier ici.
    main_ribs_max: int = 2
    rib_orientation_mode: str = "geometry_driven"


@dataclass
class GenerationInfo:
    """Informations renvoyees apres la generation."""

    # Infos utilisateur (interface simple)
    cutting_width_mm: float = 0.0
    cutting_size_mm: tuple[float, float, float] = (0.0, 0.0, 0.0)
    cutting_frame_origin: tuple[float, float, float] = (0.0, 0.0, 0.0)
    depth: str = "Standard"
    solidity: str = "Standard"
    total_height: float = 0.0
    watertight: bool = False

    # Infos techniques (accordeon details)
    main_area: float = 0.0
    island_areas: list = field(default_factory=list)
    main_ribs_count: int = 0
    bridge_ribs_count: int = 0
    scale_factor: float = 1.0
    messages: list = field(default_factory=list)


def build_params_from_simple(
    depth: str,
    solidity: str,
    fine_details: bool,
) -> CutterParams:
    """
    Convertit les choix simples de l'interface en parametres techniques.
    """
    params = CutterParams()
    params.blade_height = DEPTH_PRESETS.get(depth, DEPTH_PRESETS["Standard"])

    sol = SOLIDITY_PRESETS.get(solidity, SOLIDITY_PRESETS["Standard"])
    params.blade_thickness = sol["blade_thickness"]
    params.rim_thickness = sol["rim_thickness"]
    params.rim_height = sol["rim_height"]
    params.rib_width = sol["rib_width"]

    params.samples = SAMPLES_FINE if fine_details else SAMPLES_DEFAULT
    return params


def cutting_width(polygon: Polygon) -> float:
    """Largeur utile de decoupe (bounding box X, sans poignee)."""
    minx, _, maxx, _ = polygon.bounds
    return maxx - minx


def bounding_cutting_dimensions(polygon: Polygon) -> tuple[float, float]:
    """Largeur et hauteur utiles de decoupe (bounding box, sans poignee)."""
    minx, miny, maxx, maxy = polygon.bounds
    return maxx - minx, maxy - miny


def cutting_frame_from_main(main: Polygon, params: CutterParams):
    """
    Origine et dimensions de la zone de coupe dans le repere du maillage imprime.
    flip_for_printing inverse Y : le repere 2D du SVG doit etre adapte.
    """
    minx, miny, maxx, maxy = main.bounds
    origin = (minx, -maxy, params.rim_height)
    size = (maxx - minx, maxy - miny, rim_z_start(params))
    return origin, size


def scale_shapes_to_width(main, islands, target_width_mm: float):
    """
    Met a l'echelle la forme principale et les ilots pour atteindre
    la largeur de decoupe demandee (mm).
    """
    current = cutting_width(main)
    if current < 1e-6:
        raise ValueError("Le contour principal est trop petit pour etre mis a l'echelle.")

    factor = target_width_mm / current
    origin = (main.centroid.x, main.centroid.y)

    main_scaled = scale_shape(main, factor, factor, origin=origin)
    islands_scaled = [
        scale_shape(island, factor, factor, origin=origin) for island in islands
    ]
    return main_scaled, islands_scaled, factor


def scale_shapes_to_max_dimension(main, islands, target_max_mm: float):
    """
    Met a l'echelle pour que la plus grande dimension du contour principal
    atteigne target_max_mm (mm). L'autre dimension suit les proportions.
    """
    width, height = bounding_cutting_dimensions(main)
    current_max = max(width, height)
    if current_max < 1e-6:
        raise ValueError("Le contour principal est trop petit pour etre mis a l'echelle.")

    factor = target_max_mm / current_max
    origin = (main.centroid.x, main.centroid.y)

    main_scaled = scale_shape(main, factor, factor, origin=origin)
    islands_scaled = [
        scale_shape(island, factor, factor, origin=origin) for island in islands
    ]
    return main_scaled, islands_scaled, factor


def adaptive_blade_thickness(polygon: Polygon, params: CutterParams) -> float:
    """
    Réduit la finesse de coupe pour les petites formes afin de garder un anneau creux.
    Sans cela, la mise à l'échelle (ex. 80 mm) exclut les petits cercles du SVG.
    """
    blade = params.blade_thickness
    for _ in range(10):
        inner = polygon.buffer(-blade)
        if not inner.is_empty:
            return max(blade, 0.35)
        blade *= 0.72
    return 0.35


def is_viable_cutter_shape(polygon: Polygon, params: CutterParams) -> bool:
    """Vérifie qu'une forme peut accueillir une paroi creuse (anneau de coupe)."""
    if polygon.is_empty or polygon.area < params.min_island_area * 0.05:
        return False
    blade = adaptive_blade_thickness(polygon, params)
    inner = polygon.buffer(-blade)
    return not inner.is_empty


def is_solid_island(polygon: Polygon, params: CutterParams) -> bool:
    """
    Ilôt trop petit pour un anneau creux mais encore imprimable en poinçon plein.
    Seuil bas pour conserver les petits cercles décoratifs du SVG.
    """
    min_area = max(params.min_island_area * 0.05, 0.5)
    return not polygon.is_empty and polygon.area >= min_area


def filter_viable_islands(islands, params: CutterParams):
    """Retire les ilots trop petits apres mise a l'echelle."""
    return [island for island in islands if is_viable_cutter_shape(island, params)]


def total_height(params: CutterParams) -> float:
    return params.base_height + params.blade_height + params.rim_height


def rim_z_start(params: CutterParams) -> float:
    return params.base_height + params.blade_height


# ---------------------------------------------------------------------------
# Lecture SVG
# ---------------------------------------------------------------------------

def path_to_polygon(path, params: CutterParams) -> Polygon:
    """Convertit un chemin SVG ferme en polygone Shapely."""
    points = []
    for i in range(params.samples):
        t = i / params.samples
        p = path.point(t)
        points.append((p.real, -p.imag))

    poly = Polygon(np.array(points))
    if not poly.is_valid:
        poly = poly.buffer(0)
    return poly


def load_polygons(
    svg_path: str,
    params: CutterParams,
    *,
    geometry_semantics: str = "legacy_svg",
):
    """Adaptateur SVG → ``(main, functional_islands)``.

    ``geometry_semantics`` :
    - ``legacy_svg`` (défaut) : convention historique 1er path = main, suite = islands ;
    - ``resolved_motif`` : motif.svg Atelier — paths top-level = silhouettes multipart.

    Aucune décision produit/utilisateur ici : la sémantique doit être fournie
    explicitement par l'appelant (le défaut legacy protège les appels directs).
    """
    from core.contour_fabrication import resolve_cutter_geometry_from_svg

    if geometry_semantics not in ("resolved_motif", "legacy_svg"):
        raise ValueError(f"geometry_semantics inconnu : {geometry_semantics!r}")

    min_load_area = max(params.min_island_area * 0.01, 0.01)
    resolved = resolve_cutter_geometry_from_svg(
        svg_path,
        samples=params.samples,
        min_area=min_load_area,
        geometry_semantics=geometry_semantics,  # type: ignore[arg-type]
    )
    return resolved.main, list(resolved.functional_islands)

def inner_cavity(outer, params: CutterParams):
    return outer.buffer(-params.blade_thickness)


def effective_cavity(outer, islands, params: CutterParams):
    cavity = inner_cavity(outer, params)
    if not islands:
        return cavity
    return cavity.difference(unary_union(islands))


# ---------------------------------------------------------------------------
# Outils geometriques
# ---------------------------------------------------------------------------

CONTOUR_FIDELITY_MODES = ("inside", "center", "outside")


def apply_contour_fidelity_offset(polygon, blade_thickness: float, mode: str = "outside"):
    """
    Décale le contour de fabrication pour que le bord détecté corresponde au
    bord intérieur (inside), centré (center) ou extérieur (outside) de la lame.
    """
    fidelity = (mode or "outside").lower()
    if fidelity == "outside" or fidelity not in CONTOUR_FIDELITY_MODES:
        return polygon
    offset = blade_thickness if fidelity == "inside" else blade_thickness / 2.0
    if offset <= 0:
        return polygon
    expanded = polygon.buffer(offset, join_style=2, mitre_limit=2.0)
    if expanded.is_empty:
        raise ValueError(
            "Forme trop petite pour la fidélité du contour avec cette épaisseur de lame."
        )
    if not expanded.is_valid:
        expanded = expanded.buffer(0)
    return expanded


def apply_contour_fidelity_to_shapes(main, islands, params: CutterParams, mode: str = "outside"):
    """Applique la fidélité du contour au main et aux ilots (lame adaptative)."""
    main_out = apply_contour_fidelity_offset(main, params.blade_thickness, mode)
    islands_out = [
        apply_contour_fidelity_offset(
            island,
            adaptive_blade_thickness(island, params),
            mode,
        )
        for island in islands
    ]
    return main_out, islands_out


def _topology_snapshot(geom) -> dict:
    """Mesures topologiques pour valider un heal / une réparation."""
    if geom is None or geom.is_empty:
        return {
            "components": 0,
            "holes": 0,
            "area": 0.0,
            "valid": False,
            "empty": True,
        }
    if geom.geom_type == "Polygon":
        return {
            "components": 1,
            "holes": len(geom.interiors),
            "area": float(geom.area),
            "valid": bool(geom.is_valid),
            "empty": False,
        }
    if geom.geom_type == "MultiPolygon":
        return {
            "components": len(geom.geoms),
            "holes": sum(len(g.interiors) for g in geom.geoms),
            "area": float(geom.area),
            "valid": bool(geom.is_valid),
            "empty": False,
        }
    return {
        "components": 0,
        "holes": 0,
        "area": float(getattr(geom, "area", 0.0) or 0.0),
        "valid": bool(getattr(geom, "is_valid", False)),
        "empty": bool(getattr(geom, "is_empty", True)),
    }

class SilhouetteHealError(ValueError):
    """Heal de silhouette structurellement invalide."""

    def __init__(self, message: str, *, code: str) -> None:
        super().__init__(message)
        self.code = code


@dataclass

class HealTopologyDecision:
    """Décision pure avant/après heal — testable sans dépendre de GEOS."""

    geometry: object
    code: str
    kept_original: bool

def _validate_healed_topology(original, candidate) -> HealTopologyDecision:
    """
    Compare topologie originale vs candidat de heal.

    Les trous sont validés par matching géométrique un-à-un (même contrat que
    le bridge) — le seul nombre de trous ne suffit pas (un parasite ne
    compense pas un trou perdu).
    """
    from core.hole_matching import interiors_as_polygons, match_holes_one_to_one

    before = _topology_snapshot(original)
    if before["empty"]:
        raise SilhouetteHealError(
            "Silhouette vide avant heal.",
            code="heal_empty_input",
        )
    after = _topology_snapshot(candidate)

    if after["empty"]:
        return HealTopologyDecision(
            geometry=original,
            code="empty_after_close",
            kept_original=True,
        )
    if not after["valid"]:
        return HealTopologyDecision(
            geometry=original,
            code="invalid_after_close",
            kept_original=True,
        )
    if after["components"] < before["components"]:
        return HealTopologyDecision(
            geometry=original,
            code="component_merge_rejected",
            kept_original=True,
        )
    if after["components"] > before["components"]:
        return HealTopologyDecision(
            geometry=original,
            code="component_split_rejected",
            kept_original=True,
        )
    if before["area"] > 0 and after["area"] < before["area"] * 0.5:
        return HealTopologyDecision(
            geometry=original,
            code="area_collapse_rejected",
            kept_original=True,
        )

    original_holes = interiors_as_polygons(original)
    candidate_holes = interiors_as_polygons(candidate)
    if len(candidate_holes) < len(original_holes):
        return HealTopologyDecision(
            geometry=original,
            code="hole_loss_rejected",
            kept_original=True,
        )
    if len(candidate_holes) > len(original_holes):
        return HealTopologyDecision(
            geometry=original,
            code="extra_hole_rejected",
            kept_original=True,
        )
    if original_holes:
        if not match_holes_one_to_one(original_holes, candidate_holes):
            return HealTopologyDecision(
                geometry=original,
                code="hole_loss_rejected",
                kept_original=True,
            )

    return HealTopologyDecision(
        geometry=candidate,
        code="ok",
        kept_original=False,
    )

def _silhouette_heal_mm(blade_thickness: float, geom) -> float:
    """Fermeture morphologique scale-aware (lame + taille caractéristique)."""
    minx, miny, maxx, maxy = geom.bounds
    characteristic_size = max(float(maxx - minx), float(maxy - miny))
    return max(0.15, 0.25 * float(blade_thickness), 0.02 * characteristic_size)

def _heal_silhouette(outer, blade_thickness: float):
    """
    Ferme les pinces minces avant buffer(-blade) / profil poignée.

    Retourne ``(geom, diagnostics)``. Conserve l'original si le heal dégrade
    trous / composants et que l'original reste fabricable ; sinon erreur.

    Seules les opérations Shapely de fermeture morphologique sont récupérées
    via ``GEOM_ERRORS`` ; la validation topologique et les diagnostics
    propagent leurs erreurs de contrat sans fallback.
    """
    from shapely.validation import make_valid

    from core.hole_matching import GEOM_ERRORS

    diagnostics: list[str] = []
    original = outer if outer.is_valid else make_valid(outer)
    before = _topology_snapshot(original)
    if before["empty"]:
        raise SilhouetteHealError(
            "Silhouette vide avant heal.",
            code="heal_empty_input",
        )

    heal = _silhouette_heal_mm(blade_thickness, original)
    try:
        closed = original.buffer(heal).buffer(-heal)
        if not closed.is_empty and not closed.is_valid:
            closed = make_valid(closed)
    except GEOM_ERRORS as exc:
        if before["valid"]:
            diagnostics.append(
                f"silhouette_heal:code=exception_kept_original "
                f"err={type(exc).__name__}"
            )
            return original, diagnostics
        raise SilhouetteHealError(
            f"Heal impossible sur silhouette invalide : {exc}",
            code="heal_failed",
        ) from exc

    decision = _validate_healed_topology(original, closed)
    if decision.kept_original:
        diagnostics.append(
            f"silhouette_heal:code={decision.code} kept_original"
            + (
                f" holes={before['holes']}→{_topology_snapshot(closed)['holes']}"
                if decision.code == "hole_loss_rejected"
                else ""
            )
        )
    else:
        after = _topology_snapshot(decision.geometry)
        diagnostics.append(
            "silhouette_heal:code=ok "
            f"holes={after['holes']} components={after['components']} "
            f"area={after['area']:.3f}"
        )
    return decision.geometry, diagnostics


# Seuils locaux reunify — aire hors [SHRINK_MIN, GROWTH_MAX] × original = dérive.
_RING_REUNIFY_AREA_SHRINK_MIN = 0.5
_RING_REUNIFY_AREA_GROWTH_MAX = 1.5

# Seuils locaux reunify — aire hors [SHRINK_MIN, GROWTH_MAX] × original = dérive.
_RING_REUNIFY_AREA_SHRINK_MIN = 0.5

_RING_REUNIFY_AREA_GROWTH_MAX = 1.5

def _validate_reunified_ring_topology(original_ring, joined):
    """
    Valide un anneau après reunify morphologique.

    La réduction du nombre de composants est l'objectif de la reunification
    et n'est donc pas rejetée. Les trous doivent être conservés un-à-un ;
    un trou supplémentaire ou une dérive d'aire (effondrement / croissance)
    est fatal.

    Contrat ``make_valid`` (dans ``_try_reunify_ring_fragments``) :
    candidat brut invalide → ``make_valid`` autorisé → accepté uniquement si
    tous les invariants ci-dessous passent sur le candidat réparé.
    """
    from core.hole_matching import interiors_as_polygons, match_holes_one_to_one

    after = _topology_snapshot(joined)
    if after["empty"] or not after["valid"]:
        raise SilhouetteHealError(
            "Réunification d'anneau : résultat vide ou invalide.",
            code="ring_reunify_topology_rejected",
        )

    before = _topology_snapshot(original_ring)
    if before["area"] > 0:
        ratio = after["area"] / before["area"]
        if ratio < _RING_REUNIFY_AREA_SHRINK_MIN:
            raise SilhouetteHealError(
                "Réunification d'anneau : effondrement d'aire "
                f"(before={before['area']:.6f}, after={after['area']:.6f}, "
                f"ratio={ratio:.6f}, min={_RING_REUNIFY_AREA_SHRINK_MIN}).",
                code="ring_reunify_topology_rejected",
            )
        if ratio > _RING_REUNIFY_AREA_GROWTH_MAX:
            raise SilhouetteHealError(
                "Réunification d'anneau : croissance d'aire excessive "
                f"(before={before['area']:.6f}, after={after['area']:.6f}, "
                f"ratio={ratio:.6f}, max={_RING_REUNIFY_AREA_GROWTH_MAX}).",
                code="ring_reunify_topology_rejected",
            )

    original_holes = interiors_as_polygons(original_ring)
    candidate_holes = interiors_as_polygons(joined)
    if len(candidate_holes) < len(original_holes):
        raise SilhouetteHealError(
            "Réunification d'anneau : trou perdu.",
            code="ring_reunify_topology_rejected",
        )
    if len(candidate_holes) > len(original_holes):
        raise SilhouetteHealError(
            "Réunification d'anneau : trou supplémentaire.",
            code="ring_reunify_topology_rejected",
        )
    if original_holes and not match_holes_one_to_one(original_holes, candidate_holes):
        raise SilhouetteHealError(
            "Réunification d'anneau : trous non correspondants.",
            code="ring_reunify_topology_rejected",
        )
    return joined

def _try_reunify_ring_fragments(ring, heal_mm: float):
    """
    Réunification d'un anneau MultiPolygon fragmenté.

    Sur ``GEOM_ERRORS`` : ``SilhouetteHealError(code="ring_reunify_failed")``.
    Sur dérive topologique (trous / aire / validité) :
    ``SilhouetteHealError(code="ring_reunify_topology_rejected")``.
    Les erreurs de programmation remontent sans transformation.

    Candidat brut invalide : ``make_valid`` est autorisé ; le résultat réparé
    n'est accepté que si ``_validate_reunified_ring_topology`` valide tous les
    invariants (trous, aire, validité).
    """
    from shapely.validation import make_valid

    from core.hole_matching import GEOM_ERRORS

    try:
        joined = ring.buffer(heal_mm * 0.5).buffer(-heal_mm * 0.5)
        if not joined.is_empty and not joined.is_valid:
            joined = make_valid(joined)
    except GEOM_ERRORS as exc:
        raise SilhouetteHealError(
            f"Réunification d'anneau impossible : {exc}",
            code="ring_reunify_failed",
        ) from exc

    return _validate_reunified_ring_topology(ring, joined)

def make_ring(outer, wall_thickness, *, _healed=None):
    """
    Anneau paroi = outer − buffer(-wall_thickness).

    ``_healed`` : géométrie déjà passée par ``_heal_silhouette`` (interne).
    Si fournie, aucun second heal n'est exécuté.
    """
    from shapely.validation import make_valid

    if _healed is not None:
        geom = _healed
    else:
        geom = outer if outer.is_valid else make_valid(outer)
        if geom.is_empty:
            raise ValueError(
                f"Forme trop petite pour une paroi de {wall_thickness} mm."
            )
        geom, _heal_diags = _heal_silhouette(geom, wall_thickness)

    if geom.is_empty:
        raise ValueError(
            f"Forme trop petite pour une paroi de {wall_thickness} mm."
        )
    heal = _silhouette_heal_mm(wall_thickness, geom)

    inner = geom.buffer(-wall_thickness)
    if inner.is_empty:
        raise ValueError(
            f"Forme trop petite pour une paroi de {wall_thickness} mm."
        )
    ring = geom.difference(inner)
    if ring.is_empty:
        raise ValueError(
            f"Forme trop petite pour une paroi de {wall_thickness} mm."
        )
    if not ring.is_valid:
        ring = make_valid(ring)
    if ring.geom_type == "MultiPolygon" and len(ring.geoms) > 1:
        ring = _try_reunify_ring_fragments(ring, heal)
    return ring

def extrude_shape(geometry, height, z_offset=0.0):
    meshes = []
    if geometry.geom_type == "Polygon":
        meshes.append(trimesh.creation.extrude_polygon(geometry, height=height))
    elif geometry.geom_type == "MultiPolygon":
        for part in geometry.geoms:
            meshes.append(trimesh.creation.extrude_polygon(part, height=height))
    else:
        raise ValueError(f"Forme non supportee : {geometry.geom_type}")

    combined = trimesh.util.concatenate(meshes)
    if z_offset != 0.0:
        combined.apply_translation([0, 0, z_offset])
    return combined


def handle_profile(
    outer,
    params: CutterParams,
    blade_thickness: float | None = None,
):
    """
    Coque extérieure : recouvre toute la paroi (lame) + bourrelet extérieur.
    La cavité intérieure de coupe reste libre.
    """
    blade = blade_thickness if blade_thickness is not None else params.blade_thickness
    outer_limit = outer.buffer(params.rim_thickness)
    inner_wall = outer.buffer(-blade)
    if inner_wall.is_empty:
        profile = outer_limit.difference(outer)
    else:
        profile = outer_limit.difference(inner_wall)
    if profile.is_empty:
        raise ValueError("Impossible de creer le profil de poignee.")
    return profile


def cavity_size(inner_polygon):
    rectangle = inner_polygon.minimum_rotated_rectangle
    coords = list(rectangle.exterior.coords)
    lengths = []
    for i in range(4):
        x1, y1 = coords[i]
        x2, y2 = coords[i + 1]
        lengths.append(np.hypot(x2 - x1, y2 - y1))
    return min(lengths), max(lengths)


def principal_angles(polygon):
    rectangle = polygon.minimum_rotated_rectangle
    coords = list(rectangle.exterior.coords)
    longest = 0.0
    angle_long = 0.0
    for i in range(4):
        x1, y1 = coords[i]
        x2, y2 = coords[i + 1]
        dx, dy = x2 - x1, y2 - y1
        length = np.hypot(dx, dy)
        if length > longest:
            longest = length
            angle_long = np.degrees(np.arctan2(dy, dx))
    return angle_long, angle_long + 90.0


def chord_through_center(polygon, angle_deg):
    cx, cy = polygon.centroid.x, polygon.centroid.y
    angle = np.radians(angle_deg)
    direction = np.array([np.cos(angle), np.sin(angle)])
    minx, miny, maxx, maxy = polygon.bounds
    diag = np.hypot(maxx - minx, maxy - miny)
    line = LineString(
        [(cx, cy) - direction * diag, (cx, cy) + direction * diag]
    )
    segment = polygon.intersection(line)
    if segment.is_empty:
        return None
    if segment.geom_type == "LineString":
        return segment
    if segment.geom_type == "MultiLineString":
        return max(segment.geoms, key=lambda part: part.length)
    return None


# ---------------------------------------------------------------------------
# Construction des pieces
# ---------------------------------------------------------------------------

# Hauteur du bandeau de coupe (vert) en mm — région GLB séparée pour le Hero Moment.
CUTTING_ZONE_HEIGHT_MM = 1.0


def _wall_total_height(params: CutterParams) -> float:
    overlap_z = HANDLE_Z_OVERLAP_MM
    return max(rim_z_start(params) - overlap_z, params.base_height)


def build_wall(
    outer,
    params: CutterParams,
    blade_thickness: float | None = None,
    *,
    _healed=None,
):
    """Paroi fine creuse : pied + zone de coupe (s'arrête sous la poignée)."""
    total_h = _wall_total_height(params)
    blade = blade_thickness if blade_thickness is not None else params.blade_thickness
    ring = make_ring(outer, blade, _healed=_healed)
    wall = extrude_shape(ring, total_h, z_offset=0.0)
    if wall.is_empty or len(getattr(wall, "faces", [])) == 0:
        raise ValueError("Extrusion de paroi vide.")
    if not wall.is_volume:
        wall.merge_vertices()
        wall.update_faces(wall.nondegenerate_faces())
        wall.remove_unreferenced_vertices()
        trimesh.repair.fix_normals(wall)
        try:
            trimesh.repair.fill_holes(wall)
        except (RuntimeError, ValueError) as exc:
            raise ValueError(
                f"Réparation de paroi échouée ({type(exc).__name__}) : {exc}"
            ) from exc
    if not wall.is_volume:
        raise ValueError(
            "Paroi non volumique après extrusion (anneau fragmenté ou pincé). "
            "Simplifiez le dessin ou élargissez les traits."
        )
    return wall


# Pénétration minimale de la plaque commune dans les lames (union volumique).
MULTIPART_BASE_WALL_PENETRATE_MM = 1.0
# Marge minimale : z_bottom(base) >= cutting_top + cette valeur (mm).
MULTIPART_BASE_CUTTING_CLEARANCE_MM = RIB_CUTTING_ZONE_CLEARANCE_MM
# Quantification des bornes pour la clé canonique multipart (mm).
_MULTIPART_BOUNDS_QUANTIZE_DECIMALS = 6
_MULTIPART_METRIC_QUANTIZE_DECIMALS = 9

# Pénétration minimale de la plaque commune dans les lames (union volumique).
MULTIPART_BASE_WALL_PENETRATE_MM = 1.0
# Marge minimale : z_bottom(base) >= cutting_top + cette valeur (mm).

# Marge minimale : z_bottom(base) >= cutting_top + cette valeur (mm).
MULTIPART_BASE_CUTTING_CLEARANCE_MM = RIB_CUTTING_ZONE_CLEARANCE_MM
# Quantification des bornes pour la clé canonique multipart (mm).

# Quantification des bornes pour la clé canonique multipart (mm).
_MULTIPART_BOUNDS_QUANTIZE_DECIMALS = 6

_MULTIPART_METRIC_QUANTIZE_DECIMALS = 9

def _clean_polygon_parts(parts) -> list:
    """
    Normalise une liste de composants multipart — fail-closed.

    Chaque entrée représente exactement une lame attendue :
    - refuse ``None``, géométrie vide, réparation vide ;
    - ``make_valid`` uniquement si nécessaire ;
    - refuse tout type final autre que ``Polygon`` (y compris une entrée
      unique réparée en ``MultiPolygon`` — pas d'éclatement silencieux) ;
    - préserve exactement l'ordre et la cardinalité ;
    - erreur contextualisée avec l'index du composant.
    """
    from shapely.validation import make_valid

    cleaned: list = []
    for index, part in enumerate(parts):
        if part is None:
            raise ValueError(
                f"Composant multipart[{index}] refusé : None."
            )
        if getattr(part, "is_empty", True):
            raise ValueError(
                f"Composant multipart[{index}] refusé : géométrie vide."
            )
        geom = part if part.is_valid else make_valid(part)
        if geom.is_empty:
            raise ValueError(
                f"Composant multipart[{index}] refusé : réparation vide "
                f"(type d'entrée={getattr(part, 'geom_type', type(part).__name__)})."
            )
        if geom.geom_type != "Polygon":
            raise ValueError(
                f"Composant multipart[{index}] refusé : type final "
                f"{geom.geom_type!r} (attendu Polygon unique, pas d'éclatement)."
            )
        cleaned.append(geom)

    if len(cleaned) != len(parts):
        raise ValueError(
            "Cardinalité multipart altérée pendant le nettoyage "
            f"({len(parts)} → {len(cleaned)})."
        )
    return cleaned

def _require_multipart_clean_parts(parts) -> list:
    """Nettoyage fail-closed + exigence ≥ 2 composants (appel direct des helpers)."""
    cleaned = _clean_polygon_parts(parts)
    if len(cleaned) < 2:
        raise ValueError(
            "Base / assembly multipart exige au moins 2 composants "
            f"(reçu {len(cleaned)})."
        )
    return cleaned

def _multipart_peer_sort_key(geom) -> tuple:
    """
    Clé canonique déterministe inter-processus (pas ``hash()``).

    Ordre de départage : bornes quantifiées → aire → centroïde → WKB.
    """
    bounds = tuple(
        round(float(v), _MULTIPART_BOUNDS_QUANTIZE_DECIMALS) for v in geom.bounds
    )
    area = round(float(geom.area), _MULTIPART_METRIC_QUANTIZE_DECIMALS)
    c = geom.centroid
    centroid = (
        round(float(c.x), _MULTIPART_METRIC_QUANTIZE_DECIMALS),
        round(float(c.y), _MULTIPART_METRIC_QUANTIZE_DECIMALS),
    )
    return (bounds, area, centroid, bytes(geom.wkb))

def _canonicalize_multipart_peers(clean_parts) -> list[tuple[int, object]]:
    """
    Réordonne des Polygons déjà nettoyés pour l'assembly.

    Retourne ``[(source_index, geom), ...]`` en ordre canonique.
    ``_clean_polygon_parts`` reste préservateur d'ordre d'entrée ; cette étape
    est distincte et réservée à la construction mesh.
    """
    indexed = list(enumerate(clean_parts))
    indexed.sort(key=lambda item: _multipart_peer_sort_key(item[1]))
    return indexed

def _multipart_shared_base_profile_from_clean(clean_parts: list, params: CutterParams):
    """
    Profil 2D depuis composants déjà validés (Polygon non vides).

    Ne re-nettoie pas — à appeler uniquement après ``_clean_polygon_parts`` /
    ``_require_multipart_clean_parts``.
    """
    exteriors = [Polygon(p.exterior.coords) for p in clean_parts]
    hull = unary_union(exteriors)
    if hull.geom_type == "MultiPolygon":
        # Politique produit : plaque pleine reliant les lames (pas neutre).
        hull = hull.convex_hull
    if hull.geom_type != "Polygon" or hull.is_empty:
        hull = unary_union(exteriors).convex_hull
    if hull.geom_type != "Polygon" or hull.is_empty:
        raise ValueError("Profil de base multipart vide ou non polygonal.")
    return hull.buffer(params.rim_thickness)

def multipart_shared_base_profile(parts: list, params: CutterParams):
    """
    Profil 2D de la plaque supérieure pleine commune reliant toutes les lames.

    Entrée publique : toujours passée par ``_clean_polygon_parts`` (fail-closed,
    ≥ 2 composants). Aucun composant vide/None n'est ignoré silencieusement.

    Politique (non neutre) : si l'union des exteriors reste multi-parties,
    ``convex_hull`` comble volontairement les zones entre silhouettes pour
    former une plaque pleine unique.
    """
    clean_parts = _require_multipart_clean_parts(parts)
    return _multipart_shared_base_profile_from_clean(clean_parts, params)

def multipart_shared_base_z_bounds(params: CutterParams) -> tuple[float, float, float]:
    """Retourne ``(z_bottom, z_top, cutting_top)`` de la plaque commune."""
    penetrate = max(HANDLE_Z_OVERLAP_MM, MULTIPART_BASE_WALL_PENETRATE_MM)
    z_bottom = float(rim_z_start(params)) - penetrate
    z_top = z_bottom + float(params.rim_height) + penetrate
    cutting_top = float(params.base_height) + float(cutting_zone_height(params))
    return z_bottom, z_top, cutting_top

def _build_multipart_shared_base_from_clean(clean_parts: list, params: CutterParams):
    """Extrusion de la plaque commune depuis composants déjà nettoyés."""
    profile = _multipart_shared_base_profile_from_clean(clean_parts, params)
    penetrate = max(HANDLE_Z_OVERLAP_MM, MULTIPART_BASE_WALL_PENETRATE_MM)
    z_bottom, _z_top, cutting_top = multipart_shared_base_z_bounds(params)
    min_bottom = cutting_top + MULTIPART_BASE_CUTTING_CLEARANCE_MM
    if z_bottom < min_bottom:
        raise ValueError(
            "Base multipart trop basse pour la zone de coupe : "
            f"z_bottom={z_bottom}, cutting_top={cutting_top}, "
            f"marge minimale={MULTIPART_BASE_CUTTING_CLEARANCE_MM}."
        )
    return extrude_shape(
        profile,
        params.rim_height + penetrate,
        z_offset=z_bottom,
    )

def build_multipart_shared_base(parts: list, params: CutterParams):
    """
    Extrusion de la plaque commune — pénètre la paroi pour union volumique.

    Entrée publique fail-closed (même contrat que ``multipart_shared_base_profile``).
    """
    clean_parts = _require_multipart_clean_parts(parts)
    return _build_multipart_shared_base_from_clean(clean_parts, params)

def _assemble_multipart_base_and_blades(parts: list, params: CutterParams):
    """
    Assemble base commune + une lame par composant — sans nervures.

    - nettoyage fail-closed ;
    - ordre canonique déterministe pour base + unions des lames ;
    - chaque union shell∪lame est stricte (pas de concat fallback) ;
    - retourne ``(shell, peers)`` où ``peers`` = ``[(source_index, geom), ...]``
      en ordre canonique.
    """
    clean_parts = _require_multipart_clean_parts(parts)
    peers = _canonicalize_multipart_peers(clean_parts)
    canonical_geoms = [geom for _src, geom in peers]

    base = _build_multipart_shared_base_from_clean(canonical_geoms, params)
    shell = base
    for canonical_index, (source_index, part) in enumerate(peers):
        try:
            wall = build_wall(part, params)
        except ValueError as exc:
            raise ValueError(
                "Lame multipart non fabricable "
                f"(source_index={source_index} canonical_index={canonical_index}) : "
                f"{exc}"
            ) from exc
        shell = union_two_meshes_strict(
            shell,
            wall,
            operation=(
                f"multipart_base_plus_blade_src{source_index}_can{canonical_index}"
            ),
            left_label="shared_base_or_shell",
            right_label=f"blade_src{source_index}_can{canonical_index}",
        )
    return shell, peers

def assemble_multipart_peer_cutter(parts: list, params: CutterParams):
    """
    Cutter multi-silhouettes (lettres ABC séparées) :
    - une lame par composant (trous attachés au composant) ;
    - aucune îlot / pont silhouette entre lettres ;
    - base pleine commune qui solidarise ;
    - renforts par composant ; skip local uniquement si la lame est déjà liée à la base.

    L'ordre d'entrée est canonicalisé avant base, lames et ribs.
    Le compteur de nervures retourné compte uniquement les unions ribs réussies.
    """
    from core.mesh_boolean_union import MeshBooleanUnionError

    shell, peers = _assemble_multipart_base_and_blades(parts, params)
    messages = [
        f"multipart_peers: {len(peers)} lame(s) + base commune "
        "(pas d'îlots entre lettres)"
    ]
    ribs_integrated = 0
    ribs_generated = 0

    for canonical_index, (source_index, part) in enumerate(peers):
        ribs, _main_count, _bridge_count, rib_msgs = build_ribs(part, params, [])
        messages.extend(rib_msgs)
        ribs_generated += len(ribs)
        for rib_i, rib in enumerate(ribs):
            try:
                shell = union_two_meshes_strict(
                    shell,
                    rib,
                    operation=(
                        f"multipart_blade_src{source_index}_can{canonical_index}"
                        f"_rib_{rib_i}"
                    ),
                    left_label="shell",
                    right_label=f"rib_src{source_index}_can{canonical_index}_{rib_i}",
                )
            except MeshBooleanUnionError as exc:
                messages.append(
                    "optional_rib_skipped:code=cohesion_via_shared_base "
                    f"source_index={source_index} canonical_index={canonical_index} "
                    f"rib={rib_i} cause={type(exc).__name__} detail={exc}"
                )
                continue
            ribs_integrated += 1

    if ribs_generated:
        messages.append(
            f"multipart_ribs:generated={ribs_generated} "
            f"integrated={ribs_integrated}"
        )

    shell = make_watertight(shell)
    shell = flip_for_printing(shell, params)
    return shell, ribs_integrated, 0, messages

def cutting_zone_height(params: CutterParams) -> float:
    return min(CUTTING_ZONE_HEIGHT_MM, _wall_total_height(params) * 0.5)


def _clip_triangle_at_z(
    a: np.ndarray,
    b: np.ndarray,
    c: np.ndarray,
    threshold_z: float,
) -> tuple[list[tuple[np.ndarray, np.ndarray, np.ndarray]], list[tuple[np.ndarray, np.ndarray, np.ndarray]]]:
    """Clip un triangle à un plan z = threshold (partie haute / basse)."""
    verts = (a, b, c)
    above = [float(v[2]) >= threshold_z for v in verts]
    count = sum(above)

    if count == 3:
        return [(a, b, c)], []
    if count == 0:
        return [], [(a, b, c)]

    def intersect(p: np.ndarray, q: np.ndarray) -> np.ndarray:
        dz = float(q[2] - p[2])
        if abs(dz) < 1e-12:
            return np.array([p[0], p[1], threshold_z], dtype=float)
        t = (threshold_z - float(p[2])) / dz
        return p + t * (q - p)

    if count == 2:
        hi = [verts[i] for i in range(3) if above[i]]
        lo = [verts[i] for i in range(3) if not above[i]][0]
        p1 = intersect(hi[0], lo)
        p2 = intersect(hi[1], lo)
        return [(hi[0], hi[1], p1), (hi[1], p2, p1)], [(lo, p1, p2)]

    hi = verts[above.index(True)]
    lo = [verts[i] for i in range(3) if not above[i]]
    p1 = intersect(hi, lo[0])
    p2 = intersect(hi, lo[1])
    return [(hi, p1, p2)], [(lo[0], lo[1], p2), (lo[0], p2, p1)]


def _mesh_from_triangle_soup(triangles: list[tuple[np.ndarray, np.ndarray, np.ndarray]]) -> trimesh.Trimesh:
    if not triangles:
        return trimesh.Trimesh()
    vertices: list[np.ndarray] = []
    faces: list[list[int]] = []
    index: dict[tuple[float, float, float], int] = {}

    def key(v: np.ndarray) -> tuple[float, float, float]:
        return (round(float(v[0]), 6), round(float(v[1]), 6), round(float(v[2]), 6))

    for tri in triangles:
        face: list[int] = []
        for v in tri:
            k = key(v)
            if k not in index:
                index[k] = len(vertices)
                vertices.append(v)
            face.append(index[k])
        faces.append(face)

    mesh = trimesh.Trimesh(vertices=np.asarray(vertices, dtype=float), faces=np.asarray(faces, dtype=int))
    mesh.fix_normals()
    return mesh


def split_prepared_wall_at_cutting_zone(
    wall: trimesh.Trimesh,
    zone_height_mm: float | None = None,
) -> tuple[trimesh.Trimesh, trimesh.Trimesh]:
    """Sépare corps et bandeau sur la paroi preview (clip au plan z, tranchant en z max)."""
    if wall.is_empty:
        raise ValueError("Paroi preview vide.")

    zone_h = zone_height_mm if zone_height_mm is not None else CUTTING_ZONE_HEIGHT_MM
    z_max = float(wall.bounds[1][2])
    threshold = z_max - zone_h

    body_tris: list[tuple[np.ndarray, np.ndarray, np.ndarray]] = []
    zone_tris: list[tuple[np.ndarray, np.ndarray, np.ndarray]] = []
    for face in wall.faces:
        a, b, c = wall.vertices[face[0]], wall.vertices[face[1]], wall.vertices[face[2]]
        zone_part, body_part = _clip_triangle_at_z(a, b, c, threshold)
        zone_tris.extend(zone_part)
        body_tris.extend(body_part)

    body = _mesh_from_triangle_soup(body_tris)
    zone = _mesh_from_triangle_soup(zone_tris)
    if body.is_empty or zone.is_empty:
        raise ValueError("Clip zone de coupe preview — mesh vide.")
    return body, zone


def build_wall_presentation_parts(
    outer,
    params: CutterParams,
    frame_origin: tuple[float, float, float],
    blade_thickness: float | None = None,
    *,
    prepare_for_preview,
) -> tuple[trimesh.Trimesh, trimesh.Trimesh]:
    """Paroi preview complète → clip z max : corps blanc + bandeau vert 1 mm."""
    wall_full = prepare_for_preview(
        flip_for_printing(build_wall(outer, params, blade_thickness), params),
        frame_origin,
        simplify=False,
    )
    return split_prepared_wall_at_cutting_zone(wall_full, cutting_zone_height(params))


def build_handle(
    outer,
    params: CutterParams,
    blade_thickness: float | None = None,
):
    profile = handle_profile(outer, params, blade_thickness)
    overlap_z = HANDLE_Z_OVERLAP_MM
    return extrude_shape(
        profile,
        params.rim_height + overlap_z,
        z_offset=rim_z_start(params) - overlap_z,
    )


def _build_wall_and_handle(outer, params: CutterParams, blade_thickness: float | None = None):
    blade = blade_thickness if blade_thickness is not None else params.blade_thickness
    # Un seul heal partagé : wall et handle reçoivent la même géométrie 2D.
    healed, _heal_diags = _heal_silhouette(outer, blade)
    wall = build_wall(healed, params, blade, _healed=healed)
    handle = build_handle(healed, params, blade)
    handle_z_bottom = rim_z_start(params) - HANDLE_Z_OVERLAP_MM
    handle_z_top = rim_z_start(params) + params.rim_height
    handle = attach_cutter_handle_badge(
        handle,
        healed,
        rim_thickness=params.rim_thickness,
        handle_z_bottom=handle_z_bottom,
        handle_z_top=handle_z_top,
    )
    return wall, handle

def build_cutter_parts(outer, params: CutterParams, blade_thickness: float | None = None):
    wall, handle = _build_wall_and_handle(outer, params, blade_thickness)
    return [
        union_meshes_strict(
            [wall, handle],
            operation="island_wall_plus_handle",
        )
    ]


# Baseline 2 — ordre retenu : union séquentielle wall → chaque nervure → poignée.
# Plus stable que union N-aire : chaque nervure ne fusionne qu'avec le shell courant,
# le moteur manifold gère mieux les paires que les grands ensembles hétérogènes.
def _assemble_baseline2_shell(wall, ribs, handle, *, export_dir=None):
    shell = wall
    for index, rib in enumerate(ribs):
        shell = union_two_meshes_strict(
            shell,
            rib,
            operation=f"wall_plus_rib_{index}",
            left_label="wall_or_shell",
            right_label=f"rib_{index}",
            export_dir=export_dir,
        )
    return union_two_meshes_strict(
        shell,
        handle,
        operation="shell_plus_handle",
        left_label="wall_plus_ribs",
        right_label="handle",
        export_dir=export_dir,
    )


def build_solid_island_cutter(outer, params: CutterParams):
    """Poinçon plein pour les ilots trop petits pour une paroi creuse."""
    total_h = rim_z_start(params)
    return extrude_shape(outer, total_h, z_offset=0.0)


def build_island_parts(island, params: CutterParams):
    """Anneau creux adaptatif si possible, sinon poinçon plein."""
    blade = adaptive_blade_thickness(island, params)
    if is_viable_cutter_shape(island, params):
        return build_cutter_parts(island, params, blade_thickness=blade)
    if is_solid_island(island, params):
        return [build_solid_island_cutter(island, params)]
    return []


def _rib_anchor_overlap(params: CutterParams) -> float:
    """Extension de construction — pénétration nominale + ancrage V1."""
    return params.rib_penetration + RIB_ANCHOR_OVERLAP_MM


def rib_effective_width(params: CutterParams) -> float:
    """Section nervure = épaisseur poignée (rim_thickness)."""
    return params.rim_thickness


def _rib_half_width(params: CutterParams) -> float:
    return params.rim_thickness / 2.0


def rib_blade_material_zone(outer, params: CutterParams):
    """Zone 2D matérielle lame — ancrage des nervures."""
    inner = inner_cavity(outer, params)
    if inner.is_empty:
        return make_ring(outer, params.blade_thickness)
    return outer.difference(inner)


def rib_span_allowed_zone(outer, params: CutterParams, islands=None):
    """Corridor nervure : lame + cavité + profil poignée."""
    islands = islands or []
    ring = rib_blade_material_zone(outer, params)
    cavity = effective_cavity(outer, islands, params)
    handle = handle_profile(outer, params)
    return ring.union(cavity).union(handle)


def rib_span_through_blade(outer, params: CutterParams, angle_deg, islands=None):
    """Corde traversant la cavité — direction et portée de référence."""
    islands = islands or []
    cavity = effective_cavity(outer, islands, params)
    chord = chord_through_center(cavity, angle_deg)
    if chord is None or chord.length < params.min_cavity_width:
        return None
    return chord


def rib_clip_envelope(outer, params: CutterParams):
    """Silhouette externe max — nervure contenu dans le cutter."""
    return outer.buffer(params.rim_thickness)


def rib_outer_limit(outer, params: CutterParams):
    return rib_clip_envelope(outer, params)


def extend_segment(segment, overlap_start, overlap_end):
    (x1, y1), (x2, y2) = segment.coords[0], segment.coords[-1]
    dx, dy = x2 - x1, y2 - y1
    length = np.hypot(dx, dy)
    if length < 1e-6:
        return segment
    ux, uy = dx / length, dy / length
    return LineString(
        [
            (x1 - ux * overlap_start, y1 - uy * overlap_start),
            (x2 + ux * overlap_end, y2 + uy * overlap_end),
        ]
    )


def build_rib_from_segment(
    segment,
    allowed_zone,
    z_bottom,
    z_top,
    params: CutterParams,
    overlap_start=0.0,
    overlap_end=0.0,
    *,
    clip_envelope=None,
    span_for_validation=None,
    rib_index: int | None = None,
    outer_for_validation=None,
):
    from core.mesh_rib_anchor_validation import validate_rib_2d_anchors

    extended = extend_segment(segment, overlap_start, overlap_end)
    rib_2d = extended.buffer(_rib_half_width(params), cap_style=1, join_style=2)
    rib_2d = rib_2d.intersection(allowed_zone)
    if clip_envelope is not None and not rib_2d.is_empty:
        rib_2d = rib_2d.intersection(clip_envelope)
    if rib_2d.is_empty:
        return None

    if (
        span_for_validation is not None
        and rib_index is not None
        and outer_for_validation is not None
        and clip_envelope is not None
    ):
        blade_zone = rib_blade_material_zone(outer_for_validation, params)
        validate_rib_2d_anchors(
            span_for_validation,
            rib_2d,
            blade_zone,
            clip_envelope,
            rib_index=rib_index,
            required_anchor_mm=RIB_ANCHOR_OVERLAP_MM,
            width_mm=rib_effective_width(params),
            height_mm=params.rim_height,
        )

    height = z_top - z_bottom
    meshes = []
    if rib_2d.geom_type == "Polygon":
        if rib_2d.area >= 0.1:
            meshes.append(extrude_shape(rib_2d, height, z_offset=z_bottom))
    elif rib_2d.geom_type == "MultiPolygon":
        for part in rib_2d.geoms:
            if part.area >= 0.1:
                meshes.append(extrude_shape(part, height, z_offset=z_bottom))

    if not meshes:
        return None
    if len(meshes) == 1:
        return meshes[0]
    return trimesh.util.concatenate(meshes)


def connector_to_wall(inner_hole, inner_blade, end_point):
    cx, cy = inner_hole.centroid.x, inner_hole.centroid.y
    px, py = end_point
    dx, dy = px - cx, py - cy
    norm = np.hypot(dx, dy)
    if norm < 1e-6:
        return None
    ux, uy = dx / norm, dy / norm
    ray = LineString([(px, py), (px + ux * 200.0, py + uy * 200.0)])
    hit = inner_blade.boundary.intersection(ray)
    if hit.is_empty:
        return None
    if hit.geom_type == "Point":
        wall_point = (hit.x, hit.y)
    elif hit.geom_type == "MultiPoint":
        farthest = max(
            hit.geoms, key=lambda p: np.hypot(p.x - px, p.y - py)
        )
        wall_point = (farthest.x, farthest.y)
    elif hit.geom_type == "LineString":
        wall_point = max(
            hit.coords, key=lambda c: np.hypot(c[0] - px, c[1] - py)
        )
    else:
        return None
    return LineString([end_point, wall_point])


def union_meshes(parts):
    """Union volumique stricte — aucun fallback concat."""
    return union_meshes_strict(parts, operation="union_meshes")


def concatenate_meshes(parts):
    """Assemble des pièces séparées sans fusion booléenne (préserve les ilots SVG)."""
    parts = [p for p in parts if p is not None]
    if not parts:
        raise ValueError("Aucune piece a assembler.")
    if len(parts) == 1:
        return parts[0]
    return trimesh.util.concatenate(parts)


def build_connected_rib(
    outer,
    angle_deg,
    z_bottom,
    z_top,
    params,
    islands=None,
    *,
    rib_index: int = 0,
):
    islands = islands or []
    span = rib_span_through_blade(outer, params, angle_deg, islands)
    if span is None:
        return None

    zone = rib_span_allowed_zone(outer, params, islands)
    envelope = rib_clip_envelope(outer, params)
    anchor = _rib_anchor_overlap(params)
    return build_rib_from_segment(
        span,
        zone,
        z_bottom,
        z_top,
        params,
        overlap_start=anchor,
        overlap_end=anchor,
        clip_envelope=envelope,
        span_for_validation=span,
        rib_index=rib_index,
        outer_for_validation=outer,
    )


def rib_height_bounds(params: CutterParams):
    """Nervure : pénètre la paroi de ``rib_extend_below`` (volume d'union > 0).

    ``HANDLE_Z_OVERLAP_MM`` seul place z_bottom au sommet de la paroi → contact
    coplanaire, overlap volumique nul → échec ``wall_plus_rib_*``.

    Contrat ``rib_extend_below``
    ----------------------------
    - Pénétration appliquée : ``max(rib_extend_below, HANDLE_Z_OVERLAP_MM)``.
    - ``NaN`` / ``±inf`` : refusés (ValueError).
    - Négatif : refusé explicitement (pas de remap silencieux vers le plancher).
    - Trop grand : ValueError si ``rib_z_bottom < cutting_top + RIB_CUTTING_ZONE_CLEARANCE_MM``
      (pas de clamp silencieux). Message : valeur demandée, pénétration max
      compatible, ``rib_z_bottom``, ``cutting_top``.
    """
    raw = float(params.rib_extend_below)
    if not np.isfinite(raw):
        raise ValueError(
            f"rib_extend_below non fini refusé ({raw!r}). "
            "Attendu : nombre fini ≥ 0."
        )
    if raw < 0.0:
        raise ValueError(
            f"rib_extend_below négatif refusé ({raw}). "
            "Les valeurs négatives ne sont pas converties en pénétration valide ; "
            f"le plancher nominal est HANDLE_Z_OVERLAP_MM={HANDLE_Z_OVERLAP_MM}."
        )

    penetrate = max(raw, HANDLE_Z_OVERLAP_MM)
    rim0 = float(rim_z_start(params))
    cut_top = float(params.base_height) + float(cutting_zone_height(params))
    z_bottom = rim0 - penetrate
    z_top = rim0 + float(params.rim_height)

    min_bottom = cut_top + RIB_CUTTING_ZONE_CLEARANCE_MM
    max_penetrate = rim0 - min_bottom
    if z_bottom < min_bottom:
        raise ValueError(
            f"rib_extend_below={raw} trop grand pour la zone de coupe : "
            f"pénétration maximale compatible={max_penetrate} mm, "
            f"rib_z_bottom={z_bottom}, cutting_top={cut_top}."
        )

    return z_bottom, z_top

def build_bridge_rib(main, island, z_bottom, z_top, params, *, rib_index: int = 0):
    main_cavity = inner_cavity(main, params)
    point_main, point_island = nearest_points(
        main_cavity.boundary, island.boundary
    )
    segment = LineString([point_main, point_island])
    if segment.length < 0.5:
        return None

    allowed = rib_span_allowed_zone(main, params, [island])
    envelope = rib_clip_envelope(main, params)
    return build_rib_from_segment(
        segment,
        allowed,
        z_bottom,
        z_top,
        params,
        overlap_start=_rib_anchor_overlap(params),
        overlap_end=_rib_anchor_overlap(params),
        clip_envelope=envelope,
        span_for_validation=segment,
        rib_index=rib_index,
        outer_for_validation=main,
    )


def build_ribs(outer, params: CutterParams, islands=None):
    islands = islands or []
    if params.main_ribs_max <= 0:
        return [], 0, 0, ["Nervures principales : désactivées (stratégie structure)."]

    from core.mesh_rib_anchor_validation import RibAnchorValidationError

    cavity = effective_cavity(outer, islands, params)
    z_bottom, z_top = rib_height_bounds(params)
    cavity_ribs = []
    messages = []

    if cavity.is_empty or cavity.area < params.min_cavity_area:
        messages.append("Nervures principales : cavite trop petite.")
    else:
        min_side, max_side = cavity_size(cavity)
        angle_long, angle_perp = principal_angles(cavity)
        mode = params.rib_orientation_mode

        if mode == "horizontal":
            angles = [angle_long]
        elif mode == "vertical":
            angles = [angle_perp]
        elif mode in {"both", "grid"}:
            angles = [angle_long, angle_perp]
        else:
            angles = [angle_long]
            if (
                params.main_ribs_max >= 2
                and min_side >= params.min_cavity_width
                and max_side >= params.min_cavity_width * 1.4
            ):
                angles.append(angle_perp)

        for index, angle_deg in enumerate(angles[: params.main_ribs_max]):
            rib = build_connected_rib(
                outer,
                angle_deg,
                z_bottom,
                z_top,
                params,
                islands,
                rib_index=index,
            )
            if rib is not None:
                cavity_ribs.append(rib)

        messages.append(
            f"Nervures principales : {len(cavity_ribs)} "
            f"({z_top - z_bottom:.0f} mm)."
        )

    bridge_ribs = []
    bridge_ribs_skipped = 0
    bridge_index = len(cavity_ribs)
    for island in islands:
        try:
            bridge = build_bridge_rib(
                outer,
                island,
                z_bottom,
                z_top,
                params,
                rib_index=bridge_index,
            )
        except RibAnchorValidationError as exc:
            bridge_ribs_skipped += 1
            report = exc.report
            if report is not None:
                detail = (
                    f"gauche={report.left_anchor_overlap_mm:.2f} mm, "
                    f"droite={report.right_anchor_overlap_mm:.2f} mm"
                )
            else:
                detail = str(exc)
            messages.append(
                f"Pont secondaire ignoré (nervure {bridge_index}) : "
                f"ancrage insuffisant ({detail})."
            )
            bridge_index += 1
            continue
        if bridge is not None:
            bridge_ribs.append(bridge)
        bridge_index += 1

    if bridge_ribs:
        messages.append(
            f"Ponts secondaires : {len(bridge_ribs)} piece(s) reliee(s)."
        )
    if bridge_ribs_skipped:
        messages.append(
            f"Ponts secondaires ignorés : {bridge_ribs_skipped} "
            f"(ancrage insuffisant)."
        )

    return cavity_ribs + bridge_ribs, len(cavity_ribs), len(bridge_ribs), messages


def evaluate_rib_anchor_reports(outer, params: CutterParams, islands=None) -> list[dict]:
    """Rapport d'ancrage 2D — une entrée par nervure effective."""
    from core.mesh_rib_anchor_validation import validate_rib_2d_anchors

    islands = islands or []
    z_bottom, z_top = rib_height_bounds(params)
    anchor = _rib_anchor_overlap(params)
    reports: list[dict] = []

    def _append_span(span, rib_index: int) -> None:
        zone = rib_span_allowed_zone(outer, params, islands)
        envelope = rib_clip_envelope(outer, params)
        extended = extend_segment(span, anchor, anchor)
        rib_2d = extended.buffer(_rib_half_width(params), cap_style=1, join_style=2)
        rib_2d = rib_2d.intersection(zone).intersection(envelope)
        blade_zone = rib_blade_material_zone(outer, params)
        report = validate_rib_2d_anchors(
            span,
            rib_2d,
            blade_zone,
            envelope,
            rib_index=rib_index,
            required_anchor_mm=RIB_ANCHOR_OVERLAP_MM,
            width_mm=rib_effective_width(params),
            height_mm=params.rim_height,
        )
        reports.append(report.to_dict())

    cavity = effective_cavity(outer, islands, params)
    if not cavity.is_empty and cavity.area >= params.min_cavity_area:
        min_side, max_side = cavity_size(cavity)
        angle_long, angle_perp = principal_angles(cavity)
        mode = params.rib_orientation_mode
        if mode == "horizontal":
            angles = [angle_long]
        elif mode == "vertical":
            angles = [angle_perp]
        elif mode in {"both", "grid"}:
            angles = [angle_long, angle_perp]
        else:
            angles = [angle_long]
            if (
                params.main_ribs_max >= 2
                and min_side >= params.min_cavity_width
                and max_side >= params.min_cavity_width * 1.4
            ):
                angles.append(angle_perp)

        for index, angle_deg in enumerate(angles[: params.main_ribs_max]):
            span = rib_span_through_blade(outer, params, angle_deg, islands)
            if span is not None:
                _append_span(span, index)

    bridge_index = len(reports)
    for island in islands:
        main_cavity = inner_cavity(outer, params)
        point_main, point_island = nearest_points(
            main_cavity.boundary, island.boundary
        )
        segment = LineString([point_main, point_island])
        if segment.length >= 0.5:
            _append_span(segment, bridge_index)
            bridge_index += 1

    return reports


def _validate_fabrication_mesh(mesh, context: str = "fabrication") -> None:
    """
    Invariants mesh fabrication — appelée avant tout retour ``require_watertight``.

    Vérifie : non vide, faces/vertices, watertight, volume, bornes finies,
    aucune dimension nulle, pas de faces dégénérées critiques.
    """
    from core.mesh_union_cleanup import zero_area_face_count

    if mesh is None:
        raise ValueError(f"Mesh absent ({context}).")

    vertices = getattr(mesh, "vertices", None)
    faces = getattr(mesh, "faces", None)
    if vertices is None or len(vertices) == 0:
        raise ValueError(f"Mesh sans vertices ({context}).")
    if faces is None or len(faces) == 0:
        raise ValueError(f"Mesh sans faces ({context}).")
    if getattr(mesh, "is_empty", False):
        raise ValueError(f"Mesh vide ({context}).")

    bounds = getattr(mesh, "bounds", None)
    if bounds is None:
        raise ValueError(f"Mesh sans bornes ({context}).")
    bounds_arr = np.asarray(bounds, dtype=float)
    if bounds_arr.shape != (2, 3) or not np.isfinite(bounds_arr).all():
        raise ValueError(f"Bornes mesh non finies ({context}).")
    extents = bounds_arr[1] - bounds_arr[0]
    if float(np.min(extents)) <= 1e-12:
        raise ValueError(f"Dimension mesh nulle ({context}).")

    if not bool(getattr(mesh, "is_watertight", False)):
        raise ValueError(f"Mesh non étanche ({context}).")
    if not bool(getattr(mesh, "is_volume", False)):
        raise ValueError(f"Mesh non volumique ({context}).")

    if zero_area_face_count(mesh) > 0:
        raise ValueError(
            f"Faces dégénérées critiques restantes après réparation ({context})."
        )

# Bound (mm) for escalated sliver collapse on an *already* watertight volume.
# Default clean uses 0.05 mm; residual collinear seam / micro-fusion chains on
# calibrated fixtures need up to ~1.38 mm cumulative (see CALIBRATION.md).
# Chosen: ceil(1.3772 to 0.1 mm) = 1.4, then ~25-30% margin -> 1.8 mm (was 2.0).
_FAB_ZERO_AREA_ESCALATION_MM = 1.8


def make_watertight(mesh, *, require_watertight: bool = True, context: str = "fabrication"):
    """
    Réparation mesh post-union.

    ``require_watertight=True`` (fabrication) : tout retour passe par
    ``_validate_fabrication_mesh`` — y compris si déjà watertight.
    ``require_watertight=False`` (preview) : best-effort, non garanti.
    """
    from core.mesh_union_cleanup import (
        clean_boolean_union_mesh,
        collapse_zero_area_face_edges,
        zero_area_face_count,
    )

    mesh.fix_normals()
    if zero_area_face_count(mesh) > 0:
        mesh = clean_boolean_union_mesh(mesh)

    # Residual zero-area faces on an otherwise solid mesh: escalate bounded
    # sliver collapse (calibrated _FAB_ZERO_AREA_ESCALATION_MM). Do NOT fall
    # through to merge_vertices first — that path strips sealing collinear
    # faces and opens boundary edges.
    if (
        zero_area_face_count(mesh) > 0
        and bool(mesh.is_watertight)
        and bool(getattr(mesh, "is_volume", False))
    ):
        escalated = collapse_zero_area_face_edges(
            mesh,
            max_edge_mm=_FAB_ZERO_AREA_ESCALATION_MM,
            max_component_mm=_FAB_ZERO_AREA_ESCALATION_MM,
        )
        if (
            bool(escalated.is_watertight)
            and bool(getattr(escalated, "is_volume", False))
            and zero_area_face_count(escalated) == 0
        ):
            mesh = escalated

    # Trimesh peut déclarer watertight malgré des faces d'aire nulle : ne pas
    # court-circuiter la validation / réparation tant qu'il en reste.
    if mesh.is_watertight and zero_area_face_count(mesh) == 0:
        if require_watertight:
            _validate_fabrication_mesh(mesh, context)
        return mesh

    mesh.merge_vertices()
    mesh.update_faces(mesh.nondegenerate_faces())
    mesh.remove_unreferenced_vertices()
    mesh.fix_normals()
    try:
        trimesh.repair.fill_holes(mesh)
    except (RuntimeError, ValueError) as exc:
        if require_watertight:
            raise ValueError(
                f"Réparation mesh échouée ({context}) : {type(exc).__name__}: {exc}"
            ) from exc
        # Preview : best-effort, contrat explicitement non garanti.
        return mesh

    # Hors try/except fill_holes : erreurs de programmation (ex. ValueError) se propagent.
    mesh.fix_normals()

    if require_watertight:
        _validate_fabrication_mesh(mesh, context)
    return mesh

def flip_for_printing(mesh, params: CutterParams):
    height = total_height(params)
    half = height / 2.0
    mesh.apply_translation([0, 0, -half])
    mesh.apply_transform(
        trimesh.transformations.rotation_matrix(np.pi, [1, 0, 0])
    )
    mesh.apply_translation([0, 0, half])
    z_min = mesh.bounds[0][2]
    mesh.apply_translation([0, 0, -z_min])
    return mesh


def assemble_cutter(main, islands, params: CutterParams):
    if main.geom_type == "MultiPolygon":
        return assemble_multipart_peer_cutter(list(main.geoms), params)

    wall, handle = _build_wall_and_handle(main, params)

    used_islands = []
    solid_count = 0
    island_parts = []
    for island in islands:
        parts = build_island_parts(island, params)
        if not parts:
            continue
        island_parts.extend(parts)
        used_islands.append(island)
        if not is_viable_cutter_shape(island, params):
            solid_count += 1

    ribs, main_count, bridge_count, rib_messages = build_ribs(
        main, params, used_islands
    )
    if solid_count:
        rib_messages.append(
            f"Poinçons pleins (formes trop petites pour paroi creuse) : {solid_count}."
        )

    main_shell = _assemble_baseline2_shell(wall, ribs, handle)
    parts = [main_shell, *island_parts]
    model = concatenate_meshes(parts) if len(parts) > 1 else main_shell
    model = make_watertight(model)
    model = flip_for_printing(model, params)
    return model, main_count, bridge_count, rib_messages


def generate_cutter(
    svg_path: str,
    params: CutterParams,
    target_max_dimension_mm: float | None = None,
    target_cutting_width_mm: float | None = None,
    depth_label: str = "Standard",
    solidity_label: str = "Standard",
    contour_fidelity: str = "outside",
    *,
    geometry_semantics: str = "legacy_svg",
):
    """
    Point d'entree principal : SVG -> maillage 3D pret pour Bambu Studio.

    target_max_dimension_mm : si renseigne, met a l'echelle le SVG pour que
    la plus grande dimension de decoupe atteigne cette valeur (mm).
    target_cutting_width_mm : legacy — largeur seule (tests / API historique).
    geometry_semantics : ``legacy_svg`` (défaut) ou ``resolved_motif`` (Atelier).
    """
    main, islands = load_polygons(
        svg_path, params, geometry_semantics=geometry_semantics
    )

    scale_factor = 1.0
    if target_max_dimension_mm is not None:
        main, islands, scale_factor = scale_shapes_to_max_dimension(
            main, islands, target_max_dimension_mm
        )
    elif target_cutting_width_mm is not None:
        main, islands, scale_factor = scale_shapes_to_width(
            main, islands, target_cutting_width_mm
        )

    islands = [
        island for island in islands if is_viable_cutter_shape(island, params)
        or is_solid_island(island, params)
    ]

    if not is_viable_cutter_shape(main, params):
        raise ValueError(
            "La forme est trop petite pour cette largeur et ces réglages. "
            "Augmentez la largeur ou réduisez la finesse de coupe."
        )

    main, islands = apply_contour_fidelity_to_shapes(
        main, islands, params, contour_fidelity
    )

    if not is_viable_cutter_shape(main, params):
        raise ValueError(
            "La forme est trop petite pour la fidélité du contour choisie. "
            "Réduisez l'épaisseur de lame ou choisissez « Extérieur »."
        )

    mesh, main_ribs, bridge_ribs, rib_messages = assemble_cutter(
        main, islands, params
    )

    frame_origin, frame_size = cutting_frame_from_main(main, params)

    info = GenerationInfo(
        cutting_width_mm=cutting_width(main),
        cutting_size_mm=frame_size,
        cutting_frame_origin=frame_origin,
        depth=depth_label,
        solidity=solidity_label,
        total_height=total_height(params),
        watertight=mesh.is_watertight,
        main_area=main.area,
        island_areas=[island.area for island in islands if is_viable_cutter_shape(island, params) or is_solid_island(island, params)],
        main_ribs_count=main_ribs,
        bridge_ribs_count=bridge_ribs,
        scale_factor=scale_factor,
        messages=rib_messages + [f"Formes SVG : 1 principale + {len(islands)} ilot(s)."],
    )
    return mesh, info


def mesh_to_stl_bytes(mesh: trimesh.Trimesh) -> bytes:
    """Exporte le maillage en STL binaire dans un buffer memoire."""
    return mesh.export(file_type="stl")


def simplify_mesh_for_preview(mesh: trimesh.Trimesh, max_faces: int = 8000):
    """Reduit le nombre de faces pour un apercu 3D plus fluide."""
    if len(mesh.faces) <= max_faces:
        return mesh
    try:
        current = mesh
        for _ in range(6):
            if len(current.faces) <= max_faces:
                return current
            ratio = 1.0 - (max_faces / len(current.faces))
            ratio = min(max(ratio, 0.02), 0.99)
            simplified = current.simplify_quadric_decimation(ratio)
            if len(simplified.faces) >= len(current.faces):
                return current
            current = simplified
        return current
    except Exception:
        # Si la simplification echoue, on garde le maillage complet
        return mesh


def prepare_mesh_for_preview(
    mesh: trimesh.Trimesh,
    frame_origin: tuple[float, float, float],
    *,
    simplify: bool = True,
    max_faces: int = 8000,
):
    """
    Prepare le maillage pour l'apercu : origine au coin bas de la zone de coupe.
    La simplification est optionnelle (Plotly legacy) — desactivee pour le GLB MVP.
    """
    preview = mesh.copy()
    if simplify:
        preview = simplify_mesh_for_preview(preview, max_faces)
    preview.apply_translation([-frame_origin[0], -frame_origin[1], -frame_origin[2]])
    return preview


def _preview_axis(title: str, vmin: float, vmax: float, pad: float) -> dict:
    return dict(
        title=dict(text=title, font=dict(size=12)),
        range=[vmin - pad, vmax + pad],
        showbackground=True,
        backgroundcolor="rgba(245, 247, 250, 1)",
        gridcolor="rgba(180, 190, 200, 0.4)",
        zeroline=True,
        zerolinecolor="rgba(220, 80, 60, 0.85)",
        zerolinewidth=2,
        tickformat=".0f",
        ticksuffix=" mm",
    )


def build_preview_figure(
    mesh: trimesh.Trimesh,
    cutting_frame_origin: tuple[float, float, float],
    overlay_polygons: list | None = None,
):
    """
    Figure Plotly 3D : volumes + contours SVG superposés.
    """
    from preview_helpers import build_multibody_preview_figure

    return build_multibody_preview_figure(
        mesh,
        cutting_frame_origin,
        prepare_mesh_for_preview,
        _preview_axis,
        overlay_polygons=overlay_polygons,
        flip_y=True,
    )
