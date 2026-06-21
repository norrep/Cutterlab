"""
Packages des futurs moteurs Cutterlab.

Rib de tournage et Forme de poignée restent deux outils distincts côté interface ;
``tools.profile_core`` accueillera plus tard la base technique partagée (profil 2D).
"""

from tools.registry import FUTURE_TOOL_PACKAGES, PROFILE_CORE_PACKAGE

__all__ = ("FUTURE_TOOL_PACKAGES", "PROFILE_CORE_PACKAGE")
