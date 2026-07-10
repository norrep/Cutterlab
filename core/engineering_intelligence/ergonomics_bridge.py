"""Pont Atelier — Ergonomics Physical → CutterParams (Sprint 6.5.4 Phase 1).

Traduit uniquement les paramètres déjà supportés par le générateur :
``rim_thickness`` (largeur poignée) et ``rim_height`` (hauteur poignée).

Aucune logique ergonomique symbolique ici — Manufacturing + générateur uniquement.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Any

from cutter_engine import CutterParams
from core.engineering_intelligence.ergonomics_models import CleaningProfile
from core.manufacturing_intelligence.ergonomics_mapping import (
    ErgonomicsPhysicalParameters,
)
from core.manufacturing_intelligence.structure_mapping import (
    StructurePhysicalParameters,
)

_UNSUPPORTED_INTEGRATION_WARNINGS: tuple[tuple[str, str], ...] = (
    (
        "pressure_spread_factor",
        "pressure_spread_factor non appliqué — le générateur ne module pas encore la pression.",
    ),
    (
        "open_handle",
        "open_handle non appliqué — architecture de poignée fermée conservée.",
    ),
    (
        "cleaning_clearance_mm",
        "cleaning_clearance_mm non appliqué — transitions lame ↔ poignée fixes conservées.",
    ),
)


@dataclass(frozen=True, slots=True)
class ErgonomicsIntegrationResult:
    """Résultat intégration ergonomie — paramètres mesh + manifest appliqué."""

    cutter_params: CutterParams
    applied_physical: dict[str, Any]
    warnings: tuple[str, ...]
    had_visible_effect: bool


def _unsupported_parameter_warnings(
    physical: ErgonomicsPhysicalParameters,
    *,
    cleaning_profile: CleaningProfile | None = None,
) -> tuple[str, ...]:
    warnings: list[str] = []
    if physical.pressure_spread_factor != 1.0:
        warnings.append(_UNSUPPORTED_INTEGRATION_WARNINGS[0][1])
    if physical.open_handle:
        warnings.append(_UNSUPPORTED_INTEGRATION_WARNINGS[1][1])
    if (
        cleaning_profile is not None
        and cleaning_profile != CleaningProfile.STANDARD
    ):
        warnings.append(_UNSUPPORTED_INTEGRATION_WARNINGS[2][1])
    return tuple(dict.fromkeys(warnings))


def apply_ergonomics_physical(
    params: CutterParams,
    physical: ErgonomicsPhysicalParameters,
    *,
    structure_physical: StructurePhysicalParameters | None = None,
    cleaning_profile: CleaningProfile | None = None,
) -> ErgonomicsIntegrationResult:
    """Applique handle_width / handle_height via rim — sans toucher lame ni nervures."""
    _ = structure_physical  # traçabilité manifest ; coordination déjà faite au mapping.

    baseline_rim_thickness = params.rim_thickness
    baseline_rim_height = params.rim_height
    rim_thickness = physical.handle_width_mm
    rim_height = physical.handle_height_mm

    updated = replace(
        params,
        rim_thickness=rim_thickness,
        rim_height=rim_height,
    )

    had_visible_effect = (
        abs(rim_thickness - baseline_rim_thickness) > 1e-6
        or abs(rim_height - baseline_rim_height) > 1e-6
    )

    applied_physical = {
        "handleWidthMm": round(rim_thickness, 2),
        "handleHeightMm": round(rim_height, 2),
    }

    return ErgonomicsIntegrationResult(
        cutter_params=updated,
        applied_physical=applied_physical,
        warnings=_unsupported_parameter_warnings(
            physical,
            cleaning_profile=cleaning_profile,
        ),
        had_visible_effect=had_visible_effect,
    )
