"""Pont MaterialParameters -> moteurs cutter / tampon."""

from __future__ import annotations

from cutter_engine import CutterParams
from presets import build_cutter_preset, build_stamp_preset
from stamp_engine import STAMP_MODE_OUTLINE, StampParams

from .parameters import MaterialParameters, MaterialResolveResult, MaterialUserOverrides
from .types import MaterialIntent


def build_engine_params(
    parameters: MaterialParameters,
    *,
    tool_type: str = "cutter",
    fine_details: bool = False,
    stamp_mode: str = STAMP_MODE_OUTLINE,
) -> MaterialResolveResult:
    """Convertit MaterialParameters en paramètres moteur exécutables."""
    if tool_type == "stamp":
        stamp_params = build_stamp_preset(
            stamp_mode,
            parameters.stamp_relief,
            parameters.stamp_handle_size,
            fine_details,
        )
        return MaterialResolveResult(
            parameters=parameters,
            stamp_params=stamp_params,
            relief_label=parameters.stamp_relief,
        )

    cutter_params = build_cutter_preset(
        parameters.cutter_depth,
        parameters.cutter_solidity,
        fine_details,
    )
    return MaterialResolveResult(
        parameters=parameters,
        cutter_params=cutter_params,
        depth_label=parameters.cutter_depth,
        solidity_label=parameters.cutter_solidity,
    )


def resolve_for_tool(
    intent: MaterialIntent | str,
    *,
    tool_type: str = "cutter",
    overrides: MaterialUserOverrides | None = None,
    stamp_mode: str = STAMP_MODE_OUTLINE,
) -> MaterialResolveResult:
    from .registry import MaterialPolicyRegistry

    parameters = MaterialPolicyRegistry.resolve(intent, tool_type, overrides)
    fine = overrides.fine_details if overrides else False
    return build_engine_params(
        parameters,
        tool_type=tool_type,
        fine_details=fine,
        stamp_mode=stamp_mode,
    )
