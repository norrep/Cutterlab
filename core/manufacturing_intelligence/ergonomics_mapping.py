"""ErgonomicsDecision → paramètres physiques — Sprint 6.5.3 bis.

Mapping provisoire v1 — hypothèses documentées, calibrage via Field Notes.
Manufacturing Intelligence uniquement — jamais appelé par l'Ergonomics Solver.
"""

from __future__ import annotations

from dataclasses import dataclass

from core.engineering_intelligence.ergonomics_models import (
    CleaningProfile,
    EdgeComfort,
    ErgonomicsDecision,
    GripIntent,
)
from core.engineering_intelligence.structure_models import StructureStrategy
from core.manufacturing_profiles import HandleProfile, ProfileVersion

from .ergonomics_profiles_v1 import (
    CLEANING_CLEARANCE_BY_PROFILE,
    ERGONOMICS_PROFILE_VERSION,
    GRIP_RELIEF_DEPTH_MM,
    GRIP_RELIEF_ELIGIBLE_PROFILES,
    GRIP_WIDTH_SCALE,
    HANDLE_HEIGHT_BY_PROFILE,
    HANDLE_WIDTH_BY_PROFILE,
    LOWER_CHAMFER_BY_EDGE_COMFORT,
    LOWER_TRANSITION_BY_PROFILE,
    MAPPING_ASSUMPTIONS,
    MAX_HANDLE_HEIGHT_MM,
    MAX_HANDLE_WIDTH_MM,
    PRESSURE_SPREAD_BY_DISTRIBUTION,
    REFERENCE_SIZE_MM,
    SIZE_SCALE_MAX,
    SIZE_SCALE_MIN,
    STRUCTURE_RIM_WIDTH_GROWTH_MAX,
    TRANSITION_OPENNESS_BY_CLEANING,
    UPPER_RADIUS_BY_EDGE_COMFORT,
    VISIBILITY_WIDTH_CAP,
)
from .structure_mapping import StructurePhysicalParameters

DEFAULT_ERGONOMICS_PROFILE_VERSION = ProfileVersion(label="ergonomics_profile_v1")


@dataclass(frozen=True, slots=True)
class ErgonomicsPhysicalParameters:
    """Paramètres ergonomiques résolus — consommables par le générateur (futur)."""

    handle_width_mm: float
    handle_height_mm: float
    upper_edge_radius_mm: float
    lower_transition_radius_mm: float
    lower_chamfer_mm: float
    grip_relief_depth_mm: float
    grip_relief_enabled: bool
    cleaning_clearance_mm: float
    open_handle: bool
    pressure_spread_factor: float
    source: str
    profile_version: str
    assumptions: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class ErgonomicsPhysicalMapping:
    """Résultat mapping — paramètres + limites générateur + avertissements."""

    parameters: ErgonomicsPhysicalParameters
    unsupported_features: tuple[str, ...] = ()
    warnings: tuple[str, ...] = ()


