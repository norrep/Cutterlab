"""
Point d'entrée unique pour la génération cutter / tampon.

Rôle futur :
- Orchestrer generate_preview_tool et create_tool_order sans dépendance UI.
- Appeler cutter_engine, stamp_engine, svg_utils via une interface stable.
- Retourner GenerationSummary prêt pour preview ou sauvegarde.

Étape 2.1 : squelette uniquement — voir order_system.generate_preview_tool et
order_system.create_tool_order pour l'implémentation actuelle.

TODO (Phase 2+) : déplacer generate_preview_tool, create_tool_order et helpers
depuis order_system.py. Ne pas réécrire les moteurs 3D.
"""

from __future__ import annotations

# TODO: generate_preview_tool(...)
# TODO: create_tool_order(...)
