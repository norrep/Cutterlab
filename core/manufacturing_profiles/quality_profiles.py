"""QualityProfile — vocabulaire finition FDM (Sprint 6.5 P0).

TODO Sprint 6.5+: mapping versionné layer height, surface (R-017).
"""

from __future__ import annotations

from enum import Enum


class QualityProfile(str, Enum):
    """Profil de qualité surface — compromis finition / délai."""

    DRAFT = "draft"
    STANDARD = "standard"
    HIGH = "high"
    PREMIUM = "premium"
