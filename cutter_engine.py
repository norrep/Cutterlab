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

# Poignée : jonction lame/poignée au même plan Z (pas de chevauchement — évite z-fighting).
HANDLE_Z_OVERLAP_MM = 0.0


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
    # Ergonomics confort poignée (Sprint 6.5.5) — 0 = comportement legacy.
    handle_top_chamfer_mm: float = 0.0
    handle_transition_chamfer_mm: float = 0.0


@dataclass
class CutterSemanticRegions:
    """Provenance géométrique avant union — même orientation que le mesh fabrication."""

    wall: trimesh.Trimesh
    handle: trimesh.Trimesh
    ribs: list[trimesh.Trimesh] = field(default_factory=list)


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
    semantic_regions: CutterSemanticRegions | None = None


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


def load_polygons(svg_path: str, params: CutterParams):
    """Lit tous les contours fermés du SVG (paths simples et composés)."""
    min_load_area = max(params.min_island_area * 0.01, 0.01)
    polygons = load_all_closed_polygons(svg_path, params.samples, min_load_area)
    main = polygons[0]
    islands = polygons[1:]
    return main, islands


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


def make_ring(outer, wall_thickness):
    inner = outer.buffer(-wall_thickness)
    if inner.is_empty:
        raise ValueError(
            f"Forme trop petite pour une paroi de {wall_thickness} mm."
        )
    return outer.difference(inner)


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


def _profile_inset(profile, inset_mm: float):
    """Réduit le profil 2D — chanfrein paramétrique (anneau poignée)."""
    if inset_mm <= 1e-9:
        return profile
    shrunk = profile.buffer(-inset_mm)
    if shrunk.is_empty:
        return profile
    return shrunk


def _bounded_handle_chamfers(
    total_height: float,
    rim_thickness: float,
    top_chamfer: float,
    transition_chamfer: float,
) -> tuple[float, float]:
    """Borne les chanfreins pour rester imprimables et éviter les escaliers grossiers."""
    max_inset = rim_thickness * HANDLE_COMFORT_MAX_INSET_FRACTION
    max_zone = total_height * HANDLE_COMFORT_MAX_HEIGHT_FRACTION
    top = max(0.0, min(top_chamfer, max_inset, max_zone))
    trans = max(0.0, min(transition_chamfer, max_inset, max_zone))
    if top + trans > total_height * 0.72:
        scale = (total_height * 0.72) / max(top + trans, 1e-6)
        top *= scale
        trans *= scale
    return top, trans


def _resample_ring_coords(
    coords,
    count: int,
    *,
    centroid: tuple[float, float] | None = None,
) -> list[tuple[float, float]]:
    """Rééchantillonne un anneau — par angle si centroïde fourni (correspondance loft)."""
    ring_pts = np.asarray(list(coords)[:-1], dtype=float)
    if len(ring_pts) < 3:
        return list(coords)[:-1]

    if centroid is not None:
        cx, cy = centroid
        angles = np.arctan2(ring_pts[:, 1] - cy, ring_pts[:, 0] - cx)
        order = np.argsort(angles)
        ring_pts = ring_pts[order]
        angles = angles[order]
        angles = np.unwrap(angles)
        span = angles[-1] - angles[0]
        if span <= 1e-6:
            span = 2 * np.pi
        targets = angles[0] + (np.arange(count) / count) * span
        xs = np.interp(targets, angles, ring_pts[:, 0])
        ys = np.interp(targets, angles, ring_pts[:, 1])
        return [(float(x), float(y)) for x, y in zip(xs, ys)]

    ring = LineString(list(coords))
    if ring.length < 1e-6:
        return list(coords)[:-1]
    return [
        ring.interpolate((i / count) * ring.length).coords[0] for i in range(count)
    ]


