"""Engineering Intelligence — Sprint 6.5.1 (Blade Solver) + 6.5.2 (Structure Solver)."""

from .analysis import derive_analysis
from .blade_solver import solve_blade
from .objectives import derive_objectives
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
    "solve_structure",
]
