"""StructureDecision → paramètres physiques — Sprint 6.5.2 bis.

Mapping provisoire v1 — hypothèses documentées, calibrage via Field Notes.
Manufacturing Intelligence uniquement — jamais appelé par le Structure Solver.

Convention orientation (plan XZ du cutter, Y = hauteur) :
- ``horizontal`` : nervure le long du plus grand côté (angle_long) — rigidifie la
  portée verticale (faible sur formes allongées horizontalement).
- ``vertical`` : nervure perpendiculaire (angle_long + 90°) — rigidifie la portée
  horizontale (faible sur formes allongées verticalement).
- ``both`` / ``grid`` : les deux directions.
- ``geometry_driven`` : angle_long puis perpendiculaire si la cavité le permet.
"""

from __future__ import annotations

from dataclasses import dataclass

from cutter_engine import SOLIDITY_PRESETS
from core.engineering_intelligence.structure_models import (
    ReinforcementOrientation,
    StructureDecision,
    StructureStrategy,
)
from core.manufacturing_profiles import ProfileVersion, ReinforcementProfile

DEFAULT_STRUCTURE_PROFILE_VERSION = ProfileVersion(label="v1")

_HANDLE_ONLY_RIM_SCALE = 1.1
"""Hypothèse — renfort poignée sans traverse."""

_REINFORCEMENT_TO_SOLIDITY: dict[ReinforcementProfile, str] = {
    ReinforcementProfile.NONE: "Fine",
    ReinforcementProfile.LIGHT: "Fine",
    ReinforcementProfile.STANDARD: "Standard",
    ReinforcementProfile.HEAVY: "Renforcée",
    ReinforcementProfile.INDUSTRIAL: "Renforcée",
}

_STRATEGY_TO_MAIN_RIBS: dict[StructureStrategy, int] = {
    StructureStrategy.NONE: 0,
    StructureStrategy.HANDLE_ONLY: 0,
    StructureStrategy.SINGLE_RIB: 1,
    StructureStrategy.MULTI_RIB: 2,
    StructureStrategy.GRID: 2,
}

_ORIENTATION_TO_MODE: dict[ReinforcementOrientation, str] = {
    ReinforcementOrientation.NONE: "none",
    ReinforcementOrientation.HORIZONTAL: "horizontal",
    ReinforcementOrientation.VERTICAL: "vertical",
    ReinforcementOrientation.BOTH: "both",
    ReinforcementOrientation.GEOMETRY_DRIVEN: "geometry_driven",
}


@dataclass(frozen=True, slots=True)
class StructurePhysicalParameters:
    """Paramètres structurels résolus — consommés par CutterParams / générateur."""

    solidity_label: str
    rim_thickness_mm: float
    rim_height_mm: float
    rib_width_mm: float
    main_ribs_max: int
    rib_orientation_mode: str
    profile_version: str


def resolve_structure_physical(
    decision: StructureDecision,
    version: ProfileVersion = DEFAULT_STRUCTURE_PROFILE_VERSION,
) -> StructurePhysicalParameters:
    """Traduit une StructureDecision en paramètres physiques versionnés."""
    if version.label != "v1":
        raise KeyError(f"Structure mapping version inconnue: {version.label!r}")

    solidity = _REINFORCEMENT_TO_SOLIDITY.get(
        decision.reinforcement_profile,
        "Standard",
    )
    preset = SOLIDITY_PRESETS.get(solidity, SOLIDITY_PRESETS["Standard"])

    rim_thickness = float(preset["rim_thickness"])
    rim_height = float(preset["rim_height"])
    rib_width = float(preset["rib_width"])

    if decision.strategy == StructureStrategy.HANDLE_ONLY:
        rim_thickness *= _HANDLE_ONLY_RIM_SCALE
        rim_height *= _HANDLE_ONLY_RIM_SCALE

    main_ribs_max = _STRATEGY_TO_MAIN_RIBS.get(decision.strategy, 0)
    rib_mode = _ORIENTATION_TO_MODE.get(
        decision.orientation,
        "geometry_driven",
    )
    if main_ribs_max <= 0:
        rib_mode = "none"

    return StructurePhysicalParameters(
        solidity_label=solidity,
        rim_thickness_mm=rim_thickness,
        rim_height_mm=rim_height,
        rib_width_mm=rib_width,
        main_ribs_max=main_ribs_max,
        rib_orientation_mode=rib_mode,
        profile_version=version.label,
    )