def _profile_at_handle_transition(
    outer,
    params: CutterParams,
    blade: float,
    t: float,
):
    """Morphose 2D lame (t=0) → poignée pleine (t=1) — continuité de section."""
    t = max(0.0, min(1.0, t))
    inner = outer.buffer(-blade)
    if inner.is_empty:
        return handle_profile(outer, params, blade)
    outer_limit = outer.buffer(params.rim_thickness * t)
    profile = outer_limit.difference(inner)
    if profile.is_empty:
        return make_ring(outer, blade)
    if profile.geom_type == "MultiPolygon":
        profile = max(profile.geoms, key=lambda part: part.area)
    return profile


def _loft_polygon_pair(
    bottom,
    top,
    height: float,
    z_offset: float,
    *,
    correspondence_origin: tuple[float, float] | None = None,
) -> trimesh.Trimesh:
    """Surface réglée unique entre deux profils 2D — une pente, pas de marches."""
    if height <= 1e-6:
        return extrude_shape(bottom, 1e-6, z_offset=z_offset)
    if bottom.is_empty or top.is_empty:
        raise ValueError("Profil loft vide.")

    if bottom.geom_type == "MultiPolygon":
        bottom = max(bottom.geoms, key=lambda part: part.area)
    if top.geom_type == "MultiPolygon":
        top = max(top.geoms, key=lambda part: part.area)

    sample_count = max(
        48,
        min(192, int(max(bottom.exterior.length, top.exterior.length) * 1.5)),
    )
    if correspondence_origin is not None:
        cx, cy = correspondence_origin

        def _ring_resample(coords):
            return _resample_ring_coords(
                coords, sample_count, centroid=(cx, cy)
            )
    else:

        def _ring_resample(coords):
            return _resample_ring_coords(coords, sample_count)

    b_ext = _ring_resample(bottom.exterior.coords)
    t_ext = _ring_resample(top.exterior.coords)
    has_hole = bool(bottom.interiors) and bool(top.interiors)

    z0 = float(z_offset)
    z1 = float(z_offset + height)
    vertices: list[list[float]] = []
    faces: list[list[int]] = []

    def _add_quad(a: int, b: int, c: int, d: int) -> None:
        faces.append([a, b, c])
        faces.append([a, c, d])

    for pt in b_ext:
        vertices.append([pt[0], pt[1], z0])
    for pt in t_ext:
        vertices.append([pt[0], pt[1], z1])

    ext_base = 0
    ext_top = sample_count

    if has_hole:
        b_int = _ring_resample(bottom.interiors[0].coords)
        t_int = _ring_resample(top.interiors[0].coords)
        int_base = len(vertices)
        for pt in b_int:
            vertices.append([pt[0], pt[1], z0])
        int_top = len(vertices)
        for pt in t_int:
            vertices.append([pt[0], pt[1], z1])

        for i in range(sample_count):
            j = (i + 1) % sample_count
            _add_quad(
                ext_base + i,
                ext_base + j,
                ext_top + j,
                ext_top + i,
            )
            _add_quad(
                int_top + i,
                int_top + j,
                int_base + j,
                int_base + i,
            )
            _add_quad(
                ext_base + i,
                ext_base + j,
                int_base + j,
                int_base + i,
            )
            _add_quad(
                ext_top + i,
                ext_top + j,
                int_top + j,
                int_top + i,
            )
    else:
        centroid_b = np.mean(np.asarray(b_ext), axis=0)
        centroid_t = np.mean(np.asarray(t_ext), axis=0)
        cb = len(vertices)
        vertices.append([float(centroid_b[0]), float(centroid_b[1]), z0])
        ct = len(vertices)
        vertices.append([float(centroid_t[0]), float(centroid_t[1]), z1])
        for i in range(sample_count):
            j = (i + 1) % sample_count
            _add_quad(ext_base + i, ext_base + j, ext_top + j, ext_top + i)
            faces.append([cb, ext_base + j, ext_base + i])
            faces.append([ct, ext_top + i, ext_top + j])

    mesh = trimesh.Trimesh(vertices=np.asarray(vertices), faces=np.asarray(faces))
    mesh.merge_vertices()
    mesh.fix_normals()
    return mesh


