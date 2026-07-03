"""
Profils de presentation par type d'outil — cameraHints pour Preview Asset.

Les hints decrivent l'intention de cadrage (semantique moteur).
La camera finale est toujours calculee cote ProductViewer (viewport reel).
"""

from __future__ import annotations

from typing import Any, Literal

ToolType = Literal["cutter", "stamp"]

PRESENTATION_SCHEMA_VERSION = 1

# Defaults alignes sur viewer-config.ts (fallback viewer si hints absents).
_CAMERA_HINTS: dict[str, dict[str, Any]] = {
    "cutter": {
        "azimuthDeg": 36,
        "elevationDeg": 38,
        "opticalCenterNdcY": 0.22,
        "widthFill": 0.82,
        "heightFill": 0.66,
        "silhouetteRatio": 0.92,
        "targetAnchor": "cutting_edge",
        "priority": "width",
    },
    "stamp": {
        "azimuthDeg": 35,
        "elevationDeg": 55,
        "opticalCenterNdcY": 0.10,
        "widthFill": 0.74,
        "heightFill": 0.70,
        "targetAnchor": "imprint_face",
        "priority": "width",
    },
}


def get_camera_hints(tool_type: str) -> dict[str, Any]:
    """Retourne les cameraHints pour un type d'outil connu."""
    key = tool_type.strip().lower()
    if key not in _CAMERA_HINTS:
        raise ValueError(f"Type d'outil sans profil de presentation : {tool_type!r}")
    return dict(_CAMERA_HINTS[key])
