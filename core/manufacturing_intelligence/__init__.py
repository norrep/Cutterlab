"""Manufacturing Intelligence — résolution profil → physique Sprint 6.5.1."""

from .blade_mapping import (
    DEFAULT_BLADE_PROFILE_VERSION,
    BladePhysicalParameters,
    resolve_blade_physical,
)

__all__ = [
    "DEFAULT_BLADE_PROFILE_VERSION",
    "BladePhysicalParameters",
    "resolve_blade_physical",
]
