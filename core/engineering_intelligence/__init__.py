"""Engineering Intelligence — Sprint 6.5.1 (Blade) + 6.5.2 (Structure) + 6.5.3 (Ergonomics)."""

from .analysis import derive_analysis
from .blade_solver import solve_blade
from .objectives import derive_objectives
from .ergonomics_bridge import (
    ErgonomicsIntegrationResult,
    apply_ergonomics_physical,
)
from .ergonomics_models import (
    CleaningProfile,
    EdgeComfort,
    ErgonomicsDecision,
    GripIntent,
    PressureDistribution,
    VisibilityPriority,
)
from .ergonomics_context import (
    ERGONOMICS_FINGERTIPS_MAX_MM,
    ERGONOMICS_HAND_MAX_MM,
    ERGONOMICS_PALM_MAX_MM,
    ERGONOMICS_PINCH_MAX_MM,
    ERGONOMICS_TWO_HANDS_MIN_MM,
    ErgonomicsSolverInputs,
    build_ergonomics_inputs,
)
from .ergonomics_solver import solve_ergonomics
from .structure_models import (
    EvidenceLevel,
    ReinforcementOrientation,
    StructureDecision,
    StructureStrategy,
)
from .structure_context import (
    STRUCTURE_LARGE_MIN_MM,
    STRUCTURE_NONE_MAX_MM,
    STRUCTURE_VERY_LARGE_MIN_MM,
    StructureSolverInputs,
    build_structure_inputs,
)
from .structure_solver import solve_structure
from .cutter_engineering_resolver import (
    CutterEngineeringResolution,
    EngineeringResolvedCutter,
    companion_structure_decision,
    resolve_cutter_engineering,
)
from .structure_bridge import (
    StructureIntegrationResult,
    apply_structure_physical,
    integrate_structure_solver,
    integrate_structure_solver_from_material,
)
from .workshop_bridge import (
    BladeIntegrationResult,
    build_engineering_context,
    integrate_blade_solver,
)
from .types import (
    BladeSolverDecision,
    ConfidenceLevel,
    EngineeringAnalysis,
    EngineeringContext,
    EngineeringDrawingContext,
    EngineeringMaterialContext,
    EngineeringObjective,
    EngineeringObjectives,
    EngineeringSizeContext,
    EngineeringToolContext,
    EngineeringUserContext,
)

__all__ = [
    "BladeSolverDecision",
    "apply_ergonomics_physical",
    "ErgonomicsIntegrationResult",
    "CleaningProfile",
    "EdgeComfort",
    "ErgonomicsDecision",
    "ErgonomicsSolverInputs",
    "ERGONOMICS_FINGERTIPS_MAX_MM",
    "ERGONOMICS_HAND_MAX_MM",
    "ERGONOMICS_PALM_MAX_MM",
    "ERGONOMICS_PINCH_MAX_MM",
    "ERGONOMICS_TWO_HANDS_MIN_MM",
    "GripIntent",
    "PressureDistribution",
    "VisibilityPriority",
    "build_ergonomics_inputs",
    "ConfidenceLevel",
    "EngineeringAnalysis",
    "EngineeringContext",
    "EngineeringDrawingContext",
    "EngineeringMaterialContext",
    "EngineeringObjective",
    "EngineeringObjectives",
    "EngineeringSizeContext",
    "EngineeringToolContext",
    "EngineeringUserContext",
    "EvidenceLevel",
    "ReinforcementOrientation",
    "StructureDecision",
    "StructureSolverInputs",
    "StructureStrategy",
    "STRUCTURE_LARGE_MIN_MM",
    "STRUCTURE_NONE_MAX_MM",
    "STRUCTURE_VERY_LARGE_MIN_MM",
    "build_engineering_context",
    "build_structure_inputs",
    "companion_structure_decision",
    "CutterEngineeringResolution",
    "EngineeringResolvedCutter",
    "derive_analysis",
    "derive_objectives",
    "integrate_blade_solver",
    "BladeIntegrationResult",
    "StructureIntegrationResult",
    "apply_structure_physical",
    "integrate_structure_solver",
    "integrate_structure_solver_from_material",
    "resolve_cutter_engineering",
    "solve_blade",
    "solve_ergonomics",
    "solve_structure",
]
