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
from svgpathtools import svg2paths


# ---------------------------------------------------------------------------
# Presets pour l'interface simplifiee
# ---------------------------------------------------------------------------

DEPTH_PRESETS = {
    "Faible": 8.0,
    "Standard": 12.0,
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

SAMPLES_FINE = 500
SAMPLES_DEFAULT = 150


@dataclass
class CutterParams:
    """Parametres reglables du cutter (unites : mm)."""

    blade_thickness: float = 1.0
    blade_height: float = 12.0
    rim_thickness: float = 4.0
    rim_height: float = 4.0
    base_height: float = 3.0
    rib_width: float = 2.0
    rib_penetration: float = 0.5
    rib_extend_below: float = 6.0
    min_cavity_area: float = 300.0
    min_cavity_width: float = 8.0
    min_island_area: float = 10.0
    samples: int = SAMPLES_DEFAULT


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


def is_viable_cutter_shape(polygon: Polygon, params: CutterParams) -> bool:
    """Verifie qu'une forme peut accueillir une paroi fine."""
    if polygon.is_empty or polygon.area < params.min_island_area:
        return False
    inner = polygon.buffer(-params.blade_thickness)
    return not inner.is_empty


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
    """Lit tous les contours fermes du SVG."""
    paths, _ = svg2paths(svg_path)
    if not paths:
        raise ValueError("Aucun chemin dans le SVG.")

    polygons = []
    for path in paths:
        if not path.isclosed():
            continue
        poly = path_to_polygon(path, params)
        if not poly.is_empty:
            polygons.append(poly)

    if not polygons:
        raise ValueError("Aucun contour ferme trouve dans le SVG.")

    polygons.sort(key=lambda shape: shape.area, reverse=True)
    main = polygons[0]
    islands = [
        shape for shape in polygons[1:] if shape.area >= params.min_island_area
    ]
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


def handle_profile(outer, params: CutterParams):
    expanded = outer.buffer(params.rim_thickness)
    profile = expanded.difference(outer)
    if profile.is_empty:
        raise ValueError("Impossible de creer la poignee externe.")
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

def build_wall(outer, params: CutterParams):
    """Paroi fine creuse : pied + zone de coupe."""
    total_h = rim_z_start(params)
    ring = make_ring(outer, params.blade_thickness)
    return extrude_shape(ring, total_h, z_offset=0.0)


def build_handle(outer, params: CutterParams):
    profile = handle_profile(outer, params)
    return extrude_shape(profile, params.rim_height, z_offset=rim_z_start(params))


def build_cutter_parts(outer, params: CutterParams):
    return [build_wall(outer, params), build_handle(outer, params)]


def rib_arm_allowed_zone(outer, params: CutterParams):
    return handle_profile(outer, params).union(
        make_ring(outer, params.blade_thickness)
    )


def rib_outer_limit(outer, params: CutterParams):
    return outer.buffer(params.rim_thickness)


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
):
    extended = extend_segment(segment, overlap_start, overlap_end)
    rib_2d = extended.buffer(params.rib_width / 2.0, cap_style=2)
    rib_2d = rib_2d.intersection(allowed_zone)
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


def build_connected_rib(outer, angle_deg, z_bottom, z_top, params, islands=None):
    islands = islands or []
    cavity = effective_cavity(outer, islands, params)
    inner_blade = inner_cavity(outer, params)
    chord = chord_through_center(cavity, angle_deg)
    if chord is None or chord.length < params.min_cavity_width:
        return None

    arm_zone = rib_arm_allowed_zone(outer, params)
    outer_zone = rib_outer_limit(outer, params)
    parts = []

    main = build_rib_from_segment(
        chord,
        outer_zone,
        z_bottom,
        z_top,
        params,
        overlap_start=params.rib_penetration,
        overlap_end=params.rib_penetration,
    )
    if main is not None:
        parts.append(main)

    for end in (chord.coords[0], chord.coords[-1]):
        connector = connector_to_wall(cavity, inner_blade, end)
        if connector is not None and connector.length > 0.5:
            arm = build_rib_from_segment(
                connector,
                arm_zone,
                z_bottom,
                z_top,
                params,
                overlap_start=params.rib_penetration,
                overlap_end=0.0,
            )
            if arm is not None:
                parts.append(arm)

    if not parts:
        return None
    if len(parts) == 1:
        return parts[0]
    return union_meshes(parts)


def rib_height_bounds(params: CutterParams):
    z_top = rim_z_start(params) + params.rim_height
    z_bottom = max(
        params.base_height, rim_z_start(params) - params.rib_extend_below
    )
    return z_bottom, z_top


