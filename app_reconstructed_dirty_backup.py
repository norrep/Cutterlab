"""
Application web Cutterlab (Streamlit).
Interface utilisateur uniquement — logique métier dans config, presets, order_system.
"""

from __future__ import annotations

import base64
import hashlib
import html
import json
import re
import urllib.parse
from datetime import datetime
from collections.abc import Callable
from io import BytesIO
from pathlib import Path
from typing import Any, NamedTuple

import cv2
import numpy as np
import streamlit as st
import streamlit.components.v1 as components
from PIL import Image, ImageOps
from shapely import wkt as shapely_wkt
from shapely.geometry import Polygon

import config
from cutter_engine import CutterParams, SAMPLES_DEFAULT, SAMPLES_FINE, mesh_to_stl_bytes
from cutterlab_cropper import st_cropper
from image_vectorizer import (
    VectorizeSettings,
    adaptive_white_threshold,
    bgr_to_rgb,
    detect_crop_box_with_fallback,
    detect_drawing_bounding_box,
    extract_all_drawing_contours_from_binary,
    is_plausible_crop_box,
    pil_to_bgr,
    polygons_to_svg,
    prepare_polygons_for_product,
    prepare_stamp_polygons,
    preprocess_image_auto,
    render_polygons_on_white,
    vectorize_cropped_image,
)
from email_notify import send_order_email
from order_system import (
    GenerationSummary,
    OrderHistoryItem,
    create_tool_order,
    generate_preview_tool,
    list_orders,
    load_order_config,
    persist_draft_order,
    update_order_customer,
)
from preview_helpers import (
    PREVIEW_FIGURE_HEIGHT,
    build_clean_preview_figure,
    build_cutter_visual_preview_mesh,
    build_debug_preview_figure,
)
from svg_utils import load_scaled_polygons_from_bytes
from presets import (
    DEFAULT_DEPTH_INDEX,
    DEFAULT_HANDLE_INDEX,
    DEFAULT_RELIEF_INDEX,
    DEFAULT_SOLIDITY_INDEX,
    FINE_DETAILS_DEFAULT,
    HANDLE_SIZE_OPTIONS,
    RELIEF_OPTIONS,
    STAMP_TYPE_OPTIONS,
    TOOL_OPTIONS,
    ToolOption,
    build_cutter_preset,
    build_stamp_preset,
    available_create_tools,
    coming_soon_create_tools,
    get_tool_by_id,
    get_tool_by_product_type,
)
from stamp_engine import STAMP_MODE_FULL, STAMP_MODE_OUTLINE, StampParams
from ui_theme import (
    CONTOUR_STYLE_DEFAULT,
    CONTOUR_STYLE_DETAILED,
    CONTOUR_STYLE_SIMPLE,
    CUT_DEPTH_OPTIONS,
    CUT_DEPTH_TO_DEPTH,
    LABEL_ADJUST_DRAWING,
    LABEL_ADJUST_DRAWING_PROMPT,
    CONTOUR_DETECTED_TITLE,
    CONTOUR_DETECTED_LEAD,
    CONTOUR_DETECTED_ADJUST_LEAD,
    CTA_VALIDATE_CONTOUR,
    LABEL_CONTOUR_SMOOTH,
    LABEL_CUT_DEPTH,
    HELP_CONTOUR_SMOOTH,
    HELP_CUT_DEPTH,
    HELP_FINE_DETAILS,
    HELP_IMPORT_FILE,
    IMPORT_FILE_FORMATS,
    IMPORT_PHOTO_HINT_ITEMS,
    IMPORT_PHOTO_HINT_TITLE,
    HELP_RESISTANCE,
    help_size_text,
    HELP_STAMP_HANDLE,
    HELP_STAMP_RELIEF,
    HELP_STAMP_TYPE,
    LABEL_FINE_DETAILS,
    LABEL_RESISTANCE,
    LABEL_SIZE,
    LABEL_STAMP_HANDLE,
    LABEL_STAMP_RELIEF,
    LABEL_STAMP_TYPE,
    LABEL_HIDE_STRUCTURE,
    LABEL_VIEW_STRUCTURE,
    RESISTANCE_OPTIONS,
    RESISTANCE_TO_SOLIDITY,
    ContourStyle,
    delivery_estimate_label,
    format_price,
    GALLERY_EMPTY_BODY,
    GALLERY_EMPTY_TITLE,
    GALLERY_LOAD_ERROR_BODY,
    GALLERY_LOAD_ERROR_TITLE,
    GALLERY_LEAD,
    GALLERY_CTA_NEW,
    GALLERY_CTA_START,
    GALLERY_ACTION_EDIT,
    GALLERY_ACTION_DOWNLOAD,
    GALLERY_READY_TO_PRINT,
    GALLERY_STATUS_ORDERED,
    GALLERY_STATUS_SAVED,
    PROJECTS_DISABLED_MSG,
    PROJECTS_DISABLED_CTA,
    CREATE_PAGE_TITLE,
    CREATE_PAGE_LEAD,
    CREATE_MVP_BANNER_MSG,
    CREATE_HOW_IT_WORKS_TITLE,
    CREATE_HOW_IT_WORKS_STEPS,
    CREATE_TOOLS_AVAILABLE_LABEL,
    CREATE_TOOLS_SOON_LABEL,
    TOOL_SOON_UNAVAILABLE_MSG,
    CREATE_EXAMPLES_SECTION_LEAD,
    EXAMPLE_CARD_CTA,
    STEP_TITLES,
    mvp_step_progress_html,
    PREVIEW_STATUS_PREPARING,
    PREVIEW_STATUS_GENERATING,
    PREVIEW_STATUS_READY,
    ORDER_CTA_LABEL,
    ORDER_DIALOG_TITLE,
    ORDER_CONFIRMED_MSG,
    ORDER_CONFIRMED_EMAIL_FALLBACK,
    ORDER_MVP_TRUST_MSG,
    preview_status_ready_text,
    LABEL_DOWNLOAD_PRINT,
    modern_shell_css,
    theme_css,
)

# Vectorisation : résolution max avant détection du contour.
VECTORIZE_MAX_SIDE = 1600
PHOTO_PREVIEW_MAX_SIDE = 720
CROP_DISPLAY_MAX_SIDE_MOBILE = 320
CROP_DISPLAY_MAX_SIDE_DESKTOP = 700
CORRECTION_CROP_MAX_SIDE_MOBILE = 280
CORRECTION_CROP_MAX_SIDE_DESKTOP = 380
CORRECTION_SHAPE_PREVIEW_MAX = 200
CORRECTION_HINT = (
    "Serrez le cadre vert autour du dessin pour détecter la forme."
)
PREVIEW_STAGE_HEIGHT_DESKTOP = 520
PREVIEW_STAGE_HEIGHT_MOBILE = 340

# Seuil MVP : tampon > 70 mm → poignée Large (sans choix utilisateur).
_STAMP_HANDLE_LARGE_WIDTH_MM = 70.0


def _internal_cutter_solidity() -> str:
    return RESISTANCE_TO_SOLIDITY[RESISTANCE_OPTIONS[DEFAULT_SOLIDITY_INDEX]]


def _cutter_solidity_ui_enabled() -> bool:
    return not config.MVP_MODE


def _sync_mvp_solidity_session() -> None:
    if not config.MVP_MODE:
        return
    st.session_state.cutter_resistance_ui = RESISTANCE_OPTIONS[DEFAULT_SOLIDITY_INDEX]


def _resolve_cutter_solidity() -> str:
    if config.MVP_MODE:
        _sync_mvp_solidity_session()
        return _internal_cutter_solidity()
    resistance = st.session_state.get(
        "cutter_resistance_ui", RESISTANCE_OPTIONS[DEFAULT_SOLIDITY_INDEX]
    )
    return RESISTANCE_TO_SOLIDITY.get(resistance, _internal_cutter_solidity())


def _auto_stamp_handle_size(width_mm: float) -> str:
    if width_mm > _STAMP_HANDLE_LARGE_WIDTH_MM:
        return "Large"
    return "Standard"


def _stamp_handle_ui_enabled() -> bool:
    return not config.MVP_MODE


def _sync_mvp_stamp_handle_session() -> None:
    if not config.MVP_MODE:
        return
    width_mm = float(st.session_state.get("stamp_width_mm", config.STAMP_WIDTH_DEFAULT))
    st.session_state.stamp_handle_size = _auto_stamp_handle_size(width_mm)


def _resolve_stamp_handle_size(width_mm: float) -> str:
    if config.MVP_MODE:
        return _auto_stamp_handle_size(width_mm)
    return st.session_state.get(
        "stamp_handle_size", HANDLE_SIZE_OPTIONS[DEFAULT_HANDLE_INDEX]
    )


def _help_size() -> str:
    return help_size_text(mvp_mode=config.MVP_MODE)


def _render_cutter_resistance_select(*, show_reset: bool = True) -> None:
    if not _cutter_solidity_ui_enabled():
        return
    _param_selectbox(
        LABEL_RESISTANCE,
        RESISTANCE_OPTIONS,
        DEFAULT_SOLIDITY_INDEX,
        key="cutter_resistance_ui",
        help=HELP_RESISTANCE,
        show_reset=show_reset,
    )


def _render_stamp_handle_select(*, show_reset: bool = True) -> None:
    if not _stamp_handle_ui_enabled():
        return
    _param_selectbox(
        LABEL_STAMP_HANDLE,
        HANDLE_SIZE_OPTIONS,
        DEFAULT_HANDLE_INDEX,
        key="stamp_handle_size",
        help=HELP_STAMP_HANDLE,
        show_reset=show_reset,
    )

# ---------------------------------------------------------------------------
# État de session Streamlit
# ---------------------------------------------------------------------------


