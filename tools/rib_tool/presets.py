"""
Presets futurs — Rib de tournage.

Libellés UI pour les réglages à venir. Non branchés au configurateur actuel.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class FutureSetting:
    key: str
    label: str


RIB_FUTURE_SETTINGS: tuple[FutureSetting, ...] = (
    FutureSetting("length", "Longueur"),
    FutureSetting("height", "Hauteur"),
    FutureSetting("thickness", "Épaisseur"),
    FutureSetting("stiffness", "Rigidité"),
    FutureSetting("active_edge", "Bord actif"),
    FutureSetting("hang_hole", "Trou de suspension"),
    FutureSetting("edge_fillet", "Arrondi des bords"),
)
