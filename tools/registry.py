"""
Registre des packages futurs — lien ``ToolOption.future_engine`` → module.

Usage prévu lors du branchement des moteurs ; aucun import de géométrie pour l'instant.
"""

from __future__ import annotations

# Clé = ``presets.ToolOption.future_engine`` (ou ``ToolOption.id`` pour ces outils).
FUTURE_TOOL_PACKAGES: dict[str, str] = {
    "rib_tool": "tools.rib_tool",
    "handle_form_tool": "tools.handle_form_tool",
}

PROFILE_CORE_PACKAGE = "tools.profile_core"
