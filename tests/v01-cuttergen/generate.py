"""
Cutter ceramique optimise pour impression FDM (Bambu Studio).
Lit input.svg, genere output.stl (poignee vers le bas, prete a imprimer).
Unites : 1 unite SVG = 1 mm.
"""

import numpy as np
from svgpathtools import svg2paths
from shapely.geometry import LineString, Polygon
import trimesh

# --- Dimensions du cutter (mm) ---
BLADE_THICKNESS = 1.0     # paroi de coupe fine
BLADE_HEIGHT = 12.0       # hauteur de la zone de coupe
RIM_THICKNESS = 4.0       # epaisseur de la poignee (interne + externe)
RIM_HEIGHT = 4.0          # hauteur de la poignee
BASE_HEIGHT = 3.0         # hauteur du pied creux

# --- Nervures de rigidite (partie haute uniquement) ---
RIB_WIDTH = 2.0
RIB_PENETRATION = 0.5     # leger chevauchement pour la fusion (puis clip)
RIB_EXTEND_BELOW = 6.0    # nervures descendent dans le haut de la lame
MIN_CAVITY_AREA = 300.0
MIN_CAVITY_WIDTH = 8.0

SVG_FILE = "input.svg"
STL_FILE = "output.stl"
SAMPLES = 150


def total_height():
    """Hauteur totale du cutter avant retournement."""
    return BASE_HEIGHT + BLADE_HEIGHT + RIM_HEIGHT


def rim_z_start():
    """Hauteur Z ou commence la poignee (en mode conception, avant flip)."""
    return BASE_HEIGHT + BLADE_HEIGHT


# ---------------------------------------------------------------------------
# Etape 1 : lire le contour SVG
# ---------------------------------------------------------------------------

def path_to_polygon(path):
    """Convertit un chemin SVG ferme en polygone Shapely."""
    points = []
    for i in range(SAMPLES):
        t = i / SAMPLES
        p = path.point(t)
        points.append((p.real, -p.imag))

    poly = Polygon(np.array(points))
    if not poly.is_valid:
        poly = poly.buffer(0)
    return poly


def load_outer_polygon(filename):
    """Lit le SVG et garde le plus grand contour ferme."""
    paths, _ = svg2paths(filename)
    if not paths:
        raise ValueError("Aucun chemin dans le SVG.")

    best = None
    best_area = 0.0

    for path in paths:
        if not path.isclosed():
            continue
        poly = path_to_polygon(path)
        if poly.is_empty:
            continue
        if poly.area > best_area:
            best_area = poly.area
            best = poly

    if best is None:
        raise ValueError("Aucun contour ferme trouve. Verifiez input.svg.")

    return best


# ---------------------------------------------------------------------------
# Etape 2 : outils geometriques de base
# ---------------------------------------------------------------------------

def make_ring(outer, wall_thickness):
    """Anneau entre le contour exterieur et un decallage interieur."""
    inner = outer.buffer(-wall_thickness)
    if inner.is_empty:
        raise ValueError(
            f"Forme trop petite pour une paroi de {wall_thickness} mm."
        )
    return outer.difference(inner)


def extrude_shape(geometry, height, z_offset=0.0):
    """Extrude une forme Shapely (ou plusieurs) en maillage 3D."""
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


def handle_profile(outer):
    """
    Profil 2D de la poignee en UN SEUL BLOC.
    Relie le bourrelet externe, la paroi et le bourrelet interne.
    """
    outer_limit = outer.buffer(RIM_THICKNESS)
    inner_hole = outer.buffer(-BLADE_THICKNESS - RIM_THICKNESS)

    if inner_hole.is_empty:
        raise ValueError(
            "Forme trop petite pour une poignee interne + externe."
        )

    profile = outer_limit.difference(inner_hole)
    if profile.is_empty:
        raise ValueError("Impossible de creer le profil de poignee.")

    return profile


def cavity_size(inner_polygon):
    """Largeur utile de la cavite (petit cote du rectangle oriente)."""
    rectangle = inner_polygon.minimum_rotated_rectangle
    coords = list(rectangle.exterior.coords)
    lengths = []
    for i in range(4):
        x1, y1 = coords[i]
        x2, y2 = coords[i + 1]
        lengths.append(np.hypot(x2 - x1, y2 - y1))
    return min(lengths), max(lengths)


