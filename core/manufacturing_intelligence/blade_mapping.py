"""BladeProfile → paramètres physiques — Sprint 6.5.1.

Mapping provisoire v1 — enrichi via Field Notes / Handbook.
Manufacturing Intelligence uniquement — jamais appelé par le Blade Solver.
"""

from __future__ import annotations

from dataclasses import dataclass

from core.manufacturing_profiles import BladeProfile, ProfileVersion

DEFAULT_BLADE_PROFILE_VERSION = ProfileVersion(label="v1")


@dataclass(frozen=True, slots=True)
class BladePhysicalParameters:
    blade_height_mm: float
    blade_thickness_mm: float
    bevel_angle_deg: float
    min_radius_mm: float
    min_feature_size_mm: float
    profile_version: str


_BLADE_MAP_V1: dict[BladeProfile, BladePhysicalParameters] = {
    BladeProfile.ULTRA_FINE: BladePhysicalParameters(
        blade_height_mm=8.0,
        blade_thickness_mm=0.9,
        bevel_angle_deg=25.0,
        min_radius_mm=1.0,
        min_feature_size_mm=1.2,
        profile_version="v1",
    ),
    BladeProfile.FINE: BladePhysicalParameters(
        blade_height_mm=9.0,
        blade_thickness_mm=1.0,
        bevel_angle_deg=28.0,
        min_radius_mm=1.2,
        min_feature_size_mm=1.5,
        profile_version="v1",
    ),
    BladeProfile.STANDARD: BladePhysicalParameters(
        blade_height_mm=10.0,
        blade_thickness_mm=1.1,
        bevel_angle_deg=30.0,
        min_radius_mm=1.5,
        min_feature_size_mm=2.0,
        profile_version="v1",
    ),
    BladeProfile.REINFORCED: BladePhysicalParameters(
        blade_height_mm=10.0,
        blade_thickness_mm=1.3,
        bevel_angle_deg=32.0,
        min_radius_mm=1.5,
        min_feature_size_mm=2.0,
        profile_version="v1",
    ),
    BladeProfile.HEAVY_DUTY: BladePhysicalParameters(
        blade_height_mm=11.0,
        blade_thickness_mm=1.5,
        bevel_angle_deg=35.0,
        min_radius_mm=2.0,
        min_feature_size_mm=2.5,
        profile_version="v1",
    ),
}


def resolve_blade_physical(
    profile: BladeProfile | str,
    version: ProfileVersion = DEFAULT_BLADE_PROFILE_VERSION,
) -> BladePhysicalParameters:
    """Traduit un BladeProfile en paramètres physiques versionnés."""
    if version.label != "v1":
        raise KeyError(f"BladeProfile mapping version inconnue: {version.label!r}")

    if isinstance(profile, str):
        profile = BladeProfile(profile)

    try:
        return _BLADE_MAP_V1[profile]
    except KeyError as exc:
        raise KeyError(f"BladeProfile inconnu: {profile!r}") from exc
