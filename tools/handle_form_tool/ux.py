"""
Placeholders UX — Forme de poignée.

Textes et listes de réglages pour l'écran création « bientôt disponible ».
Deux outils distincts dans l'interface — jamais regroupés sous « Profile Tool ».
"""

from tools.handle_form_tool.presets import HANDLE_FORM_FUTURE_SETTINGS

TOOL_ID = "handle_form_tool"
TOOL_LABEL = "Forme de poignée"

COMING_SOON_TITLE = "Forme de poignée — bientôt disponible"
COMING_SOON_LEAD = (
    "Créez une forme imprimée sur laquelle presser un colombin pour obtenir "
    "des anses régulières. Ce n'est pas un moule deux parties."
)
COMING_SOON_DETAIL = (
    "Réglages prévus : "
    + ", ".join(setting.label.lower() for setting in HANDLE_FORM_FUTURE_SETTINGS)
    + "."
)

FUTURE_SETTINGS = HANDLE_FORM_FUTURE_SETTINGS
