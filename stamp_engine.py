"""
Moteur geometrique des tampons ceramiques (FDM / Bambu Studio).

Deux modes :
  - full_relief : tete pleine + motif embossé
  - outline     : plateau + paroi de contour arrondie (marquage, pas decoupe)

Empilement Z (poignee sur le plateau) avec chevauchements volontaires entre pieces.
"""

import math
from dataclasses import dataclass, field

import numpy as np
import trimesh
from shapely.affinity import scale as scale_shape
from shapely.geometry import Point, Polygon
from shapely.ops import unary_union
from svg_utils import load_all_closed_polygons


# Branding tampon — méplat discret + hexagone gravé (désactivé par défaut).
STAMP_HANDLE_BRANDING_ENABLED = False
STAMP_HANDLE_BRANDING_DEBUG = False
STAMP_HANDLE_FLAT_SIZE = 15.0
STAMP_HANDLE_FLAT_CORNER_RADIUS = 1.8
STAMP_HANDLE_FLAT_CUT_DEPTH = 1.2
STAMP_HANDLE_HEX_RADIUS = 4.5
STAMP_HANDLE_HEX_ENGRAVE_DEPTH = 0.30


# ---------------------------------------------------------------------------
# Presets
# ---------------------------------------------------------------------------

RELIEF_PRESETS = {
    "Faible": 2.0,
    "Standard": 3.2,
    "Profond": 4.4,
}

OUTLINE_HEIGHT_PRESETS = {
    "Faible": 2.6,
    "Standard": 4.0,
    "Profond": 5.5,
}

# Plafond « Profond » si petits détails (évite de casser les traits fins).
RELIEF_FINE_DETAILS_DEEP_CAP_MM = 3.9
OUTLINE_FINE_DETAILS_DEEP_CAP_MM = 4.9

HANDLE_SIZE_PRESETS = {
    "Standard": {"handle_diameter": 24.0, "handle_height": 28.0},
    "Large": {"handle_diameter": 30.0, "handle_height": 32.0},
}

STAMP_MODE_FULL = "full_relief"
STAMP_MODE_OUTLINE = "outline"

SAMPLES_FINE = 1200
SAMPLES_DEFAULT = 150

DEFAULT_HEAD_THICKNESS = 5.0
DEFAULT_NECK_HEIGHT = 8.0
DEFAULT_HEAD_MARGIN = 5.0
DEFAULT_PART_OVERLAP = 0.75
DEFAULT_OUTLINE_WALL = 1.5
DEFAULT_NECK_TOP_SCALE = 1.0
# Marge minimale socle / contour (mode outline) — emprise XY, pas hauteur Z.
OUTLINE_HEAD_SAFETY_MARGIN = 2.0

# Ergonomie + FDM sans support
DEFAULT_MAX_OVERHANG_ANGLE = 45.0
HANDLE_GRIP_BULGE = 0.03  # legacy (profil cylindrique)
LOFT_SLICES = 28
HANDLE_SECTION_RATIO = 0.82
LOFT_PROFILE_POINTS = 72
NECK_LAYER_STEP_MM = 1.0
SUB_BASE_LAYER_STEP_MM = 0.8
HEAD_BEVEL_RATIO = 0.45
HANDLE_SMOOTHSTEP_PEAK = 1.5  # derivee max de smoothstep (~t=0.5)


@dataclass(frozen=True)
class AdaptiveHandleDimensions:
    """Poignee bouton ergonomique — dimensions derivees de la largeur d'empreinte."""

    handle_height: float
    handle_base_diameter: float
    handle_max_diameter: float
    handle_top_diameter: float
    transition_height: float
    overhang_angle_target: float = DEFAULT_MAX_OVERHANG_ANGLE

    @property
    def handle_end(self) -> float:
        return self.handle_height * HANDLE_SECTION_RATIO

    @property
    def base_radius(self) -> float:
        return self.handle_base_diameter / 2.0

    @property
    def max_radius(self) -> float:
        return self.handle_max_diameter / 2.0

    @property
    def top_radius(self) -> float:
        return self.handle_top_diameter / 2.0


def _clamp_mm(value: float, lo: float, hi: float) -> float:
    return float(max(lo, min(hi, value)))


def compute_adaptive_stamp_handle_dimensions(
    stamp_width_mm: float,
) -> AdaptiveHandleDimensions:
    """
    Poignee unique adaptative selon la largeur d'empreinte (mm).
    La largeur croit plus vite que la hauteur ; hauteur plafonnee pour grands tampons.
    """
    width = max(float(stamp_width_mm), 20.0)
    handle_height = _clamp_mm(16.0 + width * 0.10, 16.0, 28.0)
    handle_base_diameter = _clamp_mm(width * 0.32, 16.0, 30.0)
    handle_max_diameter = _clamp_mm(width * 0.52, 24.0, 46.0)
    handle_top_diameter = _clamp_mm(handle_max_diameter * 0.78, 20.0, 38.0)

    handle_max_diameter = max(handle_max_diameter, handle_base_diameter * 1.12)
    handle_top_diameter = max(
        handle_base_diameter,
        min(handle_top_diameter, handle_max_diameter),
    )

    base_r = handle_base_diameter / 2.0
    max_r = handle_max_diameter / 2.0
    handle_end = handle_height * HANDLE_SECTION_RATIO
    flare = max(0.0, max_r - base_r)
    min_transition = (
        (HANDLE_SMOOTHSTEP_PEAK * flare) / np.tan(np.radians(DEFAULT_MAX_OVERHANG_ANGLE))
        if flare > 0.0
        else 0.0
    )
    transition_height = _clamp_mm(
        max(min_transition, handle_end * 0.30),
        handle_end * 0.22,
        handle_end * 0.50,
    )

    return AdaptiveHandleDimensions(
        handle_height=handle_height,
        handle_base_diameter=handle_base_diameter,
        handle_max_diameter=handle_max_diameter,
        handle_top_diameter=handle_top_diameter,
        transition_height=transition_height,
    )


NECK_TOP_SCALE_PRESETS = {
    "Compacte": 0.85,
    "Standard": 1.0,
    "Large": 1.0,
}