def _extrude_handle_with_comfort(
    profile,
    total_height: float,
    z_offset: float,
    *,
    top_chamfer: float,
    transition_chamfer: float,
    rim_thickness: float,
    outer,
    params: CutterParams,
    blade: float,
) -> trimesh.Trimesh:
    """Poignée confort — transition bas + corps + chanfrein haut en lofts continus."""
    top, trans = _bounded_handle_chamfers(
        total_height,
        rim_thickness,
        top_chamfer,
        transition_chamfer,
    )
    if top <= 1e-6 and trans <= 1e-6:
        return extrude_shape(profile, total_height, z_offset=z_offset)

    top_inset = min(
        top * HANDLE_COMFORT_TOP_INSET_SCALE,
        rim_thickness * HANDLE_COMFORT_MAX_INSET_FRACTION,
    )
    origin = (float(outer.centroid.x), float(outer.centroid.y))
    meshes: list[trimesh.Trimesh] = []
    z = z_offset

    if trans > 1e-6:
        ring_profile = _profile_at_handle_transition(outer, params, blade, 0.0)
        meshes.append(
            _loft_polygon_pair(
                ring_profile,
                profile,
                trans,
                z,
                correspondence_origin=origin,
            )
        )
        z += trans

    body_h = total_height - trans - top
    if body_h > 1e-6:
        meshes.append(extrude_shape(profile, body_h, z_offset=z))
        z += body_h

    if top > 1e-6 and top_inset > 1e-6:
        top_profile = _profile_inset(profile, top_inset)
        meshes.append(_loft_polygon_pair(profile, top_profile, top, z))

    if len(meshes) == 1:
        return meshes[0]
    return concatenate_meshes(meshes)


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


def _rib_anchor_overlap(params: CutterParams) -> float:
    return params.rib_penetration + RIB_ANCHOR_OVERLAP_MM


def rib_effective_width(params: CutterParams) -> float:
    """Section nervure = section poignée (Sprint 6.5.5 bis)."""
    return params.rim_thickness


def _rib_half_width(params: CutterParams) -> float:
    return params.rim_thickness / 2.0


def rib_blade_material_zone(outer, params: CutterParams):
    """Zone 2D matérielle lame (anneau de coupe) — ancrage des nervures."""
    inner = inner_cavity(outer, params)
    if inner.is_empty:
        return make_ring(outer, params.blade_thickness)
    return outer.difference(inner)


def rib_span_allowed_zone(outer, params: CutterParams, islands=None):
    """Corridor nervure : lame + cavité + profil poignée (section pleine)."""
    islands = islands or []
    ring = rib_blade_material_zone(outer, params)
    cavity = effective_cavity(outer, islands, params)
    handle = handle_profile(outer, params)
    return ring.union(cavity).union(handle)


def rib_span_through_blade(outer, params: CutterParams, angle_deg, islands=None):
    """Corde intérieure traversant la cavité — ancrée dans les parois de lame."""
    islands = islands or []
    cavity = effective_cavity(outer, islands, params)
    chord = chord_through_center(cavity, angle_deg)
    if chord is None or chord.length < params.min_cavity_width:
        return None
    return chord


# ---------------------------------------------------------------------------
# Construction des pieces
# ---------------------------------------------------------------------------

# Hauteur du bandeau de coupe (vert) en mm — région GLB séparée pour le Hero Moment.
CUTTING_ZONE_HEIGHT_MM = 1.0

# Poignée confort (Sprint 6.5.5) — lofts réglés, pas de tranches.
HANDLE_COMFORT_MAX_HEIGHT_FRACTION = 0.42
HANDLE_COMFORT_MAX_INSET_FRACTION = 0.48
HANDLE_COMFORT_TOP_INSET_SCALE = 0.95

# Ancrage nervures dans la lame — Sprint 6.5.5 bis.
RIB_ANCHOR_OVERLAP_MM = 1.2


