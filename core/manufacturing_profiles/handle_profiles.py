"""HandleProfile — vocabulaire poignée (Sprint 6.5 P0).

TODO Sprint 6.5+: mapping versionné diamètres, échelle, chanfreins (R-010 → R-015).
"""

from __future__ import annotations

from enum import Enum


class HandleProfile(str, Enum):
    """Profil de poignée — prise et confort."""

    MINIMAL = "minimal"
    STANDARD = "standard"
    ERGONOMIC = "ergonomic"
    COMFORT = "comfort"
    KID_SAFE = "kid_safe"
    XL = "xl"