def principal_angles(polygon):
    """Deux angles perpendiculaires selon les axes principaux de la forme."""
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
    """Corde reliant 2 cotes opposes, passee par le centre."""
    cx, cy = polygon.centroid.x, polygon.centroid.y
    angle = np.radians(angle_deg)
    direction = np.array([np.cos(angle), np.sin(angle)])

    minx, miny, maxx, maxy = polygon.bounds
    diag = np.hypot(maxx - minx, maxy - miny)
    start = (cx, cy) - direction * diag
    end = (cx, cy) + direction * diag
    line = LineString([start, end])

    segment = polygon.intersection(line)
    if segment.is_empty:
        return None
    if segment.geom_type == "LineString":
        return segment
    if segment.geom_type == "MultiLineString":
        return max(segment.geoms, key=lambda part: part.length)
    return None


# ---------------------------------------------------------------------------
# Etape 3 : construire chaque partie du cutter
# ---------------------------------------------------------------------------

def build_wall(outer):
    """
    Paroi fine creuse : pied + zone de coupe.
    S'arrete sous la poignee (pas de double paroi en haut).
    """
    ring = make_ring(outer, BLADE_THICKNESS)
    return extrude_shape(ring, rim_z_start(), z_offset=0.0)


def build_handle(outer):
    """
    Poignee en un seul bloc (interne + externe + liaison).
    Une seule extrusion = piece solide et plus rigide.
    """
    profile = handle_profile(outer)
    return extrude_shape(profile, RIM_HEIGHT, z_offset=rim_z_start())


def rib_arm_allowed_zone(outer):
    """Zone des bras radiaux : poignee + paroi fine (pas de debordement)."""
    return handle_profile(outer).union(make_ring(outer, BLADE_THICKNESS))


def rib_outer_limit(outer):
    """Limite externe max : les nervures ne depassent pas la poignee exterieure."""
    return outer.buffer(RIM_THICKNESS)


def extend_segment(segment, overlap_start, overlap_end):
    """Allonge un segment a ses extremites (chevauchement asymetrique)."""
    (x1, y1), (x2, y2) = segment.coords[0], segment.coords[-1]
    dx, dy = x2 - x1, y2 - y1
    length = np.hypot(dx, dy)
    if length < 1e-6:
        return segment

    ux, uy = dx / length, dy / length
    p1 = (x1 - ux * overlap_start, y1 - uy * overlap_start)
    p2 = (x2 + ux * overlap_end, y2 + uy * overlap_end)
    return LineString([p1, p2])


def build_rib_from_segment(
    segment, allowed_zone, z_bottom, z_top, overlap_start=0.0, overlap_end=0.0
):
    """
    Nervure extrudee le long d'un segment, clippee a la zone autorisee.
    Evite tout debordement hors de la piece.
    """
    extended = extend_segment(segment, overlap_start, overlap_end)
    rib_2d = extended.buffer(RIB_WIDTH / 2.0, cap_style=2)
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
    """
    Segment radial reliant la cavite centrale a la paroi fine de la lame.
    """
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
        points = list(hit.geoms)
        farthest = max(points, key=lambda p: np.hypot(p.x - px, p.y - py))
        wall_point = (farthest.x, farthest.y)
    elif hit.geom_type == "LineString":
        coords = list(hit.coords)
        wall_point = max(coords, key=lambda c: np.hypot(c[0] - px, c[1] - py))
    else:
        return None

    return LineString([end_point, wall_point])


def build_connected_rib(outer, angle_deg, z_bottom, z_top):
    """
    Nervure en H reliee a la piece :
    - barre centrale traverse la cavite et penetre la poignee
    - 2 bras radiaux joignent chaque extremite a la paroi fine
    """
    inner_hole = outer.buffer(-BLADE_THICKNESS - RIM_THICKNESS)
    inner_blade = outer.buffer(-BLADE_THICKNESS)

    chord = chord_through_center(inner_hole, angle_deg)
    if chord is None or chord.length < MIN_CAVITY_WIDTH:
        return None

    arm_zone = rib_arm_allowed_zone(outer)
    outer_zone = rib_outer_limit(outer)
    parts = []

    # Barre centrale : clippee au contour externe seulement
    main = build_rib_from_segment(
        chord,
        outer_zone,
        z_bottom,
        z_top,
        overlap_start=RIB_PENETRATION,
        overlap_end=RIB_PENETRATION,
    )
    if main is not None:
        parts.append(main)

    # Bras radiaux : clippees a la matiere solide (pas de depassement)
    for end in (chord.coords[0], chord.coords[-1]):
        connector = connector_to_wall(inner_hole, inner_blade, end)
        if connector is not None and connector.length > 0.5:
            arm = build_rib_from_segment(
                connector,
                arm_zone,
                z_bottom,
                z_top,
                overlap_start=RIB_PENETRATION,
                overlap_end=0.0,
            )
            if arm is not None:
                parts.append(arm)

    if not parts:
        return None
    if len(parts) == 1:
        return parts[0]
    return union_meshes(parts)


