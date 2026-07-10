"""Material Intelligence — Sprint 6.2."""

from .engine_bridge import build_engine_params, resolve_for_tool
from .intelligence import MaterialIntelligence
from .migrate import legacy_use_case_to_material_intent
from .parameters import MaterialParameters, MaterialResolveResult, MaterialUserOverrides
from .registry import MaterialPolicyRegistry
from .types import DetailLevel, MaterialIntent, parse_material_intent

__all__ = [
    "DetailLevel",
    "MaterialIntelligence",
    "MaterialIntent",
    "MaterialParameters",
    "MaterialPolicyRegistry",
    "MaterialResolveResult",
    "MaterialUserOverrides",
    "build_engine_params",
    "legacy_use_case_to_material_intent",
    "parse_material_intent",
    "resolve_for_tool",
]