def build_bridge_rib(main, island, z_bottom, z_top, params):
    main_cavity = inner_cavity(main, params)
    point_main, point_island = nearest_points(
        main_cavity.boundary, island.boundary
    )
    segment = LineString([point_main, point_island])
    if segment.length < 0.5:
        return None

    allowed = rib_outer_limit(main, params).union(
        rib_outer_limit(island, params)
    )
    allowed = allowed.union(
        rib_arm_allowed_zone(main, params).union(
            rib_arm_allowed_zone(island, params)
        )
    )
    return build_rib_from_segment(
        segment,
        allowed,
        z_bottom,
        z_top,
        params,
        overlap_start=params.rib_penetration,
        overlap_end=params.rib_penetration,
    )


def build_ribs(outer, params: CutterParams, islands=None):
    islands = islands or []
    cavity = effective_cavity(outer, islands, params)
    z_bottom, z_top = rib_height_bounds(params)
    cavity_ribs = []
    messages = []

    if cavity.is_empty or cavity.area < params.min_cavity_area:
        messages.append("Nervures principales : cavite trop petite.")
    else:
        min_side, max_side = cavity_size(cavity)
        angle_a, angle_b = principal_angles(cavity)

        rib_a = build_connected_rib(
            outer, angle_a, z_bottom, z_top, params, islands
        )
        if rib_a is not None:
            cavity_ribs.append(rib_a)

        if min_side >= params.min_cavity_width and max_side >= (
            params.min_cavity_width * 1.4
        ):
            rib_b = build_connected_rib(
                outer, angle_b, z_bottom, z_top, params, islands
            )
            if rib_b is not None:
                cavity_ribs.append(rib_b)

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


def assemble_cutter(main, islands, params: CutterParams):
    parts = []
    parts.extend(build_cutter_parts(main, params))
    for island in islands:
        parts.extend(build_cutter_parts(island, params))

    ribs, main_count, bridge_count, rib_messages = build_ribs(
        main, params, islands
    )
    parts.extend(ribs)

    model = union_meshes(parts)
    model = make_watertight(model)
    model = flip_for_printing(model, params)
    return model, main_count, bridge_count, rib_messages


def generate_cutter(
    svg_path: str,
    params: CutterParams,
    target_cutting_width_mm: float | None = None,
    depth_label: str = "Standard",
    solidity_label: str = "Standard",
):
    """
    Point d'entree principal : SVG -> maillage 3D pret pour Bambu Studio.

    target_cutting_width_mm : si renseigne, met a l'echelle le SVG pour
    atteindre cette largeur de decoupe (sans compter la poignee).
    """
    main, islands = load_polygons(svg_path, params)

    scale_factor = 1.0
    if target_cutting_width_mm is not None:
        main, islands, scale_factor = scale_shapes_to_width(
            main, islands, target_cutting_width_mm
        )

    islands = filter_viable_islands(islands, params)

    if not is_viable_cutter_shape(main, params):
        raise ValueError(
            "La forme est trop petite pour cette largeur et ces réglages. "
            "Augmentez la largeur ou réduisez la finesse de coupe."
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
        island_areas=[island.area for island in islands],
        main_ribs_count=main_ribs,
        bridge_ribs_count=bridge_ribs,
        scale_factor=scale_factor,
        messages=rib_messages,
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
        return mesh.simplify_quadric_decimation(max_faces)
    except Exception:
        # Si la simplification echoue, on garde le maillage complet
        return mesh


def prepare_mesh_for_preview(
    mesh: trimesh.Trimesh,
    frame_origin: tuple[float, float, float],
):
    """
    Prepare le maillage pour l'apercu : simplification + origine au coin
    bas de la zone de coupe (hors poignee). N'affecte pas le STL exporte.
    """
    preview = simplify_mesh_for_preview(mesh.copy())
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
):
    """
    Figure Plotly 3D : piece entiere visible, origine des axes au coin de coupe.
    Le 0 des axes = debut de la zone de coupe ; la poignee peut apparaitre en negatif.
    """
    import plotly.graph_objects as go

    preview = prepare_mesh_for_preview(mesh, cutting_frame_origin)
    vmin = preview.bounds[0]
    vmax = preview.bounds[1]
    span = vmax - vmin
    pad = max(float(span.max()), 1.0) * 0.05 + 0.5

    fig = go.Figure(
        data=[
            go.Mesh3d(
                x=preview.vertices[:, 0],
                y=preview.vertices[:, 1],
                z=preview.vertices[:, 2],
                i=preview.faces[:, 0],
                j=preview.faces[:, 1],
                k=preview.faces[:, 2],
                color="#7EC8E3",
                opacity=1.0,
                flatshading=True,
            )
        ]
    )

    fig.update_layout(
        scene=dict(
            xaxis=_preview_axis("X", float(vmin[0]), float(vmax[0]), pad),
            yaxis=_preview_axis("Y", float(vmin[1]), float(vmax[1]), pad),
            zaxis=_preview_axis("Z", float(vmin[2]), float(vmax[2]), pad),
            aspectmode="data",
        ),
        margin=dict(l=0, r=0, t=0, b=0),
        height=420,
    )
    return fig
