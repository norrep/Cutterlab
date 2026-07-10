"""Material Intelligence — façade produit Sprint 6.2."""

from __future__ import annotations

from .engine_bridge import resolve_for_tool
from .parameters import MaterialResolveResult, MaterialUserOverrides
from .types import MaterialIntent, parse_material_intent


class MaterialIntelligence:
    """
    Intelligence métier Material Intelligence™.

    Traduit une Material Intent en paramètres moteur via MaterialPolicy (interne).
    """

    @staticmethod
    def resolve(
        material_intent: MaterialIntent | str | None = None,
        *,
        tool_type: str = "cutter",
        overrides: MaterialUserOverrides | None = None,
        stamp_mode: str | None = None,
    ) -> MaterialResolveResult:
        intent = parse_material_intent(material_intent)
        kwargs: dict = {
            "tool_type": tool_type,
            "overrides": overrides,
        }
        if stamp_mode is not None:
            kwargs["stamp_mode"] = stamp_mode
        return resolve_for_tool(intent, **kwargs)

    @staticmethod
    def companion_messages(result: MaterialResolveResult) -> tuple[str, ...]:
        return result.parameters.companion_messages

    @staticmethod
    def manifest_fragment(result: MaterialResolveResult) -> dict:
        """Fragment manifest — vocabulaire produit uniquement."""
        return {
            "materialIntent": result.parameters.material_intent.value,
            "companionMessages": list(result.parameters.companion_messages),
        }
