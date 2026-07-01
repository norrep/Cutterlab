"""
Marque Cutterlab — étiquette latérale (emporte-pièce) et pastille (tampon).

Emporte-pièce : petite étiquette intégrée sur le bord extérieur de la poignée.
Tampon : pastille latérale fine (build_brand_badge + attach_stamp_side_badge).
"""

from __future__ import annotations

import math

import numpy as np
import trimesh
from shapely.geometry import Polygon, box


BRAND_BADGE_DIAMETER = 15.0
BRAND_BADGE_ENGRAVE_DEPTH = 0.55

# Emporte-pièce : étiquette latérale sur la poignée (face extérieure).
CUTTER_TAG_WIDTH_TAN = 11.0
CUTTER_TAG_HEIGHT_Z = 8.0
CUTTER_TAG_DEPTH = 1.0
CUTTER_TAG_CORNER_R = 2.0
CUTTER_TAG_EMBED = 0.38
CUTTER_TAG_HEX_RADIUS = 4.2
CUTTER_TAG_ENGRAVE_DEPTH = 0.45
CUTTER_TAG_ENGRAVE_EPS = 0.08

# Legacy — tampon latéral uniquement.
CUTTER_BADGE_THICKNESS = 1.6
CUTTER_BADGE_HEX_RADIUS = 4.2

# Tampon : pastille latérale fine pour le confort en main.
STAMP_BADGE_THICKNESS = 0.5
STAMP_BADGE_ENGRAVE_DEPTH = 0.3
STAMP_BADGE_HEX_RADIUS = 4.2


def _regular_hexagon_polygon(radius: float) -> Polygon:
    """Hexagone regulier a sommet plat (lisible en FDM 0.4 mm)."""
    angles = np.linspace(0.0, 2.0 * math.pi, 7)[:-1] + math.pi / 6.0
    pts = [(radius * math.cos(a), radius * math.sin(a)) for a in angles]
    return Polygon(pts)


def _rounded_rect_polygon(half_w: float, half_h: float, corner_r: float) -> Polygon:
    """Rectangle aux coins adoucis — profil de l'étiquette."""
    r = min(corner_r, half_w * 0.9, half_h * 0.9)
    core_w = max(half_w - r, half_w * 0.55)
    core_h = max(half_h - r, half_h * 0.55)
    rect = box(-core_w, -core_h, core_w, core_h)
    return rect.buffer(r, resolution=12)


def _handle_outward_anchor(
    outer,
    rim_thickness: float,
    cx: float,
    cy: float,
) -> tuple[float, float, float, float]:
    """Direction unitaire extérieure + point d'ancrage sur le bourrelet poignée."""
    outer_limit = outer.buffer(rim_thickness)
    coords = np.array(outer_limit.exterior.coords)
    centroid = np.array([cx, cy])
    rel = coords - centroid
    idx = int(np.argmax(rel[:, 0]))
    direction = rel[idx]
    dist = float(np.linalg.norm(direction))
    if dist < 1e-6:
        return 1.0, 0.0, float(cx), float(cy)
    direction = direction / dist
    surf = coords[idx]
    return float(direction[0]), float(direction[1]), float(surf[0]), float(surf[1])


def _orient_radial_mesh(
    mesh: trimesh.Trimesh,
    outward_x: float,
    outward_y: float,
    surface_x: float,
    surface_y: float,
    z_center: float,
    depth: float,
    embed: float,
) -> trimesh.Trimesh:
    """Oriente un solide extrudé localement (+Z) vers l'extérieur radial (+XY)."""
    rot_y = trimesh.transformations.rotation_matrix(math.pi / 2.0, [0.0, 1.0, 0.0])
    mesh.apply_transform(rot_y)
    angle = math.atan2(outward_y, outward_x)
    rot_z = trimesh.transformations.rotation_matrix(angle, [0.0, 0.0, 1.0])
    mesh.apply_transform(rot_z)
    inset = depth * embed
    mesh.apply_translation(
        [
            surface_x - outward_x * inset,
            surface_y - outward_y * inset,
            z_center,
        ]
    )
    return mesh


