"""
Estimation prix et durée d'impression.

Calcule le prix affiché TTC (hors frais de port) et estime le temps d'impression FDM
à partir des dimensions et options. Plafonds et suppléments dans config.py.
"""

from __future__ import annotations

from dataclasses import dataclass

from config import (
    BASE_PRINT_MIN_CUTTER,
    BASE_PRINT_MIN_STAMP,
    FINE_DETAILS_SURCHARGE,
    PRICE_FLOOR_EUR,
    PRICE_MAX_AUTO_EUR,
)

# Barèmes MVP — interpolation linéaire entre paliers (width_mm, price_eur TTC).
_CUTTER_PRICE_ANCHORS: tuple[tuple[float, float], ...] = (
    (50.0, 8.90),
    (80.0, 11.90),
    (120.0, 15.90),
    (150.0, 21.90),
)
_STAMP_OUTLINE_PRICE_ANCHORS: tuple[tuple[float, float], ...] = (
    (40.0, 9.90),
    (60.0, 12.90),
    (80.0, 16.90),
    (100.0, 21.90),
)
_STAMP_FULL_PRICE_ANCHORS: tuple[tuple[float, float], ...] = (
    (40.0, 10.90),
    (60.0, 14.90),
    (80.0, 19.90),
    (100.0, 24.90),
)
# Tampon sans mode explicite — moyenne cohérente (voir TODO stamp_mode ci-dessous).
_STAMP_AVERAGE_PRICE_ANCHORS: tuple[tuple[float, float], ...] = (
    (40.0, 10.90),
    (60.0, 14.90),
    (80.0, 19.90),
    (100.0, 23.40),
)

_STAMP_MODE_OUTLINE = "outline"
_STAMP_MODE_FULL = "full_relief"


@dataclass
class PriceEstimate:
    """Estimation prix et temps affichée à l'utilisateur."""

    price_eur: float
    print_minutes: int
    width_mm: float
    height_mm: float


def _piecewise_price(width_mm: float, anchors: tuple[tuple[float, float], ...]) -> float:
    """Prix TTC par interpolation linéaire ; extrapolation aux extrémités."""
    width = max(float(width_mm), 0.0)
    if width <= anchors[0][0]:
        w0, p0 = anchors[0]
        w1, p1 = anchors[1]
        slope = (p1 - p0) / (w1 - w0)
        return p0 + (width - w0) * slope
    for (w0, p0), (w1, p1) in zip(anchors, anchors[1:]):
        if width <= w1:
            t = (width - w0) / (w1 - w0)
            return p0 + t * (p1 - p0)
    w0, p0 = anchors[-2]
    w1, p1 = anchors[-1]
    slope = (p1 - p0) / (w1 - w0)
    return p1 + (width - w1) * slope


def _base_price_eur(
    width_mm: float,
    product_type: str,
    stamp_mode: str | None,
) -> float:
    if product_type == "cutter":
        return _piecewise_price(width_mm, _CUTTER_PRICE_ANCHORS)
    if stamp_mode == _STAMP_MODE_OUTLINE:
        return _piecewise_price(width_mm, _STAMP_OUTLINE_PRICE_ANCHORS)
    if stamp_mode == _STAMP_MODE_FULL:
        return _piecewise_price(width_mm, _STAMP_FULL_PRICE_ANCHORS)
    # TODO: exiger stamp_mode dès que tous les appels le fournissent systématiquement.
    return _piecewise_price(width_mm, _STAMP_AVERAGE_PRICE_ANCHORS)


def estimate_price(
    width_mm: float,
    product_type: str,
    fine_details: bool,
    height_mm: float,
    stamp_mode: str | None = None,
) -> PriceEstimate:
    """Estimation TTC du prix et du temps d'impression FDM (hors frais de port)."""
    price = _base_price_eur(width_mm, product_type, stamp_mode)
    if fine_details:
        price += FINE_DETAILS_SURCHARGE

    price = max(PRICE_FLOOR_EUR, min(price, PRICE_MAX_AUTO_EUR))

    volume_index = (width_mm * width_mm * max(height_mm, 1.0)) / 8000.0
    base_min = BASE_PRINT_MIN_CUTTER if product_type == "cutter" else BASE_PRINT_MIN_STAMP
    minutes = int(round(base_min + volume_index * 12.0))
    if fine_details:
        minutes = int(round(minutes * 1.12))

    return PriceEstimate(
        price_eur=round(price, 2),
        print_minutes=max(minutes, 30),
        width_mm=round(width_mm, 1),
        height_mm=round(height_mm, 1),
    )


def format_print_time(minutes: int) -> str:
    """Formate une durée en texte lisible (ex. « 1 h 25 min »)."""
    hours = minutes // 60
    mins = minutes % 60
    if hours:
        return f"{hours} h {mins:02d} min"
    return f"{mins} min"
