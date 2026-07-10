"""BladeProfile — vocabulaire lame (Sprint 6.5 P0).

Le Rule Engine manipule uniquement ces symboles.
Les valeurs physiques (mm, angles) vivent dans Manufacturing Intelligence
via ProfileRegistry versionné — pas ici.

TODO Sprint 6.5+: mapping versionné bladeHeight, bladeThickness, bladeBevel, …
"""

from __future__ import annotations

from enum import Enum


class BladeProfile(str, Enum):
    """Profil de lame — solidité vs fidélité (R-001 → R-005)."""

    ULTRA_FINE = "ultra_fine"
    FINE = "fine"
    STANDARD = "standard"
    REINFORCED = "reinforced"
    HEAVY_DUTY = "heavy_duty"
