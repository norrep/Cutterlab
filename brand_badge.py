"""
Pastille branding provisoire — disque 15 mm + hexagone gravé en creux.
FDM 0.4 mm, sans supports.
"""

from __future__ import annotations

import math

import numpy as np
import trimesh
from shapely.geometry import Polygon


BRAND_BADGE_DIAMETER = 15.0
BRAND_BADGE_ENGRAVE_DEPTH = 0.55

# Emporte-pièce : pastille assumée sur la poignée (contact plateau OK).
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


def build_brand_badge(
    diameter: float = BRAND_BADGE_DIAMETER,
    thickness: float = CUTTER_BADGE_THICKNESS,
    engrave_depth: float = BRAND_BADGE_ENGRAVE_DEPTH,
    hex_radius: float = CUTTER_BADGE_HEX_RADIUS,
) -> trimesh.Trimesh:
    """Pastille circulaire avec hexagone provisoire grave en creux."""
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
    center_x: float,
    center_y: float,
    handle_top_z: float,
) -> trimesh.Trimesh:
    """
    Emporte-pièce : pastille intégrée sur le dessus de la poignée (centre du motif).
    Après retournement impression, elle peut toucher le plateau — acceptable.
    """
    badge = build_brand_badge(
        diameter=BRAND_BADGE_DIAMETER,
        thickness=CUTTER_BADGE_THICKNESS,
        hex_radius=CUTTER_BADGE_HEX_RADIUS,
    )
    overlap = CUTTER_BADGE_THICKNESS * 0.35
    badge.apply_translation(
        [center_x, center_y, handle_top_z - overlap]
    )
    return _union_parts([handle_mesh, badge])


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
