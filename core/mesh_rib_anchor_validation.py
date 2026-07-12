"""Validation ancrage nervures B3 — pénétration dans les deux parois de lame."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np
from shapely.geometry import LineString, Point
from shapely.geometry.base import BaseGeometry


ANCHOR_TOLERANCE_MM = 0.15
ENVELOPE_LEAK_AREA_MM2 = 0.5


@dataclass
class RibAnchorReport:
    rib_index: int
    left_anchor_overlap_mm: float
    right_anchor_overlap_mm: float
    connected_at_both_ends: bool
    width_mm: float
    height_mm: float
    within_envelope: bool = True

    def to_dict(self) -> dict[str, Any]:
        return {
            "ribIndex": self.rib_index,
            "leftAnchorOverlapMm": round(self.left_anchor_overlap_mm, 3),
            "rightAnchorOverlapMm": round(self.right_anchor_overlap_mm, 3),
            "connectedAtBothEnds": self.connected_at_both_ends,
            "widthMm": round(self.width_mm, 3),
            "heightMm": round(self.height_mm, 3),
            "withinEnvelope": self.within_envelope,
        }


class RibAnchorValidationError(RuntimeError):
    """Échec ancrage nervure — jamais de nervure libre ou tangentielle."""

    def __init__(self, message: str, *, report: RibAnchorReport | None = None):
        super().__init__(message)
        self.report = report


def _measure_endpoint_anchor(
    span: LineString,
    material: BaseGeometry,
    *,
    at_start: bool,
    required_mm: float,
) -> float:
    coords = list(span.coords)
    if len(coords) < 2:
        return 0.0

    if at_start:
        tip = np.asarray(coords[0], dtype=float)
        neighbor = np.asarray(coords[1], dtype=float)
    else:
        tip = np.asarray(coords[-1], dtype=float)
        neighbor = np.asarray(coords[-2], dtype=float)

    inward = neighbor - tip
    norm = float(np.linalg.norm(inward))
    if norm < 1e-6:
        return 0.0
    outward = -inward / norm

    max_depth = 0.0
    for step in np.linspace(0.05, required_mm * 1.5, 40):
        probe = Point(tip + outward * step)
        if material.contains(probe) or material.boundary.distance(probe) < 0.02:
            max_depth = float(step)
        elif max_depth > 0.0:
            break
    return max_depth


def validate_rib_2d_anchors(
    span: LineString,
    rib_2d: BaseGeometry,
    blade_zone: BaseGeometry,
    envelope: BaseGeometry,
    *,
    rib_index: int,
    required_anchor_mm: float,
    width_mm: float,
    height_mm: float,
) -> RibAnchorReport:
    if rib_2d.is_empty or rib_2d.area < 0.1:
        raise RibAnchorValidationError(
            f"Nervure {rib_index} vide après clip.",
            report=RibAnchorReport(
                rib_index=rib_index,
                left_anchor_overlap_mm=0.0,
                right_anchor_overlap_mm=0.0,
                connected_at_both_ends=False,
                width_mm=width_mm,
                height_mm=height_mm,
                within_envelope=False,
            ),
        )

    leak = rib_2d.difference(envelope)
    within_envelope = leak.area <= ENVELOPE_LEAK_AREA_MM2
    if not within_envelope:
        raise RibAnchorValidationError(
            f"Nervure {rib_index} dépasse l'enveloppe extérieure ({leak.area:.2f} mm²).",
        )

    material = rib_2d.intersection(blade_zone)
    if material.is_empty or material.area < 1.0:
        raise RibAnchorValidationError(
            f"Nervure {rib_index} sans intersection matérielle avec la lame.",
        )

    left = _measure_endpoint_anchor(
        span, material, at_start=True, required_mm=required_anchor_mm
    )
    right = _measure_endpoint_anchor(
        span, material, at_start=False, required_mm=required_anchor_mm
    )
    min_required = required_anchor_mm - ANCHOR_TOLERANCE_MM
    connected = left >= min_required and right >= min_required

    report = RibAnchorReport(
        rib_index=rib_index,
        left_anchor_overlap_mm=left,
        right_anchor_overlap_mm=right,
        connected_at_both_ends=connected,
        width_mm=width_mm,
        height_mm=height_mm,
        within_envelope=within_envelope,
    )

    if not connected:
        raise RibAnchorValidationError(
            f"Nervure {rib_index} ancrage insuffisant "
            f"(gauche={left:.2f} mm, droite={right:.2f} mm, "
            f"requis≥{required_anchor_mm:.2f} mm).",
            report=report,
        )

    return report