def _init_session() -> None:
    """Initialise les clés de session au premier chargement."""
    defaults = {
        "source_type": None,
        "file_key": None,
        "file_name": None,
        "file_bytes": None,
        "contour_ready": False,
        "motif_unlocked": False,
        "motif_svg_bytes": None,
        "vector_polygons_wkt": None,
        "motif_product_type": None,
        "motif_stamp_mode": None,
        "vector_fingerprint": None,
        "vector_core_fingerprint": None,
        "vector_crop_box": None,
        "vector_crop_max_side": None,
        "vector_crop_max_side": None,
        "config_fingerprint": None,
        "generated_fingerprint": None,
        "product_type": config.DEFAULT_PRODUCT_TYPE,
        "selected_tool_id": config.DEFAULT_TOOL_ID,
        "app_view": config.VIEW_CREATE,
        "app_view": "home",
        "contour_style": "detailed",
        "show_structure": False,
        "use_manual_crop": False,
        "correction_mode": False,
        "adjust_drawing_open": False,
        "preview": None,
        "saved_order_dir": None,
        "last_gen_error": None,
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def _clear_preview() -> None:
    """Efface la preview en mémoire (pas de dossier commande)."""
    for key in (
        "preview",
        "generation",
        "generated_fingerprint",
        "preview_mesh",
        "preview_info",
        "saved_order_dir",
    ):
        st.session_state.pop(key, None)
    st.session_state.order_confirmed = False
    st.session_state.show_structure = False


def _clear_generation() -> None:
    """Alias — efface la preview mémoire."""
    _clear_preview()


def _get_preview() -> GenerationSummary | None:
    return st.session_state.get("preview") or st.session_state.get("generation")


# ── Audit 1.3.1 / 1.3.2 — téléchargements publics (UI) ───────────────────────
#
# 1.3.2 : si ENABLE_PUBLIC_STL_DOWNLOAD = False, aucun widget download n'est créé
# (pas de bouton Streamlit download, pas de bouton disabled « Télécharger », pas de badge print).
#
# Inventaire des points où l'utilisateur peut obtenir un STL / fichier de fab :
#
# 1. _render_stl_download()
#    - Bouton Streamlit download (LABEL_DOWNLOAD_PRINT) — panneau bas après preview 3D
#    - Source : _resolve_stl_bytes() (preview en mémoire)
#    - Garde : public_stl_download_enabled() en tête de fonction
#    - Entrée UI : _render_panel_actions() via show_stl
#
# 2. _render_gallery_card()
#    - Bouton Streamlit download (GALLERY_ACTION_DOWNLOAD) — model.stl du dossier commande
#    - Variante disabled si model.stl absent (même libellé, non cliquable)
#    - Garde : show_download = public_stl_download_enabled()
#    - Page : render_projects_view / Mes projets (masquée en MVP)
#
# 3. _gallery_card_html()
#    - Badge GALLERY_READY_TO_PRINT (« Prêt à imprimer ») — indice visuel, pas un bouton
#    - Garde : affiché seulement si public_stl_download_enabled()
#
# Hors périmètre public (pas de bouton download utilisateur) :
# - _resolve_stl_bytes() — helper interne pour (1) uniquement
# - order_system / email_notify — model.stl sauvegardé et envoyé à l'équipe
# - _load_example_file, _gallery_preview_visual — import exemple ou aperçu PNG inline
#
# Libellés : ui_theme.LABEL_DOWNLOAD_PRINT, GALLERY_ACTION_DOWNLOAD
# Contrôle central : config.public_stl_download_enabled() → ENABLE_PUBLIC_STL_DOWNLOAD
# MVP : ENABLE_PUBLIC_STL_DOWNLOAD = False → aucun (1)(2)(3) visible.
#
# 1.3.3 : la production interne (preview.stl_bytes, persist_draft_order,
# create_tool_order, send_order_email) ignore ce flag — voir _submit_order.
#
# ── Audit 1.4 — Mes projets (accès public) ───────────────────────────────────
# 1.4 : sans authentification, la galerie globale est masquée en MVP.
#
# Points UI contrôlés :
# - _visible_nav_items / _nav_item_enabled — lien « Mes projets » absent si désactivé (1.4.1)
# - _is_app_view_allowed / _resolve_app_view — vue projects → Créer si désactivée (1.4.2)
# - render_projects_view — garde + fallback sans list_orders (1.4.2 / 1.4.4)
# - _render_gallery_card — Rééditer / Télécharger omis si flags désactivés (1.4.3)
# - Constantes GALLERY_* (ui_theme) — affichées seulement si projects_public_enabled()
#   ou public_stl_download_enabled() pour le badge/bouton Télécharger (1.4.3)
#
# Contrôle central : config.projects_public_enabled() → ENABLE_PROJECTS and not MVP_MODE
# Code galerie conservé (list_orders, OrderHistoryItem) pour réactivation post-MVP.
#
# 1.4.5 : persist_draft_order, create_tool_order, send_order_email et _submit_order
# ignorent projects_public_enabled() — la sauvegarde interne continue en MVP.


def _resolve_stl_bytes() -> bytes | None:
    """Bytes STL pour le téléchargement public — voir audit 1.3.1 (_render_stl_download)."""
    summary = _get_preview()
    if not summary:
        return None
    if summary.stl_bytes:
        return summary.stl_bytes
    mesh, _ = _preview_mesh_and_info(summary)
    if mesh is None:
        return None
    try:
        return mesh_to_stl_bytes(mesh)
    except Exception:
        return None


def _configurator_ready() -> bool:
    """Motif validé ou preview prêt — affiche les réglages du panneau bas."""
    return bool(
        _get_preview() or st.session_state.get("motif_unlocked")
    )


def _photo_needs_shape_help() -> bool:
    """Photo importée mais contour non détecté."""
    return (
        _has_uploaded_motif()
        and st.session_state.get("source_type") != "svg"
        and not st.session_state.get("contour_ready")
    )


def _contour_needs_validation() -> bool:
    """Contour détecté — en attente de validation explicite (photos uniquement)."""
    return (
        _has_uploaded_motif()
        and st.session_state.get("source_type") != "svg"
        and st.session_state.get("contour_ready")
        and not st.session_state.get("motif_unlocked")
    )


def _has_uploaded_motif() -> bool:
    """Un dessin a été importé (image ou SVG)."""
    return bool(st.session_state.get("file_bytes"))


def _resolve_stl_bytes() -> bytes | None:
    """Bytes STL — depuis le résumé ou regénérés depuis le mesh en cache."""
    summary = _get_preview()
    if not summary:
        return None
    if summary.stl_bytes:
        return summary.stl_bytes
    mesh, _ = _preview_mesh_and_info(summary)
    if mesh is None:
        return None
    try:
        return mesh_to_stl_bytes(mesh)
    except Exception:
        return None


def _configurator_ready() -> bool:
    """Motif validé ou preview prêt — affiche les réglages du panneau bas."""
    return bool(
        _get_preview() or st.session_state.get("motif_unlocked")
    )


def _photo_needs_shape_help() -> bool:
    """Photo importée mais contour non détecté."""
    return (
        _has_uploaded_motif()
        and st.session_state.get("source_type") != "svg"
        and not st.session_state.get("motif_unlocked")
    )


def _has_uploaded_motif() -> bool:
    """Un dessin a été importé (image ou SVG)."""
    return bool(st.session_state.get("file_bytes"))


def _preview_mesh_and_info(summary: GenerationSummary) -> tuple[Any, Any]:
    """Mesh et métadonnées pour la preview — cache session si le résumé les perd."""
    mesh = summary.mesh or st.session_state.get("preview_mesh")
    info = summary.info or st.session_state.get("preview_info")
    return mesh, info


def _polygons_to_wkt(polygons: list[Polygon]) -> list[str]:
    return [polygon.wkt for polygon in polygons]


def _polygons_from_wkt(items: list[str]) -> list[Polygon]:
    return [shapely_wkt.loads(item) for item in items]


def _get_stored_polygons() -> list[Polygon]:
    wkts = st.session_state.get("vector_polygons_wkt")
    if wkts:
        return _polygons_from_wkt(wkts)
    legacy = st.session_state.get("vector_polygons")
    return legacy or []


def _reset_motif() -> None:
    st.session_state.contour_ready = False
    st.session_state.motif_unlocked = False
    st.session_state.motif_svg_bytes = None
    st.session_state.vector_polygons_wkt = None
    st.session_state.pop("vector_polygons", None)
    st.session_state.motif_product_type = None
    st.session_state.motif_stamp_mode = None
    st.session_state.vector_fingerprint = None
    st.session_state.vector_core_fingerprint = None
    st.session_state.vector_crop_box = None
    st.session_state.pop("vector_crop_max_side", None)
    st.session_state.pop("vector_crop_max_side", None)
    st.session_state.pop("motif_preview_png", None)
    st.session_state.use_manual_crop = False
    st.session_state.correction_mode = False
    st.session_state.adjust_drawing_open = False
    st.session_state.pop("advanced_settings_toggle", None)
    _clear_preview()


def _sync_raster_motif(
    polygons: list[Polygon],
    crop_box: dict | None,
    settings_fp: str,
    *,
    core_fp: str | None = None,
) -> None:
    """Met à jour le motif raster — déclenche une regénération automatique."""
    if not polygons:
        if st.session_state.get("motif_unlocked"):
            st.session_state.motif_unlocked = False
            st.session_state.contour_ready = False
            st.session_state.motif_svg_bytes = None
            st.session_state.vector_polygons_wkt = None
            _clear_generation()
        return
    prev_fp = st.session_state.get("vector_fingerprint")
    prev_core = st.session_state.get("vector_core_fingerprint")
    prev_wkt = st.session_state.get("vector_polygons_wkt")
    prev_crop = st.session_state.get("vector_crop_box")
    prev_svg = st.session_state.get("motif_svg_bytes")
    st.session_state.vector_polygons_wkt = _polygons_to_wkt(polygons)
    st.session_state.vector_crop_box = crop_box
    st.session_state.vector_fingerprint = settings_fp
    new_core = core_fp if core_fp is not None else settings_fp
    if core_fp is not None:
        st.session_state.vector_core_fingerprint = core_fp
    st.session_state.contour_ready = True
    _sync_motif_svg_from_polygons()
    new_wkt = st.session_state.get("vector_polygons_wkt")
    new_svg = st.session_state.get("motif_svg_bytes")
    core_geometry_changed = prev_core != new_core or prev_crop != crop_box
    settings_changed = prev_fp != settings_fp
    if core_geometry_changed:
        st.session_state.motif_unlocked = False
    elif settings_changed and st.session_state.get("motif_unlocked"):
        # Petits détails uniquement — ne pas demander une revalidation du contour.
        pass
    if (
        settings_changed
        or core_geometry_changed
        or prev_wkt != new_wkt
        or prev_svg != new_svg
    ):
        _clear_preview()
        st.session_state["_pending_preview_refresh"] = True


def _ensure_svg_motif(file_bytes: bytes) -> None:
    st.session_state.motif_svg_bytes = file_bytes
    st.session_state.contour_ready = True
    st.session_state.motif_unlocked = True


def _resolve_stamp_mode_from_session() -> str:
    """Mode d'empreinte tampon lu depuis la session (défaut : motif plein)."""
    if st.session_state.product_type != "stamp":
        return STAMP_MODE_FULL
    raw = st.session_state.get("stamp_type")
    if raw in STAMP_TYPE_OPTIONS.values():
        return str(raw)
    if isinstance(raw, str):
        mode = STAMP_TYPE_OPTIONS.get(raw)
        if mode:
            return mode
    stamp_type_keys = list(STAMP_TYPE_OPTIONS.keys())
    return STAMP_TYPE_OPTIONS.get(stamp_type_keys[0], STAMP_MODE_FULL)


def _stamp_mode_from_session() -> str:
    return _resolve_stamp_mode_from_session()


def _ensure_motif_svg_matches_product() -> None:
    """Resynchronise le SVG si l'outil ou l'empreinte tampon ne correspond plus."""
    has_polygons = bool(st.session_state.get("vector_polygons_wkt"))
    has_svg = bool(st.session_state.get("motif_svg_bytes"))
    if not has_polygons and not has_svg:
        return
    product = st.session_state.product_type
    motif_product = st.session_state.get("motif_product_type")
    stamp_mode = _stamp_mode_from_session()
    prev_stamp_mode = st.session_state.get("motif_stamp_mode")
    needs_sync = motif_product != product or (
        product == "stamp" and prev_stamp_mode != stamp_mode
    )
    if not needs_sync:
        return
    if has_polygons:
        _sync_motif_svg_from_polygons()
    st.session_state.motif_product_type = product
    st.session_state.motif_stamp_mode = stamp_mode
    _clear_generation()
    st.session_state["_pending_preview_refresh"] = True


def _sync_motif_svg_from_polygons() -> None:
    """Regénère le SVG motif selon l'outil (cutter simple / tampon fidèle)."""
    polygons = _get_stored_polygons()
    if not polygons:
        return
    cleanup = int(st.session_state.get("vector_contour_cleanup", 0))
    product = st.session_state.product_type
    if product == "stamp":
        prepared = prepare_stamp_polygons(
            polygons, _stamp_mode_from_session(), cleanup
        )
    else:
        prepared = prepare_polygons_for_product(polygons, product, cleanup)
    export_polys = prepared if prepared else polygons
    st.session_state.motif_svg_bytes = polygons_to_svg(export_polys).encode("utf-8")
    st.session_state.motif_product_type = product
    if product == "stamp":
        st.session_state.motif_stamp_mode = _stamp_mode_from_session()


def _reset_all() -> None:
    _reset_motif()
    st.session_state.config_fingerprint = None
    st.session_state.last_gen_error = None
    st.session_state.last_gen_error = None


def _safe_exif_transpose(pil: Image.Image) -> Image.Image:
    try:
        return ImageOps.exif_transpose(pil)
    except Exception:
        return pil


def _normalize_photo_bytes(data: bytes) -> bytes:
    """Valide et normalise une photo mobile (JPEG stable pour la session)."""
    if len(data) < 64:
        raise ValueError("Fichier photo vide ou trop petit.")
    try:
        pil = _safe_exif_transpose(Image.open(BytesIO(data))).convert("RGB")
    except Exception as exc:
        raise ValueError("Impossible de lire la photo.") from exc
    out = BytesIO()
    pil.save(out, format="JPEG", quality=92)
    return out.getvalue()


def _load_pil_raster(file_bytes: bytes, *, max_side: int | None = None) -> Image.Image:
    """Charge une photo raster en corrigeant l'orientation EXIF (appareil mobile)."""
    pil = _safe_exif_transpose(Image.open(BytesIO(file_bytes))).convert("RGB")
    if max_side and max(pil.size) > max_side:
        ratio = max_side / max(pil.size)
        pil = pil.resize(
            (max(1, int(pil.width * ratio)), max(1, int(pil.height * ratio))),
            Image.Resampling.LANCZOS,
        )
    return pil


def _display_crop_image(
    pil_full: Image.Image, max_side: int
) -> tuple[Image.Image, float, float]:
    """Image affichée dans le cropper + facteurs d'échelle vers l'original."""
    width, height = pil_full.size
    if max(width, height) <= max_side:
        return pil_full, 1.0, 1.0
    ratio = max_side / max(width, height)
    display = pil_full.resize(
        (max(1, int(width * ratio)), max(1, int(height * ratio))),
        Image.Resampling.LANCZOS,
    )
    return display, width / display.width, height / display.height


def _clamp_box_to_frame(box: dict, width: int, height: int) -> dict:
    """Garde le cadre entièrement dans l'image."""
    left = max(0, min(int(box["left"]), max(0, width - 1)))
    top = max(0, min(int(box["top"]), max(0, height - 1)))
    box_w = max(16, min(int(box["width"]), width - left))
    box_h = max(16, min(int(box["height"]), height - top))
    return {"left": left, "top": top, "width": box_w, "height": box_h}


def _default_centered_box(img: Image.Image, *, coverage: float = 0.55) -> dict:
    """Cadre centré par défaut (~55 % de l'image) si la détection échoue."""
    width, height = img.width, img.height
    box_w = max(32, int(width * coverage))
    box_h = max(32, int(height * coverage))
    return _clamp_box_to_frame(
        {
            "left": (width - box_w) // 2,
            "top": (height - box_h) // 2,
            "width": box_w,
            "height": box_h,
        },
        width,
        height,
    )


def _bounds_from_mask(mask: np.ndarray, padding_pct: float = 8.0) -> dict | None:
    """Boîte englobante d'un masque booléen, avec marge en %."""
    if not np.any(mask):
        return None
    ys, xs = np.where(mask)
    x0, x1 = int(xs.min()), int(xs.max())
    y0, y1 = int(ys.min()), int(ys.max())
    height, width = mask.shape
    pad_x = max(10, int((x1 - x0) * padding_pct / 100.0))
    pad_y = max(10, int((y1 - y0) * padding_pct / 100.0))
    x0 = max(0, x0 - pad_x)
    y0 = max(0, y0 - pad_y)
    x1 = min(width - 1, x1 + pad_x)
    y1 = min(height - 1, y1 + pad_y)
    box_w = x1 - x0
    box_h = y1 - y0
    if box_w < 16 or box_h < 16:
        return None
    return _clamp_box_to_frame(
        {"left": x0, "top": y0, "width": box_w, "height": box_h},
        width,
        height,
    )


def _trim_bounding_box(bgr: np.ndarray, *, white_threshold: int | None = None) -> dict | None:
    """Boîte englobante du dessin (pixels sombres), sans recadrer l'image."""
    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    if white_threshold is None:
        white_threshold = adaptive_white_threshold(gray)
    mask = gray < white_threshold
    return _bounds_from_mask(mask, padding_pct=10.0)


def _box_coverage(box: dict, img_area: int) -> float:
    return (box["width"] * box["height"]) / img_area


def _pick_best_box(candidates: list[dict], img_area: int) -> dict | None:
    """Choisit la meilleure boîte — évite les micro-zones parasites."""
    valid: list[tuple[float, dict]] = []
    for box in candidates:
        if box is None:
            continue
        coverage = _box_coverage(box, img_area)
        if 0.05 <= coverage <= 0.92:
            valid.append((coverage, box))
    if not valid:
        return None

    def _box_score(coverage: float) -> float:
        if coverage < 0.08:
            return coverage - 1.0
        ideal = 0.38
        return -abs(coverage - ideal)

    valid.sort(key=lambda item: _box_score(item[0]), reverse=True)
    return valid[0][1]


def _union_contour_box(
    contours: list[np.ndarray], width: int, height: int
) -> dict | None:
    """Boîte englobante de tous les contours détectés."""
    if not contours:
        return None
    xs = np.hstack([c.reshape(-1, 2)[:, 0] for c in contours])
    ys = np.hstack([c.reshape(-1, 2)[:, 1] for c in contours])
    bw = int(xs.max() - xs.min())
    bh = int(ys.max() - ys.min())
    pad = max(12, int(max(bw, bh) * 0.10))
    return _clamp_box_to_frame(
        {
            "left": int(xs.min()) - pad,
            "top": int(ys.min()) - pad,
            "width": bw + 2 * pad,
            "height": bh + 2 * pad,
        },
        width,
        height,
    )


def _contour_bounding_box(
    bgr: np.ndarray,
    *,
    denoise: int = 0,
) -> dict | None:
    """Boîte autour de tous les éléments du dessin détectés."""
    height, width = bgr.shape[:2]
    img_area = width * height
    min_area = max(60, int(img_area * 0.0008))
    binary, _ = preprocess_image_auto(
        bgr, denoise=denoise, min_area_px=min_area
    )
    contours = extract_all_drawing_contours_from_binary(binary, min_area, 8)
    if not contours:
        return None
    box = _union_contour_box(contours, width, height)
    if box is None:
        return None
    coverage = _box_coverage(box, img_area)
    if 0.03 <= coverage <= 0.92:
        return box
    return None


def _detect_drawing_box(img: Image.Image, aspect_ratio=None) -> dict:
    """
    Pré-positionne le cadre sur le dessin (analyse en pleine résolution).
    """
    del aspect_ratio
    bgr = pil_to_bgr(img)
    height, width = bgr.shape[:2]
    img_area = width * height

    detection = detect_crop_box_with_fallback(bgr)
    if detection.box is not None and is_plausible_crop_box(
        detection.box, width, height
    ):
        return detection.box

    candidates = [
        _contour_bounding_box(bgr, denoise=0),
        _contour_bounding_box(bgr, denoise=1),
        _trim_bounding_box(bgr),
        _trim_bounding_box(bgr, white_threshold=235),
    ]
    best = _pick_best_box(candidates, img_area)
    if best is not None and is_plausible_crop_box(best, width, height):
        return best

    return _default_centered_box(img, coverage=0.72)


def _scale_box_to_display(
    box: dict,
    scale_x: float,
    scale_y: float,
    display_w: int,
    display_h: int,
) -> dict:
    return _clamp_box_to_frame(
        {
            "left": int(box["left"] / scale_x),
            "top": int(box["top"] / scale_y),
            "width": int(box["width"] / scale_x),
            "height": int(box["height"] / scale_y),
        },
        display_w,
        display_h,
    )


def _fixed_box_algorithm(box: dict):
    def _algo(img: Image.Image, aspect_ratio=None) -> dict:
        del aspect_ratio
        return _clamp_box_to_frame(box, img.width, img.height)

    return _algo


def _default_denoise(source_type: str | None, is_mobile: bool) -> int:
    """Valeur par défaut du débruitage (photos mobile et desktop)."""
    del source_type, is_mobile
    return config.VECTORIZE_DENOISE_DEFAULT


def _crop_box_fingerprint(crop_box: dict | None) -> str:
    """Empreinte du cadre de recadrage (coordonnées affichage)."""
    if not crop_box:
        return "none"
    return (
        f"{int(crop_box.get('left', 0))}:"
        f"{int(crop_box.get('top', 0))}:"
        f"{int(crop_box.get('width', 0))}:"
        f"{int(crop_box.get('height', 0))}"
    )


def _vector_core_fingerprint(
    file_key: str,
    settings: VectorizeSettings,
    *,
    crop_box: dict | None = None,
) -> str:
    """Empreinte vectorisation hors « petits détails » (recadrage / détection)."""
    return (
        f"{file_key}:"
        f"{settings.threshold}:{settings.use_otsu}:{settings.invert}:"
        f"{settings.denoise}:{settings.contour_cleanup}:{settings.auto_trim}:"
        f"crop={_crop_box_fingerprint(crop_box)}"
    )


def _vector_settings_fingerprint(
    file_key: str,
    settings: VectorizeSettings,
    fine_details: bool = False,
    *,
    crop_box: dict | None = None,
) -> str:
    """Empreinte des réglages de détection + zone de recadrage."""
    return (
        f"{file_key}:"
        f"{settings.threshold}:{settings.use_otsu}:{settings.invert}:"
        f"{settings.denoise}:{settings.contour_cleanup}:{settings.auto_trim}:"
        f"fd={int(fine_details)}:minpx={settings.min_area_px}:"
        f"crop={_crop_box_fingerprint(crop_box)}"
    )


_PARAM_WIDGET_COLS = [11, 1]
_PARAM_RESETS_KEY = "cutterlab_param_resets"


def _flush_param_resets() -> None:
    """Applique les réinitialisations en attente avant l'affichage des widgets."""
    pending: dict[str, Any] = st.session_state.pop(_PARAM_RESETS_KEY, {})
    for key, value in pending.items():
        st.session_state[key] = value


def _resolve_default(
    default: Any,
    default_factory: Callable[[], Any] | None,
) -> Any:
    return default_factory() if default_factory is not None else default


def _param_reset_button(
    state_key: str,
    default: Any,
    *,
    reset_key: str,
    default_factory: Callable[[], Any] | None = None,
    compact: bool = False,
) -> None:
    def _apply_reset() -> None:
        resets = st.session_state.setdefault(_PARAM_RESETS_KEY, {})
        resets[state_key] = _resolve_default(default, default_factory)

    marker_class = (
        "cutterlab-param-reset cutterlab-param-reset--compact"
        if compact
        else "cutterlab-param-reset"
    )
    st.markdown(
        f'<span class="{marker_class}" aria-hidden="true"></span>',
        unsafe_allow_html=True,
    )
    st.button(
        "↺",
        key=reset_key,
        help="Réinitialiser la valeur par défaut",
        use_container_width=not compact,
        on_click=_apply_reset,
    )


def _param_slider(
    label: str,
    min_value: float,
    max_value: float,
    default: float,
    *,
    key: str,
    step: float = 1.0,
    disabled: bool = False,
    help: str | None = None,
    default_factory: Callable[[], float] | None = None,
    compact_reset: bool = False,
) -> float:
    col_weights = [12, 1] if compact_reset else [11, 1]
    col_widget, col_reset = st.columns(col_weights, gap="small")
    with col_widget:
        st.markdown(
            '<span class="cutterlab-param-row" aria-hidden="true"></span>',
            unsafe_allow_html=True,
        )
        st.slider(
            label,
            min_value,
            max_value,
            default,
            step=step,
            disabled=disabled,
            help=help,
            key=key,
        )
    with col_reset:
        _param_reset_button(
            key,
            default,
            reset_key=f"reset_{key}",
            default_factory=default_factory,
            compact=compact_reset,
        )
    return float(st.session_state[key])


def _render_correction_lissage_slider(
    default: float,
    *,
    key: str,
    help: str | None = None,
) -> float:
    """Slider adoucissement contour — panneau recadrage."""
    st.markdown(
        '<span class="cutterlab-correction-lissage" aria-hidden="true"></span>',
        unsafe_allow_html=True,
    )
    col_slider, col_reset = st.columns([1, 0.07], gap="small")
    with col_slider:
        st.slider(
            LABEL_CONTOUR_SMOOTH,
            0,
            8,
            default,
            step=1,
            disabled=False,
            help=help,
            key=key,
        )
    with col_reset:
        _param_reset_button(
            key,
            default,
            reset_key=f"reset_{key}",
            compact=True,
        )
    return float(st.session_state[key])


def _param_number_input(
    label: str,
    min_value: float,
    max_value: float,
    default: float,
    step: float,
    *,
    key: str,
    help: str | None = None,
    show_reset: bool = True,
) -> float:
    if show_reset:
        col_widget, col_reset = st.columns(_PARAM_WIDGET_COLS)
        with col_widget:
            st.number_input(
                label,
                min_value,
                max_value,
                default,
                step,
                help=help,
                key=key,
            )
        with col_reset:
            _param_reset_button(key, default, reset_key=f"reset_{key}")
    else:
        st.number_input(
            label,
            min_value,
            max_value,
            default,
            step,
            help=help,
            key=key,
        )
    return float(st.session_state[key])


def _bump_session_number(
    key: str,
    *,
    min_value: float,
    max_value: float,
    step: float,
    delta: float,
    fallback: float,
) -> None:
    """Incrémente ou décrémente un paramètre numérique (boutons + / −)."""
    current = float(st.session_state.get(key, fallback))
    if step >= 1:
        next_val = round(current + delta)
    else:
        step_text = f"{step:.10f}".rstrip("0").rstrip(".")
        decimals = len(step_text.split(".")[-1]) if "." in step_text else 0
        next_val = round(current + delta, decimals)
    st.session_state[key] = max(min_value, min(max_value, next_val))


def _param_size_input(
    label: str,
    min_value: float,
    max_value: float,
    default: float,
    step: float,
    *,
    key: str,
    help: str | None = None,
) -> float:
    """Champ Taille avec petits boutons − / + de part et d'autre."""
    col_minus, col_value, col_plus = st.columns([0.32, 1, 0.32], gap="small")
    with col_minus:
        st.markdown(
            '<span class="cutterlab-size-step cutterlab-size-step--minus" aria-hidden="true"></span>',
            unsafe_allow_html=True,
        )
        st.button(
            "−",
            key=f"size_minus_{key}",
            help=f"Diminuer ({step:g} mm)",
            use_container_width=True,
            on_click=_bump_session_number,
            args=(key,),
            kwargs={
                "min_value": min_value,
                "max_value": max_value,
                "step": step,
                "delta": -step,
                "fallback": default,
            },
        )
    with col_value:
        st.markdown(
            '<span class="cutterlab-size-control" aria-hidden="true"></span>',
            unsafe_allow_html=True,
        )
        st.number_input(
            label,
            min_value,
            max_value,
            default,
            step,
            help=help,
            key=key,
        )
    with col_plus:
        st.markdown(
            '<span class="cutterlab-size-step cutterlab-size-step--plus" aria-hidden="true"></span>',
            unsafe_allow_html=True,
        )
        st.button(
            "+",
            key=f"size_plus_{key}",
            help=f"Augmenter ({step:g} mm)",
            use_container_width=True,
            on_click=_bump_session_number,
            args=(key,),
            kwargs={
                "min_value": min_value,
                "max_value": max_value,
                "step": step,
                "delta": step,
                "fallback": default,
            },
        )
    return float(st.session_state[key])


def _param_selectbox(
    label: str,
    options: list[str],
    default_index: int,
    *,
    key: str,
    help: str | None = None,  # noqa: A002
    show_reset: bool = True,
) -> str:
    default = options[default_index]
    if key not in st.session_state:
        st.session_state[key] = default
    if show_reset:
        col_widget, col_reset = st.columns(_PARAM_WIDGET_COLS)
        with col_widget:
            st.selectbox(
                label,
                options,
                help=help,
                key=key,
            )
        with col_reset:
            _param_reset_button(key, default, reset_key=f"reset_{key}")
    else:
        st.selectbox(
            label,
            options,
            help=help,
            key=key,
        )
    return str(st.session_state[key])


def _param_checkbox(
    label: str,
    default: bool,
    *,
    key: str,
    help: str | None = None,
    disabled: bool = False,
) -> bool:
    col_widget, col_reset = st.columns(_PARAM_WIDGET_COLS)
    with col_widget:
        st.checkbox(label, value=default, help=help, disabled=disabled, key=key)
    with col_reset:
        _param_reset_button(
            key,
            default,
            reset_key=f"reset_{key}",
            compact=True,
        )
    return bool(st.session_state[key])


def _param_toggle(
    label: str,
    default: bool,
    *,
    key: str,
    help: str | None = None,
    show_reset: bool = True,
) -> bool:
    if show_reset:
        col_widget, col_reset = st.columns(_PARAM_WIDGET_COLS)
        with col_widget:
            st.toggle(label, value=default, help=help, key=key)
        with col_reset:
            _param_reset_button(
                key,
                default,
                reset_key=f"reset_{key}",
                compact=True,
            )
    else:
        st.toggle(label, value=default, help=help, key=key)
    return bool(st.session_state[key])


def _param_radio(
    label: str,
    options: list[str],
    default_index: int,
    *,
    key: str,
    horizontal: bool = False,
    help: str | None = None,
) -> str:
    default = options[default_index]
    col_widget, col_reset = st.columns(_PARAM_WIDGET_COLS)
    with col_widget:
        st.radio(
            label,
            options,
            index=default_index,
            horizontal=horizontal,
            help=help,
            key=key,
        )
    with col_reset:
        _param_reset_button(
            key,
            default,
            reset_key=f"reset_{key}",
            compact=True,
        )
    return str(st.session_state[key])


def _crop_box_fingerprint(crop_box: dict | None) -> str:
    """Empreinte du cadre de recadrage (coordonnées affichage)."""
    if not crop_box:
        return "none"
    return (
        f"{int(crop_box.get('left', 0))}:"
        f"{int(crop_box.get('top', 0))}:"
        f"{int(crop_box.get('width', 0))}:"
        f"{int(crop_box.get('height', 0))}"
    )


def _vector_core_fingerprint(
    file_key: str,
    settings: VectorizeSettings,
    *,
    crop_box: dict | None = None,
) -> str:
    """Empreinte vectorisation hors « petits détails » (recadrage / détection)."""
    return (
        f"{file_key}:"
        f"{settings.threshold}:{settings.use_otsu}:{settings.invert}:"
        f"{settings.denoise}:{settings.contour_cleanup}:{settings.auto_trim}:"
        f"crop={_crop_box_fingerprint(crop_box)}"
    )


def _vector_settings_fingerprint(
    file_key: str,
    settings: VectorizeSettings,
    fine_details: bool = False,
    *,
    crop_box: dict | None = None,
) -> str:
    """Empreinte des réglages de détection + zone de recadrage."""
    return (
        f"{file_key}:"
        f"{settings.threshold}:{settings.use_otsu}:{settings.invert}:"
        f"{settings.denoise}:{settings.contour_cleanup}:{settings.auto_trim}:"
        f"fd={int(fine_details)}:minpx={settings.min_area_px}:"
        f"crop={_crop_box_fingerprint(crop_box)}"
    )


_PARAM_WIDGET_COLS = [11, 1]
_PARAM_RESETS_KEY = "cutterlab_param_resets"


def _flush_param_resets() -> None:
    """Applique les réinitialisations en attente avant l'affichage des widgets."""
    pending: dict[str, Any] = st.session_state.pop(_PARAM_RESETS_KEY, {})
    for key, value in pending.items():
        st.session_state[key] = value


def _resolve_default(
    default: Any,
    default_factory: Callable[[], Any] | None,
) -> Any:
    return default_factory() if default_factory is not None else default


def _param_reset_button(
    state_key: str,
    default: Any,
    *,
    reset_key: str,
    default_factory: Callable[[], Any] | None = None,
    compact: bool = False,
) -> None:
    def _apply_reset() -> None:
        resets = st.session_state.setdefault(_PARAM_RESETS_KEY, {})
        resets[state_key] = _resolve_default(default, default_factory)

    marker_class = (
        "cutterlab-param-reset cutterlab-param-reset--compact"
        if compact
        else "cutterlab-param-reset"
    )
    st.markdown(
        f'<span class="{marker_class}" aria-hidden="true"></span>',
        unsafe_allow_html=True,
    )
    st.button(
        "↺",
        key=reset_key,
        help="Réinitialiser la valeur par défaut",
        use_container_width=not compact,
        on_click=_apply_reset,
    )


def _param_slider(
    label: str,
    min_value: float,
    max_value: float,
    default: float,
    *,
    key: str,
    step: float = 1.0,
    disabled: bool = False,
    help: str | None = None,
    default_factory: Callable[[], float] | None = None,
    compact_reset: bool = False,
) -> float:
    col_weights = [12, 1] if compact_reset else [11, 1]
    col_widget, col_reset = st.columns(col_weights, gap="small")
    with col_widget:
        st.markdown(
            '<span class="cutterlab-param-row" aria-hidden="true"></span>',
            unsafe_allow_html=True,
        )
        st.slider(
            label,
            min_value,
            max_value,
            default,
            step=step,
            disabled=disabled,
            help=help,
            key=key,
        )
    with col_reset:
        _param_reset_button(
            key,
            default,
            reset_key=f"reset_{key}",
            default_factory=default_factory,
            compact=compact_reset,
        )
    return float(st.session_state[key])


def _render_correction_lissage_slider(
    default: float,
    *,
    key: str,
    help: str | None = None,
) -> float:
    """Slider adoucissement contour — panneau recadrage."""
    st.markdown(
        '<span class="cutterlab-correction-lissage" aria-hidden="true"></span>',
        unsafe_allow_html=True,
    )
    col_slider, col_reset = st.columns([1, 0.07], gap="small")
    with col_slider:
        st.slider(
            LABEL_CONTOUR_SMOOTH,
            0,
            8,
            default,
            step=1,
            disabled=False,
            help=help,
            key=key,
        )
    with col_reset:
        _param_reset_button(
            key,
            default,
            reset_key=f"reset_{key}",
            compact=True,
        )
    return float(st.session_state[key])


def _param_number_input(
    label: str,
    min_value: float,
    max_value: float,
    default: float,
    step: float,
    *,
    key: str,
    help: str | None = None,
    show_reset: bool = True,
) -> float:
    if show_reset:
        col_widget, col_reset = st.columns(_PARAM_WIDGET_COLS)
        with col_widget:
            st.number_input(
                label,
                min_value,
                max_value,
                default,
                step,
                help=help,
                key=key,
            )
        with col_reset:
            _param_reset_button(key, default, reset_key=f"reset_{key}")
    else:
        st.number_input(
            label,
            min_value,
            max_value,
            default,
            step,
            help=help,
            key=key,
        )
    return float(st.session_state[key])


def _bump_session_number(
    key: str,
    *,
    min_value: float,
    max_value: float,
    step: float,
    delta: float,
    fallback: float,
) -> None:
    """Incrémente ou décrémente un paramètre numérique (boutons + / −)."""
    current = float(st.session_state.get(key, fallback))
    if step >= 1:
        next_val = round(current + delta)
    else:
        step_text = f"{step:.10f}".rstrip("0").rstrip(".")
        decimals = len(step_text.split(".")[-1]) if "." in step_text else 0
        next_val = round(current + delta, decimals)
    st.session_state[key] = max(min_value, min(max_value, next_val))


def _param_size_input(
    label: str,
    min_value: float,
    max_value: float,
    default: float,
    step: float,
    *,
    key: str,
    help: str | None = None,
) -> float:
    """Champ Taille avec petits boutons − / + de part et d'autre."""
    col_minus, col_value, col_plus = st.columns([0.32, 1, 0.32], gap="small")
    with col_minus:
        st.markdown(
            '<span class="cutterlab-size-step cutterlab-size-step--minus" aria-hidden="true"></span>',
            unsafe_allow_html=True,
        )
        st.button(
            "−",
            key=f"size_minus_{key}",
            help=f"Diminuer ({step:g} mm)",
            use_container_width=True,
            on_click=_bump_session_number,
            args=(key,),
            kwargs={
                "min_value": min_value,
                "max_value": max_value,
                "step": step,
                "delta": -step,
                "fallback": default,
            },
        )
    with col_value:
        st.markdown(
            '<span class="cutterlab-size-control" aria-hidden="true"></span>',
            unsafe_allow_html=True,
        )
        st.number_input(
            label,
            min_value,
            max_value,
            default,
            step,
            help=help,
            key=key,
        )
    with col_plus:
        st.markdown(
            '<span class="cutterlab-size-step cutterlab-size-step--plus" aria-hidden="true"></span>',
            unsafe_allow_html=True,
        )
        st.button(
            "+",
            key=f"size_plus_{key}",
            help=f"Augmenter ({step:g} mm)",
            use_container_width=True,
            on_click=_bump_session_number,
            args=(key,),
            kwargs={
                "min_value": min_value,
                "max_value": max_value,
                "step": step,
                "delta": step,
                "fallback": default,
            },
        )
    return float(st.session_state[key])


def _param_selectbox(
    label: str,
    options: list[str],
    default_index: int,
    *,
    key: str,
    help: str | None = None,  # noqa: A002
    show_reset: bool = True,
) -> str:
    default = options[default_index]
    if key not in st.session_state:
        st.session_state[key] = default
    if show_reset:
        col_widget, col_reset = st.columns(_PARAM_WIDGET_COLS)
        with col_widget:
            st.selectbox(
                label,
                options,
                help=help,
                key=key,
            )
        with col_reset:
            _param_reset_button(key, default, reset_key=f"reset_{key}")
    else:
        st.selectbox(
            label,
            options,
            help=help,
            key=key,
        )
    return str(st.session_state[key])


def _param_checkbox(
    label: str,
    default: bool,
    *,
    key: str,
    help: str | None = None,
    disabled: bool = False,
) -> bool:
    col_widget, col_reset = st.columns(_PARAM_WIDGET_COLS)
    with col_widget:
        st.checkbox(label, value=default, help=help, disabled=disabled, key=key)
    with col_reset:
        _param_reset_button(
            key,
            default,
            reset_key=f"reset_{key}",
            compact=True,
        )
    return bool(st.session_state[key])


def _param_toggle(
    label: str,
    default: bool,
    *,
    key: str,
    help: str | None = None,
    show_reset: bool = True,
) -> bool:
    if show_reset:
        col_widget, col_reset = st.columns(_PARAM_WIDGET_COLS)
        with col_widget:
            st.toggle(label, value=default, help=help, key=key)
        with col_reset:
            _param_reset_button(
                key,
                default,
                reset_key=f"reset_{key}",
                compact=True,
            )
    else:
        st.toggle(label, value=default, help=help, key=key)
    return bool(st.session_state[key])


def _param_radio(
    label: str,
    options: list[str],
    default_index: int,
    *,
    key: str,
    horizontal: bool = False,
    help: str | None = None,
) -> str:
    default = options[default_index]
    col_widget, col_reset = st.columns(_PARAM_WIDGET_COLS)
    with col_widget:
        st.radio(
            label,
            options,
            index=default_index,
            horizontal=horizontal,
            help=help,
            key=key,
        )
    with col_reset:
        _param_reset_button(
            key,
            default,
            reset_key=f"reset_{key}",
            compact=True,
        )
    return str(st.session_state[key])


def _crop_full_from_box(
    pil_full: Image.Image,
    box: dict,
    scale_x: float,
    scale_y: float,
) -> Image.Image:
    display_w = max(1, int(round(pil_full.width / scale_x)))
    display_h = max(1, int(round(pil_full.height / scale_y)))
    clamped = _clamp_box_to_frame(box, display_w, display_h)
    left = max(0, int(clamped["left"] * scale_x))
    top = max(0, int(clamped["top"] * scale_y))
    right = min(
        pil_full.width,
        int((clamped["left"] + clamped["width"]) * scale_x),
    )
    bottom = min(
        pil_full.height,
        int((clamped["top"] + clamped["height"]) * scale_y),
    )
    if right - left < 2 or bottom - top < 2:
        return pil_full
    return pil_full.crop((left, top, right, bottom))


def _correction_crop_max_side(is_mobile: bool) -> int:
    if is_mobile:
        return CORRECTION_CROP_MAX_SIDE_MOBILE
    return CORRECTION_CROP_MAX_SIDE_DESKTOP


def _correction_crop_max_side(is_mobile: bool) -> int:
    if is_mobile:
        return CORRECTION_CROP_MAX_SIDE_MOBILE
    return CORRECTION_CROP_MAX_SIDE_DESKTOP


def _crop_display_max_side(is_mobile: bool) -> int:
    if is_mobile:
        return CROP_DISPLAY_MAX_SIDE_MOBILE
    return CROP_DISPLAY_MAX_SIDE_DESKTOP


def _auto_crop_raster(pil_full: Image.Image) -> tuple[Image.Image, dict]:
    """Recadrage automatique — sans interaction utilisateur."""
    box = _detect_drawing_box(pil_full)
    left = max(0, int(box["left"]))
    top = max(0, int(box["top"]))
    right = min(pil_full.width, left + int(box["width"]))
    bottom = min(pil_full.height, top + int(box["height"]))
    if right - left < 2 or bottom - top < 2:
        return pil_full, box
    return pil_full.crop((left, top, right, bottom)), box


def _vectorize_settings_from_session(file_key: str) -> VectorizeSettings:
    style_params = _contour_style_params()
    if not st.session_state.get("correction_mode"):
        return VectorizeSettings(
            threshold=config.VECTORIZE_THRESHOLD_DEFAULT,
            use_otsu=True,
            invert=False,
            denoise=style_params.denoise,
            contour_cleanup=style_params.contour_cleanup,
            auto_trim=True,
            min_area_px=80,
        )
    contour_cleanup = int(
        st.session_state.get(
            f"vector_cleanup_{file_key}",
            style_params.contour_cleanup,
        )
    )
    return VectorizeSettings(
        threshold=config.VECTORIZE_THRESHOLD_DEFAULT,
        use_otsu=True,
        invert=False,
        denoise=style_params.denoise,
        contour_cleanup=contour_cleanup,
        auto_trim=True,
        min_area_px=80,
    )


def _process_motif_automatic(is_mobile: bool) -> None:
    """Vectorise le dessin importé — pipeline silencieux."""
    if not st.session_state.get("file_bytes"):
        return
    if not st.session_state.source_type:
        st.session_state.source_type = _infer_source_type_from_name(
            st.session_state.file_name
        )
    file_bytes = st.session_state.file_bytes
    if st.session_state.source_type == "svg":
        _ensure_svg_motif(file_bytes)
        return

    if (
        st.session_state.get("adjust_drawing_open")
        and st.session_state.get("correction_mode")
    ):
        return

    try:
        pil_full = _load_pil_raster(file_bytes, max_side=VECTORIZE_MAX_SIDE)
    except Exception:
        return

    file_key = st.session_state.file_key or "motif"
    if (
        st.session_state.get("correction_mode")
        and st.session_state.get("use_manual_crop")
        and st.session_state.get("vector_crop_box")
    ):
        max_side = int(
            st.session_state.get("vector_crop_max_side")
            or _correction_crop_max_side(is_mobile)
        )
        _, scale_x, scale_y = _display_crop_image(pil_full, max_side)
        cropped_pil = _crop_full_from_box(
            pil_full,
            st.session_state.vector_crop_box,
            scale_x,
            scale_y,
        )
        crop_box = st.session_state.vector_crop_box
    else:
        cropped_pil, crop_box = _auto_crop_raster(pil_full)

    settings = _vectorize_settings_from_session(file_key)
    crop_w, crop_h = cropped_pil.size
    fine_details = bool(st.session_state.get("fine_details", FINE_DETAILS_DEFAULT))
    base_min_area = max(80, int(crop_w * crop_h * 0.001))
    min_area = max(20, base_min_area // 4) if fine_details else base_min_area
    settings = VectorizeSettings(
        threshold=settings.threshold,
        use_otsu=settings.use_otsu,
        invert=settings.invert,
        denoise=settings.denoise,
        contour_cleanup=settings.contour_cleanup,
        auto_trim=False,
        min_area_px=min_area,
    )
    st.session_state.vector_contour_cleanup = settings.contour_cleanup
    settings_fp = _vector_settings_fingerprint(
        file_key, settings, fine_details, crop_box=crop_box
    )
    core_fp = _vector_core_fingerprint(file_key, settings, crop_box=crop_box)

    try:
        result = vectorize_cropped_image(pil_to_bgr(cropped_pil), settings)
    except Exception:
        return

    _sync_raster_motif(result.polygons, crop_box, settings_fp, core_fp=core_fp)


def _full_generation_fingerprint(config_fp: str) -> str:
    motif_fp = st.session_state.get("vector_fingerprint") or (
        st.session_state.get("file_key") or ""
    )
    return f"{motif_fp}:{config_fp}"


def _auto_preview() -> None:
    """Preview 3D en mémoire — ne crée aucun dossier data/orders."""
    if not st.session_state.get("motif_unlocked"):
        return
    if not st.session_state.get("motif_svg_bytes"):
        return
    if not _is_create_tool_selectable_id(
        st.session_state.get("selected_tool_id", config.DEFAULT_TOOL_ID)
    ):
        return

    (
        params,
        width_mm,
        depth,
        solidity,
        stamp_mode,
        relief,
        handle_size,
        fine_details,
        config_fp,
    ) = _build_params_from_session()
    st.session_state.config_fingerprint = config_fp
    full_fp = _full_generation_fingerprint(config_fp)
    if full_fp == st.session_state.get("generated_fingerprint"):
        return

    try:
        summary = generate_preview_tool(
            product_type=st.session_state.product_type,
            svg_bytes=st.session_state.motif_svg_bytes,
            params=params,
            width_mm=width_mm,
            fine_details=fine_details,
            source_type=st.session_state.source_type or "upload",
            file_name=st.session_state.file_name or "motif",
            depth=depth,
            solidity=solidity,
            stamp_mode=stamp_mode,
            relief=relief,
            handle_size=handle_size,
        )
        st.session_state.preview = summary
        st.session_state.preview_mesh = summary.mesh
        st.session_state.preview_info = summary.info
        st.session_state.generated_fingerprint = full_fp
        st.session_state.show_structure = False
        st.session_state.last_gen_error = None
        st.session_state.order_confirmed = False
        st.session_state.order_confirmed = False
        if st.session_state.product_type == "cutter":
            tool_settings = {
                "depth": depth,
                "solidity": solidity,
                "width_mm": width_mm,
            }
        else:
            tool_settings = {
                "stamp_mode": stamp_mode,
                "relief": relief,
                "handle_size": handle_size,
                "width_mm": width_mm,
            }
        try:
            order_dir = persist_draft_order(
                preview=summary,
                svg_bytes=st.session_state.motif_svg_bytes,
                product_type=st.session_state.product_type,
                source_type=st.session_state.source_type or "upload",
                file_name=st.session_state.file_name or "motif",
                fine_details=fine_details,
                tool_settings=tool_settings,
                existing_order_dir=st.session_state.get("saved_order_dir"),
            )
            st.session_state.saved_order_dir = str(order_dir)
        except Exception:
            pass
    except Exception as err:
        st.session_state.last_gen_error = str(err)


def _is_mobile_client() -> bool:
    """Détecte un téléphone/tablette via l'en-tête User-Agent (sans redirection)."""
    try:
        user_agent = (st.context.headers.get("User-Agent") or "").lower()
    except Exception:
        return False
    return any(
        token in user_agent
        for token in ("iphone", "ipad", "ipod", "android", "mobile")
    )


def _pil_for_display(pil: Image.Image, max_side: int = PHOTO_PREVIEW_MAX_SIDE) -> Image.Image:
    """Miniature pour l'aperçu Streamlit sans déborder de l'écran."""
    if max(pil.size) <= max_side:
        return pil
    copy = pil.copy()
    copy.thumbnail((max_side, max_side), Image.Resampling.LANCZOS)
    return copy


def _bgr_for_display(bgr, max_side: int = PHOTO_PREVIEW_MAX_SIDE):
    """Image OpenCV BGR redimensionnée pour l'affichage mobile."""
    pil = Image.fromarray(bgr_to_rgb(bgr))
    return _pil_for_display(pil, max_side)


def _raster_contour_preview_size(
    pil_full: Image.Image,
    preview_w: int,
    preview_h: int,
    *,
    is_mobile: bool,
) -> tuple[int, int]:
    """Même largeur d'affichage que la photo du cropper."""
    max_side = (
        CROP_DISPLAY_MAX_SIDE_MOBILE if is_mobile else CROP_DISPLAY_MAX_SIDE_DESKTOP
    )
    pil_display, _, _ = _display_crop_image(pil_full, max_side)
    display_w = pil_display.width
    display_h = max(
        1,
        int(round(preview_h * (display_w / max(preview_w, 1)))),
    )
    return display_w, display_h


def _preview_polygons_for_session(
    polygons: list[Polygon], cleanup: int
) -> list[Polygon]:
    """Polygones préparés pour l'aperçu (même logique que la génération STL)."""
    product = st.session_state.product_type
    if product == "stamp":
        return prepare_stamp_polygons(
            polygons, _stamp_mode_from_session(), cleanup
        )
    return prepare_polygons_for_product(polygons, product, cleanup)


def _render_svg_shape_preview(svg_bytes: bytes) -> None:
    """Affiche le SVG importé directement dans la section Ajuster le dessin."""
    import base64

    b64 = base64.b64encode(svg_bytes).decode()
    st.markdown(
        f'<div class="cutterlab-svg-preview">'
        f'<img src="data:image/svg+xml;base64,{b64}" />'
        f"</div>",
        unsafe_allow_html=True,
    )


def _render_detected_shape_preview(
    cropped_bgr: np.ndarray,
    polygons: list[Polygon],
    *,
    max_side: int = CORRECTION_SHAPE_PREVIEW_MAX,
) -> None:
    """Aperçu 2D compact de la forme détectée."""
    preview_h, preview_w = cropped_bgr.shape[:2]
    preview_bgr = render_polygons_on_white(preview_h, preview_w, polygons)
    pil = Image.fromarray(bgr_to_rgb(preview_bgr))
    pil.thumbnail((max_side, max_side), Image.Resampling.LANCZOS)
    st.markdown(
        '<span class="cutterlab-shape-preview" aria-hidden="true"></span>',
        unsafe_allow_html=True,
    )
    st.image(pil, width=min(pil.width, max_side))


def _raster_contour_preview_size(
    pil_full: Image.Image,
    preview_w: int,
    preview_h: int,
    *,
    is_mobile: bool,
) -> tuple[int, int]:
    """Même largeur d'affichage que la photo du cropper."""
    max_side = (
        CROP_DISPLAY_MAX_SIDE_MOBILE if is_mobile else CROP_DISPLAY_MAX_SIDE_DESKTOP
    )
    pil_display, _, _ = _display_crop_image(pil_full, max_side)
    display_w = pil_display.width
    display_h = max(
        1,
        int(round(preview_h * (display_w / max(preview_w, 1)))),
    )
    return display_w, display_h


def _preview_polygons_for_session(
    polygons: list[Polygon], cleanup: int
) -> list[Polygon]:
    """Polygones préparés pour l'aperçu (même logique que la génération STL)."""
    product = st.session_state.product_type
    if product == "stamp":
        return prepare_stamp_polygons(
            polygons, _stamp_mode_from_session(), cleanup
        )
    return prepare_polygons_for_product(polygons, product, cleanup)


def _render_svg_shape_preview(svg_bytes: bytes) -> None:
    """Affiche le SVG importé directement dans la section Ajuster le dessin."""
    import base64

    b64 = base64.b64encode(svg_bytes).decode()
    st.markdown(
        f'<div class="cutterlab-svg-preview">'
        f'<img src="data:image/svg+xml;base64,{b64}" />'
        f"</div>",
        unsafe_allow_html=True,
    )


def _render_detected_shape_preview(
    cropped_bgr: np.ndarray,
    polygons: list[Polygon],
    *,
    max_side: int = CORRECTION_SHAPE_PREVIEW_MAX,
) -> None:
    """Aperçu 2D compact de la forme détectée."""
    preview_h, preview_w = cropped_bgr.shape[:2]
    preview_bgr = render_polygons_on_white(preview_h, preview_w, polygons)
    pil = Image.fromarray(bgr_to_rgb(preview_bgr))
    pil.thumbnail((max_side, max_side), Image.Resampling.LANCZOS)
    st.markdown(
        '<span class="cutterlab-shape-preview" aria-hidden="true"></span>',
        unsafe_allow_html=True,
    )
    st.image(pil, width=min(pil.width, max_side))


def _safe_exif_transpose(pil: Image.Image) -> Image.Image:
    try:
        return ImageOps.exif_transpose(pil)
    except Exception:
        return pil


def _normalize_photo_bytes(data: bytes) -> bytes:
    """Valide et normalise une photo mobile (JPEG stable pour la session)."""
    if len(data) < 64:
        raise ValueError("Fichier photo vide ou trop petit.")
    try:
        pil = _safe_exif_transpose(Image.open(BytesIO(data))).convert("RGB")
    except Exception as exc:
        raise ValueError("Impossible de lire la photo.") from exc
    out = BytesIO()
    pil.save(out, format="JPEG", quality=92)
    return out.getvalue()


def _load_pil_raster(file_bytes: bytes, *, max_side: int | None = None) -> Image.Image:
    """Charge une photo raster en corrigeant l'orientation EXIF (appareil mobile)."""
    pil = _safe_exif_transpose(Image.open(BytesIO(file_bytes))).convert("RGB")
    if max_side and max(pil.size) > max_side:
        ratio = max_side / max(pil.size)
        pil = pil.resize(
            (max(1, int(pil.width * ratio)), max(1, int(pil.height * ratio))),
            Image.Resampling.LANCZOS,
        )
    return pil


def _display_crop_image(
    pil_full: Image.Image, max_side: int
) -> tuple[Image.Image, float, float]:
    """Image affichée dans le cropper + facteurs d'échelle vers l'original."""
    width, height = pil_full.size
    if max(width, height) <= max_side:
        return pil_full, 1.0, 1.0
    ratio = max_side / max(width, height)
    display = pil_full.resize(
        (max(1, int(width * ratio)), max(1, int(height * ratio))),
        Image.Resampling.LANCZOS,
    )
    return display, width / display.width, height / display.height


def _clamp_box_to_frame(box: dict, width: int, height: int) -> dict:
    """Garde le cadre entièrement dans l'image."""
    left = max(0, min(int(box["left"]), max(0, width - 1)))
    top = max(0, min(int(box["top"]), max(0, height - 1)))
    box_w = max(16, min(int(box["width"]), width - left))
    box_h = max(16, min(int(box["height"]), height - top))
    return {"left": left, "top": top, "width": box_w, "height": box_h}


def _default_centered_box(img: Image.Image, *, coverage: float = 0.55) -> dict:
    """Cadre centré par défaut (~55 % de l'image) si la détection échoue."""
    width, height = img.width, img.height
    box_w = max(32, int(width * coverage))
    box_h = max(32, int(height * coverage))
    return _clamp_box_to_frame(
        {
            "left": (width - box_w) // 2,
            "top": (height - box_h) // 2,
            "width": box_w,
            "height": box_h,
        },
        width,
        height,
    )


def _bounds_from_mask(mask: np.ndarray, padding_pct: float = 8.0) -> dict | None:
    """Boîte englobante d'un masque booléen, avec marge en %."""
    if not np.any(mask):
        return None
    ys, xs = np.where(mask)
    x0, x1 = int(xs.min()), int(xs.max())
    y0, y1 = int(ys.min()), int(ys.max())
    height, width = mask.shape
    pad_x = max(10, int((x1 - x0) * padding_pct / 100.0))
    pad_y = max(10, int((y1 - y0) * padding_pct / 100.0))
    x0 = max(0, x0 - pad_x)
    y0 = max(0, y0 - pad_y)
    x1 = min(width - 1, x1 + pad_x)
    y1 = min(height - 1, y1 + pad_y)
    box_w = x1 - x0
    box_h = y1 - y0
    if box_w < 16 or box_h < 16:
        return None
    return _clamp_box_to_frame(
        {"left": x0, "top": y0, "width": box_w, "height": box_h},
        width,
        height,
    )


def _trim_bounding_box(bgr: np.ndarray, *, white_threshold: int | None = None) -> dict | None:
    """Boîte englobante du dessin (pixels sombres), sans recadrer l'image."""
    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    if white_threshold is None:
        white_threshold = adaptive_white_threshold(gray)
    mask = gray < white_threshold
    return _bounds_from_mask(mask, padding_pct=10.0)


def _box_coverage(box: dict, img_area: int) -> float:
    return (box["width"] * box["height"]) / img_area


def _pick_best_box(candidates: list[dict], img_area: int) -> dict | None:
    """Choisit la meilleure boîte — évite les micro-zones parasites."""
    valid: list[tuple[float, dict]] = []
    for box in candidates:
        if box is None:
            continue
        coverage = _box_coverage(box, img_area)
        if 0.05 <= coverage <= 0.92:
            valid.append((coverage, box))
    if not valid:
        return None

    def _box_score(coverage: float) -> float:
        if coverage < 0.08:
            return coverage - 1.0
        ideal = 0.38
        return -abs(coverage - ideal)

    valid.sort(key=lambda item: _box_score(item[0]), reverse=True)
    return valid[0][1]


def _union_contour_box(
    contours: list[np.ndarray], width: int, height: int
) -> dict | None:
    """Boîte englobante de tous les contours détectés."""
    if not contours:
        return None
    xs = np.hstack([c.reshape(-1, 2)[:, 0] for c in contours])
    ys = np.hstack([c.reshape(-1, 2)[:, 1] for c in contours])
    bw = int(xs.max() - xs.min())
    bh = int(ys.max() - ys.min())
    pad = max(12, int(max(bw, bh) * 0.10))
    return _clamp_box_to_frame(
        {
            "left": int(xs.min()) - pad,
            "top": int(ys.min()) - pad,
            "width": bw + 2 * pad,
            "height": bh + 2 * pad,
        },
        width,
        height,
    )


def _contour_bounding_box(
    bgr: np.ndarray,
    *,
    denoise: int = 0,
) -> dict | None:
    """Boîte autour de tous les éléments du dessin détectés."""
    height, width = bgr.shape[:2]
    img_area = width * height
    min_area = max(60, int(img_area * 0.0008))
    binary, _ = preprocess_image_auto(
        bgr, denoise=denoise, min_area_px=min_area
    )
    contours = extract_all_drawing_contours_from_binary(binary, min_area, 8)
    if not contours:
        return None
    box = _union_contour_box(contours, width, height)
    if box is None:
        return None
    coverage = _box_coverage(box, img_area)
    if 0.03 <= coverage <= 0.92:
        return box
    return None


def _detect_drawing_box(img: Image.Image, aspect_ratio=None) -> dict:
    """
    Pré-positionne le cadre sur le dessin (analyse en pleine résolution).
    """
    del aspect_ratio
    bgr = pil_to_bgr(img)
    height, width = bgr.shape[:2]
    img_area = width * height

    detection = detect_crop_box_with_fallback(bgr)
    if detection.box is not None and is_plausible_crop_box(
        detection.box, width, height
    ):
        return detection.box

    candidates = [
        _contour_bounding_box(bgr, denoise=0),
        _contour_bounding_box(bgr, denoise=1),
        _trim_bounding_box(bgr),
        _trim_bounding_box(bgr, white_threshold=235),
    ]
    best = _pick_best_box(candidates, img_area)
    if best is not None and is_plausible_crop_box(best, width, height):
        return best

    return _default_centered_box(img, coverage=0.72)


def _scale_box_to_display(
    box: dict,
    scale_x: float,
    scale_y: float,
    display_w: int,
    display_h: int,
) -> dict:
    return _clamp_box_to_frame(
        {
            "left": int(box["left"] / scale_x),
            "top": int(box["top"] / scale_y),
            "width": int(box["width"] / scale_x),
            "height": int(box["height"] / scale_y),
        },
        display_w,
        display_h,
    )


def _fixed_box_algorithm(box: dict):
    def _algo(img: Image.Image, aspect_ratio=None) -> dict:
        del aspect_ratio
        return _clamp_box_to_frame(box, img.width, img.height)

    return _algo


def _default_denoise(source_type: str | None, is_mobile: bool) -> int:
    """Valeur par défaut du débruitage (photos mobile et desktop)."""
    del source_type, is_mobile
    return config.VECTORIZE_DENOISE_DEFAULT


def _crop_full_from_box(
    pil_full: Image.Image,
    box: dict,
    scale_x: float,
    scale_y: float,
) -> Image.Image:
    display_w = max(1, int(round(pil_full.width / scale_x)))
    display_h = max(1, int(round(pil_full.height / scale_y)))
    clamped = _clamp_box_to_frame(box, display_w, display_h)
    left = max(0, int(clamped["left"] * scale_x))
    top = max(0, int(clamped["top"] * scale_y))
    right = min(
        pil_full.width,
        int((clamped["left"] + clamped["width"]) * scale_x),
    )
    bottom = min(
        pil_full.height,
        int((clamped["top"] + clamped["height"]) * scale_y),
    )
    if right - left < 2 or bottom - top < 2:
        return pil_full
    return pil_full.crop((left, top, right, bottom))


def _crop_display_max_side(is_mobile: bool) -> int:
    if is_mobile:
        return CROP_DISPLAY_MAX_SIDE_MOBILE
    return CROP_DISPLAY_MAX_SIDE_DESKTOP


def _visual_crop(
    pil_full: Image.Image,
    session_key: str,
    *,
    max_side: int,
) -> tuple[Image.Image, dict]:
    """Recadrage visuel (cadre vert) — retourne l'image recadrée et la boîte de crop."""
    pil_display, scale_x, scale_y = _display_crop_image(pil_full, max_side)
    full_box = _detect_drawing_box(pil_full)
    display_box = _scale_box_to_display(
        full_box,
        scale_x,
        scale_y,
        pil_display.width,
        pil_display.height,
    )
    st.markdown(
        '<span class="cutterlab-crop-focus" aria-hidden="true"></span>',
        unsafe_allow_html=True,
    )
    crop_result = st_cropper(
        pil_display,
        realtime_update=True,
        aspect_ratio=None,
        box_color="#00C853",
        return_type="both",
        box_algorithm=_fixed_box_algorithm(display_box),
        should_resize_image=False,
        key=f"crop_{session_key}",
    )
    st.markdown("</div>", unsafe_allow_html=True)
    if isinstance(crop_result, tuple):
        _, crop_box = crop_result
    else:
        crop_box = display_box
    st.session_state.vector_crop_max_side = max_side
    return _crop_full_from_box(pil_full, crop_box, scale_x, scale_y), crop_box


def _is_mobile_client() -> bool:
    """Détecte un téléphone/tablette via l'en-tête User-Agent (sans redirection)."""
    try:
        user_agent = (st.context.headers.get("User-Agent") or "").lower()
    except Exception:
        return False
    return any(
        token in user_agent
        for token in ("iphone", "ipad", "ipod", "android", "mobile")
    )


def _pil_for_display(pil: Image.Image, max_side: int = PHOTO_PREVIEW_MAX_SIDE) -> Image.Image:
    """Miniature pour l'aperçu Streamlit sans déborder de l'écran."""
    if max(pil.size) <= max_side:
        return pil
    copy = pil.copy()
    copy.thumbnail((max_side, max_side), Image.Resampling.LANCZOS)
    return copy


def _bgr_for_display(bgr, max_side: int = PHOTO_PREVIEW_MAX_SIDE):
    """Image OpenCV BGR redimensionnée pour l'affichage mobile."""
    pil = Image.fromarray(bgr_to_rgb(bgr))
    return _pil_for_display(pil, max_side)


def detect_uploaded_file_type(uploaded_file) -> str:
    """
    Détecte le type de fichier uploadé.
    Retourne : "svg", "image" ou "unknown".
    """
    name = (uploaded_file.name or "").lower()
    mime = (getattr(uploaded_file, "type", None) or "").lower()

    if name.endswith(".svg") or mime == "image/svg+xml":
        return "svg"

    if name.endswith((".png", ".jpg", ".jpeg")) or mime in (
        "image/png",
        "image/jpeg",
        "image/jpg",
    ):
        return "image"

    return "unknown"


def _is_raster_source(source_type: str | None) -> bool:
    """Image fichier ou photo caméra — même pipeline raster."""
    return source_type in ("image", "camera")


def _is_raster_source(source_type: str | None) -> bool:
    """Image fichier ou photo caméra — même pipeline raster."""
    return source_type in ("image", "camera")


def _infer_source_type_from_name(file_name: str | None) -> str | None:
    """Secours si source_type absent (session ancienne)."""
    if not file_name:
        return None
    name = file_name.lower()
    if name.endswith(".svg"):
        return "svg"
    if name.endswith((".png", ".jpg", ".jpeg")):
        return "image"
    return None


def detect_uploaded_file_type(uploaded_file) -> str:
    """
    Détecte le type de fichier uploadé.
    Retourne : "svg", "image" ou "unknown".
    """
    name = (uploaded_file.name or "").lower()
    mime = (getattr(uploaded_file, "type", None) or "").lower()

    if name.endswith(".svg") or mime == "image/svg+xml":
        return "svg"

    if name.endswith((".png", ".jpg", ".jpeg")) or mime in (
        "image/png",
        "image/jpeg",
        "image/jpg",
    ):
        return "image"

    return "unknown"


def _infer_source_type_from_name(file_name: str | None) -> str | None:
    """Secours si source_type absent (session ancienne)."""
    if not file_name:
        return None
    name = file_name.lower()
    if name.endswith(".svg"):
        return "svg"
    if name.endswith((".png", ".jpg", ".jpeg")):
        return "image"
    return None


def _svg_preview_html(svg_bytes: bytes) -> str:
    encoded = base64.b64encode(svg_bytes).decode("ascii")
    return (
        '<div style="text-align:center;background:#fafafa;padding:12px;'
        'border-radius:8px;margin:8px 0;">'
        f'<img src="data:image/svg+xml;base64,{encoded}" '
        'style="max-width:100%;max-height:280px;" alt="Motif"/>'
        "</div>"
    )


def _contour_style_params() -> ContourStyle:
    style = st.session_state.get("contour_style", "default")
    if style == "simple":
        return CONTOUR_STYLE_SIMPLE
    if style == "detailed":
        return CONTOUR_STYLE_DETAILED
    return CONTOUR_STYLE_DEFAULT


def _load_example_file(path: Path, display_name: str) -> None:
    data = path.read_bytes()
    suffix = path.suffix.lower()
    if suffix == ".svg":
        source = "svg"
    else:
        source = "image"
        if suffix in (".jpg", ".jpeg"):
            try:
                data = _normalize_photo_bytes(data)
            except ValueError:
                pass
    st.session_state.file_key = f"example_{path.stem}"
    st.session_state.file_name = display_name
    st.session_state.file_bytes = data
    st.session_state.source_type = source
    st.session_state.pop("main_file_uploader", None)
    _reset_all()


def _inject_mobile_styles() -> None:
    """CSS global — centralisé dans ui_theme."""
    import importlib
    import ui_theme as _ui_theme

    importlib.reload(_ui_theme)
    st.markdown(
        "<style>\n"
        + _ui_theme.theme_css()
        + _ui_theme.modern_shell_css()
        + "\n</style>",
        unsafe_allow_html=True,
    )


def _render_footer() -> None:
    """Pied de page discret — feedback & crédit, ancré en bas du viewport."""
    subject = urllib.parse.quote("Avis Cutterlab")
    feedback_mail = f"mailto:{config.FEEDBACK_EMAIL}?subject={subject}"
    st.markdown(
        f'<footer class="cl-footer">'
        f'<a href="{feedback_mail}">Un bug, une idée&nbsp;?</a>'
        f'<span class="cl-footer-dot">·</span>'
        f"<span>{config.APP_TITLE} — outils sur mesure pour la terre</span>"
        f"</footer>",
        unsafe_allow_html=True,
    )
    components.html(
        """
<script>
(function () {
  const doc = window.parent.document;
  function pinFooter() {
    const footer = doc.querySelector("footer.cl-footer");
    if (!footer) return;
    footer.style.zIndex = "1000";
    footer.style.position = "fixed";
    if (footer.parentElement !== doc.body) {
      doc.body.appendChild(footer);
    }
  }
  pinFooter();
  new doc.defaultView.MutationObserver(pinFooter).observe(doc.body, {
    childList: true,
    subtree: true,
  });
})();
</script>
        """,
        height=0,
    )


def _apply_tool_selection(selected_id: str) -> None:
    """Met à jour l'outil choisi et invalide la génération si besoin."""
    if not _is_create_tool_selectable_id(selected_id):
        return
    if st.session_state.get("selected_tool_id") == selected_id:
        return
    previous = get_tool_by_id(st.session_state.selected_tool_id)
    st.session_state.selected_tool_id = selected_id
    tool = get_tool_by_id(selected_id)
    if tool and tool.product_type:
        st.session_state.product_type = tool.product_type
    if (
        previous
        and tool
        and previous.product_type != tool.product_type
        and st.session_state.get("vector_polygons_wkt")
    ):
        _sync_motif_svg_from_polygons()
    _clear_generation()




def _tool_card_html(tool_option: ToolOption, *, selected: bool, soon: bool) -> str:
    classes = ["cutterlab-tool-card"]
    if selected:
        classes.append("is-selected")
    if soon:
        classes.append("is-soon")
    badge = '<span class="cutterlab-tool-badge">Bientôt</span>' if soon else ""
    return (
        f'<div class="{" ".join(classes)}">'
        f'<div class="cutterlab-tool-icon">{tool_option.icon}</div>'
        f'<p class="cutterlab-tool-title">{tool_option.label}</p>'
        f'<p class="cutterlab-tool-desc">{tool_option.short_description}</p>'
        f"{badge}</div>"
    )


def _handle_file_upload(uploaded) -> None:
    if uploaded is None:
        return
    data = uploaded.getvalue()
    if len(data) < 64:
        return
    detected = detect_uploaded_file_type(uploaded)
    if detected == "unknown":
        return
    if detected == "image":
        try:
            data = _normalize_photo_bytes(data)
        except ValueError:
            return
        key = f"{uploaded.name}_{hashlib.md5(data).hexdigest()}"
    else:
        key = f"{uploaded.name}_{len(data)}"
    if key == st.session_state.file_key:
        return
    st.session_state.file_key = key
    st.session_state.file_name = uploaded.name
    st.session_state.file_bytes = data
    st.session_state.source_type = detected
    _reset_all()
    st.rerun()


def _import_photo_hint_html(*, compact: bool = False) -> str:
    items = "".join(f"<li>{item}</li>" for item in IMPORT_PHOTO_HINT_ITEMS)
    if compact:
        return (
            '<div class="cl-stage-upload-foot">'
            '<details class="cl-stage-upload-tips">'
            '<summary>Conseils pour une photo de dessin</summary>'
            f'<ul class="cutterlab-import-hint-list">{items}</ul>'
            "</details>"
            "</div>"
        )
    return (
        '<div class="cutterlab-import-hint">'
        f'<p class="cutterlab-import-hint-title">{IMPORT_PHOTO_HINT_TITLE}</p>'
        f"<ul class=\"cutterlab-import-hint-list\">{items}</ul>"
        f'<p class="cutterlab-import-formats">{IMPORT_FILE_FORMATS}</p>'
        "</div>"
    )


def _stage_upload_lead() -> str:
    """Sous-titre contextualisé selon l'outil en cours de création."""
    tool = get_tool_by_id(st.session_state.get("selected_tool_id", config.DEFAULT_TOOL_ID))
    tool_label = html.escape((tool.label if tool else "outil").lower())
    return f"Votre {tool_label} apparaîtra ici."


def _preview_status_message(
    phase: str, *, for_html: bool = False
) -> str:
    """Message d'état preview — preparing | generating | ready."""
    texts = {
        "preparing": PREVIEW_STATUS_PREPARING,
        "generating": PREVIEW_STATUS_GENERATING,
        "ready": PREVIEW_STATUS_READY,
    }
    text = texts.get(phase, PREVIEW_STATUS_GENERATING)
    return html.escape(text) if for_html else text


def _preparation_message(*, for_html: bool = False) -> str:
    """Message de chargement pendant la génération 3D."""
    return _preview_status_message("generating", for_html=for_html)


def _preview_loading_phase() -> str:
    """Phase affichée dans la scène pendant l'attente de l'aperçu."""
    if st.session_state.get("motif_unlocked") and not st.session_state.get(
        "motif_svg_bytes"
    ):
        return "preparing"
    return "generating"


def _render_stage_loading() -> None:
    """État intermédiaire pendant la génération de la preview."""
    phase = _preview_loading_phase()
    st.markdown(
        '<div class="cutterlab-stage-loading" role="status">'
        '<span class="cutterlab-stage-loading-spinner" aria-hidden="true"></span>'
        f'<p class="cutterlab-stage-hint">'
        f"{_preview_status_message(phase, for_html=True)}</p>"
        "</div>",
        unsafe_allow_html=True,
    )


def _preparation_message(*, for_html: bool = False) -> str:
    """Message de chargement contextualisé selon l'outil."""
    tool = get_tool_by_id(st.session_state.get("selected_tool_id", config.DEFAULT_TOOL_ID))
    label = (tool.label if tool else "outil").lower()
    text = f"Préparation de votre {label}…"
    return html.escape(text) if for_html else text


def _render_stage_loading() -> None:
    """État intermédiaire pendant la génération de la preview."""
    st.markdown(
        '<div class="cutterlab-stage-loading" role="status">'
        '<span class="cutterlab-stage-loading-spinner" aria-hidden="true"></span>'
        f'<p class="cutterlab-stage-hint">{_preparation_message(for_html=True)}</p>'
        "</div>",
        unsafe_allow_html=True,
    )


def _render_stage_upload() -> None:
    """Import du dessin — carte unique centrée dans la scène."""
    with st.container(border=False):
        st.markdown(
            '<span class="sa-stage-upload" aria-hidden="true"></span>',
            unsafe_allow_html=True,
        )
        st.markdown(
            '<div class="cl-stage-upload-head">'
            '<p class="cl-stage-upload-title">Importez votre dessin</p>'
            f'<p class="cl-stage-upload-lead">{_stage_upload_lead()}</p>'
            f'<p class="cl-stage-upload-formats">{IMPORT_FILE_FORMATS}</p>'
            "</div>",
            unsafe_allow_html=True,
        )
        uploaded = st.file_uploader(
            "Importer un dessin",
            type=["svg", "png", "jpg", "jpeg"],
            label_visibility="collapsed",
            help=HELP_IMPORT_FILE,
            key="main_file_uploader",
        )
        st.markdown(_import_photo_hint_html(compact=True), unsafe_allow_html=True)
    _handle_file_upload(uploaded)


def _render_fine_details_toggle(*, compact: bool = False) -> bool:
    """Toggle « Petits détails » — ligne dédiée dans le panneau bas."""
    del compact
    return _param_toggle(
        LABEL_FINE_DETAILS,
        FINE_DETAILS_DEFAULT,
        key="fine_details",
        help=HELP_FINE_DETAILS,
        show_reset=False,
    )


def _render_quick_settings(*, compact: bool = False, stacked: bool = False) -> None:
    if st.session_state.product_type == "cutter":
        _sync_mvp_solidity_session()
    if stacked:
        st.markdown(
            '<span class="cutterlab-panel-settings-stacked" aria-hidden="true"></span>',
            unsafe_allow_html=True,
        )
    if st.session_state.product_type == "cutter":
        if stacked:
            _param_size_input(
                LABEL_SIZE,
                config.CUTTER_WIDTH_MIN,
                config.CUTTER_WIDTH_MAX,
                config.CUTTER_WIDTH_DEFAULT,
                1.0,
                key="cutter_width_mm",
                help=_help_size(),
            )
            _param_selectbox(
                LABEL_CUT_DEPTH,
                CUT_DEPTH_OPTIONS,
                DEFAULT_DEPTH_INDEX,
                key="cutter_depth_ui",
                help=HELP_CUT_DEPTH,
                show_reset=False,
            )
            _render_cutter_resistance_select(show_reset=False)
            _render_fine_details_toggle(compact=False)
            return
        if config.MVP_MODE:
            c1, c2 = st.columns(2, gap="small")
            with c1:
                _param_size_input(
                    LABEL_SIZE,
                    config.CUTTER_WIDTH_MIN,
                    config.CUTTER_WIDTH_MAX,
                    config.CUTTER_WIDTH_DEFAULT,
                    1.0,
                    key="cutter_width_mm",
                    help=_help_size(),
                )
            with c2:
                _param_selectbox(
                    LABEL_CUT_DEPTH,
                    CUT_DEPTH_OPTIONS,
                    DEFAULT_DEPTH_INDEX,
                    key="cutter_depth_ui",
                    help=HELP_CUT_DEPTH,
                    show_reset=False,
                )
            _render_fine_details_toggle(compact=False)
            return
        if _cutter_solidity_ui_enabled():
            c1, c2, c3 = st.columns(3, gap="small")
            with c1:
                _param_size_input(
                    LABEL_SIZE,
                    config.CUTTER_WIDTH_MIN,
                    config.CUTTER_WIDTH_MAX,
                    config.CUTTER_WIDTH_DEFAULT,
                    1.0,
                    key="cutter_width_mm",
                    help=_help_size(),
                )
            with c2:
                _param_selectbox(
                    LABEL_CUT_DEPTH,
                    CUT_DEPTH_OPTIONS,
                    DEFAULT_DEPTH_INDEX,
                    key="cutter_depth_ui",
                    help=HELP_CUT_DEPTH,
                    show_reset=False,
                )
            with c3:
                _render_cutter_resistance_select(show_reset=False)
            if compact:
                _render_fine_details_toggle(compact=True)
            return
    else:
        _sync_mvp_stamp_handle_session()
        stamp_type_options = list(STAMP_TYPE_OPTIONS.keys())
        if stacked:
            _param_size_input(
                LABEL_SIZE,
                config.STAMP_WIDTH_MIN,
                config.STAMP_WIDTH_MAX,
                config.STAMP_WIDTH_DEFAULT,
                1.0,
                key="stamp_width_mm",
                help=_help_size(),
            )
            _param_selectbox(
                LABEL_STAMP_TYPE,
                stamp_type_options,
                0,
                key="stamp_type",
                help=HELP_STAMP_TYPE,
                show_reset=False,
            )
            _param_selectbox(
                LABEL_STAMP_RELIEF,
                RELIEF_OPTIONS,
                DEFAULT_RELIEF_INDEX,
                key="stamp_relief",
                help=HELP_STAMP_RELIEF,
                show_reset=False,
            )
            _render_stamp_handle_select(show_reset=False)
            _render_fine_details_toggle(compact=False)
            return
        if compact:
            r1c1, r1c2 = st.columns(2, gap="small")
        elif config.MVP_MODE:
            c1, c2, c3 = st.columns(3, gap="small")
            r1c1, r1c2 = c1, c2
        else:
            c1, c2, c3, c4 = st.columns(4)
            r1c1, r1c2 = c1, c2
        with r1c1:
            _param_size_input(
                LABEL_SIZE,
                config.STAMP_WIDTH_MIN,
                config.STAMP_WIDTH_MAX,
                config.STAMP_WIDTH_DEFAULT,
                1.0,
                key="stamp_width_mm",
                help=_help_size(),
            )
        with r1c2:
            _param_selectbox(
                LABEL_STAMP_TYPE,
                stamp_type_options,
                0,
                key="stamp_type",
                help=HELP_STAMP_TYPE,
                show_reset=False,
            )
        if compact:
            if config.MVP_MODE:
                _param_selectbox(
                    LABEL_STAMP_RELIEF,
                    RELIEF_OPTIONS,
                    DEFAULT_RELIEF_INDEX,
                    key="stamp_relief",
                    help=HELP_STAMP_RELIEF,
                    show_reset=False,
                )
            elif _stamp_handle_ui_enabled():
                r2c1, r2c2 = st.columns(2, gap="small")
                with r2c1:
                    _param_selectbox(
                        LABEL_STAMP_RELIEF,
                        RELIEF_OPTIONS,
                        DEFAULT_RELIEF_INDEX,
                        key="stamp_relief",
                        help=HELP_STAMP_RELIEF,
                        show_reset=False,
                    )
                with r2c2:
                    _render_stamp_handle_select(show_reset=False)
            _render_fine_details_toggle(compact=False)
            return
        if config.MVP_MODE:
            with c3:
                _param_selectbox(
                    LABEL_STAMP_RELIEF,
                    RELIEF_OPTIONS,
                    DEFAULT_RELIEF_INDEX,
                    key="stamp_relief",
                    help=HELP_STAMP_RELIEF,
                    show_reset=False,
                )
        elif _stamp_handle_ui_enabled():
            r2c1, r2c2 = c3, c4
            with r2c1:
                _param_selectbox(
                    LABEL_STAMP_RELIEF,
                    RELIEF_OPTIONS,
                    DEFAULT_RELIEF_INDEX,
                    key="stamp_relief",
                    help=HELP_STAMP_RELIEF,
                    show_reset=False,
                )
            with r2c2:
                _render_stamp_handle_select(show_reset=False)

    _render_fine_details_toggle()


def _open_adjust_drawing() -> None:
    st.session_state.adjust_drawing_open = True
    st.session_state.correction_mode = True
    st.session_state.use_manual_crop = True


def _validate_contour() -> None:
    """Confirme le contour détecté — débloque preview et personnalisation."""
    if not st.session_state.get("contour_ready"):
        return
    st.session_state.motif_unlocked = True


def _close_adjust_drawing() -> None:
    st.session_state.adjust_drawing_open = False
    st.session_state.correction_mode = False
    st.session_state.use_manual_crop = False
    st.session_state.pop("vector_crop_box", None)
    st.session_state.pop("vector_crop_max_side", None)
    st.session_state.pop("vector_crop_max_side", None)


def _render_adjust_drawing_header(*, show_close: bool) -> None:
    header_col, close_col = st.columns([5, 1])
    with header_col:
        st.markdown(
            f'<p class="cutterlab-section-heading">{LABEL_ADJUST_DRAWING}</p>',
            unsafe_allow_html=True,
        )
    if show_close:
        with close_col:
            st.button(
                "Fermer",
                key="close_adjust_drawing",
                use_container_width=True,
                on_click=_close_adjust_drawing,
            )


def _render_adjust_drawing_prompt(*, key: str = "open_adjust_drawing") -> None:
    st.markdown(
        '<span class="cutterlab-adjust-prompt" aria-hidden="true"></span>',
        unsafe_allow_html=True,
    )
    st.button(
        LABEL_ADJUST_DRAWING_PROMPT,
        key=key,
        type="secondary",
        use_container_width=True,
        on_click=_open_adjust_drawing,
    )


def _contour_stage_preview_data() -> tuple[np.ndarray, list[Polygon]] | None:
    """Image recadrée + polygones pour l'aperçu contour en scène."""
    polygons = _get_stored_polygons()
    if not polygons or not st.session_state.get("file_bytes"):
        return None
    cleanup = int(st.session_state.get("vector_contour_cleanup", 0))
    display_polys = _preview_polygons_for_session(polygons, cleanup) or polygons
    if not display_polys:
        return None
    try:
        pil_full = _load_pil_raster(
            st.session_state.file_bytes, max_side=VECTORIZE_MAX_SIDE
        )
    except Exception:
        return None
    crop_box = st.session_state.get("vector_crop_box")
    if not crop_box:
        cropped_pil, _ = _auto_crop_raster(pil_full)
    else:
        max_side = st.session_state.get("vector_crop_max_side")
        if max_side:
            _, scale_x, scale_y = _display_crop_image(pil_full, int(max_side))
            cropped_pil = _crop_full_from_box(
                pil_full, crop_box, scale_x, scale_y
            )
        else:
            left = int(crop_box["left"])
            top = int(crop_box["top"])
            cropped_pil = pil_full.crop(
                (
                    left,
                    top,
                    left + int(crop_box["width"]),
                    top + int(crop_box["height"]),
                )
            )
    return pil_to_bgr(cropped_pil), display_polys


def _render_stage_adjust_cta(*, primary: bool = False) -> None:
    st.markdown(
        '<span class="cutterlab-stage-adjust-cta" aria-hidden="true"></span>',
        unsafe_allow_html=True,
    )
    st.button(
        LABEL_ADJUST_DRAWING,
        key="open_adjust_drawing",
        type="primary" if primary else "secondary",
        use_container_width=True,
        on_click=_open_adjust_drawing,
    )


def _render_stage_shape_detection_issue() -> None:
    """Photo sans contour — message dans la scène + CTA ajuster."""
    st.markdown(
        '<div class="cl-stage-shape-issue">'
        '<p class="cl-stage-shape-issue-title">Forme non détectée</p>'
        f'<p class="cl-stage-shape-issue-lead">{html.escape(CORRECTION_HINT)}</p>'
        "</div>",
        unsafe_allow_html=True,
    )
    _render_stage_adjust_cta(primary=True)


def _render_stage_contour_validation(
    is_mobile: bool, *, compact: bool = False
) -> None:
    """Contour détecté — aperçu + validation avant preview 3D."""
    lead = CONTOUR_DETECTED_ADJUST_LEAD if compact else CONTOUR_DETECTED_LEAD
    st.markdown(
        '<div class="cl-stage-contour-validation">'
        f'<p class="cl-stage-contour-validation-title">'
        f"{html.escape(CONTOUR_DETECTED_TITLE)}</p>"
        f'<p class="cl-stage-contour-validation-lead">'
        f"{html.escape(lead)}</p>"
        "</div>",
        unsafe_allow_html=True,
    )
    if compact:
        return
    preview_data = _contour_stage_preview_data()
    if preview_data:
        cropped_bgr, display_polys = preview_data
        preview_max = (
            CROP_DISPLAY_MAX_SIDE_MOBILE if is_mobile else CROP_DISPLAY_MAX_SIDE_DESKTOP
        )
        st.markdown(
            '<span class="cl-stage-contour-preview" aria-hidden="true"></span>',
            unsafe_allow_html=True,
        )
        _render_detected_shape_preview(
            cropped_bgr, display_polys, max_side=min(preview_max, 320)
        )
    st.markdown(
        '<span class="cl-stage-contour-validation-actions" aria-hidden="true"></span>',
        unsafe_allow_html=True,
    )
    if is_mobile:
        st.button(
            CTA_VALIDATE_CONTOUR,
            key="validate_contour",
            type="primary",
            use_container_width=True,
            on_click=_validate_contour,
        )
        st.button(
            LABEL_ADJUST_DRAWING,
            key="adjust_contour_before_validate",
            type="secondary",
            use_container_width=True,
            on_click=_open_adjust_drawing,
        )
    else:
        validate_col, adjust_col = st.columns(2, gap="medium")
        with validate_col:
            st.button(
                CTA_VALIDATE_CONTOUR,
                key="validate_contour",
                type="primary",
                use_container_width=True,
                on_click=_validate_contour,
            )
        with adjust_col:
            st.button(
                LABEL_ADJUST_DRAWING,
                key="adjust_contour_before_validate",
                type="secondary",
                use_container_width=True,
                on_click=_open_adjust_drawing,
            )


def _render_stage_generation_issue() -> None:
    """Erreur de génération — message clair + ajuster si photo."""
    err = str(st.session_state.get("last_gen_error") or "Erreur inconnue.")
    st.markdown(
        '<div class="cl-stage-shape-issue cl-stage-shape-issue--error">'
        '<p class="cl-stage-shape-issue-title">Impossible de préparer l&apos;outil</p>'
        f'<p class="cl-stage-shape-issue-lead">{html.escape(err)}</p>'
        "</div>",
        unsafe_allow_html=True,
    )
    if st.session_state.get("source_type") != "svg":
        _render_stage_adjust_cta(primary=True)


def _render_stage_preview_controls(is_mobile: bool) -> None:
    """Toggle vue interne + recadrage — sous la preview 3D."""
    if not _get_preview():
        return

    is_photo = st.session_state.get("source_type") != "svg"
    st.markdown(
        '<span class="cutterlab-stage-preview-controls" aria-hidden="true"></span>',
        unsafe_allow_html=True,
    )

    if st.session_state.get("adjust_drawing_open"):
        _render_structure_toggle()
        if is_photo:
            st.button(
                "Fermer l'ajustement",
                key="close_stage_adjust_drawing",
                type="secondary",
                use_container_width=True,
                on_click=_close_adjust_drawing,
            )
        return

    if is_mobile or not is_photo:
        _render_structure_toggle()
        if is_photo:
            _render_adjust_drawing_prompt(key="open_stage_adjust_drawing")
        return

    col_view, col_adjust = st.columns(2, gap="medium")
    with col_view:
        _render_structure_toggle()
    with col_adjust:
        _render_adjust_drawing_prompt(key="open_stage_adjust_drawing")


def _render_adjust_drawing_drawer(is_mobile: bool) -> None:
    """Recadrage et détection — tiroir entre la scène et le dock bas."""
    if not _has_uploaded_motif():
        return
    if not st.session_state.get("adjust_drawing_open"):
        return
    with st.container(border=True):
        st.markdown(
            '<span class="cutterlab-adjust-drawer" aria-hidden="true"></span>',
            unsafe_allow_html=True,
        )
        _render_adjust_drawing_header(show_close=True)
        _render_advanced_settings(is_mobile)


def _render_advanced_settings(is_mobile: bool) -> None:
    """Recadrage et réglages de détection — panneau gauche."""
    if st.session_state.get("source_type") == "svg":
        svg_bytes = st.session_state.get("motif_svg_bytes") or st.session_state.get(
            "file_bytes"
        )
        if svg_bytes:
            st.caption("Forme détectée")
            _render_svg_shape_preview(svg_bytes)
        return

    _render_mvp_order_funnel_lead()
    st.markdown(
        '<span class="cutterlab-advanced-panel" aria-hidden="true"></span>'
        '<span class="cutterlab-correction-layout" aria-hidden="true"></span>',
        unsafe_allow_html=True,
    )
    _render_correction_controls(is_mobile)


def _render_correction_controls(is_mobile: bool) -> None:
    if st.session_state.source_type != "svg":
        try:
            pil_full = _load_pil_raster(
                st.session_state.file_bytes, max_side=VECTORIZE_MAX_SIDE
            )
        except Exception:
            pil_full = None
        if pil_full is None:
            return

        crop_key = st.session_state.file_key or "motif"
        vector_key = crop_key
        style_params = _contour_style_params()

        cleanup_key = f"vector_cleanup_{vector_key}"
        contour_cleanup = int(
            st.session_state.get(cleanup_key, style_params.contour_cleanup)
        )

        _fine = bool(st.session_state.get("fine_details", FINE_DETAILS_DEFAULT))

        shape_max = (
            CORRECTION_SHAPE_PREVIEW_MAX
            if is_mobile
            else _correction_crop_max_side(is_mobile)
        )

        def _render_shape_preview(cropped_pil: Image.Image, crop_box: dict) -> bool:
            _base_area = max(
                80, int(cropped_pil.size[0] * cropped_pil.size[1] * 0.001)
            )
            settings = VectorizeSettings(
                threshold=config.VECTORIZE_THRESHOLD_DEFAULT,
                use_otsu=True,
                invert=False,
                denoise=style_params.denoise,
                contour_cleanup=contour_cleanup,
                auto_trim=False,
                min_area_px=max(20, _base_area // 4) if _fine else _base_area,
            )
            settings_fp = _vector_settings_fingerprint(
                vector_key, settings, _fine, crop_box=crop_box
            )
            core_fp = _vector_core_fingerprint(
                vector_key, settings, crop_box=crop_box
            )
            st.caption("Forme détectée")
            try:
                result = vectorize_cropped_image(pil_to_bgr(cropped_pil), settings)
            except Exception:
                st.markdown(
                    '<p class="cl-correction-empty">Aucune forme détectée</p>',
                    unsafe_allow_html=True,
                )
                return False

            preview_polys = _preview_polygons_for_session(
                result.polygons, contour_cleanup
            )
            display_polys = preview_polys or result.polygons
            if not display_polys:
                st.markdown(
                    '<p class="cl-correction-empty">Aucune forme détectée</p>',
                    unsafe_allow_html=True,
                )
                return False

            _render_detected_shape_preview(
                result.cropped_bgr, display_polys, max_side=shape_max
            )

            st.session_state.vector_contour_cleanup = contour_cleanup
            try:
                _sync_raster_motif(
                    result.polygons, crop_box, settings_fp, core_fp=core_fp
                )
            except Exception:
                if preview_polys:
                    try:
                        _sync_raster_motif(
                            preview_polys, crop_box, settings_fp, core_fp=core_fp
                        )
                    except Exception:
                        pass
            return True

        if is_mobile:
            with st.container(border=True):
                st.caption("Recadrage")
                cropped_pil, crop_box = _visual_crop(
                    pil_full,
                    crop_key,
                    max_side=_correction_crop_max_side(is_mobile),
                )
                photo_hint = st.empty()
            with st.container(border=True):
                shape_ok = _render_shape_preview(cropped_pil, crop_box)
            if not shape_ok:
                photo_hint.markdown(
                    f'<p class="cl-correction-hint">{CORRECTION_HINT}</p>',
                    unsafe_allow_html=True,
                )
        else:
            col_photo, col_shape = st.columns(2, gap="medium")
            with col_photo:
                st.markdown(
                    '<span class="cl-correction-pane cl-correction-pane--photo"></span>',
                    unsafe_allow_html=True,
                )
                st.caption("Recadrage")
                cropped_pil, crop_box = _visual_crop(
                    pil_full,
                    crop_key,
                    max_side=_correction_crop_max_side(is_mobile),
                )
                photo_hint = st.empty()
            with col_shape:
                st.markdown(
                    '<span class="cl-correction-pane cl-correction-pane--shape"></span>',
                    unsafe_allow_html=True,
                )
                shape_ok = _render_shape_preview(cropped_pil, crop_box)
            if not shape_ok:
                photo_hint.markdown(
                    f'<p class="cl-correction-hint">{CORRECTION_HINT}</p>',
                    unsafe_allow_html=True,
                )

        _render_correction_lissage_slider(
            style_params.contour_cleanup,
            key=cleanup_key,
            help=HELP_CONTOUR_SMOOTH,
        )


def _build_params_from_session() -> tuple[Any, float, str | None, str | None, str | None, str | None, str | None, bool, str]:
    """Relit les réglages depuis la session."""
    fine_details = bool(st.session_state.get("fine_details", FINE_DETAILS_DEFAULT))
    if st.session_state.product_type == "cutter":
        width_mm = float(
            st.session_state.get("cutter_width_mm", config.CUTTER_WIDTH_DEFAULT)
        )
        depth_label = st.session_state.get(
            "cutter_depth_ui", CUT_DEPTH_OPTIONS[DEFAULT_DEPTH_INDEX]
        )
        depth = CUT_DEPTH_TO_DEPTH.get(
            depth_label,
            CUT_DEPTH_TO_DEPTH[CUT_DEPTH_OPTIONS[DEFAULT_DEPTH_INDEX]],
        )
        solidity = _resolve_cutter_solidity()
        preset = build_cutter_preset(depth, solidity, fine_details)
        params = CutterParams(
            blade_thickness=preset.blade_thickness,
            blade_height=preset.blade_height,
            base_height=preset.base_height,
            rim_thickness=preset.rim_thickness,
            rim_height=preset.rim_height,
            rib_width=preset.rib_width,
            rib_extend_below=preset.rib_extend_below,
            samples=preset.samples,
            rib_penetration=preset.rib_penetration,
            min_cavity_area=preset.min_cavity_area,
            min_cavity_width=preset.min_cavity_width,
            min_island_area=preset.min_island_area,
        )
        config_fp = (
            f"c:{width_mm}:{depth}:{solidity}:{fine_details}:"
            f"{preset.blade_thickness}:{preset.blade_height}:{preset.base_height}:"
            f"{preset.rim_thickness}:{preset.rim_height}:{preset.rib_width}:"
            f"{preset.rib_extend_below}:{preset.samples}"
        )
        return (
            params, width_mm, depth, solidity, None, None, None, fine_details, config_fp
        )

    width_mm = float(st.session_state.get("stamp_width_mm", config.STAMP_WIDTH_DEFAULT))
    relief = st.session_state.get(
        "stamp_relief", RELIEF_OPTIONS[DEFAULT_RELIEF_INDEX]
    )
    stamp_mode = _stamp_mode_from_session()
    handle_size = _resolve_stamp_handle_size(width_mm)
    preset = build_stamp_preset(stamp_mode, relief, handle_size, fine_details)
    params = StampParams(
        stamp_mode=stamp_mode,
        relief_height=preset.relief_height,
        outline_height=preset.outline_height,
        outline_wall_thickness=preset.outline_wall_thickness,
        head_thickness=preset.head_thickness,
        neck_height=preset.neck_height,
        neck_top_scale=preset.neck_top_scale,
        handle_diameter=preset.handle_diameter,
        handle_height=preset.handle_height,
        handle_size=handle_size,
        part_overlap=preset.part_overlap,
        smooth_radius=preset.smooth_radius,
        samples=preset.samples,
        max_overhang_angle=preset.max_overhang_angle,
        auto_neck_height=True,
        head_margin=preset.head_margin,
        outline_smooth_radius=preset.outline_smooth_radius,
        min_feature_area=preset.min_feature_area,
    )
    config_fp = (
        f"s:{stamp_mode}:{width_mm}:{relief}:{handle_size}:{fine_details}:"
        f"{preset.relief_height}:{preset.outline_height}:{preset.outline_wall_thickness}:"
        f"{preset.head_thickness}:{preset.neck_height}:{preset.neck_top_scale}:"
        f"{preset.handle_diameter}:{preset.handle_height}:{preset.part_overlap}:"
        f"{preset.samples}:{preset.smooth_radius}:{preset.max_overhang_angle}:1"
    )
    return (
        params,
        width_mm,
        None,
        None,
        stamp_mode,
        relief,
        handle_size,
        fine_details,
        config_fp,
    )


def _render_price_strip() -> None:
    summary = _get_preview()
    if not summary:
        return
    delivery = delivery_estimate_label(summary.print_minutes)
    st.markdown(
        f'<div class="cutterlab-hero-price">'
        f'<span class="price-value">{format_price(summary.price_eur)}</span>'
        f'<span class="price-meta">{summary.width_mm:.0f} mm · {delivery}</span>'
        f"</div>",
        unsafe_allow_html=True,
    )


def _submit_order(prenom: str, email: str) -> None:
    """Finalise une commande — réutilise le brouillon enregistré si possible.

    1.3.3 / 1.4.5 : indépendant de ENABLE_PUBLIC_STL_DOWNLOAD et ENABLE_PROJECTS —
    model.stl, source.svg, preview.png et config.json restent produits via
    create_tool_order / persist_draft_order ; l'e-mail admin joint les fichiers.
    """
    saved_dir = st.session_state.get("saved_order_dir")
    order_dir: Path | None = None
    if saved_dir:
        candidate = Path(saved_dir)
        config = load_order_config(candidate)
        if config and config.get("status") == "draft":
            order_dir = candidate

    if order_dir is None:
        (
            params,
            width_mm,
            depth,
            solidity,
            stamp_mode,
            relief,
            handle_size,
            fine_details,
            _config_fp,
        ) = _build_params_from_session()
        order = create_tool_order(
            product_type=st.session_state.product_type,
            svg_bytes=st.session_state.motif_svg_bytes,
            params=params,
            width_mm=width_mm,
            fine_details=fine_details,
            source_type=st.session_state.source_type or "upload",
            file_name=st.session_state.file_name or "motif",
            depth=depth,
            solidity=solidity,
            stamp_mode=stamp_mode,
            relief=relief,
            handle_size=handle_size,
        )
        order_dir = order.order_dir

    updated_config = update_order_customer(order_dir, prenom, email)
    email_ok, email_msg = send_order_email(order_dir, updated_config)
    st.session_state.saved_order_dir = str(order_dir)
    st.session_state.order_confirmed = True
    st.session_state.customer_prenom = prenom.strip()
    st.session_state.order_email_sent = email_ok
    st.session_state.order_email_msg = email_msg


@st.dialog(ORDER_DIALOG_TITLE)
def _order_dialog() -> None:
    """Pop-up prénom + e-mail avant enregistrement dans data/orders."""
    st.markdown(
        "Indiquez vos coordonnées pour envoyer votre demande. "
        "Nous vérifions chaque fichier avant de vous recontacter."
    )
    with st.form("order_dialog_form"):
        prenom = st.text_input("Prénom")
        email = st.text_input("E-mail")
        submitted = st.form_submit_button(
            ORDER_CTA_LABEL,
            type="primary",
            use_container_width=True,
        )

    if st.button("Annuler", use_container_width=True, key="cancel_order_dialog"):
        st.rerun()

    if submitted:
        prenom_clean = prenom.strip()
        email_clean = email.strip()
        ok, err = validate_customer_contact(prenom_clean, email_clean)
        if not ok:
            st.error(err or "Indiquez votre prénom et une adresse e-mail valide.")
            return
        try:
            _submit_order(prenom_clean, email_clean)
            st.rerun()
        except Exception as err:
            st.error(f"Impossible d'enregistrer la commande : {err}")


def _render_mvp_order_funnel_lead() -> None:
    """Message de confiance MVP — près du CTA demande de commande."""
    if not config.MVP_MODE:
        return
    st.markdown(
        '<div class="cl-mvp-order-trust">'
        f"<p>{html.escape(ORDER_MVP_TRUST_MSG)}</p>"
        "</div>",
        unsafe_allow_html=True,
    )


def _render_order_block() -> None:
    if not config.ENABLE_MANUAL_ORDER_REQUEST:
        return
    summary = _get_preview()
    if st.session_state.get("order_confirmed"):
        st.success(ORDER_CONFIRMED_MSG)
        if st.session_state.get("order_email_sent") is False:
            st.caption(ORDER_CONFIRMED_EMAIL_FALLBACK)
        return

    _render_mvp_order_funnel_lead()
    st.markdown(
        '<span class="cutterlab-order-action" aria-hidden="true"></span>',
        unsafe_allow_html=True,
    )
    if st.button(
        ORDER_CTA_LABEL,
        type="primary",
        use_container_width=True,
        key="open_order_dialog",
        disabled=summary is None,
    ):
        _order_dialog()


def _render_panel_settings_group(is_mobile: bool) -> None:
    """Réglages principaux — bloc visuellement délimité."""
    with st.container(border=True):
        st.markdown(
            '<span class="cutterlab-panel-settings-group" aria-hidden="true"></span>'
            '<p class="cutterlab-panel-section-title">Personnalisation</p>',
            unsafe_allow_html=True,
        )
        _render_quick_settings(compact=True, stacked=is_mobile)


def _render_structure_toggle() -> bool:
    """Interrupteur vue produit / vue interne."""
    st.markdown(
        '<span class="cutterlab-structure-toggle" aria-hidden="true"></span>',
        unsafe_allow_html=True,
    )
    show_internal = st.toggle(
        LABEL_VIEW_STRUCTURE,
        key="show_structure",
    )
    return bool(show_internal)


def _run_pipeline(is_mobile: bool) -> None:
    if st.session_state.get("file_bytes"):
        prep_spinner = (
            st.session_state.get("source_type") != "svg"
            and not st.session_state.get("contour_ready")
            and not (
                st.session_state.get("adjust_drawing_open")
                and st.session_state.get("correction_mode")
            )
        )
        if prep_spinner:
            with st.spinner(_preview_status_message("preparing")):
                _process_motif_automatic(is_mobile)
        else:
            _process_motif_automatic(is_mobile)
    _ensure_motif_svg_matches_product()
    (
        _params,
        _w,
        _d,
        _s,
        _sm,
        _r,
        _h,
        _f,
        config_fp,
    ) = _build_params_from_session()
    st.session_state.config_fingerprint = config_fp
    full_fp = _full_generation_fingerprint(config_fp)
    needs_preview = (
        st.session_state.get("motif_unlocked")
        and full_fp != st.session_state.get("generated_fingerprint")
    )
    if needs_preview:
        with st.spinner(_preview_status_message("generating")):
            _auto_preview()
    else:
        _auto_preview()


def _render_stage_preview_ready_notice() -> None:
    st.markdown(
        f'<p class="cl-stage-preview-ready" role="status">'
        f"{html.escape(preview_status_ready_text(mvp_mode=config.MVP_MODE))}</p>",
        unsafe_allow_html=True,
    )


def _build_tool_preview(
    summary: GenerationSummary, show_internal: bool, *, height: int = PREVIEW_FIGURE_HEIGHT
):
    """Vue produit (défaut) ou vue technique avec composants séparés."""
    mesh, info = _preview_mesh_and_info(summary)
    if mesh is None or info is None:
        return summary.preview_figure

    if summary.product_type == "cutter":
        from cutter_engine import prepare_mesh_for_preview

        frame_origin = info.cutting_frame_origin
        frame_size = info.cutting_size_mm
        flip_y = True
    else:
        from stamp_engine import prepare_mesh_for_preview

        frame_origin = info.imprint_frame_origin
        frame_size = info.imprint_size_mm
        flip_y = False

    size_guide = dict(frame_size=frame_size, width_mm=summary.width_mm)

    if show_internal:
        overlays = None
        svg_bytes = st.session_state.get("motif_svg_bytes")
        if svg_bytes:
            try:
                overlays = load_scaled_polygons_from_bytes(
                    svg_bytes, summary.width_mm, summary.product_type
                )
            except Exception:
                pass
        return build_debug_preview_figure(
            mesh,
            frame_origin,
            prepare_mesh_for_preview,
            overlay_polygons=overlays,
            flip_y=flip_y,
            height=height,
            **size_guide,
        )

    if summary.product_type == "cutter":
        svg_bytes = st.session_state.get("motif_svg_bytes")
        if svg_bytes:
            try:
                params, *_ = _build_params_from_session()
                _fd = bool(st.session_state.get("fine_details", FINE_DETAILS_DEFAULT))
                polygons = load_scaled_polygons_from_bytes(
                    svg_bytes,
                    summary.width_mm,
                    summary.product_type,
                    samples=SAMPLES_FINE if _fd else SAMPLES_DEFAULT,
                )
                visual = build_cutter_visual_preview_mesh(polygons, params)
                return build_clean_preview_figure(
                    mesh,
                    frame_origin,
                    prepare_mesh_for_preview,
                    height=height,
                    visual_mesh=visual,
                    **size_guide,
                )
            except Exception:
                pass

    if summary.product_type == "cutter":
        svg_bytes = st.session_state.get("motif_svg_bytes")
        if svg_bytes:
            try:
                params, *_ = _build_params_from_session()
                _fd = bool(st.session_state.get("fine_details", FINE_DETAILS_DEFAULT))
                polygons = load_scaled_polygons_from_bytes(
                    svg_bytes,
                    summary.width_mm,
                    summary.product_type,
                    samples=SAMPLES_FINE if _fd else SAMPLES_DEFAULT,
                )
                visual = build_cutter_visual_preview_mesh(polygons, params)
                return build_clean_preview_figure(
                    mesh,
                    frame_origin,
                    prepare_mesh_for_preview,
                    height=height,
                    visual_mesh=visual,
                )
            except Exception:
                pass

    return build_clean_preview_figure(
        mesh,
        frame_origin,
        prepare_mesh_for_preview,
        height=height,
        **size_guide,
    )


def _render_product_preview(
    summary: GenerationSummary,
    *,
    show_internal: bool = False,
    height: int = PREVIEW_FIGURE_HEIGHT,
) -> None:
    """Preview 3D interactive — produit propre ou structure technique."""
    if summary.mesh is None and summary.preview_figure is None:
        return

    preview_fig = _build_tool_preview(summary, show_internal, height=height)
    if not preview_fig:
        return

    _render_stage_preview_ready_notice()
    preview_key = st.session_state.get("generated_fingerprint", "preview")
    st.plotly_chart(
        preview_fig,
        use_container_width=True,
        key=f"preview_{preview_key}_{'debug' if show_internal else 'clean'}",
    )


def _render_stl_download() -> None:
    """Téléchargement STL public — panneau bas (1.3.2 : no-op si flag désactivé)."""
    if not config.public_stl_download_enabled():
        return
    stl_bytes = _resolve_stl_bytes()
    if not stl_bytes:
        return
    st.markdown(
        '<span class="cutterlab-stl-download" aria-hidden="true"></span>',
        unsafe_allow_html=True,
    )
    st.download_button(
        LABEL_DOWNLOAD_PRINT,
        data=stl_bytes,
        file_name="cutterlab.stl",
        mime="model/stl",
        use_container_width=True,
        key="download_stl",
    )


# ---------------------------------------------------------------------------
# Page principale
# ---------------------------------------------------------------------------

config.ensure_data_dirs()

st.set_page_config(
    page_title=config.APP_TITLE,
    page_icon=config.APP_ICON,
    layout="wide",
    initial_sidebar_state="collapsed",
)
_init_session()
_flush_param_resets()
_inject_mobile_styles()
is_mobile = _is_mobile_client()

# ---------------------------------------------------------------------------
# Navigation & vues (refonte UX — branche ui_higgs)
#
# Cible : un outil créatif moderne — navigation haute globale, scène centrale
# (la preview est l'objet principal), panneau de contrôle compact en bas, et
# une galerie quand aucun projet n'est actif. La logique métier (vectorisation,
# génération, commande) est réutilisée telle quelle : on ne réorganise QUE
# l'interface. Tous les widgets gardent leurs clés de session existantes.
# ---------------------------------------------------------------------------

_VIEW_CREATE = config.VIEW_CREATE
_VIEW_CREATION = config.VIEW_CREATION
_VIEW_SHOP = config.VIEW_SHOP
_VIEW_PROJECTS = config.VIEW_PROJECTS

_CONTACT_EMAIL = config.FEEDBACK_EMAIL


def _nav_item_enabled(item: config.NavItem) -> bool:
    """Entrée de navigation autorisée selon les feature flags (1.4.1)."""
    if item.id == "shop":
        return config.ENABLE_SHOP and not config.MVP_MODE
    if item.id == "projects":
        return config.projects_public_enabled()
    return True


def _visible_nav_items() -> tuple[config.NavItem, ...]:
    """Navigation filtrée — Mes projets masqué si MVP ou ENABLE_PROJECTS=False."""
    return tuple(item for item in config.NAV_ITEMS if _nav_item_enabled(item))


def _is_app_view_allowed(view: str) -> bool:
    """Vue accessible dans la configuration courante (1.4.2)."""
    if view == _VIEW_SHOP and (config.MVP_MODE or not config.ENABLE_SHOP):
        return False
    if view == _VIEW_PROJECTS and not config.projects_public_enabled():
        return False
    return True


def _resolve_app_view() -> str:
    """Vue courante — normalise, puis redirige vers Créer si vue interdite (1.4.2).

    Si app_view vaut VIEW_PROJECTS (ou legacy « gallery ») alors que
    MVP_MODE=True ou ENABLE_PROJECTS=False, retourne VIEW_CREATE et
    programme un message discret sur la page Créer (1.4.4).
    Le dispatch réécrit st.session_state.app_view avec cette valeur.
    """
    view = config.normalize_app_view(st.session_state.get("app_view"))
    if not _is_app_view_allowed(view):
        if view == _VIEW_PROJECTS:
            st.session_state["_show_projects_disabled_notice"] = True
        return _VIEW_CREATE
    return view


def _active_nav_view() -> str:
    """Section surlignée dans la barre de navigation."""
    view = _resolve_app_view()
    if view == _VIEW_CREATION:
        return _VIEW_CREATE
    return view

class _HomeInspiration(NamedTuple):
    id: str
    icon: str
    title: str
    kind: str
    tool_id: str
    filename: str | None = None


_HOME_INSPIRATIONS: tuple[_HomeInspiration, ...] = (
    _HomeInspiration("monstera", "✂️", "Feuille de monstera", "Emporte-pièce", "cutter", "monstera.svg"),
    _HomeInspiration("etoile", "✂️", "Étoile festive", "Emporte-pièce", "cutter", "etoile.svg"),
    _HomeInspiration("coeur", "✂️", "Cœur", "Emporte-pièce", "cutter", "coeur.svg"),
    _HomeInspiration("logo_atelier", "🪵", "Logo d'atelier", "Tampon", "stamp", "logo_atelier.svg"),
    _HomeInspiration("fleur", "🪵", "Motif floral", "Tampon", "stamp", "fleur.svg"),
    _HomeInspiration("chevron", "🪵", "Bandes zigzag", "Tampon", "stamp", "chevron.svg"),
)
_HOME_INSPIRATION_BY_ID = {item.id: item for item in _HOME_INSPIRATIONS}
_EXAMPLE_SVG_PREVIEW_URIS: dict[str, str] = {}


def _example_svg_preview_uri(filename: str | None) -> str | None:
    """Data URI SVG pour l'aperçu d'une carte exemple."""
    if not filename:
        return None
    cached = _EXAMPLE_SVG_PREVIEW_URIS.get(filename)
    if cached is not None:
        return cached
    path = config.EXAMPLES_DIR / filename
    if not path.is_file() or path.suffix.lower() != ".svg":
        return None
    try:
        svg_text = path.read_text(encoding="utf-8")
    except OSError:
        return None
    uri = "data:image/svg+xml;charset=utf-8," + urllib.parse.quote(svg_text)
    _EXAMPLE_SVG_PREVIEW_URIS[filename] = uri
    return uri


def _set_view(view: str) -> None:
    view = config.normalize_app_view(view)
    if not _is_app_view_allowed(view):
        if view == _VIEW_PROJECTS:
            st.session_state["_show_projects_disabled_notice"] = True
        view = _VIEW_CREATE
    st.session_state.app_view = view


def _start_creation(tool_id: str | None = None) -> None:
    """Bascule en mode création, en pré-sélectionnant un outil au besoin."""
    st.session_state.order_confirmed = False
    if tool_id:
        if not _is_create_tool_selectable_id(tool_id):
            return
        _apply_tool_selection(tool_id)
    elif not _is_create_tool_selectable_id(
        st.session_state.get("selected_tool_id", config.DEFAULT_TOOL_ID)
    ):
        _ensure_mvp_tool_selection()
    st.session_state.app_view = _VIEW_CREATION


def _is_create_tool_selectable(tool: ToolOption | None) -> bool:
    """Outil autorisé à démarrer une création dans la configuration courante."""
    if tool is None or not tool.available:
        return False
    if config.MVP_MODE:
        return tool.product_type in ("cutter", "stamp")
    return True


def _is_create_tool_selectable_id(tool_id: str) -> bool:
    return _is_create_tool_selectable(get_tool_by_id(tool_id))


def _ensure_mvp_tool_selection() -> None:
    """Ramène la session sur un outil MVP si la sélection courante est invalide."""
    tool_id = st.session_state.get("selected_tool_id", config.DEFAULT_TOOL_ID)
    if not _is_create_tool_selectable_id(tool_id):
        st.session_state.selected_tool_id = config.DEFAULT_TOOL_ID
        st.session_state.product_type = config.DEFAULT_PRODUCT_TYPE
        return
    tool = get_tool_by_id(tool_id)
    if tool and tool.product_type:
        st.session_state.product_type = tool.product_type


def _start_new_tool() -> None:
    """« Nouvel outil » : repart d'une création vierge."""
    st.session_state.file_key = None
    st.session_state.file_name = None
    st.session_state.file_bytes = None
    st.session_state.source_type = None
    st.session_state.pop("main_file_uploader", None)
    _reset_motif()
    st.session_state.app_view = _VIEW_CREATION


def _engine_depth_to_ui(depth: str) -> str:
    for label in CUT_DEPTH_OPTIONS:
        if CUT_DEPTH_TO_DEPTH[label] == depth:
            return label
    return CUT_DEPTH_OPTIONS[DEFAULT_DEPTH_INDEX]


def _engine_solidity_to_ui(solidity: str) -> str:
    for label in RESISTANCE_OPTIONS:
        if RESISTANCE_TO_SOLIDITY[label] == solidity:
            return label
    return RESISTANCE_OPTIONS[DEFAULT_SOLIDITY_INDEX]


def _stamp_mode_to_ui(stamp_mode: str) -> str:
    for label, mode in STAMP_TYPE_OPTIONS.items():
        if mode == stamp_mode:
            return label
    return list(STAMP_TYPE_OPTIONS.keys())[0]


def _load_order_for_reedit(order_dir: Path) -> bool:
    """Restaure motif + réglages depuis un dossier commande sauvegardé."""
    config_data = load_order_config(order_dir)
    if not config_data:
        return False

    svg_path = order_dir / "source.svg"
    if not svg_path.is_file():
        return False
    svg_bytes = svg_path.read_bytes()
    if len(svg_bytes) < 32:
        return False

    st.session_state.file_key = None
    st.session_state.file_name = None
    st.session_state.file_bytes = None
    st.session_state.source_type = None
    _reset_motif()
    st.session_state.pop("pending_reedit_dir", None)

    product_type = config_data.get("product_type", config.DEFAULT_PRODUCT_TYPE)
    tool = get_tool_by_product_type(product_type)
    if tool:
        st.session_state.selected_tool_id = tool.id
        st.session_state.product_type = product_type

    fine_details = bool(config_data.get("fine_details", FINE_DETAILS_DEFAULT))
    st.session_state.fine_details = fine_details

    tool_settings = config_data.get("tool_settings") or {}
    width_mm = float(
        tool_settings.get("width_mm", config_data.get("width_mm", config.CUTTER_WIDTH_DEFAULT))
    )

    if product_type == "cutter":
        st.session_state.cutter_width_mm = width_mm
        st.session_state.cutter_depth_ui = _engine_depth_to_ui(
            tool_settings.get("depth", "Standard")
        )
        st.session_state.cutter_resistance_ui = _engine_solidity_to_ui(
            tool_settings.get("solidity", "Standard")
        )
        _sync_mvp_solidity_session()
    else:
        st.session_state.stamp_width_mm = width_mm
        st.session_state.stamp_relief = tool_settings.get(
            "relief", RELIEF_OPTIONS[DEFAULT_RELIEF_INDEX]
        )
        st.session_state.stamp_handle_size = tool_settings.get(
            "handle_size", HANDLE_SIZE_OPTIONS[DEFAULT_HANDLE_INDEX]
        )
        _sync_mvp_stamp_handle_session()
        stamp_mode = tool_settings.get("stamp_mode", STAMP_MODE_FULL)
        st.session_state.stamp_type = _stamp_mode_to_ui(stamp_mode)
        st.session_state.motif_stamp_mode = stamp_mode

    order_id = config_data.get("order_id", order_dir.name)
    file_name = config_data.get("file_name") or "source.svg"
    st.session_state.file_key = f"reedit_{order_id}"
    st.session_state.file_name = file_name
    st.session_state.file_bytes = svg_bytes
    st.session_state.source_type = "svg"
    st.session_state.motif_svg_bytes = svg_bytes
    st.session_state.motif_unlocked = True
    st.session_state.contour_ready = True
    st.session_state.motif_product_type = product_type

    try:
        polygons = load_scaled_polygons_from_bytes(svg_bytes, width_mm, product_type)
        if polygons:
            st.session_state.vector_polygons_wkt = _polygons_to_wkt(polygons)
            st.session_state.vector_fingerprint = st.session_state.file_key
    except Exception:
        pass

    st.session_state.generated_fingerprint = None
    st.session_state.config_fingerprint = None
    st.session_state.saved_order_dir = str(order_dir)
    st.session_state.last_gen_error = None
    st.session_state.pop("main_file_uploader", None)
    return True


def _reedit_order(order_dir: Path) -> None:
    """Recharge un projet sauvegardé et ouvre la vue création."""
    if _load_order_for_reedit(order_dir):
        st.session_state.app_view = _VIEW_CREATION
    else:
        st.toast(
            "Impossible de recharger ce projet (configuration ou motif manquant).",
            icon="⚠️",
        )


@st.dialog("Contact")
def render_contact_view() -> None:
    """Contact — pop-up depuis la navigation principale."""
    st.markdown(
        '<span class="sa-contact-dialog" aria-hidden="true"></span>',
        unsafe_allow_html=True,
    )
    st.markdown(f"### {config.CONTACT_TITLE}")
    st.markdown(config.CONTACT_LEAD)
    st.link_button(
        config.CONTACT_EMAIL_CTA,
        _feedback_mailto(subject="Avis Cutterlab"),
        type="primary",
        use_container_width=True,
    )
    if config.FEEDBACK_FORM_URL:
        st.link_button(
            config.CONTACT_FORM_CTA,
            config.FEEDBACK_FORM_URL,
            type="secondary",
            use_container_width=True,
        )


def _upload_session_key(uploaded) -> str | None:
    """Empreinte stable d'un fichier importé (alignée sur ``_handle_file_upload``)."""
    data = uploaded.getvalue()
    if len(data) < 64:
        return None
    detected = detect_uploaded_file_type(uploaded)
    if detected == "unknown":
        return None
    if detected == "image":
        try:
            data = _normalize_photo_bytes(data)
        except ValueError:
            return None
        return f"{uploaded.name}_{hashlib.md5(data).hexdigest()}"
    return f"{uploaded.name}_{len(data)}"


def _sync_upload_from_session() -> None:
    """Traite l'upload avant le pipeline (widget rendu dans la scène)."""
    uploaded = st.session_state.get("main_file_uploader")
    if uploaded is None:
        return
    widget_key = _upload_session_key(uploaded)
    if widget_key is None:
        return
    current_key = st.session_state.get("file_key")
    if current_key and widget_key == current_key:
        return
    _handle_file_upload(uploaded)


def _request_contact() -> None:
    st.session_state["_open_contact_dialog"] = True


def _feedback_mailto(*, subject: str, body: str = "") -> str:
    params = f"subject={urllib.parse.quote(subject)}"
    if body:
        params += f"&body={urllib.parse.quote(body)}"
    return f"mailto:{config.FEEDBACK_EMAIL}?{params}"


def _tool_notify_mailto(tool: ToolOption) -> str:
    subject = f"Cutterlab — intérêt pour {tool.label}"
    body = (
        "Bonjour,\n\n"
        f"Je souhaite être prévenu(e) lorsque l'outil « {tool.label} » "
        "sera disponible.\n\nMerci !"
    )
    return _feedback_mailto(subject=subject, body=body)


def _shop_notify_mailto(product: config.ShopProduct) -> str:
    subject = f"Cutterlab — intérêt boutique : {product.name}"
    body = (
        "Bonjour,\n\n"
        f"Je souhaite être prévenu(e) lorsque « {product.name} » "
        "sera disponible en boutique.\n\nMerci !"
    )
    return _feedback_mailto(subject=subject, body=body)


def _upload_session_key(uploaded) -> str | None:
    """Empreinte stable d'un fichier importé (alignée sur ``_handle_file_upload``)."""
    data = uploaded.getvalue()
    if len(data) < 64:
        return None
    detected = detect_uploaded_file_type(uploaded)
    if detected == "unknown":
        return None
    if detected == "image":
        try:
            data = _normalize_photo_bytes(data)
        except ValueError:
            return None
        return f"{uploaded.name}_{hashlib.md5(data).hexdigest()}"
    return f"{uploaded.name}_{len(data)}"


def _sync_upload_from_session() -> None:
    """Traite l'upload avant le pipeline (widget rendu dans la scène)."""
    uploaded = st.session_state.get("main_file_uploader")
    if uploaded is None:
        return
    widget_key = _upload_session_key(uploaded)
    if widget_key is None:
        return
    current_key = st.session_state.get("file_key")
    if current_key and widget_key == current_key:
        return
    _handle_file_upload(uploaded)


def _render_topnav() -> None:
    """Header plateforme — logo + Créer / Boutique / Mes projets / Contact."""
    view = _resolve_app_view()
    nav_view = _active_nav_view()
    bar = st.container(border=False)
    with bar:
        topnav_cls = (
            "cl-topnav cl-topnav--creation" if view == _VIEW_CREATION else "cl-topnav"
        )
        st.markdown(
            f'<span class="{topnav_cls}" aria-hidden="true"></span>',
            unsafe_allow_html=True,
        )
        c_logo, c_nav = st.columns([1.1, 2], gap="medium", vertical_alignment="center")
        with c_logo:
            if view == _VIEW_CREATION:
                tool = get_tool_by_id(
                    st.session_state.get("selected_tool_id", config.DEFAULT_TOOL_ID)
                )
                tool_label = html.escape(tool.label if tool else "Outil")
                st.markdown(
                    '<span class="cl-brand-wrap sa-topnav-creation-marker" '
                    'aria-hidden="true"></span>'
                    '<div class="sa-topnav-creation">'
                    f'<div class="sa-logo">{html.escape(config.APP_TITLE)}</div>'
                    '<span class="sa-topnav-tool-sep" aria-hidden="true">·</span>'
                    f'<span class="sa-topnav-tool-title">{tool_label}</span>'
                    "</div>",
                    unsafe_allow_html=True,
                )
                st.button(
                    "\u200b",
                    key="creation_back",
                    type="tertiary",
                    on_click=_set_view,
                    args=(_VIEW_CREATE,),
                    help="Retour à Créer",
                )
            else:
                st.markdown(
                    f'<span class="cl-brand-wrap" aria-hidden="true"></span>'
                    f'<div class="sa-logo">{config.APP_TITLE}</div>',
                    unsafe_allow_html=True,
                )
                st.button(
                    "\u200b",
                    key="nav_brand",
                    type="tertiary",
                    on_click=_set_view,
                    args=(_VIEW_CREATE,),
                    help=config.APP_TITLE,
                )
        with c_nav:
            st.markdown(
                '<span class="sa-nav-actions" aria-hidden="true"></span>',
                unsafe_allow_html=True,
            )
            nav_items = _visible_nav_items()
            nav_cols = st.columns(len(nav_items), gap="small", vertical_alignment="center")
            for col, item in zip(nav_cols, nav_items):
                with col:
                    st.markdown(
                        f'<span class="sa-nav-item-wrap sa-nav-{item.id}" '
                        f'aria-hidden="true"></span>',
                        unsafe_allow_html=True,
                    )
                    if item.kind == "dialog":
                        st.button(
                            item.label,
                            key=f"nav_{item.id}",
                            type="tertiary",
                            on_click=_request_contact,
                        )
                    elif nav_view == item.view:
                        st.markdown(
                            f'<span class="sa-nav-item is-active">{item.label}</span>',
                            unsafe_allow_html=True,
                        )
                    else:
                        st.button(
                            item.label,
                            key=f"nav_{item.id}",
                            type="tertiary",
                            on_click=_set_view,
                            args=(item.view,),
                        )

    if st.session_state.pop("_open_contact_dialog", False):
        render_contact_view()


def _platform_card_html(
    *,
    icon: str,
    title: str,
    description: str,
    soon: bool = False,
    preview_uri: str | None = None,
    preview_alt: str = "",
) -> str:
    """Carte plateforme — corps visuel uniforme, action en dehors du HTML."""
    soon_cls = " sa-platform-card--soon" if soon else ""
    soon_badge = (
        '<span class="sa-product-soon-badge">Bientôt</span>' if soon else ""
    )
    if preview_uri:
        visual = (
            '<div class="sa-product-visual sa-product-visual--media">'
            f'<img src="{preview_uri}" alt="{html.escape(preview_alt)}" '
            'loading="lazy" decoding="async" />'
            "</div>"
        )
    else:
        visual = f'<div class="sa-product-visual">{icon}</div>'
    return (
        f'<div class="sa-platform-card sa-product-card{soon_cls}">'
        f"{soon_badge}"
        f"{visual}"
        f'<p class="sa-product-title">{html.escape(title)}</p>'
        f'<p class="sa-product-desc">{html.escape(description)}</p>'
        f"</div>"
    )


def _home_product_card_html(
    *,
    icon: str,
    title: str,
    description: str,
    soon: bool = False,
    preview_uri: str | None = None,
    preview_alt: str = "",
    action_hint_label: str | None = None,
) -> str:
    """Carte avec hint d'action — conservée pour les exemples/inspirations."""
    soon_cls = " sa-product-card--soon" if soon else " sa-product-card--action"
    soon_badge = (
        '<span class="sa-product-soon-badge">Bientôt</span>' if soon else ""
    )
    action_hint = (
        f'<span class="sa-product-action-hint" aria-hidden="true">'
        f"{html.escape(action_hint_label)}</span>"
        if action_hint_label
        else ""
    )
    if preview_uri:
        visual = (
            '<div class="sa-product-visual sa-product-visual--media">'
            f'<img src="{preview_uri}" alt="{html.escape(preview_alt)}" '
            'loading="lazy" decoding="async" />'
            "</div>"
        )
    else:
        visual = f'<div class="sa-product-visual">{icon}</div>'
    return (
        f'<div class="sa-product-card{soon_cls}">'
        f"{soon_badge}"
        f"{visual}"
        f'<p class="sa-product-title">{html.escape(title)}</p>'
        f'<p class="sa-product-desc">{html.escape(description)}</p>'
        f"{action_hint}"
        f"</div>"
    )


def _home_product_card_html(
    *,
    icon: str,
    title: str,
    description: str,
    soon: bool = False,
    preview_uri: str | None = None,
    preview_alt: str = "",
    action_hint_label: str | None = None,
) -> str:
    """Carte produit accueil — même structure pour actif et bientôt."""
    soon_cls = " sa-product-card--soon" if soon else " sa-product-card--action"
    soon_badge = (
        '<span class="sa-product-soon-badge">Bientôt</span>' if soon else ""
    )
    action_hint = (
        f'<span class="sa-product-action-hint" aria-hidden="true">'
        f"{html.escape(action_hint_label)}</span>"
        if action_hint_label
        else ""
    )
    if preview_uri:
        visual = (
            '<div class="sa-product-visual sa-product-visual--media">'
            f'<img src="{preview_uri}" alt="{html.escape(preview_alt)}" '
            'loading="lazy" decoding="async" />'
            "</div>"
        )
    else:
        visual = f'<div class="sa-product-visual">{icon}</div>'
    return (
        f'<div class="sa-product-card{soon_cls}">'
        f"{soon_badge}"
        f"{visual}"
        f'<p class="sa-product-title">{html.escape(title)}</p>'
        f'<p class="sa-product-desc">{html.escape(description)}</p>'
        f"{action_hint}"
        f"</div>"
    )


def _open_home_inspiration(insp_id: str) -> None:
    """Ouvre la création avec l'outil adapté et charge l'exemple si disponible."""
    item = _HOME_INSPIRATION_BY_ID[insp_id]
    _apply_tool_selection(item.tool_id)
    if item.filename:
        path = config.EXAMPLES_DIR / item.filename
        if path.is_file():
            _load_example_file(path, item.title)
    st.session_state.app_view = _VIEW_CREATION


def _render_example_card(item: _HomeInspiration, *, col) -> None:
    """Carte exemple cliquable — aperçu SVG du motif."""
    preview_uri = _example_svg_preview_uri(item.filename)
    with col:
        card = _home_product_card_html(
            icon=item.icon,
            title=item.title,
            description=item.kind,
            preview_uri=preview_uri,
            preview_alt=item.title,
            action_hint_label="Essayer",
        )
        st.markdown(
            f'<div class="sa-product-card-slot sa-example-card sa-example-{item.id}">{card}</div>',
            unsafe_allow_html=True,
        )
        st.button(
            "\u200b",
            key=f"home_insp_{item.id}",
            type="tertiary",
            use_container_width=True,
            on_click=_open_home_inspiration,
            args=(item.id,),
        )


def _render_home_inspirations(is_mobile: bool) -> None:
    preview_uri = _examples_preview_data_uri()
    preview_html = ""
    if preview_uri:
        preview_html = (
            '<div class="sa-home-examples-preview">'
            '<img src="'
            f"{preview_uri}"
            '" alt="Tampon en action sur une tasse en céramique" '
            'loading="lazy" decoding="async" />'
            "</div>"
        )
    st.markdown(
        '<div class="sa-home-examples">'
        '<h2 class="sa-home-section-title">Exemples &amp; inspirations</h2>'
        '<p class="sa-home-section-lead">'
        "Essayez un dessin type pour voir le résultat, ou partez de votre propre fichier."
        "</p>"
        f"{preview_html}"
        "</div>",
        unsafe_allow_html=True,
    )
    st.markdown(
        '<span class="sa-home-examples-grid" aria-hidden="true"></span>',
        unsafe_allow_html=True,
    )
    st.markdown(
        '<span class="sa-home-tools" aria-hidden="true"></span>',
        unsafe_allow_html=True,
    )

    per_row = 2 if is_mobile else 3
    for row_start in range(0, len(_HOME_INSPIRATIONS), per_row):
        row_items = _HOME_INSPIRATIONS[row_start : row_start + per_row]
        cols = st.columns(per_row, gap="medium")
        for col_idx, item in enumerate(row_items):
            _render_example_card(item, col=cols[col_idx])


def _open_home_inspiration(insp_id: str) -> None:
    """Ouvre la création avec l'outil adapté et charge l'exemple si disponible."""
    item = _HOME_INSPIRATION_BY_ID[insp_id]
    _apply_tool_selection(item.tool_id)
    if item.filename:
        path = config.EXAMPLES_DIR / item.filename
        if path.is_file():
            _load_example_file(path, item.title)
    st.session_state.app_view = _VIEW_CREATION


def _render_example_card(item: _HomeInspiration, *, col) -> None:
    """Carte exemple cliquable — aperçu SVG du motif."""
    preview_uri = _example_svg_preview_uri(item.filename)
    with col:
        card = _home_product_card_html(
            icon=item.icon,
            title=item.title,
            description=item.kind,
            preview_uri=preview_uri,
            preview_alt=item.title,
            action_hint_label="Essayer",
        )
        st.markdown(
            f'<div class="sa-product-card-slot sa-example-card sa-example-{item.id}">{card}</div>',
            unsafe_allow_html=True,
        )
        st.button(
            "\u200b",
            key=f"home_insp_{item.id}",
            type="tertiary",
            use_container_width=True,
            on_click=_open_home_inspiration,
            args=(item.id,),
        )


def _render_home_inspirations(is_mobile: bool) -> None:
    st.markdown(
        '<div class="sa-home-examples">'
        '<h2 class="sa-home-section-title">Exemples &amp; inspirations</h2>'
        '<p class="sa-home-section-lead">'
        "Essayez un dessin type pour voir le résultat, ou partez de votre propre fichier."
        "</p></div>",
        unsafe_allow_html=True,
    )
    st.markdown(
        '<span class="sa-home-examples-grid" aria-hidden="true"></span>',
        unsafe_allow_html=True,
    )
    per_row = 2 if is_mobile else 3
    for row_start in range(0, len(_HOME_INSPIRATIONS), per_row):
        row_items = _HOME_INSPIRATIONS[row_start : row_start + per_row]
        cols = st.columns(per_row, gap="medium")
        for col_idx, item in enumerate(row_items):
            _render_example_card(item, col=cols[col_idx])


def _render_tool_card(tool: ToolOption, *, col, show_soon_ui: bool = False) -> None:
    """Carte outil Créer — bouton visible sous la carte si sélectionnable."""
    selectable = _is_create_tool_selectable(tool)
    soon = show_soon_ui or not selectable
    with col:
        slot_cls = " sa-product-card-slot--soon" if soon else ""
        st.markdown(
            f'<div class="sa-platform-card-slot sa-product-card-slot '
            f'sa-product-{tool.id}{slot_cls}">'
            f"{_platform_card_html(icon=tool.icon, title=tool.label, description=tool.short_description, soon=soon)}"
            "</div>",
            unsafe_allow_html=True,
        )
        if selectable and not show_soon_ui:
            st.button(
                config.CREATE_TOOL_CTA,
                key=f"create_tool_{tool.id}",
                type="primary",
                use_container_width=True,
                on_click=_start_creation,
                args=(tool.id,),
            )
        elif show_soon_ui:
            st.markdown(
                f'<p class="sa-tool-soon-unavailable">'
                f"{html.escape(TOOL_SOON_UNAVAILABLE_MSG)}</p>",
                unsafe_allow_html=True,
            )


def _render_product_card(tool, *, col) -> None:
    """Alias interne — grille outils Créer."""
    _render_tool_card(tool, col=col)


def _render_tool_grid(
    tools: tuple,
    *,
    per_row: int,
    grid_marker: str,
    show_soon_ui: bool = False,
) -> None:
    """Grille uniforme de cartes outils."""
    if not tools:
        return
    st.markdown(
        f'<span class="{grid_marker}" aria-hidden="true"></span>',
        unsafe_allow_html=True,
    )
    tool_list = list(tools)
    for row_start in range(0, len(tool_list), per_row):
        cols = st.columns(per_row, gap="medium")
        for col_idx, tool in enumerate(tool_list[row_start : row_start + per_row]):
            _render_tool_card(tool, col=cols[col_idx], show_soon_ui=show_soon_ui)


def _render_home_tool_grid(tools: tuple, *, per_row: int, grid_marker: str) -> None:
    """Alias — compatibilité."""
    _render_tool_grid(tools, per_row=per_row, grid_marker=grid_marker)


# ── Section Créer ────────────────────────────────────────────────────────────


def _resolve_mvp_step_index() -> int:
    """Index actif dans STEP_TITLES (0–4) selon l'état du tunnel."""
    if _resolve_app_view() != _VIEW_CREATION:
        return 0
    if not _has_uploaded_motif():
        return 1
    if not st.session_state.get("motif_unlocked"):
        return 2
    summary = _get_preview()
    if summary and (summary.mesh is not None or summary.preview_figure):
        return 4
    return 3


def _render_mvp_step_progress(is_mobile: bool) -> None:
    """Progression du parcours MVP — informative, non cliquable."""
    if not config.MVP_MODE:
        return
    st.markdown(
        mvp_step_progress_html(
            STEP_TITLES,
            _resolve_mvp_step_index(),
            vertical=is_mobile,
        ),
        unsafe_allow_html=True,
    )


def _render_create_how_it_works() -> None:
    steps_html = "".join(
        f"<li>{html.escape(step)}</li>" for step in CREATE_HOW_IT_WORKS_STEPS
    )
    st.markdown(
        '<div class="sa-create-how-it-works">'
        f'<p class="sa-create-how-it-works-title">'
        f"{html.escape(CREATE_HOW_IT_WORKS_TITLE)}</p>"
        f'<ol class="sa-create-how-it-works-steps">{steps_html}</ol>'
        "</div>",
        unsafe_allow_html=True,
    )


def _render_projects_disabled_fallback(is_mobile: bool) -> None:
    """Message discret + CTA quand Mes projets est désactivé (1.4.4)."""
    st.markdown(
        '<div class="cl-projects-disabled-fallback">'
        f"<p>{html.escape(PROJECTS_DISABLED_MSG)}</p>"
        "</div>",
        unsafe_allow_html=True,
    )
    st.button(
        PROJECTS_DISABLED_CTA,
        type="primary",
        key="projects_disabled_cta",
        use_container_width=is_mobile,
        on_click=_start_new_tool,
    )


def render_create_view(is_mobile: bool) -> None:
    """Créer — outils personnalisables disponibles et à venir."""
    if st.session_state.pop("_show_projects_disabled_notice", False):
        _render_projects_disabled_fallback(is_mobile)
    if config.MVP_MODE:
        st.markdown(
            f'<p class="sa-mvp-banner" role="status">'
            f"{html.escape(CREATE_MVP_BANNER_MSG)}</p>",
            unsafe_allow_html=True,
        )
        _render_mvp_step_progress(is_mobile)
    st.markdown(
        '<div class="sa-page-head">'
        f"<h1>{html.escape(CREATE_PAGE_TITLE)}</h1>"
        f'<p class="sa-lead">{html.escape(CREATE_PAGE_LEAD)}</p>'
        "</div>",
        unsafe_allow_html=True,
    )
    if config.MVP_MODE:
        _render_create_how_it_works()

    available = tuple(
        tool for tool in available_create_tools() if _is_create_tool_selectable(tool)
    )
    coming_soon = coming_soon_create_tools() if config.ENABLE_COMING_SOON_TOOLS else ()

    st.markdown(
        f'<p class="sa-create-tools-available-label">{html.escape(CREATE_TOOLS_AVAILABLE_LABEL)}</p>',
        unsafe_allow_html=True,
    )
    _render_tool_grid(
        available,
        per_row=2,
        grid_marker="sa-create-tools-available",
    )

    if coming_soon:
        st.markdown(
            '<div class="sa-create-tools-soon-head">'
            f'<p class="sa-create-tools-soon-label">{html.escape(CREATE_TOOLS_SOON_LABEL)}</p>'
            "</div>",
            unsafe_allow_html=True,
        )
        per_row_soon = 2 if is_mobile else 3
        _render_tool_grid(
            coming_soon,
            per_row=per_row_soon,
            grid_marker="sa-create-tools-soon",
            show_soon_ui=True,
        )

    _render_home_inspirations(is_mobile)


def home_view(is_mobile: bool) -> None:
    """Alias — compatibilité tests et anciennes références."""
    render_create_view(is_mobile)


# ── Section Boutique (placeholder) ───────────────────────────────────────────


def _render_shop_product_card(product: config.ShopProduct, *, col) -> None:
    with col:
        st.markdown(
            '<div class="sa-platform-card-slot sa-product-card-slot sa-shop-card '
            f'sa-shop-{product.id} sa-product-card-slot--soon">'
            f"{_platform_card_html(icon=product.icon, title=product.name, description=product.description, soon=True)}"
            "</div>",
            unsafe_allow_html=True,
        )
        st.link_button(
            config.NOTIFY_SHOP_CTA,
            _shop_notify_mailto(product),
            type="secondary",
            use_container_width=True,
        )


def render_shop_view(is_mobile: bool) -> None:
    """Boutique — catalogue placeholder sans panier ni paiement."""
    st.markdown(
        '<div class="sa-page-head sa-shop-page-head">'
        "<h1>Boutique</h1>"
        f'<p class="sa-lead">{html.escape(config.SHOP_LEAD)}</p>'
        "</div>",
        unsafe_allow_html=True,
    )
    st.markdown(
        '<span class="sa-shop-page" aria-hidden="true"></span>',
        unsafe_allow_html=True,
    )

    per_row = 2 if is_mobile else 3
    for category in config.SHOP_CATEGORIES:
        products = [
            product
            for product in config.SHOP_PRODUCTS
            if product.category_id == category.id
        ]
        if not products:
            continue
        st.markdown(
            '<div class="sa-shop-category">'
            f'<h2 class="sa-shop-category-title">{html.escape(category.label)}</h2>'
            f'<p class="sa-shop-category-lead">{html.escape(category.description)}</p>'
            "</div>",
            unsafe_allow_html=True,
        )
        st.markdown(
            f'<span class="sa-shop-grid sa-shop-grid-{category.id}" aria-hidden="true"></span>',
            unsafe_allow_html=True,
        )
        for row_start in range(0, len(products), per_row):
            cols = st.columns(per_row, gap="medium")
            for col_idx, product in enumerate(products[row_start : row_start + per_row]):
                _render_shop_product_card(product, col=cols[col_idx])


# ── Vue création : scène centrale + panneau de contrôle bas ──────────────────


def _render_stage_preview(is_mobile: bool) -> None:
    """Scène centrale : preview 3D, ou zone d'import tant qu'il n'y a pas d'aperçu."""
    summary = _get_preview()
    preview_height = (
        PREVIEW_STAGE_HEIGHT_MOBILE if is_mobile else PREVIEW_STAGE_HEIGHT_DESKTOP
    )
    if summary and (summary.mesh is not None or summary.preview_figure):
        show_internal = bool(st.session_state.get("show_structure"))
        _render_product_preview(
            summary, show_internal=show_internal, height=preview_height
        )
        _render_stage_preview_controls(is_mobile)
    elif _contour_needs_validation():
        _render_stage_contour_validation(
            is_mobile,
            compact=st.session_state.get("adjust_drawing_open"),
        )
    elif _photo_needs_shape_help():
        _render_stage_shape_detection_issue()
    elif st.session_state.get("last_gen_error"):
        _render_stage_generation_issue()
        if not _has_uploaded_motif():
            _render_stage_upload()
    elif st.session_state.get("motif_unlocked"):
        _render_stage_loading()
    else:
        _render_stage_upload()


def _render_panel_inputs(is_mobile: bool) -> None:
    """Contrôles du panneau bas (sans import — géré dans la scène)."""
    if not _has_uploaded_motif():
        return

    st.markdown(
        '<span class="cutterlab-panel-row cutterlab-panel-row-inputs"></span>',
        unsafe_allow_html=True,
    )
    _render_panel_settings_group(is_mobile)


def _render_panel_actions(is_mobile: bool) -> None:
    """Actions du panneau bas (après génération) : prix, demande de commande, STL optionnel."""
    if not _has_uploaded_motif():
        return

    show_order = config.ENABLE_MANUAL_ORDER_REQUEST
    # 1.3.2 — ne pas appeler _render_stl_download si ENABLE_PUBLIC_STL_DOWNLOAD = False
    show_stl = config.public_stl_download_enabled()

    st.markdown(
        '<span class="cutterlab-panel-row cutterlab-panel-row-actions"></span>',
        unsafe_allow_html=True,
    )
    if is_mobile:
        _render_price_strip()
        if show_order:
            _render_order_block()
        if show_stl:
            _render_stl_download()
        return

    cols = st.columns([1.5, 2], gap="medium")
    with cols[0]:
        st.markdown(
            '<span class="cutterlab-panel-price"></span>', unsafe_allow_html=True
        )
        _render_price_strip()
    with cols[1]:
        if show_order and show_stl:
            btn_cols = st.columns(2, gap="small")
            with btn_cols[0]:
                st.markdown(
                    '<span class="cutterlab-panel-action-btn"></span>',
                    unsafe_allow_html=True,
                )
                _render_order_block()
            with btn_cols[1]:
                st.markdown(
                    '<span class="cutterlab-panel-download-btn"></span>',
                    unsafe_allow_html=True,
                )
                _render_stl_download()
        elif show_order:
            st.markdown(
                '<span class="cutterlab-panel-action-btn"></span>',
                unsafe_allow_html=True,
            )
            _render_order_block()
        elif show_stl:
            st.markdown(
                '<span class="cutterlab-panel-download-btn"></span>',
                unsafe_allow_html=True,
            )
            _render_stl_download()


def creation_view(is_mobile: bool) -> None:
    """Mode création : scène centrale, dock bas (contexte outil dans la topnav)."""
    _ensure_mvp_tool_selection()
    _sync_mvp_solidity_session()
    _sync_mvp_stamp_handle_session()
    _sync_upload_from_session()
    if config.MVP_MODE:
        _render_mvp_step_progress(is_mobile)
    if _has_uploaded_motif():
        _run_pipeline(is_mobile)

    if _has_uploaded_motif():
        with st.container(border=True):
            st.markdown(
                '<span class="cutterlab-creation-stage" aria-hidden="true"></span>',
                unsafe_allow_html=True,
            )
            _render_stage_preview(is_mobile)
        _render_adjust_drawing_drawer(is_mobile)
        if _configurator_ready():
            with st.container(border=True):
                st.markdown(
                    '<span class="cutterlab-bottom-control-panel" aria-hidden="true"></span>',
                    unsafe_allow_html=True,
                )
                _render_panel_inputs(is_mobile)
                _render_panel_actions(is_mobile)
    else:
        with st.container(border=False):
            st.markdown(
                '<span class="cutterlab-creation-stage" aria-hidden="true"></span>',
                unsafe_allow_html=True,
            )
            _render_stage_preview(is_mobile)

    if st.session_state.pop("_pending_preview_refresh", False):
        st.rerun()


# ── Vue galerie ──────────────────────────────────────────────────────────────


def _format_created_at(iso: str) -> str:
    """Date lisible pour la galerie — ex. « 11 juin 2026 · 12h24 »."""
    if not iso:
        return "—"
    months = (
        "janv.",
        "févr.",
        "mars",
        "avr.",
        "mai",
        "juin",
        "juil.",
        "août",
        "sept.",
        "oct.",
        "nov.",
        "déc.",
    )
    try:
        dt = datetime.fromisoformat(iso.replace("Z", "+00:00"))
        if dt.tzinfo is not None:
            dt = dt.astimezone()
        month = months[dt.month - 1]
        return f"{dt.day} {month} {dt.year} · {dt.hour:02d}h{dt.minute:02d}"
    except ValueError:
        return iso.replace("T", " ")[:16]


def _gallery_motif_label(file_name: str) -> str:
    """Nom affiché du dessin — sans extension ni chemin."""
    stem = Path(file_name).stem if file_name else "motif"
    label = stem.replace("_", " ").replace("-", " ").strip()
    return label or "Motif"


def _gallery_print_file_name(item: OrderHistoryItem) -> str:
    """Nom de fichier pour le download galerie — audit 1.3.1 #2 (si activé)."""
    slug = re.sub(r"[^\w\-]+", "-", _gallery_motif_label(item.file_name), flags=re.UNICODE)
    slug = re.sub(r"-+", "-", slug).strip("-").lower() or "motif"
    kind = "emporte-piece" if item.product_type == "cutter" else "tampon"
    return f"{kind}-{slug}.stl"


def _gallery_status_label(status: str) -> str:
    labels = {
        "ordered": GALLERY_STATUS_ORDERED,
        "draft": GALLERY_STATUS_SAVED,
    }
    return labels.get(status, status.replace("_", " ").capitalize())


def _gallery_preview_visual(item: OrderHistoryItem) -> str:
    """Aperçu intégré à la carte — image ou icône produit."""
    if item.preview_path and item.preview_path.is_file():
        data = base64.b64encode(item.preview_path.read_bytes()).decode("ascii")
        return (
            '<div class="cl-gallery-visual cl-gallery-visual--media">'
            f'<img src="data:image/png;base64,{data}" alt="" '
            'loading="lazy" decoding="async" />'
            "</div>"
        )
    tool = get_tool_by_product_type(item.product_type)
    icon = html.escape(tool.icon if tool else "◇")
    return f'<div class="cl-gallery-visual">{icon}</div>'


def _gallery_card_html(item: OrderHistoryItem) -> str:
    """Carte galerie — preview, type, taille, statut (audit 1.3.1 #3 badge print)."""
    status_label = _gallery_status_label(item.status)
    # Badge « Prêt à imprimer » : uniquement si téléchargement public autorisé
    watertight_hint = ""
    if item.watertight and config.public_download_wording_visible():
        watertight_hint = f" · {GALLERY_READY_TO_PRINT}"
    motif_label = html.escape(_gallery_motif_label(item.file_name))
    product_line = html.escape(f"{item.product_label} · {item.width_mm:.0f} mm")
    meta = html.escape(_format_created_at(item.created_at))
    status_text = html.escape(f"{status_label}{watertight_hint}")
    return (
        '<div class="cl-gallery-card">'
        f"{_gallery_preview_visual(item)}"
        f'<div class="cl-gallery-card-copy">'
        f'<p class="cl-gallery-card-kicker">{product_line}</p>'
        f'<p class="cl-gallery-card-title">{motif_label}</p>'
        f'<p class="cl-gallery-card-meta">{meta}</p>'
        f'<span class="cl-gallery-status-badge">{status_text}</span>'
        f"</div>"
        f"</div>"
    )


def _render_gallery_card(item: OrderHistoryItem) -> None:
    """Carte galerie — 1.4.3 : no-op si Mes projets est masqué."""
    if not config.projects_public_enabled():
        return
    st.markdown(
        f'<div class="sa-gallery-card-slot">{_gallery_card_html(item)}</div>',
        unsafe_allow_html=True,
    )
    show_edit = config.projects_public_enabled()
    show_download = config.public_stl_download_enabled()
    if not show_edit and not show_download:
        return
    st.markdown(
        '<span class="cl-gallery-card-actions" aria-hidden="true"></span>',
        unsafe_allow_html=True,
    )
    if show_edit and show_download:
        action_cols = st.columns(2, gap="small")
        edit_col, download_col = action_cols[0], action_cols[1]
    else:
        edit_col = download_col = None
        single_col = st.columns(1, gap="small")[0]

    if show_edit:
        with edit_col if edit_col is not None else single_col:
            st.button(
                GALLERY_ACTION_EDIT,
                key=f"gallery_edit_{item.order_id}",
                type="primary",
                use_container_width=True,
                on_click=_reedit_order,
                args=(item.order_dir,),
            )
    if show_download:
        with download_col if download_col is not None else single_col:
            model_path = item.order_dir / "model.stl"
            if model_path.is_file():
                st.download_button(
                    GALLERY_ACTION_DOWNLOAD,
                    data=model_path.read_bytes(),
                    file_name=_gallery_print_file_name(item),
                    mime="model/stl",
                    key=f"gallery_dl_{item.order_id}",
                    use_container_width=True,
                )
            else:
                st.button(
                    GALLERY_ACTION_DOWNLOAD,
                    key=f"gallery_dl_{item.order_id}",
                    disabled=True,
                    use_container_width=True,
                )


def render_projects_view(is_mobile: bool) -> None:
    """Mes projets — galerie des créations sauvegardées ou commandées."""
    if not config.projects_public_enabled():
        _render_projects_disabled_fallback(is_mobile)
        return

    load_error = False
    try:
        orders = list_orders(limit=24)
    except Exception:
        orders = []
        load_error = True

    count_label = f"{len(orders)} projet{'s' if len(orders) != 1 else ''}"
    lead_html = html.escape(GALLERY_LEAD)
    if orders:
        lead_html = f"{lead_html} · {count_label}"
    page_head = (
        '<div class="sa-page-head cl-gallery-page-head">'
        "<h1>Mes projets</h1>"
        f'<p class="sa-lead">{lead_html}</p>'
        "</div>"
    )

    if load_error:
        st.markdown(page_head, unsafe_allow_html=True)
        st.markdown(
            '<div class="cl-gallery-notice cl-gallery-notice--error">'
            f"<p><strong>{html.escape(GALLERY_LOAD_ERROR_TITLE)}</strong></p>"
            f"<p>{html.escape(GALLERY_LOAD_ERROR_BODY)}</p>"
            "</div>",
            unsafe_allow_html=True,
        )
        st.button(
            GALLERY_CTA_START,
            type="primary",
            key="gallery_error_cta",
            use_container_width=is_mobile,
            on_click=_start_new_tool,
        )
        return

    if not orders:
        st.markdown(page_head, unsafe_allow_html=True)
        st.markdown(
            '<div class="cl-gallery-empty">'
            f"<p><strong>{html.escape(GALLERY_EMPTY_TITLE)}</strong></p>"
            f"<p>{html.escape(GALLERY_EMPTY_BODY)}</p>"
            "</div>",
            unsafe_allow_html=True,
        )
        st.button(
            GALLERY_CTA_START,
            type="primary",
            key="gallery_empty_cta",
            use_container_width=is_mobile,
            on_click=_start_new_tool,
        )
        return

    if is_mobile:
        st.markdown(page_head, unsafe_allow_html=True)
        st.button(
            GALLERY_CTA_NEW,
            type="primary",
            key="gallery_new_cta",
            use_container_width=True,
            on_click=_start_new_tool,
        )
    else:
        st.markdown(
            '<span class="cl-gallery-head-row" aria-hidden="true"></span>',
            unsafe_allow_html=True,
        )
        head_col, cta_col = st.columns([4, 1], gap="medium")
        with head_col:
            st.markdown(page_head, unsafe_allow_html=True)
        with cta_col:
            st.button(
                GALLERY_CTA_NEW,
                type="primary",
                key="gallery_new_cta",
                use_container_width=True,
                on_click=_start_new_tool,
            )

    st.markdown(
        '<span class="sa-gallery-grid" aria-hidden="true"></span>',
        unsafe_allow_html=True,
    )

    per_row = 1 if is_mobile else 3
    for row_start in range(0, len(orders), per_row):
        cols = st.columns(per_row, gap="medium")
        for col_idx, item in enumerate(orders[row_start : row_start + per_row]):
            with cols[col_idx]:
                _render_gallery_card(item)


def gallery_view(is_mobile: bool) -> None:
    """Alias — compatibilité tests et anciennes références."""
    render_projects_view(is_mobile)


# ── Dispatch ─────────────────────────────────────────────────────────────────

_render_topnav()

_active_view = _resolve_app_view()
st.session_state.app_view = _active_view
if _active_view == _VIEW_CREATION:
    creation_view(is_mobile)
elif _active_view == _VIEW_PROJECTS:
    render_projects_view(is_mobile)
elif _active_view == _VIEW_SHOP:
    render_shop_view(is_mobile)
else:
    render_create_view(is_mobile)

_render_footer()
