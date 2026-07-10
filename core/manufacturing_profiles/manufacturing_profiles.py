"""ManufacturingProfile — vocabulaire procédé atelier (Sprint 6.5 P0).

Identifiant de procédé (hygiène, enfant, premium).
Ne pas confondre avec la structure ManufacturingProfile (Objectives/Constraints)
documentée dans MANUFACTURING_INTELLIGENCE.md.

TODO Sprint 6.5+: mapping versionné filament dédié, QC, nettoyage.
"""

from __future__ import annotations

from enum import Enum


class ManufacturingProfile(str, Enum):
    """Profil de procédé fabrication atelier."""

    STANDARD = "standard"
    FOOD_SAFE = "food_safe"
    KID_SAFE = "kid_safe"
    PREMIUM = "premium"
    HIGH_DETAIL = "high_detail"
