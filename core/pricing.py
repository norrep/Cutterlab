"""
Estimation prix et durée d'impression.

Calcule le prix affiché à l'utilisateur et estime le temps d'impression FDM
à partir des dimensions et options. Les constantes tarifaires restent dans
config.py (Phase 2.2).
"""

from __future__ import annotations

from dataclasses import dataclass

from config import (
    BASE_PRICE_CUTTER,
    BASE_PRICE_STAMP,
    BASE_PRINT_MIN_CUTTER,
    BASE_PRINT_MIN_STAMP,
    FINE_DETAILS_SURCHARGE,
    PRICE_PER_MM_WIDTH,
)


@dataclass
class PriceEstimate:
    """Estimation prix et temps affichée à l'utilisateur."""

    price_eur: float
    print_minutes: int
    width_mm: float
    height_mm: float


def estimate_price(
    width_mm: float,
    product_type: str,
    fine_details: bool,
    height_mm: float,
) -> PriceEstimate:
    """Estimation simple du prix et du temps d'impression FDM."""
    base = BASE_PRICE_CUTTER if product_type == "cutter" else BASE_PRICE_STAMP
    price = base + width_mm * PRICE_PER_MM_WIDTH
    if fine_details:
        price += FINE_DETAILS_SURCHARGE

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