def build_cutter_side_tag(
    outward_x: float,
    outward_y: float,
    surface_x: float,
    surface_y: float,
    z_center: float,
    *,
    tag_height_z: float = CUTTER_TAG_HEIGHT_Z,
) -> trimesh.Trimesh:
    """Étiquette latérale compacte avec hexagone gravé sur la face extérieure."""
    profile = _rounded_rect_polygon(
        CUTTER_TAG_WIDTH_TAN / 2.0,
        tag_height_z / 2.0,
        CUTTER_TAG_CORNER_R,
    )
    depth = CUTTER_TAG_DEPTH + CUTTER_TAG_ENGRAVE_EPS
    tag = trimesh.creation.extrude_polygon(profile, height=depth)
    tag.vertices[:, 2] -= tag.vertices[:, 2].min()

    hex_cutter = trimesh.creation.extrude_polygon(
        _regular_hexagon_polygon(CUTTER_TAG_HEX_RADIUS),
        height=CUTTER_TAG_ENGRAVE_DEPTH + CUTTER_TAG_ENGRAVE_EPS,
    )
    hex_cutter.vertices[:, 2] -= hex_cutter.vertices[:, 2].min()
    hex_cutter.apply_translation([0.0, 0.0, depth - CUTTER_TAG_ENGRAVE_DEPTH])

    try:
        tag = trimesh.boolean.difference([tag, hex_cutter], engine="manifold")
    except Exception:
        pass

    tag.fix_normals()
    return _orient_radial_mesh(
        tag,
        outward_x,
        outward_y,
        surface_x,
        surface_y,
        z_center,
        CUTTER_TAG_DEPTH,
        CUTTER_TAG_EMBED,
    )


def build_brand_badge(
    diameter: float = BRAND_BADGE_DIAMETER,
    thickness: float = CUTTER_BADGE_THICKNESS,
    engrave_depth: float = BRAND_BADGE_ENGRAVE_DEPTH,
    hex_radius: float = CUTTER_BADGE_HEX_RADIUS,
) -> trimesh.Trimesh:
    """Pastille circulaire avec hexagone provisoire grave en creux (tampon latéral)."""
    disc = trimesh.creation.cylinder(
        radius=diameter / 2.0,
        height=thickness,
        sections=64,
    )
    disc.vertices[:, 2] -= disc.vertices[:, 2].min()

    hex_poly = _regular_hexagon_polygon(hex_radius)
    cutter = trimesh.creation.extrude_polygon(hex_poly, height=engrave_depth + 0.08)
    cutter.apply_translation([0.0, 0.0, thickness - engrave_depth])

    try:
        badge = trimesh.boolean.difference([disc, cutter], engine="manifold")
    except Exception:
        badge = disc

    badge.fix_normals()
    return badge


def _union_parts(parts: list[trimesh.Trimesh]) -> trimesh.Trimesh:
    parts = [p for p in parts if p is not None]
    if len(parts) == 1:
        return parts[0]
    try:
        return trimesh.boolean.union(parts, engine="manifold")
    except Exception:
        return trimesh.util.concatenate(parts)


def attach_cutter_handle_badge(
    handle_mesh: trimesh.Trimesh,
    outer,
    *,
    rim_thickness: float,
    handle_z_bottom: float,
    handle_z_top: float,
) -> trimesh.Trimesh:
    """
    Emporte-pièce : étiquette latérale intégrée sur le bord extérieur de la poignée.

    Excroissance radiale fine, fusionnée à la poignée — pas de surplomb vertical
    (impression à plat, poignée sur le plateau). Hexagone gravé sur la face extérieure.
    """
    z_before = float(handle_mesh.bounds[1][2])
    cx, cy = outer.centroid.x, outer.centroid.y
    outward_x, outward_y, surf_x, surf_y = _handle_outward_anchor(
        outer, rim_thickness, cx, cy
    )
    handle_span = max(handle_z_top - handle_z_bottom, 1.0)
    tag_height = min(CUTTER_TAG_HEIGHT_Z, handle_span * 0.88)
    z_center = (handle_z_bottom + handle_z_top) / 2.0

    tag = build_cutter_side_tag(
        outward_x,
        outward_y,
        surf_x,
        surf_y,
        z_center,
        tag_height_z=tag_height,
    )
    try:
        merged = trimesh.boolean.union([handle_mesh, tag], engine="manifold")
        merged.fix_normals()
    except Exception:
        return handle_mesh

    z_after = float(merged.bounds[1][2])
    if z_after > z_before + 1e-3:
        return handle_mesh
    return merged


def attach_stamp_side_badge(
    handle_mesh: trimesh.Trimesh,
    center_x: float,
    center_y: float,
    handle_radius: float,
    badge_z: float,
) -> trimesh.Trimesh:
    """
    Tampon : pastille sur la face laterale (+X), pas sur le dessus (plateau).
    """
    badge = build_brand_badge(
        diameter=BRAND_BADGE_DIAMETER,
        thickness=STAMP_BADGE_THICKNESS,
        engrave_depth=STAMP_BADGE_ENGRAVE_DEPTH,
        hex_radius=STAMP_BADGE_HEX_RADIUS,
    )
    rot = trimesh.transformations.rotation_matrix(math.pi / 2.0, [0.0, 1.0, 0.0])
    badge.apply_transform(rot)
    inset = STAMP_BADGE_THICKNESS * 0.35
    badge.apply_translation(
        [center_x + handle_radius - inset, center_y, badge_z]
    )
    return _union_parts([handle_mesh, badge])
