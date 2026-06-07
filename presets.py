"""
Presets conviviaux pour l'interface Cutterlab.
Couche entre l'UI et les moteurs géométriques (cutter_engine, stamp_engine).
"""

from __future__ import annotations

from dataclasses import dataclass

from cutter_engine import CutterParams
from cutter_engine import build_params_from_simple as _build_cutter_engine
from stamp_engine import (
    NECK_TOP_SCALE_PRESETS,
    STAMP_MODE_FULL,
    STAMP_MODE_OUTLINE,
    StampParams,
)
from stamp_engine import build_params_from_simple as _build_stamp_engine

# ── Catalogue d'outils (UI) ──────────────────────────────────────────────────


@dataclass(frozen=True)
class ToolOption:
    id: str
    label: str
    short_description: str
    why: str
    available: bool
    icon: str = "✨"
    product_type: str | None = None


TOOL_OPTIONS: tuple[ToolOption, ...] = (
    ToolOption(
        id="cutter",
        label="Emporte-pièce",
        short_description="Découper une forme dans la terre.",
        why="Pour découper rapidement une forme dans une plaque de terre.",
        available=True,
        icon="✂️",
        product_type="cutter",
    ),
    ToolOption(
        id="stamp",
        label="Tampon",
        short_description="Créer une empreinte dans la terre.",
        why="Pour imprimer un motif en relief dans la terre.",
        available=True,
        icon="🪵",
        product_type="stamp",
    ),
    ToolOption(
        id="cup_cutter",
        label="Cutter tasse",
        short_description="Forme adaptée aux tasses.",
        why="Pour créer une forme adaptée aux tasses et anses.",
        available=False,
        icon="☕",
    ),
    ToolOption(
        id="texture_roller",
        label="Rouleau à empreinte",
        short_description="Répéter un motif sur une surface.",
        why="Pour répéter un motif sur une grande surface.",
        available=False,
        icon="🌀",
    ),
    ToolOption(
        id="footring",
        label="Pied de coupe",
        short_description="Pied régulier sous une pièce.",
        why="Pour créer un pied régulier sous une pièce.",
        available=False,
        icon="⭕",
    ),
)


def get_tool_by_id(tool_id: str) -> ToolOption | None:
    for tool in TOOL_OPTIONS:
        if tool.id == tool_id:
            return tool
    return None


def get_tool_by_product_type(product_type: str) -> ToolOption | None:
    for tool in TOOL_OPTIONS:
        if tool.product_type == product_type:
            return tool
    return None


def tool_radio_label(tool_id: str) -> str:
    tool = get_tool_by_id(tool_id)
    if tool is None:
        return tool_id
    suffix = "" if tool.available else " — bientôt"
    return f"{tool.label}{suffix}"


# ── Listes affichées dans l'interface ────────────────────────────────────────

DEPTH_OPTIONS = ["Faible", "Standard", "Profonde"]
SOLIDITY_OPTIONS = ["Fine", "Standard", "Renforcée"]
RELIEF_OPTIONS = ["Faible", "Standard", "Profond"]
HANDLE_SIZE_OPTIONS = ["Standard", "Large"]
STAMP_TYPE_OPTIONS = {"Motif plein": STAMP_MODE_FULL, "Contour": STAMP_MODE_OUTLINE}
OVERHANG_ANGLE_OPTIONS = {"35°": 35.0, "45°": 45.0, "55°": 55.0}
NECK_WIDTH_OPTIONS = list(NECK_TOP_SCALE_PRESETS.keys())

# Index par défaut dans les selectbox (0 = premier choix)
DEFAULT_DEPTH_INDEX = 1       # Standard
DEFAULT_SOLIDITY_INDEX = 1    # Standard
DEFAULT_RELIEF_INDEX = 1      # Standard
DEFAULT_HANDLE_INDEX = 0      # Standard
DEFAULT_OVERHANG_INDEX = 1    # 45°
DEFAULT_NECK_WIDTH_INDEX = 1  # Standard

# Mode détails fins
FINE_DETAILS_DEFAULT = False


# ── Construction des paramètres moteur ───────────────────────────────────────


def build_cutter_preset(
    depth: str,
    solidity: str,
    fine_details: bool = FINE_DETAILS_DEFAULT,
) -> CutterParams:
    """Convertit les choix simples cutter en paramètres techniques."""
    return _build_cutter_engine(depth, solidity, fine_details)


def build_stamp_preset(
    stamp_mode: str,
    relief: str,
    handle_size: str,
    fine_details: bool = FINE_DETAILS_DEFAULT,
) -> StampParams:
    """Convertit les choix simples tampon en paramètres techniques."""
    return _build_stamp_engine(stamp_mode, relief, handle_size, fine_details)


def stamp_mode_label(stamp_mode: str) -> str:
    """Libellé lisible pour le mode tampon."""
    if stamp_mode == STAMP_MODE_FULL:
        return "Motif plein"
    if stamp_mode == STAMP_MODE_OUTLINE:
        return "Contour"
    return stamp_mode


def product_type_label(product_type: str) -> str:
    """Libellé lisible pour le type d'outil."""
    tool = get_tool_by_product_type(product_type)
    return tool.label if tool else product_type
