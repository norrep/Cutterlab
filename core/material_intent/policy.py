"""MaterialPolicy — résolution interne Sprint 6.2."""

from __future__ import annotations

from cutter_engine import DEPTH_PRESETS, SOLIDITY_PRESETS

from .parameters import MaterialParameters, MaterialUserOverrides
from .policy_profiles import PolicyProfile


def _solidity_label(base: str, robustness: float | None) -> str:
    if robustness is None:
        return base
    if robustness < 0.33:
        return "Fine"
    if robustness > 0.66:
        return "Renforcée"
    return "Standard"


def _depth_label(base: str, height_mm: float | None) -> str:
    if height_mm is None:
        return base
    if height_mm <= 7.0:
        return "Faible"
    if height_mm >= 13.0:
        return "Profonde"
    return "Standard"


class MaterialPolicy:
    """Policy interne — une instance par famille MVP."""

    def __init__(self, profile: PolicyProfile) -> None:
        self._profile = profile

    @property
    def material_intent(self):
        return self._profile.material_intent

    @property
    def policy_id(self) -> str:
        return self._profile.policy_id

    def resolve(
        self,
        tool_type: str,
        overrides: MaterialUserOverrides | None = None,
    ) -> MaterialParameters:
        overrides = overrides or MaterialUserOverrides()
        profile = self._profile

        depth = _depth_label(profile.cutter_depth, overrides.height_mm)
        solidity = _solidity_label(profile.cutter_solidity, overrides.robustness)

        cutting_height_mm = DEPTH_PRESETS.get(depth, DEPTH_PRESETS["Standard"])
        sol = SOLIDITY_PRESETS.get(solidity, SOLIDITY_PRESETS["Standard"])

        messages: list[str] = [profile.companion_on_select, *profile.companion_on_apply]

        return MaterialParameters(
            material_intent=profile.material_intent,
            policy_id=profile.policy_id,
            cutter_depth=depth,
            cutter_solidity=solidity,
            stamp_relief=profile.stamp_relief,
            stamp_handle_size=profile.stamp_handle_size,
            cutting_height_mm=cutting_height_mm,
            blade_thickness_mm=sol["blade_thickness"],
            min_printable_thickness_mm=profile.min_printable_thickness_mm,
            wall_thickness_mm=sol["rim_thickness"],
            reinforcement_level=profile.reinforcement_level,
            min_feature_size_mm=profile.min_feature_size_mm,
            detail_level=profile.detail_level,
            draft_angle_deg=profile.draft_angle_deg,
            simplification_factor=profile.simplification_factor,
            companion_messages=tuple(messages),
        )