def resolve_ergonomics_physical(
    decision: ErgonomicsDecision,
    *,
    max_dimension_mm: float,
    width_mm: float | None = None,
    height_mm: float | None = None,
    structure_physical: StructurePhysicalParameters | None = None,
    structure_strategy: StructureStrategy | None = None,
    version: ProfileVersion = DEFAULT_ERGONOMICS_PROFILE_VERSION,
) -> ErgonomicsPhysicalMapping:
    """Traduit une ErgonomicsDecision en paramètres physiques versionnés."""
    if version.label != ERGONOMICS_PROFILE_VERSION:
        raise KeyError(f"Ergonomics mapping version inconnue: {version.label!r}")

    unsupported: list[str] = ["true_upper_fillet", "grip_relief_geometry"]
    warnings: list[str] = list(decision.warnings)
    conflicts = list(decision.conflicts)

    size_scale = _bounded_size_scale(max_dimension_mm)
    visibility_cap = VISIBILITY_WIDTH_CAP.get(
        decision.visibility_priority.value,
        1.0,
    )
    grip_scale = GRIP_WIDTH_SCALE.get(decision.grip_intent, 1.0)

    base_width = HANDLE_WIDTH_BY_PROFILE.get(
        decision.handle_profile,
        HANDLE_WIDTH_BY_PROFILE[HandleProfile.STANDARD],
    )
    base_height = HANDLE_HEIGHT_BY_PROFILE.get(
        decision.handle_profile,
        HANDLE_HEIGHT_BY_PROFILE[HandleProfile.STANDARD],
    )

    handle_width = base_width * grip_scale * size_scale * visibility_cap
    handle_height = base_height * size_scale

    handle_width = min(handle_width, MAX_HANDLE_WIDTH_MM)
    handle_height = min(handle_height, MAX_HANDLE_HEIGHT_MM)

    upper_radius = UPPER_RADIUS_BY_EDGE_COMFORT.get(
        decision.edge_comfort,
        UPPER_RADIUS_BY_EDGE_COMFORT[EdgeComfort.SOFTENED],
    )

    transition_scale = TRANSITION_OPENNESS_BY_CLEANING.get(
        decision.cleaning_profile,
        1.0,
    )
    lower_transition = (
        LOWER_TRANSITION_BY_PROFILE.get(
            decision.handle_profile,
            LOWER_TRANSITION_BY_PROFILE[HandleProfile.STANDARD],
        )
        * transition_scale
    )
    lower_chamfer = LOWER_CHAMFER_BY_EDGE_COMFORT.get(
        decision.edge_comfort,
        LOWER_CHAMFER_BY_EDGE_COMFORT[EdgeComfort.SOFTENED],
    )

    cleaning_clearance = CLEANING_CLEARANCE_BY_PROFILE.get(
        decision.cleaning_profile,
        CLEANING_CLEARANCE_BY_PROFILE[CleaningProfile.STANDARD],
    )
    pressure_spread = PRESSURE_SPREAD_BY_DISTRIBUTION.get(
        decision.pressure_distribution,
        1.0,
    )
    open_handle = decision.cleaning_profile == CleaningProfile.OPEN

    grip_relief_enabled = False
    grip_relief_depth = (
        GRIP_RELIEF_DEPTH_MM
        if decision.handle_profile in GRIP_RELIEF_ELIGIBLE_PROFILES
        else 0.0
    )

    if structure_physical is not None:
        handle_width, handle_height, structure_warnings = _coordinate_structure(
            handle_width,
            handle_height,
            structure_physical,
            structure_strategy,
        )
        warnings.extend(structure_warnings)

    if decision.grip_intent == GripIntent.TWO_HANDS:
        warnings.append(
            "Usage à deux mains — le générateur ne crée pas encore deux zones de prise distinctes."
        )
        unsupported.append("dual_grip_zones")

    if conflicts:
        warnings.extend(conflicts)

    warnings.append(
        "Upper fillet not supported; using chamfer fallback via upper_edge_radius_mm."
    )

    parameters = ErgonomicsPhysicalParameters(
        handle_width_mm=round(handle_width, 2),
        handle_height_mm=round(handle_height, 2),
        upper_edge_radius_mm=round(upper_radius, 2),
        lower_transition_radius_mm=round(lower_transition, 2),
        lower_chamfer_mm=round(lower_chamfer, 2),
        grip_relief_depth_mm=round(grip_relief_depth, 2),
        grip_relief_enabled=grip_relief_enabled,
        cleaning_clearance_mm=round(cleaning_clearance, 2),
        open_handle=open_handle,
        pressure_spread_factor=round(pressure_spread, 3),
        source=ERGONOMICS_PROFILE_VERSION,
        profile_version=ERGONOMICS_PROFILE_VERSION,
        assumptions=MAPPING_ASSUMPTIONS,
    )
    return ErgonomicsPhysicalMapping(
        parameters=parameters,
        unsupported_features=tuple(dict.fromkeys(unsupported)),
        warnings=tuple(dict.fromkeys(warnings)),
    )


def _bounded_size_scale(max_dimension_mm: float) -> float:
    if max_dimension_mm <= 0:
        return 1.0
    raw = max_dimension_mm / REFERENCE_SIZE_MM
    return max(SIZE_SCALE_MIN, min(SIZE_SCALE_MAX, raw))


def _coordinate_structure(
    handle_width: float,
    handle_height: float,
    structure: StructurePhysicalParameters,
    structure_strategy: StructureStrategy | None,
) -> tuple[float, float, list[str]]:
    warnings: list[str] = []
    rim_w = structure.rim_thickness_mm
    rim_h = structure.rim_height_mm

    if rim_w >= handle_width:
        handle_width = rim_w
        warnings.append(
            "Base structurelle rim suffisante — largeur poignée alignée sur le rim existant."
        )
    elif structure_strategy == StructureStrategy.GRID:
        capped = rim_w * STRUCTURE_RIM_WIDTH_GROWTH_MAX
        if handle_width > capped:
            handle_width = capped
            warnings.append(
                "Structure GRID — largeur poignée plafonnée pour éviter une masse excessive."
            )

    if rim_h >= handle_height:
        handle_height = rim_h
        warnings.append(
            "Hauteur structurelle suffisante — réutilisation du rim existant."
        )

    if structure.main_ribs_max > 0:
        warnings.append(
            "Les nervures structurelles ne constituent pas des zones de prise."
        )

    return handle_width, handle_height, warnings
