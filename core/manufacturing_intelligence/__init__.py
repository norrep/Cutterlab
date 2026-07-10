"""Manufacturing Intelligence — résolution profil → physique Sprint 6.5.1 + 6.5.2 bis."""

from .blade_mapping import (
    DEFAULT_BLADE_PROFILE_VERSION,
    BladePhysicalParameters,
    resolve_blade_physical,
)
from .structure_mapping import (
    DEFAULT_STRUCTURE_PROFILE_VERSION,
    StructurePhysicalParameters,
    resolve_structure_physical,
)

__all__ = [
    "DEFAULT_BLADE_PROFILE_VERSION",
    "DEFAULT_STRUCTURE_PROFILE_VERSION",
    "BladePhysicalParameters",
    "StructurePhysicalParameters",
    "resolve_blade_physical",
    "resolve_structure_physical",
]