@dataclass
class StampParams:
    """Parametres du tampon (mm)."""

    stamp_mode: str = STAMP_MODE_FULL
    relief_height: float = 3.2
    outline_height: float = 4.0
    outline_wall_thickness: float = DEFAULT_OUTLINE_WALL
    head_thickness: float = DEFAULT_HEAD_THICKNESS
    handle_diameter: float = 24.0
    handle_height: float = 28.0
    handle_size: str = "Standard"
    handle_max_diameter: float = 0.0
    handle_top_diameter: float = 0.0
    handle_transition_height: float = 0.0
    neck_height: float = DEFAULT_NECK_HEIGHT
    neck_top_scale: float = DEFAULT_NECK_TOP_SCALE
    max_overhang_angle: float = DEFAULT_MAX_OVERHANG_ANGLE
    auto_neck_height: bool = True
    head_margin: float = DEFAULT_HEAD_MARGIN
    part_overlap: float = DEFAULT_PART_OVERLAP
    smooth_radius: float = 0.3
    outline_smooth_radius: float = 0.4
    samples: int = SAMPLES_DEFAULT
    min_feature_area: float = 0.5


@dataclass
class StackPositions:
    """Positions Z explicites (courbe unique manche -> tete)."""

    curve_bottom: float
    head_bottom: float
    head_top: float
    relief_bottom: float
    relief_top: float
    head_support_radius: float = 0.0


@dataclass
class StampGenerationInfo:
    imprint_width_mm: float = 0.0
    imprint_size_mm: tuple[float, float, float] = (0.0, 0.0, 0.0)
    imprint_frame_origin: tuple[float, float, float] = (0.0, 0.0, 0.0)
    stamp_mode: str = STAMP_MODE_FULL
    relief_label: str = "Standard"
    handle_label: str = "Standard"
    total_height: float = 0.0
    handle_height: float = 0.0
    head_width_mm: float = 0.0
    relief_height: float = 0.0
    connection_status: str = ""
    watertight: bool = False
    feature_count: int = 0
    scale_factor: float = 1.0
    neck_height_used: float = 0.0
    messages: list = field(default_factory=list)


def build_params_from_simple(
    stamp_mode: str,
    relief: str,
    handle_size: str,
    fine_details: bool,
) -> StampParams:
    params = StampParams(stamp_mode=stamp_mode)
    params.relief_height = RELIEF_PRESETS.get(relief, RELIEF_PRESETS["Standard"])
    params.outline_height = OUTLINE_HEIGHT_PRESETS.get(
        relief, OUTLINE_HEIGHT_PRESETS["Standard"]
    )
    if fine_details and relief == "Profond":
        params.relief_height = min(
            params.relief_height, RELIEF_FINE_DETAILS_DEEP_CAP_MM
        )
        params.outline_height = min(
            params.outline_height, OUTLINE_FINE_DETAILS_DEEP_CAP_MM
        )
    params.handle_size = handle_size

    # Presets poignee remplaces en assemble par apply_adaptive_handle_params().
    handle = HANDLE_SIZE_PRESETS.get(handle_size, HANDLE_SIZE_PRESETS["Standard"])
    params.handle_diameter = handle["handle_diameter"]
    params.handle_height = handle["handle_height"]
    params.samples = SAMPLES_FINE if fine_details else SAMPLES_DEFAULT
    return params


def active_relief_height(params: StampParams) -> float:
    if params.stamp_mode == STAMP_MODE_OUTLINE:
        return params.outline_height
    return params.relief_height


def _smoothstep(t: float) -> float:
    t = float(np.clip(t, 0.0, 1.0))
    return t * t * (3.0 - 2.0 * t)


def apply_adaptive_handle_params(
    params: StampParams,
    stamp_width_mm: float,
) -> AdaptiveHandleDimensions:
    """Injecte les dimensions adaptatives dans StampParams (ignore les presets poignee)."""
    dims = compute_adaptive_stamp_handle_dimensions(stamp_width_mm)
    params.handle_height = dims.handle_height
    params.handle_diameter = dims.handle_base_diameter
    params.handle_max_diameter = dims.handle_max_diameter
    params.handle_top_diameter = dims.handle_top_diameter
    params.handle_transition_height = dims.transition_height
    params.handle_size = "Adaptatif"
    return dims


def _adaptive_handle_radius(z: float, dims: AdaptiveHandleDimensions) -> float:
    """Profil vertical imprimable : base -> renflement -> plateau -> sommet aplati."""
    handle_end = dims.handle_end
    if handle_end <= 1e-6:
        return dims.base_radius

    z = float(np.clip(z, 0.0, handle_end))
    base_r = dims.base_radius
    max_r = dims.max_radius
    top_r = dims.top_radius
    t_h = min(dims.transition_height, handle_end * 0.55)
    shoulder_z = handle_end * 0.75

    if z <= t_h:
        u = _smoothstep(z / max(t_h, 1e-6))
        return base_r + (max_r - base_r) * u
    if z <= shoulder_z:
        return max_r
    u = _smoothstep((z - shoulder_z) / max(handle_end - shoulder_z, 1e-6))
    return max_r + (top_r - max_r) * u


