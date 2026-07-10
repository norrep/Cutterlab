"""MaterialPolicyRegistry — Sprint 6.2."""

from __future__ import annotations

from .parameters import MaterialParameters, MaterialUserOverrides
from .policy import MaterialPolicy
from .policy_profiles import ALL_PROFILES
from .types import MaterialIntent, parse_material_intent


class MaterialPolicyRegistry:
    _policies: dict[MaterialIntent, MaterialPolicy] = {}

    @classmethod
    def register(cls, policy: MaterialPolicy) -> None:
        cls._policies[policy.material_intent] = policy

    @classmethod
    def get(cls, intent: MaterialIntent | str) -> MaterialPolicy:
        parsed = parse_material_intent(intent)
        policy = cls._policies.get(parsed)
        if policy is None:
            raise KeyError(f"Aucune MaterialPolicy pour {parsed!r}")
        return policy

    @classmethod
    def resolve(
        cls,
        intent: MaterialIntent | str,
        tool_type: str = "cutter",
        overrides: MaterialUserOverrides | None = None,
    ) -> MaterialParameters:
        return cls.get(intent).resolve(tool_type, overrides)

    @classmethod
    def registered_intents(cls) -> tuple[MaterialIntent, ...]:
        return tuple(cls._policies.keys())


def _bootstrap() -> None:
    if MaterialPolicyRegistry._policies:
        return
    for profile in ALL_PROFILES:
        MaterialPolicyRegistry.register(MaterialPolicy(profile))


_bootstrap()
