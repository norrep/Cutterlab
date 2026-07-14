"""Atelier — taille max & dimensions calculées (Sprint 6.5.2)."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any


class SizeClass(str, Enum):
    SMALL = "SMALL"
    MEDIUM = "MEDIUM"
    LARGE = "LARGE"
    XL = "XL"


@dataclass(frozen=True, slots=True)
class WorkshopSizeSpec:
    max_dimension_mm: float
    computed_width_mm: float
    computed_height_mm: float
    aspect_ratio: float
    size_class: SizeClass


def bounding_dimensions(polygon) -> tuple[float, float]:
    """Largeur et hauteur utiles depuis la bounding box (unités source)."""
    minx, miny, maxx, maxy = polygon.bounds
    return maxx - minx, maxy - miny


def resolve_size_class(max_dimension_mm: float) -> SizeClass:
    if max_dimension_mm < 60:
        return SizeClass.SMALL
    if max_dimension_mm < 120:
        return SizeClass.MEDIUM
    if max_dimension_mm < 180:
        return SizeClass.LARGE
    return SizeClass.XL


def compute_scaled_dimensions(
    source_width: float,
    source_height: float,
    max_dimension_mm: float,
) -> tuple[float, float, float]:
    """Retourne (largeur_mm, hauteur_mm, aspect_ratio width/height)."""
    if source_width < 1e-6 or source_height < 1e-6:
        raise ValueError("Dimensions source trop petites pour le calcul de taille.")

    aspect_ratio = source_width / source_height
    if source_width >= source_height:
        return max_dimension_mm, max_dimension_mm / aspect_ratio, aspect_ratio
    return max_dimension_mm * aspect_ratio, max_dimension_mm, aspect_ratio


def resolve_workshop_size(
    source_width: float,
    source_height: float,
    max_dimension_mm: float,
) -> WorkshopSizeSpec:
    width_mm, height_mm, aspect_ratio = compute_scaled_dimensions(
        source_width,
        source_height,
        max_dimension_mm,
    )
    return WorkshopSizeSpec(
        max_dimension_mm=max_dimension_mm,
        computed_width_mm=width_mm,
        computed_height_mm=height_mm,
        aspect_ratio=aspect_ratio,
        size_class=resolve_size_class(max_dimension_mm),
    )


def scale_factor_for_max_dimension(
    source_width: float,
    source_height: float,
    max_dimension_mm: float,
) -> float:
    current_max = max(source_width, source_height)
    if current_max < 1e-6:
        raise ValueError("Le motif est trop petit pour être mis à l'échelle.")
    return max_dimension_mm / current_max


def clamp_max_dimension_mm(value: float, product_type: str) -> float:
    """Borne la taille max (plus grande dimension) selon le type d'outil."""
    from config import CUTTER_WIDTH_MAX, CUTTER_WIDTH_MIN, STAMP_WIDTH_MAX, STAMP_WIDTH_MIN

    if product_type == "cutter":
        lo, hi = CUTTER_WIDTH_MIN, CUTTER_WIDTH_MAX
    else:
        lo, hi = STAMP_WIDTH_MIN, STAMP_WIDTH_MAX
    return max(lo, min(hi, float(value)))


def validate_max_dimension_mm(value: float, product_type: str):
    """Délègue à validation_service — retourne ValidationResult."""
    from core.validation_service import validate_width

    return validate_width(product_type, float(value))


def cutter_size_bounds_hint() -> str:
    return "Les emporte-pièces peuvent mesurer entre 1 cm et 25 cm."


def workshop_size_manifest_fragment(spec: WorkshopSizeSpec) -> dict[str, Any]:
    return {
        "maxDimensionMm": round(spec.max_dimension_mm, 2),
        "computedWidthMm": round(spec.computed_width_mm, 2),
        "computedHeightMm": round(spec.computed_height_mm, 2),
        "aspectRatio": round(spec.aspect_ratio, 4),
        "sizeClass": spec.size_class.value,
    }
