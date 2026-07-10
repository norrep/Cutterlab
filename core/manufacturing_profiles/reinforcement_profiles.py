"""ReinforcementProfile — vocabulaire structure (Sprint 6.5 P0).

TODO Sprint 6.5+: mapping versionné count, pattern, seuils (R-006 → R-009).
"""

from __future__ import annotations

from enum import Enum


class ReinforcementProfile(str, Enum):
    """Profil de renfort — rigidité structurelle."""

    NONE = "none"
    LIGHT = "light"
    STANDARD = "standard"
    HEAVY = "heavy"
    INDUSTRIAL = "industrial"
