"""PrintProfile — vocabulaire stratégie impression (Sprint 6.5 P0).

TODO Sprint 6.5+: mapping versionné vitesse, couche, parcours (R-016, R-019).
"""

from __future__ import annotations

from enum import Enum


class PrintProfile(str, Enum):
    """Profil d'impression — compromis vitesse / précision."""

    FAST = "fast"
    STANDARD = "standard"
    QUALITY = "quality"
    ULTRA_DETAIL = "ultra_detail"
