"""Source de vérité — Material → Blade → Structure (Sprint 6.5.2 ter)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from cutter_engine import CutterParams
from core.material_intent import MaterialIntelligence, MaterialUserOverrides
from core.material_intent.parameters import MaterialResolveResult
from core.workshop_size import WorkshopSizeSpec

from .structure_bridge import integrate_structure_solver_from_material
from .structure_models import StructureDecision
from .types import BladeSolverDecision
from .workshop_bridge import integrate_blade_solver


@dataclass(frozen=True, slots=True)
class CutterEngineeringResolution:
    """Résultat unifié du pipeline Engineering pour cutters Atelier."""

    material: MaterialResolveResult
    cutter_params: CutterParams
    engineering_fragment: dict[str, Any]
    blade_decision: BladeSolverDecision
    structure_decision: StructureDecision | None
    solidity_label: str
    structure_fallback_used: bool


def companion_structure_decision(
    resolution: CutterEngineeringResolution,
) -> StructureDecision | None:
    """Décision structure pour Companion — uniquement si renfort réel (pas fallback)."""
    if resolution.structure_fallback_used or resolution.structure_decision is None:
        return None
    return resolution.structure_decision


def resolve_cutter_engineering(
    *,
    material_intent: str | None,
    context_id: str,
    width_mm: float,
    fine_details: bool = True,
    kid_safe: bool = False,
    size_spec: WorkshopSizeSpec | None = None,
    height_mm: float | None = None,
    max_dimension_mm: float | None = None,
    aspect_ratio: float | None = None,
    size_class: str | None = None,
) -> CutterEngineeringResolution:
    """Material Intelligence + Blade + Structure Solver → CutterParams + manifest."""
    material = MaterialIntelligence.resolve(
        material_intent,
        tool_type="cutter",
        overrides=MaterialUserOverrides(fine_details=fine_details),
    )

    computed_width = (
        size_spec.computed_width_mm
        if size_spec
        else (width_mm if height_mm is None else width_mm)
    )
    computed_height = (
        size_spec.computed_height_mm
        if size_spec
        else (height_mm if height_mm is not None else width_mm)
    )
    max_dimension = (
        size_spec.max_dimension_mm
        if size_spec
        else (max_dimension_mm if max_dimension_mm is not None else width_mm)
    )
    resolved_aspect = (
        size_spec.aspect_ratio
        if size_spec
        else (aspect_ratio if aspect_ratio is not None else 1.0)
    )
    resolved_size_class = (
        size_spec.size_class.value if size_spec else size_class
    )

    blade = integrate_blade_solver(
        material,
        context_id=context_id,
        product_type="cutter",
        width_mm=computed_width,
        height_mm=computed_height,
        max_dimension_mm=max_dimension,
        aspect_ratio=resolved_aspect,
        size_class=resolved_size_class,
        fine_details=fine_details,
        kid_safe=kid_safe,
    )
    structure = integrate_structure_solver_from_material(
        material,
        blade.cutter_params,
        blade.decision,
        context_id=context_id,
        product_type="cutter",
        width_mm=computed_width,
        height_mm=computed_height,
        max_dimension_mm=max_dimension,
        aspect_ratio=resolved_aspect,
        size_class=resolved_size_class,
        fine_details=fine_details,
        kid_safe=kid_safe,
    )

    engineering_fragment = dict(blade.manifest_fragment)
    engineering_fragment.update(structure.manifest_fragment)
    solidity_label = (
        structure.solidity_label
        if not structure.fallback_used
        else (material.solidity_label or "Standard")
    )

    return CutterEngineeringResolution(
        material=material,
        cutter_params=structure.cutter_params,
        engineering_fragment=engineering_fragment,
        blade_decision=blade.decision,
        structure_decision=structure.decision,
        solidity_label=solidity_label,
        structure_fallback_used=structure.fallback_used,
    )
