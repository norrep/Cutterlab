"""ProfileRegistry — stubs Sprint 6.5 P0.

Résolution profil + version → paramètres physiques : Manufacturing Intelligence uniquement.
Aucune logique métier ni valeur mm dans ce module à ce stade.

TODO Sprint 6.5+:
  - enregistrer mappings versionnés par famille
  - resolve(ProfileReference) -> PhysicalParameters
  - pinning version manifest commande
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

ProfileFamily = Literal[
    "blade",
    "handle",
    "reinforcement",
    "quality",
    "manufacturing",
    "print",
]


@dataclass(frozen=True, slots=True)
class ProfileVersion:
    """Version sémantique d'un profil — ex. v1, v2."""

    label: str


@dataclass(frozen=True, slots=True)
class ProfileReference:
    """Référence versionnée — choix Rule Engine + version registry atelier."""

    family: ProfileFamily
    profile_id: str
    version: ProfileVersion


@dataclass(frozen=True, slots=True)
class ProfileDecisionSet:
    """Ensemble de profils symboliques — sortie cible du Rule Engine.

    Champs typés par enum dans les modules *_profiles.py.
    TODO Sprint 6.5+: remplacer profile_id str par enums stricts + ruleRefs.
    """

    blade_profile_id: str
    handle_profile_id: str
    reinforcement_profile_id: str
    quality_profile_id: str
    manufacturing_profile_id: str
    print_profile_id: str
    handbook_version: str


class ProfileRegistry:
    """Registre des mappings profil → physique — non implémenté P0."""

    # TODO Sprint 6.5+: register_mapping(family, profile_id, version, physical_params)
    # TODO Sprint 6.5+: resolve(reference: ProfileReference) -> dict[str, object]
