"""Ergonomics physical profiles V1 — hypothèses centralisées Sprint 6.5.3 bis.

Toutes les valeurs numériques sont provisoires — à valider par Field Notes.
Ne pas disperser ces constantes dans ergonomics_mapping.py.
"""

from __future__ import annotations

from core.engineering_intelligence.ergonomics_models import (
    CleaningProfile,
    EdgeComfort,
    GripIntent,
    PressureDistribution,
)
from core.manufacturing_profiles import HandleProfile

ERGONOMICS_PROFILE_VERSION = "ergonomics_profile_v1"

# Hypothèse actuelle — taille de référence pour le facteur d'échelle borné.
REFERENCE_SIZE_MM = 80.0
SIZE_SCALE_MIN = 0.75
SIZE_SCALE_MAX = 1.25

# Hypothèse actuelle — largeur effective de la zone d'appui (mm).
HANDLE_WIDTH_BY_PROFILE: dict[HandleProfile, float] = {
    HandleProfile.MINIMAL: 3.0,
    HandleProfile.STANDARD: 4.0,
    HandleProfile.ERGONOMIC: 5.0,
    HandleProfile.COMFORT: 6.0,
    HandleProfile.KID_SAFE: 5.5,
    HandleProfile.XL: 7.0,
}

# Hypothèse actuelle — hauteur utile de poignée (mm), indépendante de la largeur.
HANDLE_HEIGHT_BY_PROFILE: dict[HandleProfile, float] = {
    HandleProfile.MINIMAL: 3.0,
    HandleProfile.STANDARD: 4.0,
    HandleProfile.ERGONOMIC: 4.5,
    HandleProfile.COMFORT: 5.0,
    HandleProfile.KID_SAFE: 4.5,
    HandleProfile.XL: 5.5,
}

# Hypothèse actuelle — rayon supérieur cible (mm) ; fallback chanfrein si pas de congé.
UPPER_RADIUS_BY_EDGE_COMFORT: dict[EdgeComfort, float] = {
    EdgeComfort.MINIMAL: 0.8,
    EdgeComfort.SOFTENED: 1.2,
    EdgeComfort.COMFORT: 1.8,
    EdgeComfort.MAX_COMFORT: 2.5,
}

# Hypothèse actuelle — transition lame ↔ poignée (mm), congé cible ou chanfrein progressif.
LOWER_TRANSITION_BY_PROFILE: dict[HandleProfile, float] = {
    HandleProfile.MINIMAL: 0.6,
    HandleProfile.STANDARD: 0.8,
    HandleProfile.ERGONOMIC: 1.0,
    HandleProfile.COMFORT: 1.2,
    HandleProfile.KID_SAFE: 1.1,
    HandleProfile.XL: 1.3,
}

# Hypothèse actuelle — chanfrein inférieur poignée (mm), hors zone de coupe.
LOWER_CHAMFER_BY_EDGE_COMFORT: dict[EdgeComfort, float] = {
    EdgeComfort.MINIMAL: 0.4,
    EdgeComfort.SOFTENED: 0.6,
    EdgeComfort.COMFORT: 0.8,
    EdgeComfort.MAX_COMFORT: 1.0,
}

# Hypothèse actuelle — modulation largeur selon le geste (bornée).
GRIP_WIDTH_SCALE: dict[GripIntent, float] = {
    GripIntent.PINCH: 0.85,
    GripIntent.FINGERTIPS: 0.95,
    GripIntent.HAND: 1.0,
    GripIntent.PALM: 1.12,
    GripIntent.TWO_HANDS: 1.18,
}

# Hypothèse actuelle — plafond largeur selon visibilité du dessin.
VISIBILITY_WIDTH_CAP: dict[str, float] = {
    "preserve": 1.0,
    "balanced": 1.08,
    "secondary": 1.15,
}

PRESSURE_SPREAD_BY_DISTRIBUTION: dict[PressureDistribution, float] = {
    PressureDistribution.LOCAL: 0.85,
    PressureDistribution.BALANCED: 1.0,
    PressureDistribution.PALM_SPREAD: 1.15,
    PressureDistribution.TWO_HAND: 1.2,
}

# Hypothèse actuelle — espace de nettoyage autour des transitions (mm).
CLEANING_CLEARANCE_BY_PROFILE: dict[CleaningProfile, float] = {
    CleaningProfile.STANDARD: 0.5,
    CleaningProfile.EASY: 1.0,
    CleaningProfile.OPEN: 1.5,
}

# Hypothèse actuelle — ouverture des transitions pour le nettoyage.
TRANSITION_OPENNESS_BY_CLEANING: dict[CleaningProfile, float] = {
    CleaningProfile.STANDARD: 1.0,
    CleaningProfile.EASY: 1.15,
    CleaningProfile.OPEN: 1.25,
}

# Hypothèse actuelle — relief de préhension (désactivé V1 — générateur non prêt).
GRIP_RELIEF_DEPTH_MM = 0.3
GRIP_RELIEF_ELIGIBLE_PROFILES: frozenset[HandleProfile] = frozenset(
    {
        HandleProfile.ERGONOMIC,
        HandleProfile.XL,
        HandleProfile.KID_SAFE,
    }
)

# Hypothèse actuelle — plafond d'extension au-delà du rim structurel (évite masse GRID).
STRUCTURE_RIM_WIDTH_GROWTH_MAX = 1.15

# Hypothèse actuelle — plafond absolu largeur poignée (évite croissance excessive TWO_HANDS).
MAX_HANDLE_WIDTH_MM = 8.5

# Hypothèse actuelle — plafond absolu hauteur poignée.
MAX_HANDLE_HEIGHT_MM = 6.5

MAPPING_ASSUMPTIONS: tuple[str, ...] = (
    "Valeurs V1 non validées physiquement — Field Notes requis.",
    "Bord supérieur : congé non supporté par le générateur — fallback chanfrein.",
    "Relief de préhension désactivé jusqu'à support générateur.",
    "Facteur d'échelle taille borné — pas de décision métier dans le mapping.",
)