def build_ribs(outer):
    """
    Nervures reliees a la poignee et a la paroi fine (partie haute).
    N'atteignent pas la zone de coupe en bas.
    """
    inner_hole = outer.buffer(-BLADE_THICKNESS - RIM_THICKNESS)

    if inner_hole.is_empty or inner_hole.area < MIN_CAVITY_AREA:
        print("  Nervures : cavite trop petite, aucune nervure ajoutee.")
        return []

    min_side, max_side = cavity_size(inner_hole)
    angle_a, angle_b = principal_angles(inner_hole)

    z_top = rim_z_start() + RIM_HEIGHT
    z_bottom = max(BASE_HEIGHT, rim_z_start() - RIB_EXTEND_BELOW)

    ribs = []
    rib_a = build_connected_rib(outer, angle_a, z_bottom, z_top)
    if rib_a is not None:
        ribs.append(rib_a)

    if min_side >= MIN_CAVITY_WIDTH and max_side >= MIN_CAVITY_WIDTH * 1.4:
        rib_b = build_connected_rib(outer, angle_b, z_bottom, z_top)
        if rib_b is not None:
            ribs.append(rib_b)

    rib_height = z_top - z_bottom
    print(
        f"  Nervures : {len(ribs)} reliees a la piece "
        f"({rib_height:.0f} mm, cavite ~ {inner_hole.area:.0f} mm2)."
    )
    return ribs


# ---------------------------------------------------------------------------
# Etape 4 : assembler, retourner pour l'impression, exporter
# ---------------------------------------------------------------------------

def union_meshes(parts):
    """Fusionne les pieces en un seul volume solide."""
    parts = [p for p in parts if p is not None]
    if len(parts) == 1:
        return parts[0]

    try:
        return trimesh.boolean.union(parts, engine="manifold")
    except Exception:
        return trimesh.util.concatenate(parts)


def make_watertight(mesh):
    """Nettoie le maillage pour Bambu Studio."""
    mesh.fix_normals()

    if mesh.is_watertight:
        return mesh

    mesh.merge_vertices()
    mesh.update_faces(mesh.nondegenerate_faces())
    mesh.remove_unreferenced_vertices()
    mesh.fix_normals()
    trimesh.repair.fill_holes(mesh)
    mesh.fix_normals()

    return mesh


def flip_for_printing(mesh):
    """
    Retourne la piece : poignee vers le bas (sur le plateau).
    Evite les supports : on imprime d'abord la poignee, la lame en dernier.
    """
    height = total_height()
    half = height / 2.0

    # Rotation 180 deg autour de X, centree sur le milieu de la piece
    mesh.apply_translation([0, 0, -half])
    flip = trimesh.transformations.rotation_matrix(np.pi, [1, 0, 0])
    mesh.apply_transform(flip)
    mesh.apply_translation([0, 0, half])

    # Poser la poignee a plat sur le plateau (z = 0)
    z_min = mesh.bounds[0][2]
    mesh.apply_translation([0, 0, -z_min])

    return mesh


def assemble_cutter(outer):
    """Construit toutes les pieces puis les fusionne."""
    parts = [
        build_wall(outer),
        build_handle(outer),
    ]
    parts.extend(build_ribs(outer))

    model = union_meshes(parts)
    model = make_watertight(model)
    model = flip_for_printing(model)
    return model


# ---------------------------------------------------------------------------
# Programme principal
# ---------------------------------------------------------------------------

def main():
    print("=== Generation cutter ceramique FDM ===")

    outer = load_outer_polygon(SVG_FILE)
    print(f"Contour charge : aire ~ {outer.area:.1f} mm2")

    model = assemble_cutter(outer)

    if not model.is_watertight:
        print("Attention : le maillage n'est pas parfaitement etanche.")
    else:
        print("Maillage etanche : OK")

    model.export(STL_FILE)

    h = total_height()
    print(f"Fichier cree : {STL_FILE}")
    print(f"  Pied/lame : {BASE_HEIGHT + BLADE_HEIGHT} mm (paroi {BLADE_THICKNESS} mm, creux)")
    print(f"  Poignee   : {RIM_HEIGHT} mm (bloc unique interne+externe, {RIM_THICKNESS} mm)")
    print(f"  Hauteur   : {h} mm")
    print("  Orientation : poignee vers le bas (pret pour Bambu Studio)")


if __name__ == "__main__":
    main()