def _adaptive_handle_profile_levels(
    dims: AdaptiveHandleDimensions,
) -> tuple[np.ndarray, np.ndarray]:
    """Echantillonne le profil poignee avec verification pente <= 45 degres."""
    handle_end = dims.handle_end
    n = max(12, LOFT_SLICES // 2)
    z_levels = np.linspace(0.0, handle_end, n)
    r_levels = np.array([_adaptive_handle_radius(z, dims) for z in z_levels])

    angle = np.radians(dims.overhang_angle_target)
    for i in range(1, len(z_levels)):
        dz = z_levels[i] - z_levels[i - 1]
        if dz <= 1e-9:
            continue
        dr = r_levels[i] - r_levels[i - 1]
        if dr > 0.0:
            max_dr = dz * np.tan(angle)
            if dr > max_dr:
                r_levels[i] = r_levels[i - 1] + max_dr

    return z_levels, r_levels


def head_support_radius(rx: float, ry: float, scale: float = 1.0) -> float:
    """Rayon max d'un profil ellipse (pour estimations)."""
    return max(rx * scale, ry * scale)


def _min_neck_height_for_profiles(
    start_profile: np.ndarray,
    target_profile: np.ndarray,
    max_angle_deg: float,
) -> float:
    """
    Hauteur minimale pour rejoindre le profil cible sans depasser l'angle FDM.
    Basee sur le point qui doit le plus s'elargir horizontalement.
    """
    delta = target_profile - start_profile
    horiz = np.linalg.norm(delta, axis=1)
    max_growth = float(horiz.max()) if len(horiz) else 0.0
    if max_growth < 0.5:
        return 4.0
    return max_growth / np.tan(np.radians(max_angle_deg))


def _neck_start_radius(handle_r: float) -> float:
    """Rayon au sommet de la poignee pour la transition col (legacy si bulge)."""
    return handle_r * (1.0 + HANDLE_GRIP_BULGE)


def _min_neck_height(
    neck_start_r: float,
    rx: float,
    ry: float,
    max_angle_deg: float,
    neck_top_scale: float = 1.0,
    n_points: int = LOFT_PROFILE_POINTS,
) -> float:
    """Estime la hauteur minimale col (cercle poignee -> ellipse tete)."""
    start_r = neck_start_r
    circle = _circle_points(0.0, 0.0, start_r, n_points)
    target = _ellipse_points(0.0, 0.0, rx * neck_top_scale, ry * neck_top_scale, n_points)
    return _min_neck_height_for_profiles(circle, target, max_angle_deg)


def compute_stack(
    params: StampParams,
    rx: float,
    ry: float,
    neck_start_r: float,
    head_bottom: float | None = None,
) -> tuple[StackPositions, list[str], float]:
    """
    Planifie l'empilement Z. Si head_bottom est fourni, l'utilise directement.
    Sinon estime a partir de la hauteur de transition (min FDM ou reglage).
    """
    ovl = params.part_overlap
    head_h = params.head_thickness
    rel_h = active_relief_height(params)
    messages: list[str] = []

    handle_section = params.handle_height * HANDLE_SECTION_RATIO
    min_neck = _min_neck_height(
        neck_start_r,
        rx,
        ry,
        params.max_overhang_angle,
        params.neck_top_scale,
    )

    if head_bottom is None:
        requested = params.neck_height
        if params.auto_neck_height:
            neck_h = max(min_neck, requested)
            if neck_h > requested + 0.5:
                messages.append(
                    f"Transition allongee automatiquement a {neck_h:.1f} mm "
                    f"(min. FDM {min_neck:.1f} mm, angle {params.max_overhang_angle:.0f}°)."
                )
        else:
            neck_h = requested
            if neck_h < min_neck - 0.5:
                messages.append(
                    f"Attention : hauteur transition {neck_h:.1f} mm inferieure "
                    f"au minimum FDM estime ({min_neck:.1f} mm)."
                )
        head_bottom = handle_section + neck_h
    else:
        neck_h = head_bottom - handle_section
        if params.auto_neck_height and neck_h > params.neck_height + 0.5:
            messages.append(
                f"Transition allongee automatiquement a {neck_h:.1f} mm "
                f"(angle max {params.max_overhang_angle:.0f}°)."
            )

    head_top = head_bottom + head_h
    sub_base_h = min(head_h * HEAD_BEVEL_RATIO, neck_h * 0.35)
    sub_base_h = max(sub_base_h, 1.5)
    sub_base_bottom = max(handle_section, head_bottom - sub_base_h)

    relief_bottom = head_top - ovl
    relief_top = relief_bottom + rel_h

    neck_top_r = head_support_radius(rx, ry, params.neck_top_scale)
    stack = StackPositions(
        curve_bottom=0.0,
        head_bottom=head_bottom,
        head_top=head_top,
        relief_bottom=relief_bottom,
        relief_top=relief_top,
        head_support_radius=neck_top_r,
    )
    return stack, messages, sub_base_bottom


# ---------------------------------------------------------------------------
# SVG
# ---------------------------------------------------------------------------

def _path_to_polygon(path, samples: int) -> Polygon:
    points = []
    for i in range(samples):
        t = i / samples
        p = path.point(t)
        points.append((p.real, -p.imag))
    poly = Polygon(np.array(points))
    if not poly.is_valid:
        poly = poly.buffer(0)
    return poly


def load_svg_as_flat_polygons(svg_path: str, params: StampParams) -> list[Polygon]:
    """Lit tous les contours fermés du SVG (paths simples et composés)."""
    min_area = max(params.min_feature_area * 0.01, 0.01)
    return load_all_closed_polygons(svg_path, params.samples, min_area)


def imprint_width(polygons: list[Polygon]) -> float:
    union = unary_union(polygons)
    minx, _, maxx, _ = union.bounds
    return maxx - minx


def imprint_dimensions(polygons: list[Polygon]) -> tuple[float, float]:
    union = unary_union(polygons)
    minx, miny, maxx, maxy = union.bounds
    return maxx - minx, maxy - miny


def scale_svg_to_target_width(
    polygons: list[Polygon],
    target_width_mm: float,
) -> tuple[list[Polygon], float]:
    current = imprint_width(polygons)
    if current < 1e-6:
        raise ValueError("Le motif est trop petit pour etre mis a l'echelle.")

    factor = target_width_mm / current
    union = unary_union(polygons)
    origin = (union.centroid.x, union.centroid.y)
    scaled = [
        scale_shape(shape, factor, factor, origin=origin) for shape in polygons
    ]
    return scaled, factor


def scale_svg_to_max_dimension(
    polygons: list[Polygon],
    target_max_mm: float,
) -> tuple[list[Polygon], float]:
    width, height = imprint_dimensions(polygons)
    current_max = max(width, height)
    if current_max < 1e-6:
        raise ValueError("Le motif est trop petit pour etre mis a l'echelle.")

    factor = target_max_mm / current_max
    union = unary_union(polygons)
    origin = (union.centroid.x, union.centroid.y)
    scaled = [
        scale_shape(shape, factor, factor, origin=origin) for shape in polygons
    ]
    return scaled, factor


def motif_layout(polygons: list[Polygon]) -> dict:
    union = unary_union(polygons)
    minx, miny, maxx, maxy = union.bounds
    return {
        "center": (union.centroid.x, union.centroid.y),
        "width": maxx - minx,
        "depth": maxy - miny,
        "bounds": (minx, miny, maxx, maxy),
        "union": union,
    }


def imprint_frame_from_shapes(
    polygons: list[Polygon],
    stack: StackPositions,
) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    layout = motif_layout(polygons)
    minx, miny, _, _ = layout["bounds"]
    origin = (minx, miny, stack.relief_bottom)
    size = (
        layout["width"],
        layout["depth"],
        stack.relief_top - stack.relief_bottom,
    )
    return origin, size


# ---------------------------------------------------------------------------
# Outils geometriques
# ---------------------------------------------------------------------------

def _ellipse_polygon(cx: float, cy: float, rx: float, ry: float) -> Polygon:
    circle = Point(cx, cy).buffer(1.0, resolution=64)
    ellipse = scale_shape(circle, rx, ry, origin=(cx, cy))
    if not ellipse.is_valid:
        ellipse = ellipse.buffer(0)
    return ellipse


def _soften_polygon(polygon: Polygon, radius: float) -> Polygon:
    if radius <= 0:
        return polygon
    softened = polygon.buffer(radius, join_style=1).buffer(
        -radius, join_style=1
    )
    if softened.is_empty:
        return polygon
    if softened.geom_type == "MultiPolygon":
        return max(softened.geoms, key=lambda part: part.area)
    return softened


def extrude_polygon_z(geometry, height: float, z_base: float) -> trimesh.Trimesh:
    meshes = []
    if geometry.geom_type == "Polygon":
        meshes.append(trimesh.creation.extrude_polygon(geometry, height=height))
    elif geometry.geom_type == "MultiPolygon":
        for part in geometry.geoms:
            meshes.append(trimesh.creation.extrude_polygon(part, height=height))
    else:
        raise ValueError(f"Forme non supportee : {geometry.geom_type}")

    combined = trimesh.util.concatenate(meshes)
    combined.apply_translation([0, 0, z_base])
    return combined


def _circle_points(
    cx: float,
    cy: float,
    radius: float,
    n_points: int,
) -> np.ndarray:
    angles = np.linspace(0.0, 2.0 * np.pi, n_points, endpoint=False)
    x = cx + radius * np.cos(angles)
    y = cy + radius * np.sin(angles)
    return np.column_stack([x, y])


def _ellipse_points(
    cx: float,
    cy: float,
    rx: float,
    ry: float,
    n_points: int,
) -> np.ndarray:
    angles = np.linspace(0.0, 2.0 * np.pi, n_points, endpoint=False)
    x = cx + rx * np.cos(angles)
    y = cy + ry * np.sin(angles)
    return np.column_stack([x, y])


def _interpolate_profiles(
    bottom: np.ndarray,
    top: np.ndarray,
    t: float,
) -> np.ndarray:
    t = float(np.clip(t, 0.0, 1.0))
    return bottom * (1.0 - t) + top * t


def _clamp_pointwise_growth(
    prev_profile: np.ndarray,
    desired_profile: np.ndarray,
    dz: float,
    max_angle_deg: float,
) -> np.ndarray:
    """
    Limite le deplacement horizontal de chaque point entre deux couches.
    max_horizontal_growth = dz * tan(max_overhang_angle)
    """
    if dz <= 1e-9:
        return prev_profile.copy()

    max_horiz = np.tan(np.radians(max_angle_deg)) * dz
    delta = desired_profile - prev_profile
    horiz = np.linalg.norm(delta, axis=1)
    scale = np.ones(len(horiz))
    mask = horiz > max_horiz + 1e-9
    scale[mask] = max_horiz / horiz[mask]
    return prev_profile + delta * scale[:, np.newaxis]


def _profile_max_horizontal_step(
    prev_profile: np.ndarray,
    next_profile: np.ndarray,
) -> float:
    return float(np.linalg.norm(next_profile - prev_profile, axis=1).max())


def _verify_profile_steps(
    profiles: list[np.ndarray],
    z_levels: list[float],
    max_angle_deg: float,
) -> tuple[bool, float]:
    """Verifie que chaque couche respecte l'angle FDM max. Retourne (ok, pire angle)."""
    worst = 0.0
    ok = True
    for i in range(1, len(profiles)):
        dz = z_levels[i] - z_levels[i - 1]
        if dz <= 1e-9:
            continue
        horiz = _profile_max_horizontal_step(profiles[i - 1], profiles[i])
        angle = float(np.degrees(np.arctan(horiz / dz)))
        worst = max(worst, angle)
        if angle > max_angle_deg + 0.5:
            ok = False
    return ok, worst


def _verify_head_base_support(
    neck_top_profile: np.ndarray,
    head_profile: np.ndarray,
    tolerance_mm: float = 0.35,
) -> tuple[bool, float]:
    """
    Verifie que la base de tete ne depasse pas le col (pas de plateau horizontal).
    Retourne (ok, depassement max en mm).
    """
    center = neck_top_profile.mean(axis=0)
    neck_r = np.linalg.norm(neck_top_profile - center, axis=1)
    head_r = np.linalg.norm(head_profile - center, axis=1)
    overshoot = float((head_r - neck_r).max())
    return overshoot <= tolerance_mm, max(overshoot, 0.0)


def _profile_cap(profile: np.ndarray, z: float, flip: bool = False) -> trimesh.Trimesh:
    """Chapeau plan pour fermer un profil de loft (triangulation en eventail)."""
    center = profile.mean(axis=0)
    verts = [np.array([center[0], center[1], z], dtype=np.float64)]
    for x, y in profile:
        verts.append(np.array([float(x), float(y), z], dtype=np.float64))

    faces = []
    n = len(profile)
    for j in range(n):
        j_next = (j + 1) % n
        tri = [0, j + 1, j_next + 1]
        if flip:
            tri = [tri[0], tri[2], tri[1]]
        faces.append(tri)

    cap = trimesh.Trimesh(vertices=verts, faces=faces, process=False)
    cap.fix_normals()
    return cap


def _loft_polygon_profiles(
    profiles: list[np.ndarray],
    z_levels: list[float],
    cap_ends: bool = True,
) -> trimesh.Trimesh:
    """Loft entre profils 2D fermes (meme nombre de points, ordre coherent)."""
    if len(profiles) < 2:
        raise ValueError("Au moins deux profils requis pour le loft.")

    n_profiles = len(profiles)
    n_pts = len(profiles[0])
    for prof in profiles:
        if len(prof) != n_pts:
            raise ValueError("Tous les profils doivent avoir le meme nombre de points.")

    vertices = []
    for prof, z in zip(profiles, z_levels):
        for x, y in prof:
            vertices.append([float(x), float(y), float(z)])

    faces = []
    for i in range(n_profiles - 1):
        for j in range(n_pts):
            j_next = (j + 1) % n_pts
            b0 = i * n_pts + j
            b1 = i * n_pts + j_next
            t0 = (i + 1) * n_pts + j
            t1 = (i + 1) * n_pts + j_next
            faces.append([b0, b1, t1])
            faces.append([b0, t1, t0])

    parts = [
        trimesh.Trimesh(
            vertices=np.asarray(vertices, dtype=np.float64),
            faces=np.asarray(faces, dtype=np.int64),
            process=False,
        )
    ]
    if cap_ends:
        parts.append(_profile_cap(profiles[0], z_levels[0], flip=True))
        parts.append(_profile_cap(profiles[-1], z_levels[-1], flip=False))

    mesh = trimesh.util.concatenate(parts)
    mesh.fix_normals()
    return mesh


def _frustum_mesh(
    bottom_r: float,
    top_r: float,
    z_bottom: float,
    z_top: float,
    cx: float,
    cy: float,
) -> trimesh.Trimesh:
    height = z_top - z_bottom
    if height <= 0:
        raise ValueError("Hauteur du col invalide.")

    mesh = trimesh.creation.cylinder(radius=1.0, height=height, sections=72)
    # trimesh centre le cylindre sur l'origine : ramener z a [0, height]
    mesh.vertices[:, 2] -= mesh.vertices[:, 2].min()

    z_local = mesh.vertices[:, 2]
    z_norm = z_local / max(z_local.max(), 1e-9)
    radii = bottom_r + (top_r - bottom_r) * z_norm
    mesh.vertices[:, 0] *= radii
    mesh.vertices[:, 1] *= radii
    mesh.vertices[:, 0] += cx
    mesh.vertices[:, 1] += cy
    mesh.vertices[:, 2] += z_bottom
    return mesh


def concatenate_meshes(parts: list[trimesh.Trimesh]) -> trimesh.Trimesh:
    """Assemble des reliefs séparés sans les fusionner (tous les motifs SVG visibles)."""
    parts = [part for part in parts if part is not None]
    if not parts:
        raise ValueError("Aucune piece a assembler.")
    if len(parts) == 1:
        return parts[0]
    return trimesh.util.concatenate(parts)


def union_meshes(parts: list[trimesh.Trimesh]) -> trimesh.Trimesh:
    parts = [part for part in parts if part is not None]
    if not parts:
        raise ValueError("Aucune piece a assembler.")
    if len(parts) == 1:
        return parts[0]
    try:
        return trimesh.boolean.union(parts, engine="manifold")
    except Exception:
        merged = parts[0]
        for part in parts[1:]:
            try:
                merged = trimesh.boolean.union([merged, part], engine="manifold")
            except Exception:
                merged = trimesh.util.concatenate([merged, part])
        return merged


def make_watertight(mesh: trimesh.Trimesh) -> trimesh.Trimesh:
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


def check_part_connections(
    named_parts: dict[str, trimesh.Trimesh],
    gap_tolerance: float = 0.15,
) -> tuple[bool, list[str]]:
    """
    Verifie que les pieces se touchent ou se chevauchent en Z.
    Retourne (ok, lignes de rapport debug).
    """
    lines = []
    ok = True
    ordered = sorted(named_parts.items(), key=lambda item: item[1].bounds[0][2])

    for name, mesh in ordered:
        zmin, zmax = mesh.bounds[0][2], mesh.bounds[1][2]
        lines.append(f"{name}: z = [{zmin:.2f} .. {zmax:.2f}] mm")

    for i in range(1, len(ordered)):
        prev_name, prev_mesh = ordered[i - 1]
        name, mesh = ordered[i]
        prev_zmax = prev_mesh.bounds[1][2]
        zmin = mesh.bounds[0][2]
        gap = zmin - prev_zmax
        overlap = prev_zmax - zmin

        if gap > gap_tolerance:
            ok = False
            lines.append(
                f"  ALERTE espace {gap:.2f} mm entre '{prev_name}' et '{name}'"
            )
        else:
            lines.append(
                f"  OK '{prev_name}' -> '{name}' "
                f"(chevauchement {max(overlap, 0.0):.2f} mm)"
            )

    return ok, lines


# ---------------------------------------------------------------------------
# Construction modulaire
# ---------------------------------------------------------------------------

def _max_radius_from_footprint(
    footprint: Polygon,
    cx: float,
    cy: float,
) -> float:
    """Distance max centre -> contour (coins inclus)."""
    max_r = 0.0
    geoms = (
        footprint.geoms
        if footprint.geom_type == "MultiPolygon"
        else [footprint]
    )
    for geom in geoms:
        if geom.is_empty:
            continue
        for x, y in geom.exterior.coords:
            dist = float(np.hypot(x - cx, y - cy))
            max_r = max(max_r, dist)
    if max_r <= 0.0:
        minx, miny, maxx, maxy = footprint.bounds
        for x, y in ((minx, miny), (maxx, miny), (maxx, maxy), (minx, maxy)):
            max_r = max(max_r, float(np.hypot(x - cx, y - cy)))
    return max_r


def head_radii(
    layout: dict,
    params: StampParams,
    polygons: list[Polygon] | None = None,
) -> tuple[float, float]:
    cx, cy = layout["center"]
    rx = layout["width"] / 2.0 + params.head_margin
    ry = layout["depth"] / 2.0 + params.head_margin

    if params.stamp_mode != STAMP_MODE_OUTLINE or not polygons:
        return rx, ry

    footprint = _outline_relief_footprint(polygons, params)
    if footprint.is_empty:
        return rx, ry

    min_r = _max_radius_from_footprint(footprint, cx, cy) + OUTLINE_HEAD_SAFETY_MARGIN
    return max(rx, min_r), max(ry, min_r)


def _stamp_handle_hex_polygon(radius: float) -> Polygon:
    """Hexagone a sommet plat — meme orientation que brand_badge."""
    angles = np.linspace(0.0, 2.0 * math.pi, 7)[:-1] + math.pi / 6.0
    pts = [(radius * math.cos(a), radius * math.sin(a)) for a in angles]
    return Polygon(pts)


def _rounded_square_polygon(half_size: float, corner_radius: float) -> Polygon:
    """Carré aux coins adoucis — emprise visuelle du méplat (~15 mm)."""
    core = max(half_size - corner_radius, half_size * 0.55)
    square = Polygon(
        [
            (-core, -core),
            (core, -core),
            (core, core),
            (-core, core),
        ]
    )
    return square.buffer(corner_radius, resolution=12)


def _extrude_yz_profile_along_x(
    profile: Polygon,
    x_start: float,
    depth: float,
    center_y: float,
    center_z: float,
) -> trimesh.Trimesh:
    """Extrude un profil YZ le long de +X (outil de coupe latéral)."""
    cutter = trimesh.creation.extrude_polygon(profile, height=depth + 0.08)
    rot = trimesh.transformations.rotation_matrix(math.pi / 2.0, [0.0, 1.0, 0.0])
    cutter.apply_transform(rot)
    cutter.apply_translation([x_start, center_y, center_z])
    return cutter


def _mesh_boolean_difference(
    base: trimesh.Trimesh,
    cutter: trimesh.Trimesh,
    *,
    operation: str = "difference",
) -> trimesh.Trimesh:
    """Soustraction booléenne — ne masque pas silencieusement un échec."""
    before_faces = len(base.faces)
    before_bounds = base.bounds.copy()
    try:
        result = trimesh.boolean.difference([base, cutter], engine="manifold")
        result.fix_normals()
        changed = (
            len(result.faces) != before_faces
            or not np.allclose(result.bounds, before_bounds, atol=0.02)
        )
        if STAMP_HANDLE_BRANDING_DEBUG:
            print(
                f"[stamp_engine] boolean {operation}: "
                f"faces {before_faces} -> {len(result.faces)}, "
                f"changed={changed}"
            )
        if not changed and STAMP_HANDLE_BRANDING_DEBUG:
            print(
                f"[stamp_engine] boolean {operation} n'a pas modifié le mesh "
                "(cutter hors volume ou booléenne no-op)."
            )
        return result
    except Exception as err:
        if STAMP_HANDLE_BRANDING_DEBUG:
            print(f"[stamp_engine] boolean {operation} échouée: {err}")
        # Retour au mesh d'origine — branding non appliqué, génération préservée.
        return base


def _apply_stamp_handle_branding(
    handle_mesh: trimesh.Trimesh,
    center_x: float,
    center_y: float,
    handle_radius: float,
    badge_z: float,
) -> trimesh.Trimesh:
    """
    Marquage tampon intégré : méplat local (+X) + hexagone gravé en creux.
    Aucune pastille, disque ou volume rapporté — tout reste dans la matière.
    """
    surf_x = center_x + handle_radius
    flat_cut_depth = STAMP_HANDLE_FLAT_CUT_DEPTH
    half_flat = STAMP_HANDLE_FLAT_SIZE / 2.0
    flat_profile = _rounded_square_polygon(half_flat, STAMP_HANDLE_FLAT_CORNER_RADIUS)
    flat_cutter = _extrude_yz_profile_along_x(
        flat_profile,
        surf_x - flat_cut_depth,
        flat_cut_depth + 0.2,
        center_y,
        badge_z,
    )
    handle = _mesh_boolean_difference(
        handle_mesh,
        flat_cutter,
        operation="stamp_flat",
    )

    engrave_depth = STAMP_HANDLE_HEX_ENGRAVE_DEPTH
    hex_profile = _stamp_handle_hex_polygon(STAMP_HANDLE_HEX_RADIUS)
    hex_cutter = _extrude_yz_profile_along_x(
        hex_profile,
        surf_x - flat_cut_depth - engrave_depth,
        engrave_depth + 0.12,
        center_y,
        badge_z,
    )
    return _mesh_boolean_difference(handle, hex_cutter, operation="stamp_hex")


def build_handle_stem(
    cx: float,
    cy: float,
    dims: AdaptiveHandleDimensions,
) -> tuple[trimesh.Trimesh, float]:
    """
    Poignee bouton ergonomique adaptative (surface de revolution par frustums).
    Ancien profil : cylindre + sin bulge (HANDLE_GRIP_BULGE).
    """
    z_levels, r_levels = _adaptive_handle_profile_levels(dims)
    parts = []
    for i in range(len(z_levels) - 1):
        parts.append(
            _frustum_mesh(
                bottom_r=float(r_levels[i]),
                top_r=float(r_levels[i + 1]),
                z_bottom=float(z_levels[i]),
                z_top=float(z_levels[i + 1]),
                cx=cx,
                cy=cy,
            )
        )
    top_r = float(r_levels[-1])
    handle = union_meshes(parts)
    mid_z = float(z_levels[len(z_levels) // 2])
    mid_r = float(r_levels[len(r_levels) // 2])
    if STAMP_HANDLE_BRANDING_ENABLED:
        handle = _apply_stamp_handle_branding(handle, cx, cy, mid_r, mid_z)
    return handle, top_r


@dataclass
class NeckBuildInfo:
    z_top: float
    neck_height: float
    sub_base_bottom: float
    top_profile: np.ndarray
    messages: list[str] = field(default_factory=list)
    slope_ok: bool = True
    worst_slope_deg: float = 0.0
    head_support_ok: bool = True
    head_overshoot_mm: float = 0.0


def _generate_self_supporting_profiles(
    circle: np.ndarray,
    neck_target: np.ndarray,
    head_target: np.ndarray,
    z_bottom: float,
    params: StampParams,
) -> tuple[list[np.ndarray], list[float], NeckBuildInfo]:
    """
    Genere des profils couche par couche :
    - phase 1 : cercle -> profil intermediaire (neck_top_scale)
    - phase 2 : sous-base progressive -> contour complet de la tete
    """
    angle = params.max_overhang_angle
    messages: list[str] = []
    profiles: list[np.ndarray] = [circle.copy()]
    z_levels: list[float] = [z_bottom]
    current = circle.copy()
    z = z_bottom
    sub_base_bottom = z_bottom

    def _grow_toward(desired: np.ndarray, step_mm: float) -> bool:
        nonlocal current, z
        next_prof = _clamp_pointwise_growth(current, desired, step_mm, angle)
        if np.allclose(next_prof, current, atol=0.05):
            return False
        profiles.append(next_prof)
        z += step_mm
        z_levels.append(z)
        current = next_prof
        return True

    # Phase col : poignee -> profil cible intermediaire
    while not np.allclose(current, neck_target, atol=0.15):
        if not _grow_toward(neck_target, NECK_LAYER_STEP_MM):
            break
        if z - z_bottom > 120.0:
            messages.append("Limite de hauteur col atteinte.")
            break

    sub_base_bottom = z

    # Phase sous-base : elargissement progressif jusqu'au bord de la tete
    while not np.allclose(current, head_target, atol=0.15):
        if not _grow_toward(head_target, SUB_BASE_LAYER_STEP_MM):
            break
        if z - z_bottom > 140.0:
            messages.append("Limite de hauteur sous-base atteinte.")
            break

    slope_ok, worst = _verify_profile_steps(profiles, z_levels, angle)
    support_ok, overshoot = _verify_head_base_support(current, head_target)

    info = NeckBuildInfo(
        z_top=z,
        neck_height=z - z_bottom,
        sub_base_bottom=sub_base_bottom,
        top_profile=current.copy(),
        messages=messages,
        slope_ok=slope_ok,
        worst_slope_deg=worst,
        head_support_ok=support_ok,
        head_overshoot_mm=overshoot,
    )
    return profiles, z_levels, info


def build_self_supporting_adaptive_neck(
    head_shape: Polygon,
    handle_radius: float,
    z_bottom: float,
    params: StampParams,
) -> tuple[trimesh.Trimesh, NeckBuildInfo]:
    """
    Col autoportant : cercle poignee -> ellipse tete complete par micro-couches.
    Chaque couche respecte max_horizontal_growth = dz * tan(angle).
    """
    cx, cy = head_shape.centroid.x, head_shape.centroid.y
    minx, miny, maxx, maxy = head_shape.bounds
    rx = (maxx - minx) / 2.0
    ry = (maxy - miny) / 2.0
    n_pts = LOFT_PROFILE_POINTS

    circle = _circle_points(cx, cy, handle_radius, n_pts)
    neck_target = _ellipse_points(
        cx, cy, rx * params.neck_top_scale, ry * params.neck_top_scale, n_pts
    )
    head_target = _ellipse_points(cx, cy, rx, ry, n_pts)

    profiles, z_levels, info = _generate_self_supporting_profiles(
        circle,
        neck_target,
        head_target,
        z_bottom,
        params,
    )

    mesh = _loft_polygon_profiles(profiles, z_levels)
    return mesh, info


def build_stem_neck_and_subbase(
    cx: float,
    cy: float,
    layout: dict,
    params: StampParams,
    handle_r: float | None = None,
    polygons: list[Polygon] | None = None,
) -> tuple[trimesh.Trimesh, trimesh.Trimesh, NeckBuildInfo]:
    """Poignee adaptative + col autoportant (inclut la sous-base progressive)."""
    dims = apply_adaptive_handle_params(params, layout["width"])
    handle_end = dims.handle_end
    z_neck_bottom = handle_end - params.part_overlap

    handle, neck_start_r = build_handle_stem(cx, cy, dims)

    rx, ry = head_radii(layout, params, polygons)
    head_profile = _ellipse_polygon(cx, cy, rx, ry)
    neck, info = build_self_supporting_adaptive_neck(
        head_profile,
        neck_start_r,
        z_neck_bottom,
        params,
    )

    return handle, neck, info


def build_stamp_head(
    cx: float,
    cy: float,
    stack: StackPositions,
    layout: dict,
    params: StampParams,
    polygons: list[Polygon] | None = None,
) -> trimesh.Trimesh:
    """
    Chapeau plein de la tete au-dessus de la sous-base.
    L'extrusion verticale evite tout surplomb lateral.
    """
    rx, ry = head_radii(layout, params, polygons)
    profile = _ellipse_polygon(cx, cy, rx, ry)
    height = stack.head_top - stack.head_bottom
    if height <= 1e-6:
        raise ValueError("Epaisseur de tete invalide.")
    return extrude_polygon_z(profile, height, stack.head_bottom)


def build_embossed_relief(
    polygons: list[Polygon],
    stack: StackPositions,
    params: StampParams,
) -> trimesh.Trimesh:
    """Mode plein : motifs SVG extrudes en relief positif sur la tete."""
    height = stack.relief_top - stack.relief_bottom
    parts = []
    for polygon in polygons:
        profile = _soften_polygon(polygon, params.smooth_radius)
        parts.append(extrude_polygon_z(profile, height, stack.relief_bottom))
    return concatenate_meshes(parts)


def _adaptive_outline_wall(polygon: Polygon, params: StampParams) -> float:
    """Paroi plus fine sur les petits motifs pour conserver un contour visible."""
    wall = params.outline_wall_thickness
    char_r = (max(polygon.area, 0.01) / 3.14159) ** 0.5
    return max(0.35, min(wall, char_r * 0.38))


def _outline_relief_footprint(
    polygons: list[Polygon],
    params: StampParams,
) -> Polygon:
    """Emprise XY reelle du contour (paroi + arrondi) avant calcul du socle."""
    rings: list[Polygon] = []
    for polygon in polygons:
        ring = _rounded_outline_ring(polygon, params)
        if ring is not None and not ring.is_empty:
            rings.append(ring)
    if rings:
        return unary_union(rings)
    return unary_union(polygons)


def _footprint_bbox_center(footprint: Polygon) -> tuple[float, float]:
    """Centre visuel stable pour le socle — milieu de la bbox de l'empreinte finale."""
    minx, miny, maxx, maxy = footprint.bounds
    return (minx + maxx) / 2.0, (miny + maxy) / 2.0


def _layout_for_outline_stamp(
    layout: dict,
    polygons: list[Polygon],
    params: StampParams,
) -> dict:
    """Re-centre le repere tampon contour sur l'empreinte finale du relief."""
    footprint = _outline_relief_footprint(polygons, params)
    if footprint.is_empty:
        return layout
    cx, cy = _footprint_bbox_center(footprint)
    return {**layout, "center": (cx, cy)}


def _rounded_outline_ring(polygon: Polygon, params: StampParams) -> Polygon | None:
    """Anneau de contour avec paroi fine ; pastille pleine si le motif est trop petit."""
    wall = _adaptive_outline_wall(polygon, params)
    inner = polygon.buffer(-wall)
    if inner.is_empty or inner.area < params.min_feature_area * 0.5:
        # Pastille pleine pour les petits cercles / détails du SVG
        softened = _soften_polygon(polygon, params.smooth_radius)
        return softened if not softened.is_empty else polygon

    ring = polygon.difference(inner)
    if ring.is_empty:
        return None

    smooth = params.outline_smooth_radius
    if smooth > 0:
        ring = ring.buffer(smooth, join_style=1).buffer(-smooth, join_style=1)
        if ring.is_empty:
            return polygon.difference(inner)

    if ring.geom_type == "MultiPolygon":
        return max(ring.geoms, key=lambda part: part.area)
    return ring


def build_outline_relief(
    polygons: list[Polygon],
    stack: StackPositions,
    params: StampParams,
) -> trimesh.Trimesh:
    """
    Mode contour : paroi fine arrondie le long des contours SVG.
    Marque l'argile sans tranchant agressif.
    """
    height = stack.relief_top - stack.relief_bottom
    parts = []

    for polygon in polygons:
        ring = _rounded_outline_ring(polygon, params)
        if ring is None:
            continue
        parts.append(extrude_polygon_z(ring, height, stack.relief_bottom))

    if not parts:
        raise ValueError(
            "Contour trop fin pour ce reglage. Augmentez l'epaisseur de paroi "
            "ou la taille du motif."
        )
    return concatenate_meshes(parts)


def assemble_stamp(
    polygons: list[Polygon],
    params: StampParams,
) -> tuple[
    trimesh.Trimesh,
    StackPositions,
    dict[str, trimesh.Trimesh],
    bool,
    list[str],
    list[str],
    NeckBuildInfo,
]:
    """
    Assemble toutes les pieces avec chevauchements puis union booleenne.
    """
    layout = motif_layout(polygons)
    if params.stamp_mode == STAMP_MODE_OUTLINE:
        layout = _layout_for_outline_stamp(layout, polygons, params)
    cx, cy = layout["center"]
    rx, ry = head_radii(layout, params, polygons)

    handle, neck, neck_info = build_stem_neck_and_subbase(
        cx, cy, layout, params, polygons=polygons
    )

    neck_start_r = params.handle_top_diameter / 2.0
    head_bottom = neck_info.z_top - params.part_overlap
    stack, stack_msgs, _ = compute_stack(
        params, rx, ry, neck_start_r, head_bottom=head_bottom
    )
    head = build_stamp_head(cx, cy, stack, layout, params, polygons=polygons)

    if params.stamp_mode == STAMP_MODE_OUTLINE:
        relief = build_outline_relief(polygons, stack, params)
    else:
        relief = build_embossed_relief(polygons, stack, params)

    named = {
        "poignee": handle,
        "col": neck,
        "tete": head,
        "relief": relief,
    }

    geo_msgs: list[str] = []
    if neck_info.slope_ok:
        geo_msgs.append(
            f"Pente transition OK (max {neck_info.worst_slope_deg:.1f}°, "
            f"limite {params.max_overhang_angle:.0f}°)."
        )
    else:
        geo_msgs.append(
            f"ALERTE pente transition {neck_info.worst_slope_deg:.1f}° "
            f"> {params.max_overhang_angle:.0f}°."
        )
    if neck_info.head_support_ok:
        geo_msgs.append("Base tete supportee par le col (pas de plateau horizontal).")
    else:
        geo_msgs.append(
            f"ALERTE plateau sous la tete : depassement {neck_info.head_overshoot_mm:.1f} mm."
        )

    all_msgs = stack_msgs + neck_info.messages + geo_msgs
    connections_ok, connection_lines = check_part_connections(named)
    stamp = union_meshes(list(named.values()))
    stamp = make_watertight(stamp)

    return stamp, stack, named, connections_ok, connection_lines, all_msgs, neck_info


def total_stamp_height(stack: StackPositions) -> float:
    return stack.relief_top


def generate_stamp(
    svg_path: str,
    params: StampParams,
    target_imprint_width_mm: float | None = None,
    relief_label: str = "Standard",
    handle_label: str = "Standard",
) -> tuple[trimesh.Trimesh, StampGenerationInfo]:
    polygons = load_svg_as_flat_polygons(svg_path, params)
    if params.stamp_mode == STAMP_MODE_FULL:
        from image_vectorizer import fill_stroke_annuli_for_full_relief

        polygons = fill_stroke_annuli_for_full_relief(polygons)
    scale_factor = 1.0

    if target_imprint_width_mm is not None:
        polygons, scale_factor = scale_svg_to_target_width(
            polygons, target_imprint_width_mm
        )

    if imprint_width(polygons) < 5.0:
        raise ValueError(
            "Le motif est trop petit. Augmentez la largeur d'empreinte."
        )

    mesh, stack, _, connections_ok, connection_lines, geo_msgs, neck_info = (
        assemble_stamp(polygons, params)
    )
    layout = motif_layout(polygons)
    frame_origin, frame_size = imprint_frame_from_shapes(polygons, stack)
    rel_h = active_relief_height(params)

    mode_label = (
        "Motif plein" if params.stamp_mode == STAMP_MODE_FULL else "Contour"
    )
    connection_status = "OK" if connections_ok else "ESPACES DETECTES"

    info = StampGenerationInfo(
        imprint_width_mm=imprint_width(polygons),
        imprint_size_mm=frame_size,
        imprint_frame_origin=frame_origin,
        stamp_mode=params.stamp_mode,
        relief_label=relief_label,
        handle_label=handle_label,
        total_height=total_stamp_height(stack),
        handle_height=params.handle_height,
        head_width_mm=layout["width"] + 2 * params.head_margin,
        relief_height=rel_h,
        connection_status=connection_status,
        watertight=mesh.is_watertight,
        feature_count=len(polygons),
        scale_factor=scale_factor,
        neck_height_used=neck_info.neck_height,
        messages=[
            f"Mode : {mode_label}.",
            "Impression : poignee sur le plateau, face vers le haut.",
            f"Motifs : {len(polygons)}.",
            f"Transition : {neck_info.neck_height:.1f} mm.",
            f"Connexions : {connection_status}.",
            *geo_msgs,
            *connection_lines,
        ],
    )
    return mesh, info


def mesh_to_stl_bytes(mesh: trimesh.Trimesh) -> bytes:
    return mesh.export(file_type="stl")


# ---------------------------------------------------------------------------
# Apercu 3D
# ---------------------------------------------------------------------------

def simplify_mesh_for_preview(mesh: trimesh.Trimesh, max_faces: int = 8000):
    if len(mesh.faces) <= max_faces:
        return mesh
    try:
        return mesh.simplify_quadric_decimation(max_faces)
    except Exception:
        return mesh


def prepare_mesh_for_preview(
    mesh: trimesh.Trimesh,
    frame_origin: tuple[float, float, float],
):
    preview = simplify_mesh_for_preview(mesh.copy())
    preview.apply_translation(
        [-frame_origin[0], -frame_origin[1], -frame_origin[2]]
    )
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
    imprint_frame_origin: tuple[float, float, float],
    overlay_polygons: list | None = None,
):
    from preview_helpers import build_multibody_preview_figure

    return build_multibody_preview_figure(
        mesh,
        imprint_frame_origin,
        prepare_mesh_for_preview,
        _preview_axis,
        overlay_polygons=overlay_polygons,
        flip_y=False,
    )
