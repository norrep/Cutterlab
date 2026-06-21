"""
Placeholders UX — Rib de tournage.

Textes et listes de réglages pour l'écran création « bientôt disponible ».
Deux outils distincts dans l'interface — jamais regroupés sous « Profile Tool ».
"""

from tools.rib_tool.presets import RIB_FUTURE_SETTINGS

TOOL_ID = "rib_tool"
TOOL_LABEL = "Rib de tournage"

COMING_SOON_TITLE = "Rib de tournage — bientôt disponible"
COMING_SOON_LEAD = (
    "Dessinez un profil sur mesure pour fabriquer un rib plat ou légèrement "
    "ergonomique, utilisé au tour pour profiler la terre."
)
COMING_SOON_DETAIL = (
    "Réglages prévus : "
    + ", ".join(setting.label.lower() for setting in RIB_FUTURE_SETTINGS)
    + "."
)

FUTURE_SETTINGS = RIB_FUTURE_SETTINGS
