"""Structure Solver — modèles symboliques Sprint 6.5.2.

Aucune valeur physique (mm, °) ni géométrie.
La traduction en nervures / parois appartient à Manufacturing Intelligence.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from core.manufacturing_profiles import HandleProfile, ReinforcementProfile

from .types import ConfidenceLevel


class EvidenceLevel(str, Enum):
    """Niveau de preuve d'une règle — alimenté par Field Notes à terme."""

    CONFIRMED = "confirmed"
    HYPOTHESIS = "hypothesis"
    EXPERIMENTAL = "experimental"


class ReinforcementOrientation(str, Enum):
    """Orientation symbolique des renforts — pas de vecteurs 3D."""

    NONE = "none"
    HORIZONTAL = "horizontal"
    VERTICAL = "vertical"
    BOTH = "both"
    GEOMETRY_DRIVEN = "geometry_driven"


class StructureStrategy(str, Enum):
    """Stratégie structurelle — du moins au plus intrusif."""

    NONE = "none"
    HANDLE_ONLY = "handle_only"
    SINGLE_RIB = "single_rib"
    MULTI_RIB = "multi_rib"
    GRID = "grid"


@dataclass(frozen=True, slots=True)
class StructureDecision:
    """Sortie Structure Solver — besoin structurel symbolique + traçabilité."""

    reinforcement_profile: ReinforcementProfile
    handle_profile: HandleProfile
    orientation: ReinforcementOrientation
    strategy: StructureStrategy
    rule_refs: tuple[str, ...]
    reasons: tuple[str, ...]
    confidence: ConfidenceLevel
    rule_evidence: tuple[tuple[str, EvidenceLevel], ...] = ()