def _wall_total_height(params: CutterParams) -> float:
    return rim_z_start(params)


def build_wall(outer, params: CutterParams, blade_thickness: float | None = None):
    """Paroi fine creuse : pied + zone de coupe (s'arrête sous la poignée)."""
    total_h = _wall_total_height(params)
    blade = blade_thickness if blade_thickness is not None else params.blade_thickness
    ring = make_ring(outer, blade)
    return extrude_shape(ring, total_h, z_offset=0.0)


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
    blade = blade_thickness if blade_thickness is not None else params.blade_thickness
    return _extrude_handle_with_comfort(
        profile,
        params.rim_height,
        rim_z_start(params),
        top_chamfer=params.handle_top_chamfer_mm,
        transition_chamfer=params.handle_transition_chamfer_mm,
        rim_thickness=params.rim_thickness,
        outer=outer,
        params=params,
        blade=blade,
    )


def build_wall_and_handle(
    outer,
    params: CutterParams,
    blade_thickness: float | None = None,
) -> tuple[trimesh.Trimesh, trimesh.Trimesh]:
    blade = blade_thickness if blade_thickness is not None else params.blade_thickness
    wall = build_wall(outer, params, blade)
    handle = build_handle(outer, params, blade)
    handle_z_bottom = rim_z_start(params)
    handle_z_top = rim_z_start(params) + params.rim_height
    handle = attach_cutter_handle_badge(
        handle,
        outer,
        rim_thickness=params.rim_thickness,
        handle_z_bottom=handle_z_bottom,
        handle_z_top=handle_z_top,
    )
    return wall, handle


def build_cutter_parts(outer, params: CutterParams, blade_thickness: float | None = None):
    return list(build_wall_and_handle(outer, params, blade_thickness))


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


def rib_arm_allowed_zone(outer, params: CutterParams):
    """Zone autorisée pour les bras de nervure — tolère les petits îlots."""
    handle = handle_profile(outer, params)
    try:
        ring = make_ring(outer, params.blade_thickness)
    except ValueError:
        return handle
    return handle.union(ring)


def rib_outer_limit(outer, params: CutterParams):
    return outer.buffer(params.rim_thickness)


def rib_clip_envelope(outer, params: CutterParams):
    """Silhouette externe max — nervure ne dépasse pas de la poignée/lame."""
    return rib_outer_limit(outer, params)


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
):
    extended = extend_segment(segment, overlap_start, overlap_end)
    rib_2d = extended.buffer(_rib_half_width(params), cap_style=1, join_style=2)
    rib_2d = rib_2d.intersection(allowed_zone)
    if clip_envelope is not None and not rib_2d.is_empty:
        rib_2d = rib_2d.intersection(clip_envelope)
    if rib_2d.is_empty:
        return None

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
    parts = [p for p in parts if p is not None]
    if not parts:
        raise ValueError("Aucune piece a assembler.")
    if len(parts) == 1:
        return parts[0]
    try:
        return trimesh.boolean.union(parts, engine="manifold")
    except Exception:
        return trimesh.util.concatenate(parts)


def concatenate_meshes(parts):
    """Assemble des pièces séparées sans fusion booléenne (préserve les ilots SVG)."""
    parts = [p for p in parts if p is not None]
    if not parts:
        raise ValueError("Aucune piece a assembler.")
    if len(parts) == 1:
        return parts[0]
    return trimesh.util.concatenate(parts)


def build_connected_rib(outer, angle_deg, z_bottom, z_top, params, islands=None):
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
    )


def rib_height_bounds(params: CutterParams):
    """Hauteur nervure = hauteur poignée (Sprint 6.5.5 bis)."""
    z_bottom = rim_z_start(params)
    z_top = rim_z_start(params) + params.rim_height
    return z_bottom, z_top


def build_bridge_rib(main, island, z_bottom, z_top, params):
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
    )


