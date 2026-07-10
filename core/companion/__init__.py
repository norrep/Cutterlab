"""Cutterlab Companion — bénéfices utilisateur.

Import paresseux de ``resolve_workshop_companion`` (``__getattr__``) : évite une
importation circulaire avec ``cutter_engineering_resolver`` ; aucun comportement métier
différé — charge ``workshop.py`` à la première demande uniquement.
"""

from .messages import build_companion_messages, companion_intro

__all__ = [
    "build_companion_messages",
    "companion_intro",
    "resolve_workshop_companion",
]


def __getattr__(name: str):
    if name == "resolve_workshop_companion":
        from .workshop import resolve_workshop_companion

        return resolve_workshop_companion
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
