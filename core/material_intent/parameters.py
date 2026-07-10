"""MaterialParameters — contrat interne Sprint 6.2."""

from __future__ import annotations

from dataclasses import dataclass, field

from cutter_engine import CutterParams
from stamp_engine import StampParams

from .types import DetailLevel, MaterialIntent


@dataclass(frozen=True)
class MaterialUserOverrides:
    """Réglages visibles utilisateur (partiels)."""

    robustness: float | None = None
    height_mm: float | None = None
    fine_details: bool = False


@dataclass(frozen=True)
class MaterialParameters:
    """Paramètres internes résolus par MaterialPolicy — jamais exposés tels quels à l'UI."""

    material_intent: MaterialIntent
    policy_id: str

    cutter_depth: str
    cutter_solidity: str
    stamp_relief: str
    stamp_handle_size: str

    cutting_height_mm: float
    blade_thickness_mm: float
    min_printable_thickness_mm: float
    wall_thickness_mm: float
    reinforcement_level: float
    min_feature_size_mm: float
    detail_level: DetailLevel
    draft_angle_deg: float
    simplification_factor: float

    companion_messages: tuple[str, ...] = field(default_factory=tuple)


@dataclass(frozen=True)
class MaterialResolveResult:
    """Résultat Material Intelligence — prêt pour le moteur."""

    parameters: MaterialParameters
    cutter_params: CutterParams | None = None
    stamp_params: StampParams | None = None
    depth_label: str | None = None
    solidity_label: str | None = None
    relief_label: str | None = None