def build_ribs(outer, params: CutterParams, islands=None):
    islands = islands or []
    if params.main_ribs_max <= 0:
        return [], 0, 0, ["Nervures principales : désactivées (stratégie structure)."]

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

        for angle_deg in angles[: params.main_ribs_max]:
            rib = build_connected_rib(
                outer, angle_deg, z_bottom, z_top, params, islands
            )
            if rib is not None:
                cavity_ribs.append(rib)

        messages.append(
            f"Nervures principales : {len(cavity_ribs)} "
            f"({z_top - z_bottom:.0f} mm)."
        )

    bridge_ribs = []
    for island in islands:
        bridge = build_bridge_rib(
            outer, island, z_bottom, z_top, params
        )
        if bridge is not None:
            bridge_ribs.append(bridge)

    if bridge_ribs:
        messages.append(
            f"Ponts secondaires : {len(bridge_ribs)} piece(s) reliee(s)."
        )

    return cavity_ribs + bridge_ribs, len(cavity_ribs), len(bridge_ribs), messages


def make_watertight(mesh):
    mesh.fix_normals()
    if mesh.is_watertight:
        return mesh
    mesh.merge_vertices()
    mesh.update_faces(mesh.nondegenerate_faces())
    mesh.remove_unreferenced_vertices()
    mesh.fix_normals()
    try:
        trimesh.repair.fill_holes(mesh)
        mesh.fix_normals()
    except Exception:
        pass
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


def _build_semantic_regions(
    wall: trimesh.Trimesh,
    handle: trimesh.Trimesh,
    ribs: list[trimesh.Trimesh],
    params: CutterParams,
) -> CutterSemanticRegions:
    """Copies orientées impression — géométrie source avant fusion booléenne."""
    return CutterSemanticRegions(
        wall=flip_for_printing(wall.copy(), params),
        handle=flip_for_printing(handle.copy(), params),
        ribs=[flip_for_printing(rib.copy(), params) for rib in ribs],
    )


def _assemble_main_shell(
    wall: trimesh.Trimesh,
    handle: trimesh.Trimesh,
    ribs: list[trimesh.Trimesh],
) -> trimesh.Trimesh:
    """Fusion monobloc : booléen lame+nervures puis +poignée."""
    try:
        if ribs:
            blade_core = union_meshes([wall, *ribs])
            return union_meshes([blade_core, handle])
        return union_meshes([wall, handle])
    except Exception:
        return concatenate_meshes([wall, handle, *ribs])


def assemble_cutter(main, islands, params: CutterParams):
    wall, handle = build_wall_and_handle(main, params)

    island_parts: list[trimesh.Trimesh] = []
    used_islands = []
    solid_count = 0
    for island in islands:
        parts_for_island = build_island_parts(island, params)
        if not parts_for_island:
            continue
        island_parts.extend(parts_for_island)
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

    semantic_regions = _build_semantic_regions(wall, handle, ribs, params)
    main_shell = _assemble_main_shell(wall, handle, ribs)
    parts: list[trimesh.Trimesh] = [main_shell, *island_parts]

    model = concatenate_meshes(parts)
    model = make_watertight(model)
    model = flip_for_printing(model, params)
    return model, main_count, bridge_count, rib_messages, semantic_regions


def generate_cutter(
    svg_path: str,
    params: CutterParams,
    target_max_dimension_mm: float | None = None,
    target_cutting_width_mm: float | None = None,
    depth_label: str = "Standard",
    solidity_label: str = "Standard",
    contour_fidelity: str = "outside",
):
    """
    Point d'entree principal : SVG -> maillage 3D pret pour Bambu Studio.

    target_max_dimension_mm : si renseigne, met a l'echelle le SVG pour que
    la plus grande dimension de decoupe atteigne cette valeur (mm).
    target_cutting_width_mm : legacy — largeur seule (tests / API historique).
    """
    main, islands = load_polygons(svg_path, params)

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

    mesh, main_ribs, bridge_ribs, rib_messages, semantic_regions = assemble_cutter(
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
        semantic_regions=semantic_regions,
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
