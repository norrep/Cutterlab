"""
Application web Cutterlab (Streamlit).
Interface utilisateur uniquement — logique métier dans config, presets, order_system.
"""

from __future__ import annotations

import base64
import hashlib
import html
import json
import urllib.parse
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
    get_tool_by_id,
    get_tool_by_product_type,
)
from stamp_engine import STAMP_MODE_FULL, StampParams
from ui_theme import (
    CONTOUR_STYLE_DEFAULT,
    CONTOUR_STYLE_DETAILED,
    CONTOUR_STYLE_SIMPLE,
    CUT_DEPTH_OPTIONS,
    CUT_DEPTH_TO_DEPTH,
    LABEL_ADJUST_DRAWING,
    LABEL_ADJUST_DRAWING_PROMPT,
    LABEL_CUT_DEPTH,
    HELP_CONTOUR_SMOOTH,
    HELP_CUT_DEPTH,
    HELP_FINE_DETAILS,
    HELP_IMPORT_FILE,
    IMPORT_FILE_FORMATS,
    IMPORT_PHOTO_HINT_ITEMS,
    IMPORT_PHOTO_HINT_TITLE,
    HELP_RESISTANCE,
    HELP_SIZE,
    HELP_STAMP_HANDLE,
    HELP_STAMP_RELIEF,
    HELP_STAMP_TYPE,
    LABEL_FINE_DETAILS,
    LABEL_RESISTANCE,
    LABEL_SIZE,
    LABEL_STAMP_RELIEF,
    LABEL_STAMP_TYPE,
    LABEL_VIEW_STRUCTURE,
    RESISTANCE_OPTIONS,
    RESISTANCE_TO_SOLIDITY,
    ContourStyle,
    delivery_estimate_label,
    format_price,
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
        "vector_fingerprint": None,
        "vector_crop_box": None,
        "vector_crop_max_side": None,
        "config_fingerprint": None,
        "generated_fingerprint": None,
        "product_type": config.DEFAULT_PRODUCT_TYPE,
        "selected_tool_id": config.DEFAULT_TOOL_ID,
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
    """Motif ou preview prêt — affiche les réglages du panneau gauche."""
    return bool(
        _get_preview() or st.session_state.get("motif_unlocked")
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
    st.session_state.vector_fingerprint = None
    st.session_state.vector_crop_box = None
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
    prev_wkt = st.session_state.get("vector_polygons_wkt")
    prev_crop = st.session_state.get("vector_crop_box")
    prev_svg = st.session_state.get("motif_svg_bytes")
    st.session_state.vector_polygons_wkt = _polygons_to_wkt(polygons)
    st.session_state.vector_crop_box = crop_box
    st.session_state.vector_fingerprint = settings_fp
    st.session_state.contour_ready = True
    st.session_state.motif_unlocked = True
    _sync_motif_svg_from_polygons()
    if (
        prev_fp != settings_fp
        or prev_wkt != st.session_state.get("vector_polygons_wkt")
        or prev_crop != crop_box
        or prev_svg != st.session_state.get("motif_svg_bytes")
    ):
        _clear_preview()
        st.session_state["_pending_preview_refresh"] = True


def _ensure_svg_motif(file_bytes: bytes) -> None:
    st.session_state.motif_svg_bytes = file_bytes
    st.session_state.contour_ready = True
    st.session_state.motif_unlocked = True


def _stamp_mode_from_session() -> str:
    """Mode d'empreinte tampon lu depuis la session (défaut : motif plein)."""
    if st.session_state.product_type != "stamp":
        return STAMP_MODE_FULL
    stamp_type_keys = list(STAMP_TYPE_OPTIONS.keys())
    stamp_type_label = st.session_state.get("stamp_type", stamp_type_keys[0])
    return STAMP_TYPE_OPTIONS.get(stamp_type_label, STAMP_MODE_FULL)


def _ensure_motif_svg_matches_product() -> None:
    """Resynchronise le SVG si l'outil ou l'empreinte tampon ne correspond plus."""
    if not st.session_state.get("vector_polygons_wkt"):
        return
    product = st.session_state.product_type
    motif_product = st.session_state.get("motif_product_type")
    stamp_mode = _stamp_mode_from_session()
    prev_stamp_mode = st.session_state.get("motif_stamp_mode")
    needs_sync = motif_product != product or (
        product == "stamp" and prev_stamp_mode != stamp_mode
    )
    if needs_sync:
        _sync_motif_svg_from_polygons()
        st.session_state.motif_stamp_mode = stamp_mode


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
    st.session_state.motif_svg_bytes = polygons_to_svg(prepared).encode("utf-8")
    st.session_state.motif_product_type = product
    if product == "stamp":
        st.session_state.motif_stamp_mode = _stamp_mode_from_session()


def _reset_all() -> None:
    _reset_motif()
    st.session_state.config_fingerprint = None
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
    """Slider Lissage pleine largeur — panneau recadrage."""
    st.markdown(
        '<span class="cutterlab-correction-lissage" aria-hidden="true"></span>',
        unsafe_allow_html=True,
    )
    col_slider, col_reset = st.columns([1, 0.07], gap="small")
    with col_slider:
        st.slider(
            "Lissage",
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
    if show_reset:
        col_widget, col_reset = st.columns(_PARAM_WIDGET_COLS)
        with col_widget:
            st.selectbox(
                label,
                options,
                index=default_index,
                help=help,
                key=key,
            )
        with col_reset:
            _param_reset_button(key, default, reset_key=f"reset_{key}")
    else:
        st.selectbox(
            label,
            options,
            index=default_index,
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
    if isinstance(crop_result, tuple):
        _, crop_box = crop_result
    else:
        crop_box = display_box
    st.session_state.vector_crop_max_side = max_side
    return _crop_full_from_box(pil_full, crop_box, scale_x, scale_y), crop_box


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

    try:
        result = vectorize_cropped_image(pil_to_bgr(cropped_pil), settings)
    except Exception:
        return

    _sync_raster_motif(result.polygons, crop_box, settings_fp)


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
    """CSS global (theme v2) + ajustements layout mobile."""
    st.markdown(
        "<style>\n"
        + theme_css()
        + modern_shell_css()
        + """
[data-testid="stSidebar"],
[data-testid="stSidebarCollapsedControl"] {
  display: none !important;
}
.cutterlab-param-reset [data-testid="stButton"],
[data-testid="stHorizontalBlock"]:has(.cutterlab-param-row) [data-testid="stColumn"]:has(.cutterlab-param-reset) [data-testid="stButton"] {
  margin-top: 1.85rem;
}
.cutterlab-param-reset--compact [data-testid="stButton"],
[data-testid="stHorizontalBlock"]:has(.cutterlab-param-row) [data-testid="stColumn"]:has(.cutterlab-param-reset) [data-testid="stButton"] {
  margin-top: 0.15rem;
}
[data-testid="stHorizontalBlock"]:has(.cutterlab-param-row) [data-testid="stColumn"]:has(.cutterlab-param-reset) [data-testid="stButton"] button {
  min-height: 2rem !important;
  height: 2rem !important;
  width: 2.25rem !important;
  min-width: 2.25rem !important;
  max-width: 2.25rem !important;
  padding: 0 !important;
}
[data-testid="stHorizontalBlock"]:has(.cutterlab-param-row) {
  align-items: flex-end !important;
  gap: 0.35rem !important;
}
[data-testid="stHorizontalBlock"]:has(.cutterlab-param-row) > [data-testid="stColumn"]:first-child {
  flex: 1 1 0 !important;
  min-width: 0 !important;
}
[data-testid="stHorizontalBlock"]:has(.cutterlab-param-row) > [data-testid="stColumn"]:last-child {
  flex: 0 0 2.25rem !important;
  max-width: 2.25rem !important;
}
@media (max-width: 768px) {
  :root { --cl-page-gutter: 1rem; }
  [data-testid="stVerticalBlock"]:not(:has(.cl-topnav)) .stButton > button,
  [data-testid="stVerticalBlock"]:not(:has(.cl-topnav)) .stDownloadButton > button {
    width: 100% !important;
  }
  [data-testid="stHorizontalBlock"]:has(.cutterlab-param-row) [data-testid="stColumn"]:has(.cutterlab-param-reset) [data-testid="stButton"] > button {
    width: 2.25rem !important;
    min-width: 2.25rem !important;
    max-width: 2.25rem !important;
  }
  .cutterlab-param-reset [data-testid="stButton"],
  [data-testid="stHorizontalBlock"]:has(.cutterlab-param-row) [data-testid="stColumn"]:has(.cutterlab-param-reset) [data-testid="stButton"] {
    margin-top: 1.55rem;
  }
}

/* Header — logo à gauche, menu à droite, alignés en hauteur */
[data-testid="stVerticalBlock"]:has(.cl-topnav) .stButton > button,
[data-testid="stVerticalBlock"]:has(.cl-topnav) [data-testid="baseButton-tertiary"] {
  border: none !important;
  box-shadow: none !important;
  outline: none !important;
  background: transparent !important;
  min-height: auto !important;
  height: auto !important;
  padding: 0 !important;
}
[data-testid="stVerticalBlock"]:has(.cl-topnav)
  > [data-testid="stLayoutWrapper"]
  > [data-testid="stHorizontalBlock"],
[data-testid="stVerticalBlock"]:has(.cl-topnav)
  > [data-testid="stHorizontalBlock"] {
  align-items: center !important;
  justify-content: space-between !important;
  display: flex !important;
  width: 100% !important;
  min-height: clamp(2rem, 4.5vw, 2.875rem) !important;
  gap: 1rem !important;
}
[data-testid="stVerticalBlock"]:has(.cl-topnav)
  > [data-testid="stLayoutWrapper"]
  > [data-testid="stHorizontalBlock"]
  > [data-testid="stColumn"],
[data-testid="stVerticalBlock"]:has(.cl-topnav)
  > [data-testid="stHorizontalBlock"]
  > [data-testid="stColumn"] {
  display: flex !important;
  flex-direction: column !important;
  justify-content: center !important;
  align-self: stretch !important;
  min-height: clamp(2rem, 4.5vw, 2.875rem) !important;
  padding-top: 0 !important;
  padding-bottom: 0 !important;
}
[data-testid="stVerticalBlock"]:has(.cl-topnav)
  > [data-testid="stLayoutWrapper"]
  > [data-testid="stHorizontalBlock"]
  > [data-testid="stColumn"]:has(.cl-brand-wrap),
[data-testid="stVerticalBlock"]:has(.cl-topnav)
  > [data-testid="stHorizontalBlock"]
  > [data-testid="stColumn"]:has(.cl-brand-wrap) {
  flex: 0 0 auto !important;
  min-width: max-content !important;
  width: auto !important;
  max-width: none !important;
  align-items: flex-start !important;
}
[data-testid="stColumn"]:has(.cl-brand-wrap) [data-testid="stMarkdownContainer"],
[data-testid="stColumn"]:has(.cl-brand-wrap) [data-testid="stMarkdownContainer"] p {
  width: auto !important;
  max-width: none !important;
  overflow: visible !important;
}
[data-testid="stVerticalBlock"]:has(.cl-topnav)
  > [data-testid="stLayoutWrapper"]
  > [data-testid="stHorizontalBlock"]
  > [data-testid="stColumn"]:has(.sa-nav-actions),
[data-testid="stVerticalBlock"]:has(.cl-topnav)
  > [data-testid="stHorizontalBlock"]
  > [data-testid="stColumn"]:has(.sa-nav-actions) {
  flex: 1 1 auto !important;
  width: auto !important;
  align-items: flex-end !important;
  margin-left: auto !important;
}
[data-testid="stColumn"]:has(.sa-nav-actions) {
  align-items: flex-end !important;
  justify-content: center !important;
}
[data-testid="stColumn"]:has(.sa-nav-actions) > [data-testid="stVerticalBlock"] {
  display: flex !important;
  flex-direction: column !important;
  align-items: flex-end !important;
  justify-content: center !important;
  min-height: clamp(2rem, 4.5vw, 2.875rem) !important;
  width: 100% !important;
}
[data-testid="stColumn"]:has(.sa-nav-actions) [data-testid="stHorizontalBlock"] {
  display: flex !important;
  flex-direction: row !important;
  flex-wrap: nowrap !important;
  justify-content: flex-end !important;
  align-items: center !important;
  gap: 1.75rem !important;
  width: auto !important;
  min-height: clamp(2rem, 4.5vw, 2.875rem) !important;
}
[data-testid="stColumn"]:has(.sa-nav-actions)
  [data-testid="stHorizontalBlock"]
  > [data-testid="stColumn"] {
  flex: 0 0 auto !important;
  width: auto !important;
  align-items: center !important;
  justify-content: center !important;
}
[data-testid="stColumn"]:has(.sa-nav-gallery),
[data-testid="stColumn"]:has(.sa-nav-contact) {
  align-items: center !important;
  justify-content: center !important;
  align-self: center !important;
  display: flex !important;
  flex-direction: column !important;
}
[data-testid="stElementContainer"]:has(.sa-nav-actions) {
  display: none !important;
  height: 0 !important;
  margin: 0 !important;
  padding: 0 !important;
}
[data-testid="stVerticalBlock"]:has(.cl-topnav)
  > [data-testid="stLayoutWrapper"]
  > [data-testid="stHorizontalBlock"]
  > [data-testid="stColumn"]:not(:has(.cl-brand-wrap)):not(:has(.sa-nav-actions)),
[data-testid="stVerticalBlock"]:has(.cl-topnav)
  > [data-testid="stHorizontalBlock"]
  > [data-testid="stColumn"]:not(:has(.cl-brand-wrap)):not(:has(.sa-nav-actions)) {
  flex: 1 1 auto !important;
  min-width: 0 !important;
}
[data-testid="stColumn"]:has(.cl-brand-wrap) .sa-logo {
  font-size: clamp(2rem, 4.5vw, 2.875rem) !important;
  font-weight: 900 !important;
  letter-spacing: -0.045em !important;
  line-height: 1 !important;
  height: clamp(2rem, 4.5vw, 2.875rem) !important;
  display: inline-block !important;
  text-align: left !important;
  white-space: nowrap !important;
  margin: 0 !important;
  padding: 0 !important;
  pointer-events: none !important;
  color: var(--cl-text) !important;
}
.cl-brand-wrap {
  display: none !important;
  height: 0 !important;
  width: 0 !important;
  overflow: hidden !important;
  position: absolute !important;
}
[data-testid="stColumn"]:has(.cl-brand-wrap) {
  flex: 0 0 auto !important;
  width: auto !important;
  min-width: 9rem !important;
  max-width: none !important;
}
[data-testid="stColumn"]:has(.cl-brand-wrap) [data-testid="stMarkdownContainer"],
[data-testid="stColumn"]:has(.cl-brand-wrap) [data-testid="stMarkdownContainer"] div {
  width: auto !important;
  max-width: none !important;
  overflow: visible !important;
}
[data-testid="stColumn"]:has(.cl-brand-wrap) > [data-testid="stVerticalBlock"] {
  display: flex !important;
  align-items: center !important;
  min-height: clamp(2rem, 4.5vw, 2.875rem) !important;
  width: auto !important;
}
[data-testid="stColumn"]:has(.cl-brand-wrap) .stButton > button p,
[data-testid="stColumn"]:has(.cl-brand-wrap) [data-testid="baseButton-tertiary"] p {
  display: none !important;
}
[data-testid="stColumn"]:has(.sa-nav-gallery) .stButton > button,
[data-testid="stColumn"]:has(.sa-nav-contact) .stButton > button {
  font-size: 0.9rem !important;
  font-weight: 500 !important;
  color: var(--cl-muted) !important;
  white-space: nowrap !important;
  line-height: 1 !important;
  min-height: 0 !important;
  height: auto !important;
  display: inline-flex !important;
  align-items: center !important;
}
[data-testid="stColumn"]:has(.sa-nav-gallery) .stButton,
[data-testid="stColumn"]:has(.sa-nav-contact) .stButton {
  width: auto !important;
  flex-shrink: 0 !important;
  display: flex !important;
  align-items: center !important;
  justify-content: center !important;
  height: clamp(2rem, 4.5vw, 2.875rem) !important;
  min-height: clamp(2rem, 4.5vw, 2.875rem) !important;
}
[data-testid="stColumn"]:has(.sa-nav-gallery) .stButton > button,
[data-testid="stColumn"]:has(.sa-nav-contact) .stButton > button {
  width: auto !important;
  min-width: 0 !important;
  margin: 0 !important;
  padding: 0 !important;
  overflow: visible !important;
}
[data-testid="stColumn"]:has(.sa-nav-gallery) .stButton > button:hover,
[data-testid="stColumn"]:has(.sa-nav-contact) .stButton > button:hover {
  color: var(--cl-text) !important;
  background: transparent !important;
}
[data-testid="stColumn"]:has(.sa-nav-gallery) .sa-nav-item.is-active {
  font-size: 0.9rem !important;
  font-weight: 600 !important;
  color: var(--cl-text) !important;
  text-align: right;
  display: inline-flex !important;
  align-items: center !important;
  justify-content: center !important;
  height: clamp(2rem, 4.5vw, 2.875rem) !important;
  min-height: clamp(2rem, 4.5vw, 2.875rem) !important;
  line-height: 1 !important;
  white-space: nowrap;
}
[data-testid="stElementContainer"]:has(.cl-topnav),
[data-testid="stElementContainer"]:has(.sa-nav-gallery),
[data-testid="stElementContainer"]:has(.sa-nav-contact) {
  display: none !important;
  height: 0 !important;
  margin: 0 !important;
  padding: 0 !important;
}
/* Header — overrides Streamlit column flex (logo gauche, nav droite) */
[data-testid="stVerticalBlock"]:has(.cl-topnav) [data-testid="stHorizontalBlock"] {
  justify-content: space-between !important;
  align-items: center !important;
}
[data-testid="stVerticalBlock"]:has(.cl-topnav)
  [data-testid="stHorizontalBlock"]
  > [data-testid="stColumn"]:first-child {
  flex: 0 0 auto !important;
  min-width: max-content !important;
  width: auto !important;
  max-width: none !important;
}
[data-testid="stVerticalBlock"]:has(.cl-topnav)
  [data-testid="stHorizontalBlock"]
  > [data-testid="stColumn"]:last-child {
  flex: 1 1 auto !important;
  min-width: 0 !important;
  width: auto !important;
  margin-left: auto !important;
  align-items: flex-end !important;
}
[data-testid="stVerticalBlock"]:has(.cl-topnav) .sa-logo {
  white-space: nowrap !important;
  display: inline-block !important;
  word-break: keep-all !important;
  overflow: visible !important;
}
[data-testid="stVerticalBlock"]:has(.cl-topnav) [data-testid="stMarkdownContainer"] .sa-logo {
  white-space: nowrap !important;
}
[data-testid="stVerticalBlock"]:has(.cl-topnav)
  [data-testid="stHorizontalBlock"]
  > [data-testid="stColumn"]:last-child
  > [data-testid="stVerticalBlock"],
[data-testid="stVerticalBlock"]:has(.cl-topnav)
  [data-testid="stHorizontalBlock"]
  > [data-testid="stColumn"]:last-child
  > [data-testid="stLayoutWrapper"]
  > [data-testid="stVerticalBlock"] {
  width: 100% !important;
  align-items: flex-end !important;
  justify-content: center !important;
}
[data-testid="stColumn"]:has(.sa-nav-actions) [data-testid="stHorizontalBlock"] {
  width: 100% !important;
  justify-content: flex-end !important;
  align-items: center !important;
  gap: 1.75rem !important;
}
[data-testid="stColumn"]:has(.sa-nav-actions)
  [data-testid="stHorizontalBlock"]
  > [data-testid="stColumn"]:first-child {
  flex: 1 1 auto !important;
  min-width: 0 !important;
  width: auto !important;
}
[data-testid="stColumn"]:has(.sa-nav-actions)
  [data-testid="stHorizontalBlock"]
  > [data-testid="stColumn"]:not(:first-child) {
  flex: 0 0 auto !important;
  width: auto !important;
  min-width: max-content !important;
}
[data-testid="stColumn"]:has(.sa-nav-gallery),
[data-testid="stColumn"]:has(.sa-nav-contact) {
  min-width: max-content !important;
  width: auto !important;
}

/* ui-build: 2026-06-10-home-grid-v2 — cartes HTML identiques + overlay cliquable */
[data-testid="stVerticalBlock"]:has(.sa-home-tools) > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"],
[data-testid="stVerticalBlock"]:has(.sa-home-tools) > [data-testid="stHorizontalBlock"],
[data-testid="stVerticalBlock"]:has(.sa-home-examples-grid) > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"],
[data-testid="stVerticalBlock"]:has(.sa-home-examples-grid) > [data-testid="stHorizontalBlock"],
[data-testid="stVerticalBlock"]:has(.sa-gallery-grid) > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"],
[data-testid="stVerticalBlock"]:has(.sa-gallery-grid) > [data-testid="stHorizontalBlock"] {
  gap: 0.75rem !important;
  align-items: stretch !important;
  width: 100% !important;
  flex-wrap: nowrap !important;
  margin-bottom: 0.75rem !important;
}
html body .stApp [data-testid="stVerticalBlock"]:has(.sa-home-tools) > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:has(.sa-product-card-slot),
html body .stApp [data-testid="stVerticalBlock"]:has(.sa-home-tools) > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:has(.sa-product-card-slot),
html body .stApp [data-testid="stVerticalBlock"]:has(.sa-home-examples-grid) > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:has(.sa-product-card-slot),
html body .stApp [data-testid="stVerticalBlock"]:has(.sa-home-examples-grid) > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:has(.sa-product-card-slot),
html body .stApp [data-testid="stVerticalBlock"]:has(.sa-gallery-grid) > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:has(.cl-gallery-card),
html body .stApp [data-testid="stVerticalBlock"]:has(.sa-gallery-grid) > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:has(.cl-gallery-card) {
  flex: 1 1 0 !important;
  width: 0 !important;
  min-width: 0 !important;
  max-width: none !important;
  align-self: stretch !important;
  display: flex !important;
  flex-direction: column !important;
  justify-content: flex-start !important;
}
[data-testid="stElementContainer"]:has(.sa-gallery-grid) {
  display: none !important;
  height: 0 !important;
  margin: 0 !important;
  padding: 0 !important;
  overflow: hidden !important;
}
[data-testid="stVerticalBlock"]:has(.sa-home-tools) .sa-product-card,
[data-testid="stVerticalBlock"]:has(.sa-home-examples-grid) .sa-product-card {
  height: 11rem !important;
  min-height: 11rem !important;
  max-height: 11rem !important;
  box-sizing: border-box !important;
  display: flex !important;
  flex-direction: column !important;
  overflow: hidden !important;
  border: 1.5px solid var(--cl-border-strong) !important;
  border-radius: var(--cl-radius) !important;
  background: var(--cl-surface) !important;
  box-shadow: 0 1px 0 rgba(17, 17, 17, 0.04), 0 2px 8px rgba(17, 17, 17, 0.06) !important;
  transition: border-color 0.15s, box-shadow 0.15s !important;
  margin: 0 !important;
  pointer-events: none !important;
}
[data-testid="stColumn"]:has(.sa-product-card-slot) > [data-testid="stVerticalBlock"] {
  gap: 0 !important;
  min-height: 11rem !important;
}
[data-testid="stColumn"]:has(.sa-product-card-slot):not(:has(.stButton)) > [data-testid="stVerticalBlock"] {
  justify-content: flex-start !important;
}
[data-testid="stColumn"]:has(.sa-product-card-slot):not(:has(.stButton)) [data-testid="stElementContainer"]:has(.sa-product-card-slot) {
  height: 11rem !important;
  min-height: 11rem !important;
  max-height: 11rem !important;
}
[data-testid="stColumn"]:has(.sa-product-card-slot) > [data-testid="stVerticalBlock"] > [data-testid="stElementContainer"] {
  margin: 0 !important;
  padding: 0 !important;
}
[data-testid="stColumn"]:has(.sa-product-card-slot) [data-testid="stElementContainer"]:has(.sa-product-card-slot) {
  margin: 0 !important;
  padding: 0 !important;
  min-height: 11rem !important;
}
[data-testid="stColumn"]:has(.sa-product-card-slot) [data-testid="stElementContainer"]:has(.stButton) {
  position: relative !important;
  width: 100% !important;
  height: 11rem !important;
  margin: -11rem 0 0 0 !important;
  padding: 0 !important;
  z-index: 2 !important;
}
[data-testid="stColumn"]:has(.sa-product-card-slot) .stButton {
  width: 100% !important;
  height: 100% !important;
  margin: 0 !important;
}
[data-testid="stColumn"]:has(.sa-product-card-slot) .stButton > button,
[data-testid="stColumn"]:has(.sa-product-card-slot) .stButton > button p {
  width: 100% !important;
  height: 100% !important;
  min-height: 100% !important;
  max-height: none !important;
  margin: 0 !important;
  padding: 0 !important;
}
[data-testid="stColumn"]:has(.sa-product-card-slot) .stButton > button {
  opacity: 0 !important;
  border: none !important;
  background: transparent !important;
  box-shadow: none !important;
  cursor: pointer !important;
}
[data-testid="stColumn"]:has(.sa-product-card-slot):has(.stButton:hover) .sa-product-card,
[data-testid="stColumn"]:has(.sa-product-card-slot):has(.stButton:focus-visible) .sa-product-card {
  border-color: var(--cl-text) !important;
  box-shadow: 0 2px 0 rgba(17, 17, 17, 0.05), 0 4px 16px rgba(17, 17, 17, 0.1) !important;
}
@media (max-width: 768px) {
  html body .stApp [data-testid="stVerticalBlock"]:has(.sa-home-tools) > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:empty,
  html body .stApp [data-testid="stVerticalBlock"]:has(.sa-home-tools) > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:empty,
  html body .stApp [data-testid="stVerticalBlock"]:has(.sa-home-examples-grid) > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:empty,
  html body .stApp [data-testid="stVerticalBlock"]:has(.sa-home-examples-grid) > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:empty,
  html body .stApp [data-testid="stVerticalBlock"]:has(.sa-gallery-grid) > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:has(.cl-gallery-card):empty,
  html body .stApp [data-testid="stVerticalBlock"]:has(.sa-gallery-grid) > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:has(.cl-gallery-card):empty {
    display: none !important;
  }
  [data-testid="stVerticalBlock"]:has(.sa-home-tools) .sa-product-card,
  [data-testid="stVerticalBlock"]:has(.sa-home-examples-grid) .sa-product-card {
    height: 10.5rem !important;
    min-height: 10.5rem !important;
    max-height: 10.5rem !important;
  }
  [data-testid="stColumn"]:has(.sa-product-card-slot) > [data-testid="stVerticalBlock"] {
    min-height: 10.5rem !important;
  }
  [data-testid="stColumn"]:has(.sa-product-card-slot) [data-testid="stElementContainer"]:has(.sa-product-card-slot) {
    min-height: 10.5rem !important;
  }
  [data-testid="stColumn"]:has(.sa-product-card-slot) [data-testid="stElementContainer"]:has(.stButton) {
    height: 10.5rem !important;
    margin-top: -10.5rem !important;
  }
}

/* Recadrage — deux panneaux harmonisés côte à côte */
html body .stApp [data-testid="stVerticalBlock"]:has(.cutterlab-correction-layout)
  [data-testid="stHorizontalBlock"]:has(.cl-correction-pane--photo) {
  align-items: stretch !important;
  gap: 0.75rem !important;
  width: 100% !important;
}
html body .stApp [data-testid="stVerticalBlock"]:has(.cutterlab-correction-layout)
  [data-testid="stHorizontalBlock"]:has(.cl-correction-pane--photo)
  > [data-testid="stColumn"] {
  flex: 1 1 0 !important;
  width: 0 !important;
  min-width: 0 !important;
}
[data-testid="stColumn"]:has(.cl-correction-pane--photo),
[data-testid="stColumn"]:has(.cl-correction-pane--shape) {
  background: var(--cl-surface) !important;
  border: 1px solid var(--cl-border) !important;
  border-radius: var(--cl-radius) !important;
  padding: 0.75rem 0.85rem 0.95rem !important;
  box-sizing: border-box !important;
  box-shadow: 0 1px 0 rgba(17, 17, 17, 0.04), 0 2px 8px rgba(17, 17, 17, 0.05) !important;
}
[data-testid="stColumn"]:has(.cl-correction-pane--photo) [data-testid="stCaptionContainer"],
[data-testid="stColumn"]:has(.cl-correction-pane--shape) [data-testid="stCaptionContainer"] {
  margin: 0 0 0.4rem 0 !important;
  padding: 0 !important;
}
[data-testid="stColumn"]:has(.cl-correction-pane--photo) [data-testid="stCaptionContainer"] p,
[data-testid="stColumn"]:has(.cl-correction-pane--shape) [data-testid="stCaptionContainer"] p {
  font-size: 0.8125rem !important;
  font-weight: 700 !important;
  color: var(--cl-text) !important;
  text-transform: none !important;
  letter-spacing: 0 !important;
  line-height: 1.3 !important;
  margin: 0 !important;
}
[data-testid="stColumn"]:has(.cl-correction-pane--photo) > [data-testid="stVerticalBlock"],
[data-testid="stColumn"]:has(.cl-correction-pane--shape) > [data-testid="stVerticalBlock"] {
  gap: 0 !important;
}
[data-testid="stColumn"]:has(.cl-correction-pane--shape) [data-testid="stElementContainer"]:has([data-testid="stImage"]) {
  margin: 0 !important;
  padding: 0 !important;
  display: flex !important;
  justify-content: flex-start !important;
  align-items: flex-start !important;
  width: 100% !important;
}
[data-testid="stColumn"]:has(.cl-correction-pane--shape) [data-testid="stImage"] {
  display: block !important;
  max-width: 100% !important;
  margin: 0 !important;
  padding: 0 !important;
  text-align: left !important;
}
[data-testid="stColumn"]:has(.cl-correction-pane--shape) [data-testid="stImage"] img {
  width: auto !important;
  max-width: 100% !important;
  object-fit: contain !important;
  object-position: left top !important;
  margin: 0 !important;
  display: block !important;
  border-radius: var(--cl-radius-sm) !important;
  border: 1px solid var(--cl-border) !important;
  background: var(--cl-bg-soft) !important;
}
[data-testid="stColumn"]:has(.cl-correction-pane--photo) [data-testid="stElementContainer"]:has(.cl-correction-hint),
[data-testid="stColumn"]:has(.cl-correction-pane--shape) [data-testid="stElementContainer"]:has(.cl-correction-empty),
[data-testid="stColumn"]:has(.cl-correction-pane--photo) [data-testid="stMarkdownContainer"]:has(.cl-correction-hint),
[data-testid="stColumn"]:has(.cl-correction-pane--shape) [data-testid="stMarkdownContainer"]:has(.cl-correction-empty) {
  margin: 0.75rem 0 0 0 !important;
  padding: 0 !important;
  width: 100% !important;
  max-width: none !important;
}
.cl-correction-hint,
.cl-correction-empty {
  font-size: 0.8125rem !important;
  color: var(--cl-muted) !important;
  line-height: 1.55 !important;
  margin: 0 !important;
  padding: 0 !important;
  text-align: left !important;
  white-space: normal !important;
  word-break: normal !important;
  overflow-wrap: anywhere !important;
}
.cl-correction-empty {
  text-align: left !important;
}
[data-testid="stVerticalBlock"]:has(.cutterlab-correction-layout)
  [data-testid="stColumn"]:has(.cutterlab-crop-focus) [data-testid="stCustomComponentV1"] {
  max-width: 100% !important;
  margin: 0 !important;
}
[data-testid="stElementContainer"]:has(.cutterlab-crop-focus),
[data-testid="stElementContainer"]:has(.cutterlab-tool-chips),
[data-testid="stElementContainer"]:has(.cutterlab-import-zone),
[data-testid="stElementContainer"]:has(.cutterlab-structure-toggle) {
  display: none !important;
  height: 0 !important;
  overflow: hidden !important;
  margin: 0 !important;
  padding: 0 !important;
}
[data-testid="stElementContainer"]:has(.cutterlab-shape-preview) {
  height: 0 !important;
  overflow: hidden !important;
  margin: 0 !important;
  padding: 0 !important;
}
[data-testid="stVerticalBlock"]:has(.cutterlab-correction-layout)
  [data-testid="stVerticalBlockBorderWrapper"] {
  margin-bottom: 0.65rem !important;
}
[data-testid="stElementContainer"]:has(.cl-correction-pane--photo),
[data-testid="stElementContainer"]:has(.cl-correction-pane--shape) {
  height: 0 !important;
  overflow: hidden !important;
  margin: 0 !important;
  padding: 0 !important;
}

/* Lissage — pleine largeur, lisible dans le panneau bas */
[data-testid="stVerticalBlock"]:has(.cutterlab-correction-lissage)
  [data-testid="stHorizontalBlock"]:has([data-testid="stSlider"]) {
  width: 100% !important;
  align-items: center !important;
  gap: 0.5rem !important;
}
html body .stApp [data-testid="stVerticalBlock"]:has(.cutterlab-correction-lissage)
  [data-testid="stHorizontalBlock"]:has([data-testid="stSlider"])
  > [data-testid="stColumn"]:first-child {
  flex: 1 1 0 !important;
  width: 0 !important;
  min-width: 0 !important;
  max-width: none !important;
}
html body .stApp [data-testid="stVerticalBlock"]:has(.cutterlab-correction-lissage)
  [data-testid="stHorizontalBlock"]:has([data-testid="stSlider"])
  > [data-testid="stColumn"]:last-child {
  flex: 0 0 2.5rem !important;
  width: 2.5rem !important;
  min-width: 2.5rem !important;
  max-width: 2.5rem !important;
}
[data-testid="stVerticalBlock"]:has(.cutterlab-correction-lissage) [data-testid="stSlider"],
[data-testid="stVerticalBlock"]:has(.cutterlab-correction-lissage) [data-testid="stSlider"] > div,
[data-testid="stVerticalBlock"]:has(.cutterlab-correction-lissage) [data-baseweb="slider"] {
  width: 100% !important;
  max-width: 100% !important;
}
[data-testid="stVerticalBlock"]:has(.cutterlab-correction-lissage) [data-testid="stWidgetLabel"] p,
[data-testid="stVerticalBlock"]:has(.cutterlab-correction-lissage) [data-testid="stWidgetLabel"] label {
  font-size: 0.8125rem !important;
  font-weight: 600 !important;
  color: var(--cl-text) !important;
  text-transform: none !important;
  letter-spacing: 0 !important;
  line-height: 1.3 !important;
}
[data-testid="stVerticalBlock"]:has(.cutterlab-correction-lissage)
  [data-testid="stColumn"]:has(.cutterlab-param-reset) [data-testid="stButton"] {
  margin-top: 0 !important;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cutterlab-bottom-control-panel)
  [data-testid="stHorizontalBlock"]:has([data-testid="stSlider"]) {
  align-items: center !important;
}
[data-testid="stElementContainer"]:has(.cutterlab-correction-lissage) {
  height: 0 !important;
  overflow: hidden !important;
  margin: 0 !important;
  padding: 0 !important;
}

[data-testid="stVerticalBlock"]:has(.cutterlab-tool-chips) [data-testid="stButton"] button {
  min-height: 3.25rem !important;
  padding: 0.45rem 0.35rem 0.4rem !important;
  font-size: 0.72rem !important;
  border-radius: var(--cl-radius-sm) !important;
}
[data-testid="stVerticalBlock"]:has(.cutterlab-tool-chips) [data-testid="stButton"] button p:first-child {
  font-size: 1.05rem !important;
}
.sa-product-visual {
  height: 4.25rem !important;
  aspect-ratio: auto !important;
  font-size: 1.65rem !important;
}
[data-testid="stVerticalBlock"]:has(.sa-home-examples-grid) .sa-product-visual--media {
  height: 5.75rem !important;
}
.sa-product-title {
  font-size: 0.88rem !important;
  padding: 0.55rem 0.85rem 0.2rem !important;
}
.sa-product-desc {
  font-size: 0.78rem !important;
  padding: 0 0.85rem 0.75rem !important;
  line-height: 1.4 !important;
}

/* Vue création — hiérarchie typographique */
.sa-creation-title {
  font-size: clamp(1.25rem, 2.2vw, 1.5rem) !important;
  font-weight: 800 !important;
  text-align: right !important;
  letter-spacing: -0.02em !important;
  margin: 0 !important;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .sa-creation-head)
  [data-testid="stColumn"]:not(:has(.sa-back-link)) {
  display: flex !important;
  justify-content: flex-end !important;
  align-items: center !important;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .sa-creation-head)
  [data-testid="stColumn"]:not(:has(.sa-back-link)) [data-testid="stMarkdownContainer"] {
  width: 100% !important;
  text-align: right !important;
}
.cl-stage-empty-title {
  font-size: 1.125rem !important;
}
.cl-stage-empty-desc,
.cutterlab-stage-hint {
  font-size: 0.8125rem !important;
}
.cutterlab-import-hint-title {
  font-size: 0.6875rem !important;
  font-weight: 600 !important;
  text-transform: uppercase !important;
  letter-spacing: 0.05em !important;
  color: var(--cl-muted) !important;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cutterlab-bottom-control-panel)
  [data-testid="stWidgetLabel"] label {
  font-size: 0.6875rem !important;
  font-weight: 600 !important;
  text-transform: uppercase !important;
  letter-spacing: 0.05em !important;
  color: var(--cl-muted) !important;
}

/* Petits détails — ligne dédiée sous les réglages, label horizontal */
[data-testid="stElementContainer"]:has(.cutterlab-fine-details-toggle) {
  display: none !important;
  height: 0 !important;
  margin: 0 !important;
  padding: 0 !important;
  overflow: hidden !important;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cutterlab-bottom-control-panel)
  [data-testid="stElementContainer"]:has([data-testid="stToggle"]) {
  margin-top: 0.35rem !important;
  max-width: 16rem !important;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cutterlab-bottom-control-panel)
  [data-testid="stToggle"] {
  width: 100% !important;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cutterlab-bottom-control-panel)
  [data-testid="stToggle"] [data-testid="stWidgetLabel"] p,
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cutterlab-bottom-control-panel)
  [data-testid="stToggle"] [data-testid="stWidgetLabel"] label {
  text-transform: none !important;
  letter-spacing: 0 !important;
  white-space: nowrap !important;
  font-size: 0.8125rem !important;
  font-weight: 600 !important;
  color: var(--cl-text) !important;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cutterlab-bottom-control-panel)
  [data-testid="stToggle"] label[data-baseweb="checkbox"] {
  white-space: nowrap !important;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cutterlab-bottom-control-panel)
  .stNumberInput input,
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cutterlab-bottom-control-panel)
  [data-baseweb="select"] > div {
  min-height: var(--cl-input-h) !important;
  border-radius: var(--cl-radius-sm) !important;
  font-size: 0.9375rem !important;
  font-weight: 600 !important;
  color: var(--cl-text) !important;
}

/* Taille — boutons − / + compacts autour du champ */
[data-testid="stElementContainer"]:has(.cutterlab-size-control),
[data-testid="stElementContainer"]:has(.cutterlab-size-step) {
  height: 0 !important;
  overflow: hidden !important;
  margin: 0 !important;
  padding: 0 !important;
}
[data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"]:has(.cutterlab-size-step)) {
  align-items: flex-end !important;
  gap: 0.3rem !important;
  width: 100% !important;
}
[data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"]:has(.cutterlab-size-step))
  > [data-testid="stColumn"]:first-child,
[data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"]:has(.cutterlab-size-step))
  > [data-testid="stColumn"]:last-child {
  flex: 0 0 2.25rem !important;
  width: 2.25rem !important;
  min-width: 2.25rem !important;
  max-width: 2.25rem !important;
}
[data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"]:has(.cutterlab-size-step))
  > [data-testid="stColumn"]:nth-child(2) {
  flex: 1 1 0 !important;
  min-width: 0 !important;
}
[data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"]:has(.cutterlab-size-step))
  > [data-testid="stColumn"]:has(.cutterlab-size-step) [data-testid="stButton"] {
  margin-top: 1.85rem !important;
}
[data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"]:has(.cutterlab-size-step))
  > [data-testid="stColumn"]:has(.cutterlab-size-step) [data-testid="stButton"] button {
  min-height: var(--cl-input-h) !important;
  height: var(--cl-input-h) !important;
  width: 2.25rem !important;
  min-width: 2.25rem !important;
  max-width: 2.25rem !important;
  padding: 0 !important;
  font-size: 1.125rem !important;
  font-weight: 700 !important;
  line-height: 1 !important;
}
[data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"]:has(.cutterlab-size-step))
  [data-testid="stNumberInput"] button,
[data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"]:has(.cutterlab-size-step))
  [data-testid="stNumberInputStepDown"],
[data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"]:has(.cutterlab-size-step))
  [data-testid="stNumberInputStepUp"] {
  display: none !important;
}
@media (max-width: 768px) {
  [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"]:has(.cutterlab-size-step))
    > [data-testid="stColumn"]:has(.cutterlab-size-step) [data-testid="stButton"] {
    margin-top: 1.55rem !important;
  }
  [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"]:has(.cutterlab-size-step))
    > [data-testid="stColumn"]:has(.cutterlab-size-step) [data-testid="stButton"] > button {
    width: 2.25rem !important;
    min-width: 2.25rem !important;
    max-width: 2.25rem !important;
  }
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cutterlab-bottom-control-panel)
  .cutterlab-hero-price .price-value {
  font-size: 1.625rem !important;
  font-weight: 800 !important;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cutterlab-bottom-control-panel)
  .cutterlab-hero-price .price-meta {
  font-size: 0.875rem !important;
  font-weight: 500 !important;
}
[data-testid="stVerticalBlock"]:has(.cutterlab-panel-row-actions)
  [data-testid="stHorizontalBlock"] {
  align-items: flex-end !important;
  gap: 1rem !important;
}
[data-testid="stVerticalBlock"]:has(.cutterlab-panel-row-actions)
  [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:has(.cutterlab-panel-price) {
  flex: 1 1 auto !important;
  min-width: 0 !important;
}
[data-testid="stVerticalBlock"]:has(.cutterlab-panel-row-actions)
  [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:has(.cutterlab-panel-action-btn) {
  flex: 0 0 11.25rem !important;
  width: 11.25rem !important;
  max-width: 11.25rem !important;
  min-width: 11.25rem !important;
  margin-left: auto !important;
}
[data-testid="stVerticalBlock"]:has(.cutterlab-panel-row-actions)
  [data-testid="stColumn"]:has(.cutterlab-panel-action-btn) .stButton,
[data-testid="stVerticalBlock"]:has(.cutterlab-panel-row-actions)
  [data-testid="stColumn"]:has(.cutterlab-panel-action-btn) [data-testid="stDownloadButton"] {
  width: 100% !important;
  max-width: 11.25rem !important;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cutterlab-creation-stage):has(.sa-stage-upload)
  [data-testid="stWidgetLabel"] p,
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cutterlab-creation-stage):has(.sa-stage-upload)
  [data-testid="stWidgetLabel"] label {
  font-size: 0.8125rem !important;
  font-weight: 600 !important;
  color: var(--cl-muted) !important;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cutterlab-creation-stage):has(.sa-stage-upload)
  [data-testid="stElementContainer"]:has([data-testid="stVerticalBlockBorderWrapper"]) {
  display: flex !important;
  justify-content: center !important;
  width: 100% !important;
}
[data-testid="stVerticalBlockBorderWrapper"]:has(.sa-stage-upload) {
  max-width: 26rem !important;
  width: calc(100% - 0.5rem) !important;
  margin: 0 auto !important;
}
[data-testid="stVerticalBlockBorderWrapper"]:has(.sa-stage-upload)
  [data-testid="stVerticalBlockBorder"] {
  border: 1.5px solid var(--cl-border-strong) !important;
  border-radius: var(--cl-radius) !important;
  background: var(--cl-surface) !important;
  box-shadow: 0 1px 0 rgba(17, 17, 17, 0.04), 0 4px 20px rgba(17, 17, 17, 0.07) !important;
}
[data-testid="stVerticalBlockBorderWrapper"]:has(.sa-stage-upload)
  [data-testid="stFileUploader"] button::after {
  content: "Choisir un fichier";
  font-size: 0.9rem !important;
  font-weight: 600 !important;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cutterlab-creation-stage):has(.cutterlab-stage-adjust)
  [data-testid="stElementContainer"]:has(.cutterlab-adjust-prompt)
  + [data-testid="stElementContainer"] {
  width: 100% !important;
  max-width: 28rem !important;
  margin: 0 auto !important;
}

/* Dialog Contact — centré viewport (largeur + hauteur) */
div[data-testid="stDialog"]:has(.sa-contact-dialog) {
  display: flex !important;
  align-items: center !important;
  justify-content: center !important;
  padding: 1.5rem !important;
  box-sizing: border-box !important;
}
div[data-testid="stDialog"]:has(.sa-contact-dialog) > div {
  display: flex !important;
  align-items: center !important;
  justify-content: center !important;
  width: 100% !important;
  min-height: 100% !important;
}
div[data-testid="stDialog"]:has(.sa-contact-dialog) div[role="dialog"] {
  margin: 0 !important;
  max-width: min(28rem, calc(100vw - 3rem)) !important;
  width: 100% !important;
}

/* Footer — ancré en bas de viewport */
[data-testid="stElementContainer"]:has(.cl-footer),
[data-testid="stMarkdownContainer"]:has(.cl-footer) {
  height: 0 !important;
  margin: 0 !important;
  padding: 0 !important;
  overflow: visible !important;
}
.cl-footer {
  position: fixed !important;
  left: 0 !important;
  right: 0 !important;
  bottom: 0 !important;
  top: auto !important;
  width: 100% !important;
  z-index: 50 !important;
  margin: 0 !important;
  padding: 0.65rem var(--cl-page-gutter)
    calc(0.65rem + env(safe-area-inset-bottom, 0px)) !important;
  border-top: 1px solid var(--cl-border) !important;
  background: rgba(255, 255, 255, 0.96) !important;
  backdrop-filter: blur(10px);
  text-align: center !important;
  font-size: 0.82rem !important;
  color: var(--cl-muted) !important;
  box-sizing: border-box !important;
}
.block-container {
  padding-bottom: calc(2.5rem + var(--cl-footer-h)) !important;
}
.block-container:has(.cutterlab-panel-row) {
  padding-bottom: calc(13rem + var(--cl-footer-h)) !important;
}
[data-testid="stVerticalBlock"]:has(.cutterlab-panel-row-actions)
  .stButton > button[kind="primary"],
[data-testid="stVerticalBlock"]:has(.cutterlab-panel-row-actions)
  .stButton > button[data-testid="baseButton-primary"] {
  width: 100% !important;
  min-height: var(--cl-btn-h) !important;
  visibility: visible !important;
  opacity: 1 !important;
}
[data-testid="stElementContainer"]:has(.cutterlab-stl-download) {
  display: none !important;
  height: 0 !important;
  overflow: hidden !important;
  margin: 0 !important;
  padding: 0 !important;
}
[data-testid="stVerticalBlock"]:has(.cutterlab-panel-row-actions)
  [data-testid="stDownloadButton"] {
  display: block !important;
  visibility: visible !important;
  opacity: 1 !important;
  width: 100% !important;
  margin-top: 0.35rem !important;
}
[data-testid="stVerticalBlock"]:has(.cutterlab-panel-row-actions)
  [data-testid="stDownloadButton"] > button {
  width: 100% !important;
  min-height: var(--cl-btn-h) !important;
  visibility: visible !important;
  opacity: 1 !important;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cutterlab-bottom-control-panel) {
  bottom: var(--cl-footer-h) !important;
}

/* Galerie — boutons Rééditer / Fichier 3D côte à côte, compacts */
html body .stApp [data-testid="stColumn"]:has(.cl-gallery-card)
  [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {
  flex: 1 1 0 !important;
  width: auto !important;
  min-width: 0 !important;
  max-width: none !important;
  display: block !important;
  visibility: visible !important;
  overflow: visible !important;
}
html body .stApp [data-testid="stColumn"]:has(.cl-gallery-card)
  [data-testid="stHorizontalBlock"] .stButton > button,
html body .stApp [data-testid="stColumn"]:has(.cl-gallery-card)
  [data-testid="stHorizontalBlock"] .stDownloadButton > button {
  min-height: 2.25rem !important;
  height: 2.25rem !important;
  max-height: 2.25rem !important;
  font-size: 0.8125rem !important;
  opacity: 1 !important;
  visibility: visible !important;
  display: inline-flex !important;
  align-items: center !important;
  justify-content: center !important;
  padding: 0 0.5rem !important;
}
html body .stApp [data-testid="stColumn"]:has(.cl-gallery-card)
  [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:first-child
  .stButton > button {
  background: var(--cl-accent) !important;
  border-color: var(--cl-accent) !important;
  color: var(--cl-on-accent) !important;
}

</style>
""",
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


def _render_tool_chips() -> None:
    tool_ids = [tool.id for tool in TOOL_OPTIONS]
    current_id = st.session_state.get("selected_tool_id", config.DEFAULT_TOOL_ID)
    if current_id not in tool_ids:
        current_id = config.DEFAULT_TOOL_ID
    st.markdown(
        '<span class="cutterlab-tool-chips" aria-hidden="true"></span>',
        unsafe_allow_html=True,
    )
    cols = st.columns(len(TOOL_OPTIONS), gap="small")
    for column, tool in zip(cols, TOOL_OPTIONS):
        with column:
            is_selected = tool.id == current_id
            soon = not tool.available
            btn_type = "primary" if is_selected else "secondary"
            st.button(
                f"{tool.icon}\n{tool.label}",
                key=f"tool_chip_{tool.id}",
                use_container_width=True,
                type=btn_type,
                disabled=soon,
                on_click=_apply_tool_selection if not soon else None,
                args=(tool.id,) if not soon else None,
            )
    selected_tool = get_tool_by_id(current_id)
    if selected_tool:
        st.markdown(
            f'<p class="cutterlab-tool-selected-desc">{selected_tool.why}</p>',
            unsafe_allow_html=True,
        )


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


def _render_stage_upload() -> None:
    """Import du dessin — carte unique centrée dans la scène."""
    with st.container(border=True):
        st.markdown(
            '<span class="sa-stage-upload" aria-hidden="true"></span>'
            '<div class="cl-stage-upload-head">'
            '<p class="cl-stage-upload-title">Importez votre dessin</p>'
            '<p class="cl-stage-upload-lead">Votre outil 3D apparaîtra ici.</p>'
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


def _render_import_bar() -> None:
    st.markdown(
        '<span class="cutterlab-import-zone" aria-hidden="true"></span>',
        unsafe_allow_html=True,
    )
    st.markdown(_import_photo_hint_html(), unsafe_allow_html=True)
    uploaded = st.file_uploader(
        "Importer un dessin",
        type=["svg", "png", "jpg", "jpeg"],
        label_visibility="collapsed",
        help=HELP_IMPORT_FILE,
        key="main_file_uploader",
    )
    _handle_file_upload(uploaded)


    return bool(st.session_state[key])


def _render_fine_details_toggle(*, compact: bool = False) -> bool:
    """Toggle « Petits détails » — ligne dédiée en mode compact dock bas."""
    if compact:
        st.markdown(
            '<span class="cutterlab-fine-details-toggle" aria-hidden="true"></span>',
            unsafe_allow_html=True,
        )
    return _param_toggle(
        LABEL_FINE_DETAILS,
        FINE_DETAILS_DEFAULT,
        key="fine_details",
        help=HELP_FINE_DETAILS,
        show_reset=False,
    )


def _render_quick_settings(*, compact: bool = False) -> None:
    if st.session_state.product_type == "cutter":
        c1, c2, c3 = st.columns(3, gap="small")
        with c1:
            _param_size_input(
                LABEL_SIZE,
                config.CUTTER_WIDTH_MIN,
                config.CUTTER_WIDTH_MAX,
                config.CUTTER_WIDTH_DEFAULT,
                1.0,
                key="cutter_width_mm",
                help=HELP_SIZE,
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
            _param_selectbox(
                LABEL_RESISTANCE,
                RESISTANCE_OPTIONS,
                DEFAULT_SOLIDITY_INDEX,
                key="cutter_resistance_ui",
                help=HELP_RESISTANCE,
                show_reset=False,
            )
        if compact:
            _render_fine_details_toggle(compact=True)
            return
    else:
        stamp_type_options = list(STAMP_TYPE_OPTIONS.keys())
        if compact:
            c1, c2, c3, c4 = st.columns(4, gap="small")
        else:
            c1, c2, c3, c4 = st.columns(4)
        with c1:
            _param_size_input(
                LABEL_SIZE,
                config.STAMP_WIDTH_MIN,
                config.STAMP_WIDTH_MAX,
                config.STAMP_WIDTH_DEFAULT,
                1.0,
                key="stamp_width_mm",
                help=HELP_SIZE,
            )
        with c2:
            _param_selectbox(
                LABEL_STAMP_TYPE,
                stamp_type_options,
                0,
                key="stamp_type",
                help=HELP_STAMP_TYPE,
                show_reset=False,
            )
        with c3:
            _param_selectbox(
                LABEL_STAMP_RELIEF,
                RELIEF_OPTIONS,
                DEFAULT_RELIEF_INDEX,
                key="stamp_relief",
                help=HELP_STAMP_RELIEF,
                show_reset=False,
            )
        with c4:
            _param_selectbox(
                "Poignée",
                HANDLE_SIZE_OPTIONS,
                DEFAULT_HANDLE_INDEX,
                key="stamp_handle_size",
                help=HELP_STAMP_HANDLE,
                show_reset=False,
            )
        if compact:
            _render_fine_details_toggle(compact=True)
            return

    _render_fine_details_toggle()


def _open_adjust_drawing() -> None:
    st.session_state.adjust_drawing_open = True
    st.session_state.correction_mode = True
    st.session_state.use_manual_crop = True


def _close_adjust_drawing() -> None:
    st.session_state.adjust_drawing_open = False
    st.session_state.correction_mode = False
    st.session_state.use_manual_crop = False
    st.session_state.pop("vector_crop_box", None)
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


def _render_adjust_drawing_prompt() -> None:
    st.markdown(
        '<span class="cutterlab-adjust-prompt" aria-hidden="true"></span>',
        unsafe_allow_html=True,
    )
    st.button(
        LABEL_ADJUST_DRAWING_PROMPT,
        key="open_adjust_drawing",
        use_container_width=True,
        on_click=_open_adjust_drawing,
    )


def _render_stage_adjust_prompt() -> None:
    """Lien discret sous la preview 3D — ouvre les réglages dans le panneau bas."""
    if not _get_preview():
        return
    if st.session_state.get("adjust_drawing_open"):
        return
    st.markdown(
        '<span class="cutterlab-stage-adjust" aria-hidden="true"></span>',
        unsafe_allow_html=True,
    )
    _render_adjust_drawing_prompt()


def _render_panel_divider() -> None:
    st.markdown(
        '<div class="cutterlab-panel-divider"></div>', unsafe_allow_html=True
    )


def _render_adjust_drawing_section(is_mobile: bool) -> None:
    """Recadrage et détection — au-dessus des réglages outil quand ouvert."""
    if not _configurator_ready():
        return
    if not st.session_state.get("adjust_drawing_open"):
        return
    _render_panel_divider()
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
            st.caption("Forme détectée")
            try:
                result = vectorize_cropped_image(pil_to_bgr(cropped_pil), settings)
                preview_polys = _preview_polygons_for_session(
                    result.polygons, contour_cleanup
                )
                _render_detected_shape_preview(
                    result.cropped_bgr, preview_polys, max_side=shape_max
                )
                st.session_state.vector_contour_cleanup = contour_cleanup
                _sync_raster_motif(result.polygons, crop_box, settings_fp)
                return True
            except Exception:
                st.markdown(
                    '<p class="cl-correction-empty">Aucune forme détectée</p>',
                    unsafe_allow_html=True,
                )
                return False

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
        resistance = st.session_state.get(
            "cutter_resistance_ui", RESISTANCE_OPTIONS[DEFAULT_SOLIDITY_INDEX]
        )
        solidity = RESISTANCE_TO_SOLIDITY.get(
            resistance,
            RESISTANCE_TO_SOLIDITY[RESISTANCE_OPTIONS[DEFAULT_SOLIDITY_INDEX]],
        )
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
    stamp_type_keys = list(STAMP_TYPE_OPTIONS.keys())
    stamp_type_label = st.session_state.get("stamp_type", stamp_type_keys[0])
    stamp_mode = STAMP_TYPE_OPTIONS.get(stamp_type_label, STAMP_MODE_FULL)
    handle_size = st.session_state.get(
        "stamp_handle_size", HANDLE_SIZE_OPTIONS[DEFAULT_HANDLE_INDEX]
    )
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


@st.fragment
def _render_hero_preview(is_mobile: bool) -> None:
    summary = _get_preview()
    preview_height = (
        PREVIEW_STAGE_HEIGHT_MOBILE if is_mobile else PREVIEW_STAGE_HEIGHT_DESKTOP
    )
    hero_classes = "cutterlab-hero-slot"
    with st.container(border=True):
        st.markdown(
            f'<span class="{hero_classes}" aria-hidden="true"></span>',
            unsafe_allow_html=True,
        )
        if summary and (summary.mesh is not None or summary.preview_figure):
            show_internal = bool(st.session_state.get("show_structure"))
            _render_product_preview(
                summary, show_internal=show_internal, height=preview_height
            )
            _render_structure_toggle()
        elif st.session_state.get("last_gen_error"):
            st.error(st.session_state.last_gen_error)
        elif st.session_state.get("motif_unlocked"):
            st.markdown(
                '<p class="cutterlab-hero-loading">Création en cours…</p>',
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                '<p class="cutterlab-hero-empty">'
                "Importez un dessin pour créer votre outil</p>",
                unsafe_allow_html=True,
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


def _render_config_panel(
    is_mobile: bool, *, before_pipeline: bool = False, after_pipeline: bool = False
) -> None:
    """Colonne configuration : outil, import, réglages, ajustement."""
    if before_pipeline:
        _render_tool_chips()
        st.markdown(
            '<div class="cutterlab-panel-divider"></div>', unsafe_allow_html=True
        )
        _render_import_bar()
        if _has_uploaded_motif():
            st.markdown(
                '<div class="cutterlab-panel-divider"></div>', unsafe_allow_html=True
            )
            if _configurator_ready():
                _render_adjust_drawing_section(is_mobile)
            _render_quick_settings()
        return

    if after_pipeline:
        return


def _render_sticky_preview_column(is_mobile: bool) -> None:
    """Colonne gauche desktop : preview + prix + commande."""
    if not is_mobile:
        st.markdown(
            '<div class="cutterlab-preview-sticky-marker" aria-hidden="true"></div>',
            unsafe_allow_html=True,
        )
    _render_hero_preview(is_mobile)
    if _get_preview():
        _render_price_strip()
        _render_order_block()
        _render_stl_download()


def _submit_order(prenom: str, email: str) -> None:
    """Enregistre la commande sur disque — uniquement après coordonnées client."""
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
    updated_config = update_order_customer(order.order_dir, prenom, email)
    email_ok, email_msg = send_order_email(order.order_dir, updated_config)
    st.session_state.saved_order_dir = order.order_dir
    st.session_state.order_confirmed = True
    st.session_state.customer_prenom = prenom.strip()
    st.session_state.order_email_sent = email_ok
    st.session_state.order_email_msg = email_msg


@st.dialog("Commander cet outil")
def _order_dialog() -> None:
    """Pop-up prénom + e-mail avant enregistrement dans data/orders."""
    st.markdown(
        "Indiquez vos coordonnées pour finaliser la commande. "
        "Nous vous recontacterons très bientôt."
    )
    with st.form("order_dialog_form"):
        prenom = st.text_input("Prénom")
        email = st.text_input("E-mail")
        submitted = st.form_submit_button(
            "Confirmer la commande",
            type="primary",
            use_container_width=True,
        )

    if st.button("Annuler", use_container_width=True, key="cancel_order_dialog"):
        st.rerun()

    if submitted:
        prenom_clean = prenom.strip()
        email_clean = email.strip()
        if not prenom_clean or not email_clean or "@" not in email_clean:
            st.error("Indiquez votre prénom et une adresse e-mail valide.")
            return
        try:
            _submit_order(prenom_clean, email_clean)
            st.rerun()
        except Exception as err:
            st.error(f"Impossible d'enregistrer la commande : {err}")


def _render_order_block() -> None:
    summary = _get_preview()
    if st.session_state.get("order_confirmed"):
        st.success(
            f"Merci {st.session_state.get('customer_prenom', '')} ! "
            "Nous vous recontactons très bientôt."
        )
        if st.session_state.get("order_email_sent") is False:
            st.caption(
                "⚠️ Notification interne non envoyée — "
                "vérifiez la configuration e-mail (secrets SMTP)."
            )
        return

    st.markdown(
        '<span class="cutterlab-order-action" aria-hidden="true"></span>',
        unsafe_allow_html=True,
    )
    if st.button(
        "Commander cet outil",
        type="primary",
        use_container_width=True,
        key="open_order_dialog",
        disabled=summary is None,
    ):
        _order_dialog()


def _render_structure_toggle() -> bool:
    """Interrupteur vue produit / vue technique — sous la preview 3D."""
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
        with st.spinner("Création de votre outil…"):
            _auto_preview()
    else:
        _auto_preview()


def _run_instant_configurator(is_mobile: bool) -> None:
    if is_mobile:
        _render_config_panel(is_mobile, before_pipeline=True)
        _run_pipeline(is_mobile)
        _render_config_panel(is_mobile, after_pipeline=True)
        _render_sticky_preview_column(is_mobile)
    else:
        left_col, right_col = st.columns([5, 7], gap="medium")
        with right_col:
            _render_config_panel(is_mobile, before_pipeline=True)
        _run_pipeline(is_mobile)
        with left_col:
            _render_sticky_preview_column(is_mobile)
        with right_col:
            _render_config_panel(is_mobile, after_pipeline=True)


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
        flip_y = True
    else:
        from stamp_engine import prepare_mesh_for_preview

        frame_origin = info.imprint_frame_origin
        flip_y = False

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
                )
            except Exception:
                pass

    return build_clean_preview_figure(
        mesh,
        frame_origin,
        prepare_mesh_for_preview,
        height=height,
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

    preview_key = st.session_state.get("generated_fingerprint", "preview")
    st.plotly_chart(
        preview_fig,
        use_container_width=True,
        key=f"preview_{preview_key}_{'debug' if show_internal else 'clean'}",
    )


def _render_stl_download() -> None:
    """Téléchargement STL — action secondaire, depuis la preview en mémoire."""
    stl_bytes = _resolve_stl_bytes()
    if not stl_bytes:
        return
    st.markdown(
        '<span class="cutterlab-stl-download" aria-hidden="true"></span>',
        unsafe_allow_html=True,
    )
    st.download_button(
        "Télécharger le fichier 3D",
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

_VIEW_HOME = "home"
_VIEW_CREATION = "creation"
_VIEW_GALLERY = "gallery"

_CONTACT_EMAIL = config.FEEDBACK_EMAIL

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
_EXAMPLES_CARD_PREVIEW_PATH = config.EXAMPLES_DIR / "tampon.gif"
_EXAMPLES_CARD_PREVIEW_URI: str | None = None


def _media_mime(data: bytes) -> str:
    if data[:6] in (b"GIF87a", b"GIF89a"):
        return "image/gif"
    if data[:3] == b"\xff\xd8\xff":
        return "image/jpeg"
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return "image/png"
    return "application/octet-stream"


def _example_card_preview_uri() -> str | None:
    """Data URI du GIF tampon pour les cartes exemples (examples/tampon.gif)."""
    global _EXAMPLES_CARD_PREVIEW_URI
    if _EXAMPLES_CARD_PREVIEW_URI is not None:
        return _EXAMPLES_CARD_PREVIEW_URI
    path = _EXAMPLES_CARD_PREVIEW_PATH
    if not path.is_file():
        return None
    data = path.read_bytes()
    if len(data) < 64:
        return None
    mime = _media_mime(data)
    if mime == "application/octet-stream":
        return None
    _EXAMPLES_CARD_PREVIEW_URI = (
        f"data:{mime};base64,{base64.b64encode(data).decode('ascii')}"
    )
    return _EXAMPLES_CARD_PREVIEW_URI


def _set_view(view: str) -> None:
    st.session_state.app_view = view


def _start_creation(tool_id: str | None = None) -> None:
    """Bascule en mode création, en pré-sélectionnant un outil au besoin."""
    st.session_state.order_confirmed = False
    if tool_id:
        _apply_tool_selection(tool_id)
    st.session_state.app_view = _VIEW_CREATION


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
    else:
        st.session_state.stamp_width_mm = width_mm
        st.session_state.stamp_relief = tool_settings.get(
            "relief", RELIEF_OPTIONS[DEFAULT_RELIEF_INDEX]
        )
        st.session_state.stamp_handle_size = tool_settings.get(
            "handle_size", HANDLE_SIZE_OPTIONS[DEFAULT_HANDLE_INDEX]
        )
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
def _contact_dialog() -> None:
    st.markdown(
        '<span class="sa-contact-dialog" aria-hidden="true"></span>',
        unsafe_allow_html=True,
    )
    subject = urllib.parse.quote("Avis Cutterlab")
    feedback_mail = f"mailto:{config.FEEDBACK_EMAIL}?subject={subject}"
    st.write("Une question, une remarque, un retour sur l'app ? On vous répond vite.")
    st.markdown(f"**E-mail :** [{_CONTACT_EMAIL}](mailto:{_CONTACT_EMAIL})")
    st.markdown(f"[Signaler un bug ou proposer une idée]({feedback_mail})")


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


def _render_topnav() -> None:
    """Header minimal — logo + menu texte sur une seule ligne."""
    view = st.session_state.get("app_view", _VIEW_HOME)
    bar = st.container(border=False)
    with bar:
        st.markdown(
            '<span class="cl-topnav" aria-hidden="true"></span>',
            unsafe_allow_html=True,
        )
        c_logo, c_nav = st.columns([1, 1], gap="medium")
        with c_logo:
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
                args=(_VIEW_HOME,),
            )
        with c_nav:
            st.markdown(
                '<span class="sa-nav-actions" aria-hidden="true"></span>',
                unsafe_allow_html=True,
            )
            c_sp, c_gallery, c_contact = st.columns([4, 1, 1], gap="medium")
            with c_sp:
                st.empty()
            with c_gallery:
                st.markdown(
                    '<span class="sa-nav-gallery" aria-hidden="true"></span>',
                    unsafe_allow_html=True,
                )
                if view == _VIEW_GALLERY:
                    st.markdown(
                        '<span class="sa-nav-item is-active">Mes projets</span>',
                        unsafe_allow_html=True,
                    )
                else:
                    st.button(
                        "Mes projets",
                        key="nav_gallery",
                        type="tertiary",
                        on_click=_set_view,
                        args=(_VIEW_GALLERY,),
                    )
            with c_contact:
                st.markdown(
                    '<span class="sa-nav-contact" aria-hidden="true"></span>',
                    unsafe_allow_html=True,
                )
                st.button(
                    "Contact",
                    key="nav_contact",
                    type="tertiary",
                    on_click=_request_contact,
                )

    if st.session_state.pop("_open_contact_dialog", False):
        _contact_dialog()


def _home_product_card_html(
    *,
    icon: str,
    title: str,
    description: str,
    soon: bool = False,
    preview_media: bool = False,
    preview_uri: str | None = None,
    preview_alt: str = "",
) -> str:
    """Carte produit accueil — même structure pour actif et bientôt."""
    soon_cls = " sa-product-card--soon" if soon else ""
    if preview_media:
        visual = '<div class="sa-product-visual sa-product-visual--media" aria-hidden="true"></div>'
    elif preview_uri:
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
        f"{visual}"
        f'<p class="sa-product-title">{html.escape(title)}</p>'
        f'<p class="sa-product-desc">{html.escape(description)}</p>'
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


def _render_example_card(
    item: _HomeInspiration, *, col, preview_media: bool
) -> None:
    """Carte exemple cliquable — même style que les cartes outils."""
    with col:
        card = _home_product_card_html(
            icon=item.icon,
            title=item.title,
            description=item.kind,
            preview_media=preview_media,
        )
        st.markdown(
            f'<div class="sa-product-card-slot sa-example-{item.id}">{card}</div>',
            unsafe_allow_html=True,
        )
        st.button(
            item.title,
            key=f"home_insp_{item.id}",
            type="secondary",
            use_container_width=True,
            on_click=_open_home_inspiration,
            args=(item.id,),
        )


def _render_home_inspirations(is_mobile: bool) -> None:
    preview_uri = _example_card_preview_uri()
    preview_media = preview_uri is not None
    st.markdown(
        '<div class="sa-home-examples">'
        '<h2 class="sa-home-section-title">Exemples &amp; inspirations</h2>'
        '<p class="sa-home-section-lead">'
        "Essayez un dessin type pour voir le résultat, ou partez de votre propre fichier."
        "</p></div>",
        unsafe_allow_html=True,
    )
    if preview_uri:
        st.markdown(
            "<style>"
            '[data-testid="stVerticalBlock"]:has(.sa-home-examples-grid) '
            ".sa-product-visual--media {"
            f"background-image: url({json.dumps(preview_uri)});"
            "background-size: cover; background-position: center; "
            "background-repeat: no-repeat;"
            "}"
            "</style>",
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
            _render_example_card(item, col=cols[col_idx], preview_media=preview_media)


def _render_product_card(tool, *, col) -> None:
    """Carte produit cliquable — grille type StickerApp."""
    with col:
        card = _home_product_card_html(
            icon=tool.icon,
            title=tool.label,
            description=tool.short_description,
            soon=not tool.available,
        )
        st.markdown(
            f'<div class="sa-product-card-slot sa-product-{tool.id}">{card}</div>',
            unsafe_allow_html=True,
        )
        if not tool.available:
            return
        st.button(
            tool.label,
            key=f"home_tool_{tool.id}",
            type="secondary",
            use_container_width=True,
            on_click=_start_creation,
            args=(tool.id,),
        )


# ── Vue d'accueil ────────────────────────────────────────────────────────────


def home_view(is_mobile: bool) -> None:
    """Accueil type StickerApp : titre + grille produits."""
    st.markdown(
        '<div class="sa-page-head">'
        "<h1>Créez vos outils</h1>"
        f'<p class="sa-lead">{config.APP_CAPTION}</p>'
        "</div>",
        unsafe_allow_html=True,
    )

    st.markdown(
        '<span class="sa-home-tools" aria-hidden="true"></span>',
        unsafe_allow_html=True,
    )

    per_row = 2 if is_mobile else 3
    for row_start in range(0, len(TOOL_OPTIONS), per_row):
        cols = st.columns(per_row, gap="medium")
        for col_idx, tool in enumerate(TOOL_OPTIONS[row_start : row_start + per_row]):
            _render_product_card(tool, col=cols[col_idx])

    _render_home_inspirations(is_mobile)

    # Styles home en dernier — priorité sur les styles Streamlit (emotion)
    st.markdown(
        """
<style>
html body .stApp [data-testid="stVerticalBlock"]:has(.sa-home-tools) > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"],
html body .stApp [data-testid="stVerticalBlock"]:has(.sa-home-tools) > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"],
html body .stApp [data-testid="stVerticalBlock"]:has(.sa-home-examples-grid) > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"],
html body .stApp [data-testid="stVerticalBlock"]:has(.sa-home-examples-grid) > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {
  flex: 1 1 0 !important;
  width: 0 !important;
  min-width: 0 !important;
  max-width: none !important;
}
</style>
        """,
        unsafe_allow_html=True,
    )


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
        _render_structure_toggle()
        _render_stage_adjust_prompt()
    elif st.session_state.get("last_gen_error"):
        st.error(st.session_state.last_gen_error)
        if not _has_uploaded_motif():
            _render_stage_upload()
    elif st.session_state.get("motif_unlocked") or _has_uploaded_motif():
        st.markdown(
            '<p class="cutterlab-stage-hint">Création en cours…</p>',
            unsafe_allow_html=True,
        )
    else:
        _render_stage_upload()


def _panel_tool_label(tool) -> str:
    return f"{tool.icon} {tool.label}"


def _apply_panel_tool() -> None:
    """Callback du sélecteur d'outil compact (barre du bas)."""
    label = st.session_state.get("panel_tool_select")
    for tool in TOOL_OPTIONS:
        if tool.available and _panel_tool_label(tool) == label:
            _apply_tool_selection(tool.id)
            return


def _render_compact_tool_selector() -> None:
    """Sélecteur d'outil compact (outils disponibles uniquement).

    L'état du widget est resynchronisé à chaque run sur ``selected_tool_id`` :
    une sélection faite ailleurs (carte d'accueil, « Nouvel outil ») reste
    prioritaire, et le callback applique les changements faits ici.
    """
    available = [tool for tool in TOOL_OPTIONS if tool.available]
    ids = [tool.id for tool in available]
    labels = [_panel_tool_label(tool) for tool in available]
    label_by_id = dict(zip(ids, labels))
    current = st.session_state.get("selected_tool_id", config.DEFAULT_TOOL_ID)
    if current not in ids:
        current = ids[0]
    st.session_state["panel_tool_select"] = label_by_id[current]
    st.markdown(
        '<p class="cutterlab-panel-section-title">Outil</p>',
        unsafe_allow_html=True,
    )
    st.selectbox(
        "Outil",
        labels,
        key="panel_tool_select",
        label_visibility="collapsed",
        on_change=_apply_panel_tool,
    )


def _render_panel_inputs(is_mobile: bool) -> None:
    """Contrôles du panneau bas (sans import — géré dans la scène)."""
    if not _has_uploaded_motif():
        return

    st.markdown(
        '<span class="cutterlab-panel-row cutterlab-panel-row-inputs"></span>',
        unsafe_allow_html=True,
    )
    if is_mobile:
        _render_compact_tool_selector()
        _render_adjust_drawing_section(is_mobile)
        _render_quick_settings(compact=True)
        return

    _render_compact_tool_selector()
    _render_adjust_drawing_section(is_mobile)
    _render_quick_settings(compact=True)


def _render_panel_actions(is_mobile: bool) -> None:
    """Actions du panneau bas (après génération) : prix, commander."""
    if not _has_uploaded_motif():
        return

    st.markdown(
        '<span class="cutterlab-panel-row cutterlab-panel-row-actions"></span>',
        unsafe_allow_html=True,
    )
    if is_mobile:
        _render_price_strip()
        _render_order_block()
        _render_stl_download()
        return

    cols = st.columns([1, 1], gap="medium")
    with cols[0]:
        st.markdown(
            '<span class="cutterlab-panel-price"></span>', unsafe_allow_html=True
        )
        _render_price_strip()
    with cols[1]:
        st.markdown(
            '<span class="cutterlab-panel-action-btn"></span>', unsafe_allow_html=True
        )
        _render_order_block()
        _render_stl_download()


def creation_view(is_mobile: bool) -> None:
    """Mode création : retour discret, scène centrale, dock bas."""
    tool = get_tool_by_id(st.session_state.get("selected_tool_id", config.DEFAULT_TOOL_ID))
    tool_label = tool.label if tool else "Outil"

    with st.container(border=False):
        st.markdown('<span class="sa-creation-head"></span>', unsafe_allow_html=True)
        back_c, title_c = st.columns([1, 4] if not is_mobile else [1, 2])
        with back_c:
            st.markdown('<span class="sa-back-link"></span>', unsafe_allow_html=True)
            st.button(
                "← Tous les outils",
                key="creation_back",
                on_click=_set_view,
                args=(_VIEW_HOME,),
            )
        with title_c:
            st.markdown(
                f'<p class="sa-creation-title">{tool_label}</p>',
                unsafe_allow_html=True,
            )

    _sync_upload_from_session()
    if _has_uploaded_motif():
        _run_pipeline(is_mobile)

    with st.container(border=False):
        st.markdown(
            '<span class="cutterlab-creation-stage" aria-hidden="true"></span>',
            unsafe_allow_html=True,
        )
        _render_stage_preview(is_mobile)

    if _has_uploaded_motif():
        with st.container(border=False):
            st.markdown(
                '<span class="cutterlab-bottom-control-panel" aria-hidden="true"></span>',
                unsafe_allow_html=True,
            )
            _render_panel_inputs(is_mobile)
            _render_panel_actions(is_mobile)

    if st.session_state.pop("_pending_preview_refresh", False):
        st.rerun()


# ── Vue galerie ──────────────────────────────────────────────────────────────


def _format_created_at(iso: str) -> str:
    if not iso:
        return "—"
    return iso.replace("T", " ")[:16]


def _gallery_status_label(status: str) -> str:
    labels = {
        "ordered": "Commandé",
        "draft": "Brouillon",
    }
    return labels.get(status, status.replace("_", " ").capitalize())


def _render_gallery_card(item: OrderHistoryItem) -> None:
    status_label = _gallery_status_label(item.status)
    watertight_hint = " · Prêt à imprimer" if item.watertight else ""

    with st.container(border=True):
        st.markdown(
            '<span class="cl-gallery-card" aria-hidden="true"></span>',
            unsafe_allow_html=True,
        )
        if item.preview_path and item.preview_path.is_file():
            st.image(str(item.preview_path), use_container_width=True)
        else:
            st.markdown(
                '<div class="cl-gallery-thumb" aria-hidden="true">🧩</div>',
                unsafe_allow_html=True,
            )
        st.markdown(
            f'<div class="cl-gallery-card-copy">'
            f'<p class="cl-gallery-card-title">{item.product_label} · {item.width_mm:.0f} mm</p>'
            f'<p class="cl-gallery-card-meta">{_format_created_at(item.created_at)} · '
            f"{status_label}{watertight_hint}</p>"
            f"</div>",
            unsafe_allow_html=True,
        )
        st.markdown(
            '<span class="cl-gallery-actions" aria-hidden="true"></span>',
            unsafe_allow_html=True,
        )
        actions = st.columns(2, gap="small")
        with actions[0]:
            st.button(
                "Rééditer",
                key=f"gallery_edit_{item.order_id}",
                type="primary",
                use_container_width=True,
                on_click=_reedit_order,
                args=(item.order_dir,),
            )
        with actions[1]:
            model_path = item.order_dir / "model.stl"
            if model_path.is_file():
                st.download_button(
                    "Fichier 3D",
                    data=model_path.read_bytes(),
                    file_name=f"{item.order_id}.stl",
                    mime="model/stl",
                    key=f"gallery_dl_{item.order_id}",
                    use_container_width=True,
                )
            else:
                st.button(
                    "Fichier 3D",
                    key=f"gallery_dl_{item.order_id}",
                    disabled=True,
                    use_container_width=True,
                )


def gallery_view(is_mobile: bool) -> None:
    """Vue galerie — grille de projets sauvegardés."""
    try:
        orders = list_orders(limit=24)
    except Exception:
        orders = []

    count_label = f"{len(orders)} projet{'s' if len(orders) != 1 else ''}"
    st.markdown(
        '<div class="sa-page-head">'
        "<h1>Mes projets</h1>"
        f'<p class="sa-lead">Retrouvez, rééditez et téléchargez vos créations'
        f'{" · " + count_label if orders else ""}.</p>'
        "</div>",
        unsafe_allow_html=True,
    )

    if not orders:
        st.markdown(
            '<div class="cl-gallery-empty">'
            "<p><strong>Aucun projet pour le moment</strong></p>"
            "<p>Créez votre premier outil — il apparaîtra ici après génération.</p>"
            "</div>",
            unsafe_allow_html=True,
        )
        st.button(
            "Commencer une création",
            type="primary",
            key="gallery_empty_cta",
            use_container_width=is_mobile,
            on_click=_start_new_tool,
        )
        return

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


# ── Dispatch ─────────────────────────────────────────────────────────────────

_render_topnav()

_active_view = st.session_state.get("app_view", _VIEW_HOME)
if _active_view == _VIEW_CREATION:
    creation_view(is_mobile)
elif _active_view == _VIEW_GALLERY:
    gallery_view(is_mobile)
else:
    home_view(is_mobile)

_render_footer()
