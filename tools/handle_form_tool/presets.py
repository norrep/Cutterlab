"""
Presets futurs — Forme de poignée.

Libellés UI pour les réglages à venir. Non branchés au configurateur actuel.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class FutureSetting:
    key: str
    label: str


HANDLE_FORM_FUTURE_SETTINGS: tuple[FutureSetting, ...] = (
    FutureSetting("length", "Longueur"),
    FutureSetting("coil_width", "Largeur du colombin"),
    FutureSetting("curvature", "Courbure"),
    FutureSetting("groove_depth", "Profondeur de gorge"),
    FutureSetting("stable_base", "Base stable"),
    FutureSetting("soft_fillet", "Arrondi doux"),
    FutureSetting("smooth_surface", "Surface lisse"),
)
