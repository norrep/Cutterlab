"""Ergonomics Solver — modèles symboliques Sprint 6.5.3 P0.

Aucune valeur physique (mm, °) ni géométrie.
La traduction en poignée / chanfreins appartient à Manufacturing Intelligence.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from core.manufacturing_profiles import HandleProfile

from .structure_models import EvidenceLevel
from .types import ConfidenceLevel


class GripIntent(str, Enum):
    """Geste utilisateur attendu — hypothèses de travail."""

    PINCH = "pinch"
    FINGERTIPS = "fingertips"
    HAND = "hand"
    PALM = "palm"
    TWO_HANDS = "two_hands"


class PressureDistribution(str, Enum):
    """Répartition symbolique de la pression."""

    LOCAL = "local"
    BALANCED = "balanced"
    PALM_SPREAD = "palm_spread"
    TWO_HAND = "two_hand"


class EdgeComfort(str, Enum):
    """Adoucissement symbolique des arêtes supérieures."""

    MINIMAL = "minimal"
    SOFTENED = "softened"
    COMFORT = "comfort"
    MAX_COMFORT = "max_comfort"


class CleaningProfile(str, Enum):
    """Facilité de nettoyage symbolique."""

    STANDARD = "standard"
    EASY = "easy"
    OPEN = "open"


class VisibilityPriority(str, Enum):
    """Priorité visibilité du dessin vs confort de prise."""

    PRESERVE = "preserve"
    BALANCED = "balanced"
    SECONDARY = "secondary"


@dataclass(frozen=True, slots=True)
class ErgonomicsDecision:
    """Sortie Ergonomics Solver — stratégie de prise symbolique + traçabilité."""

    grip_intent: GripIntent
    handle_profile: HandleProfile
    pressure_distribution: PressureDistribution
    edge_comfort: EdgeComfort
    cleaning_profile: CleaningProfile
    visibility_priority: VisibilityPriority
    rule_refs: tuple[str, ...]
    reasons: tuple[str, ...]
    confidence: ConfidenceLevel
    rule_evidence: tuple[tuple[str, EvidenceLevel], ...] = ()
    conflicts: tuple[str, ...] = ()
    warnings: tuple[str, ...] = ()
