"""Engineering Intelligence — types Sprint 6.5.1."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum

from core.material_intent.types import MaterialIntent


class EngineeringObjective(str, Enum):
    FIDELITY = "fidelity"
    CUTTING = "cutting"
    ROBUSTNESS = "robustness"
    COMFORT = "comfort"
    CLEANING = "cleaning"
    SAFETY = "safety"
    MANUFACTURABILITY = "manufacturability"
    COST = "cost"


class ConfidenceLevel(str, Enum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    EXPERIMENTAL = "experimental"


@dataclass(frozen=True, slots=True)
class ObjectiveWeight:
    objective: EngineeringObjective
    weight: float
    source: str = "default"
    rule_refs: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class EngineeringObjectives:
    active: tuple[ObjectiveWeight, ...]
    primary: EngineeringObjective
    suppressed: tuple[EngineeringObjective, ...] = ()
    rationale: str = ""


@dataclass(frozen=True, slots=True)
class EngineeringDrawingContext:
    complexity: str = "medium"
    detail_level: str = "standard"
    feature_density: float = 0.5
    aspect_ratio: float = 1.0


@dataclass(frozen=True, slots=True)
class EngineeringSizeContext:
    max_dimension_mm: float
    width_mm: float
    height_mm: float
    size_class: str
    aspect_ratio: float = 1.0


@dataclass(frozen=True, slots=True)
class EngineeringToolContext:
    type: str = "cutter"
    width_mm: float = 80.0
    height_mm: float | None = None


@dataclass(frozen=True, slots=True)
class EngineeringUserContext:
    robustness_override: float | None = None
    kid_safe: bool = False
    settings: dict[str, object] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class EngineeringMaterialContext:
    intent: MaterialIntent
    profile_ref: str = ""


@dataclass(frozen=True, slots=True)
class EngineeringContext:
    context_id: str
    drawing: EngineeringDrawingContext = field(default_factory=EngineeringDrawingContext)
    material: EngineeringMaterialContext = field(
        default_factory=lambda: EngineeringMaterialContext(intent=MaterialIntent.CLAY)
    )
    tool: EngineeringToolContext = field(default_factory=EngineeringToolContext)
    size: EngineeringSizeContext | None = None
    user: EngineeringUserContext = field(default_factory=EngineeringUserContext)
    handbook_version: str = "1.1"
    captured_at: str = ""


@dataclass(frozen=True, slots=True)
class EngineeringAnalysis:
    flags: tuple[str, ...] = ()
    feature_density: float = 0.5
    estimated_stiffness: str = "medium"
    detail_preservation_score: float = 0.5
    manufacturability_score: float = 0.5
    notes: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class BladeSolverDecision:
    """Sortie Blade Solver — profil symbolique + traçabilité Companion."""

    profile_id: str
    rule_refs: tuple[str, ...]
    reasons: tuple[str, ...]
    objectives_used: tuple[str, ...]
    confidence: ConfidenceLevel
