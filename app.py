"""
Application web Cutterlab (Streamlit).
Interface utilisateur uniquement — logique métier dans config, presets, order_system.
"""

from __future__ import annotations

import base64
import hashlib
import urllib.parse
from collections.abc import Callable
from io import BytesIO
from pathlib import Path
from typing import Any

import cv2
import numpy as np
import streamlit as st
from PIL import Image, ImageOps
from shapely import wkt as shapely_wkt
from shapely.geometry import Polygon

import config
from cutter_engine import CutterParams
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
    preprocess_image_auto,
    render_polygons_on_white,
    vectorize_cropped_image,
)
from order_system import (
    GenerationSummary,
    create_tool_order,
    generate_preview_tool,
    update_order_customer,
)
from preview_helpers import (
    PREVIEW_FIGURE_HEIGHT,
    build_clean_preview_figure,
    build_cutter_visual_preview_mesh,
    build_debug_preview_figure,
    collect_preview_mesh_debug,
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
)
from stamp_engine import STAMP_MODE_FULL, StampParams
from ui_theme import (
    CONTOUR_STYLE_DEFAULT,
    CONTOUR_STYLE_DETAILED,
    CONTOUR_STYLE_SIMPLE,
    CUT_DEPTH_OPTIONS,
    CUT_DEPTH_TO_DEPTH,
    LABEL_ADJUST_DRAWING,
    LABEL_CUT_DEPTH,
    LABEL_FINE_DETAILS,
    LABEL_HIDE_STRUCTURE,
    LABEL_RESISTANCE,
    LABEL_SIZE,
    LABEL_STAMP_RELIEF,
    LABEL_VIEW_STRUCTURE,
    RESISTANCE_OPTIONS,
    RESISTANCE_TO_SOLIDITY,
    ContourStyle,
    delivery_estimate_label,
    format_price,
    theme_css,
)

# Vectorisation : résolution max avant détection du contour.
VECTORIZE_MAX_SIDE = 1600
PHOTO_PREVIEW_MAX_SIDE = 720
CROP_DISPLAY_MAX_SIDE_MOBILE = 320
CROP_DISPLAY_MAX_SIDE_DESKTOP = 700
PREVIEW_STAGE_HEIGHT_DESKTOP = 520
PREVIEW_STAGE_HEIGHT_MOBILE = 340

# ---------------------------------------------------------------------------
# État de session Streamlit
# ---------------------------------------------------------------------------


def _init_session() -> None:
    """Initialise les clés de session au premier chargement."""
    defaults = {
        "source_type": None,
        "import_method": "upload",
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
        "config_fingerprint": None,
        "generated_fingerprint": None,
        "product_type": config.DEFAULT_PRODUCT_TYPE,
        "selected_tool_id": config.DEFAULT_TOOL_ID,
        "contour_style": "detailed",
        "show_structure": False,
        "use_manual_crop": False,
        "correction_mode": False,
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


def _configurator_ready() -> bool:
    """Motif ou preview prêt — affiche les réglages du panneau gauche."""
    return bool(
        _get_preview() or st.session_state.get("motif_unlocked")
    )


def _has_uploaded_motif() -> bool:
    """Un dessin a été importé (image ou SVG)."""
    return bool(st.session_state.get("file_bytes"))


def _toggle_show_structure() -> None:
    """Inverse la vue produit / vue technique de la preview 3D."""
    st.session_state.show_structure = not bool(
        st.session_state.get("show_structure", False)
    )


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
    st.session_state.pop("motif_preview_png", None)
    st.session_state.use_manual_crop = False
    st.session_state.correction_mode = False
    st.session_state.pop("advanced_settings_toggle", None)
    for key in (
        "crop_detection_method",
        "crop_detection_box",
        "crop_detection_mask_bgr",
    ):
        st.session_state.pop(key, None)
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
    st.session_state.vector_polygons_wkt = _polygons_to_wkt(polygons)
    st.session_state.vector_crop_box = crop_box
    st.session_state.vector_fingerprint = settings_fp
    st.session_state.contour_ready = True
    st.session_state.motif_unlocked = True
    _sync_motif_svg_from_polygons()
    if prev_fp != settings_fp:
        _clear_preview()


def _ensure_svg_motif(file_bytes: bytes) -> None:
    st.session_state.motif_svg_bytes = file_bytes
    st.session_state.contour_ready = True
    st.session_state.motif_unlocked = True


def _sync_motif_svg_from_polygons() -> None:
    """Regénère le SVG motif selon l'outil (cutter simple / tampon fidèle)."""
    polygons = _get_stored_polygons()
    if not polygons:
        return
    cleanup = int(st.session_state.get("vector_contour_cleanup", 0))
    prepared = prepare_polygons_for_product(
        polygons, st.session_state.product_type, cleanup
    )
    st.session_state.motif_svg_bytes = polygons_to_svg(prepared).encode("utf-8")
    st.session_state.motif_product_type = st.session_state.product_type


def _reset_all() -> None:
    _reset_motif()
    st.session_state.config_fingerprint = None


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


def _store_crop_detection_debug(
    *,
    method: str,
    box: dict | None,
    mask_bgr: np.ndarray | None,
) -> None:
    st.session_state.crop_detection_method = method
    st.session_state.crop_detection_box = box
    st.session_state.crop_detection_mask_bgr = mask_bgr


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
        _store_crop_detection_debug(
            method=detection.method,
            box=detection.box,
            mask_bgr=detection.mask,
        )
        return detection.box

    candidates = [
        _contour_bounding_box(bgr, denoise=0),
        _contour_bounding_box(bgr, denoise=1),
        _trim_bounding_box(bgr),
        _trim_bounding_box(bgr, white_threshold=235),
    ]
    best = _pick_best_box(candidates, img_area)
    if best is not None and is_plausible_crop_box(best, width, height):
        _store_crop_detection_debug(
            method="fallback",
            box=best,
            mask_bgr=None,
        )
        return best

    centered = _default_centered_box(img, coverage=0.72)
    _store_crop_detection_debug(
        method="centré",
        box=centered,
        mask_bgr=None,
    )
    return centered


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


def _vector_settings_fingerprint(
    file_key: str,
    settings: VectorizeSettings,
) -> str:
    """Empreinte des réglages de détection (hors recadrage et surface calculée)."""
    return (
        f"{file_key}:"
        f"{settings.threshold}:{settings.use_otsu}:{settings.invert}:"
        f"{settings.denoise}:{settings.contour_cleanup}:{settings.auto_trim}"
    )


_PARAM_WIDGET_COLS = [0.91, 0.09]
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

    css_class = (
        "cutterlab-param-reset cutterlab-param-reset--compact"
        if compact
        else "cutterlab-param-reset"
    )
    st.markdown(f'<div class="{css_class}">', unsafe_allow_html=True)
    st.button(
        "↺",
        key=reset_key,
        help="Réinitialiser la valeur par défaut",
        use_container_width=True,
        on_click=_apply_reset,
    )
    st.markdown("</div>", unsafe_allow_html=True)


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
) -> float:
    col_widget, col_reset = st.columns(_PARAM_WIDGET_COLS)
    with col_widget:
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
) -> float:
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
    return float(st.session_state[key])


def _param_selectbox(
    label: str,
    options: list[str],
    default_index: int,
    *,
    key: str,
    help: str | None = None,  # noqa: A002
) -> str:
    default = options[default_index]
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
) -> bool:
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
    st.markdown('<div class="cutterlab-crop-focus">', unsafe_allow_html=True)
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
    denoise = int(
        st.session_state.get(f"denoise_{file_key}", style_params.denoise)
    )
    use_otsu = bool(
        st.session_state.get(f"vector_use_otsu_{file_key}", True)
    )
    threshold = int(
        st.session_state.get(
            f"vector_threshold_{file_key}",
            config.VECTORIZE_THRESHOLD_DEFAULT,
        )
    )
    return VectorizeSettings(
        threshold=threshold,
        use_otsu=use_otsu,
        invert=False,
        denoise=denoise,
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
        max_side = _crop_display_max_side(is_mobile)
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
    settings = VectorizeSettings(
        threshold=settings.threshold,
        use_otsu=settings.use_otsu,
        invert=settings.invert,
        denoise=settings.denoise,
        contour_cleanup=settings.contour_cleanup,
        auto_trim=False,
        min_area_px=max(80, int(crop_w * crop_h * 0.001)),
    )
    st.session_state.vector_contour_cleanup = settings.contour_cleanup
    settings_fp = _vector_settings_fingerprint(file_key, settings)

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


def _clear_camera_photo() -> None:
    st.session_state.file_key = None
    st.session_state.file_name = None
    st.session_state.file_bytes = None
    st.session_state.source_type = None
    st.session_state.pop("camera_mobile_photo", None)
    _reset_all()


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


def _apply_camera_photo(data: bytes) -> bool:
    """Enregistre une photo (caméra directe ou sélecteur mobile)."""
    try:
        normalized = _normalize_photo_bytes(data)
    except ValueError as err:
        st.error(str(err))
        return False

    key = f"camera_{hashlib.md5(normalized).hexdigest()}"
    if key != st.session_state.file_key:
        st.session_state.file_key = key
        st.session_state.file_name = "photo_camera.jpg"
        st.session_state.file_bytes = normalized
        st.session_state.source_type = "camera"
        _reset_all()
    return True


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
    _reset_all()


def _inject_mobile_styles() -> None:
    """CSS global (theme) + ajustements layout mobile uniquement."""
    st.markdown(
        "<style>\n"
        + theme_css()
        + """
[data-testid="stSidebar"],
[data-testid="stSidebarCollapsedControl"] {
  display: none !important;
}
.cutterlab-param-reset [data-testid="stButton"] { margin-top: 1.85rem; }
.cutterlab-param-reset--compact [data-testid="stButton"] { margin-top: 0.15rem; }
@media (max-width: 768px) {
  .block-container {
    padding-top: 0.85rem;
    padding-left: 1rem;
    padding-right: 1rem;
    max-width: 100% !important;
  }
  .cutterlab-stage { position: static; }
  .cutterlab-stage-canvas { min-height: 280px; padding: 0.85rem; }
  .cutterlab-stage-empty,
  .cutterlab-stage-motif { min-height: 240px; }
  .cutterlab-preview-frame [data-testid="stPlotlyChart"],
  .cutterlab-preview-frame [data-testid="stPlotlyChart"] .js-plotly-plot {
    min-height: 300px !important;
  }
  .cutterlab-header h1 { font-size: 1.35rem !important; }
  .cutterlab-tool-grid [data-testid="stHorizontalBlock"],
  .cutterlab-import-choice [data-testid="stHorizontalBlock"] {
    flex-direction: column !important;
  }
  [data-testid="stImage"] img {
    max-width: 100% !important;
    height: auto !important;
    object-fit: contain !important;
  }
  [data-testid="stCameraInput"] video {
    max-height: 320px;
    border-radius: var(--cl-radius);
  }
  .stButton > button,
  .stDownloadButton > button,
  [data-testid="stFormSubmitButton"] button {
    width: 100% !important;
  }
  .cutterlab-param-reset [data-testid="stButton"] { margin-top: 1.55rem; }
}
</style>
""",
        unsafe_allow_html=True,
    )


def _inject_feedback_bubble() -> None:
    """Bulle flottante « Donner mon avis » en bas à droite."""
    subject = urllib.parse.quote("Avis Cutterlab")
    mailto = f"mailto:{config.FEEDBACK_EMAIL}?subject={subject}"
    form_url = (config.FEEDBACK_FORM_URL or "").strip()

    if form_url:
        bubble_html = (
            '<details class="cutterlab-feedback-details">'
            '<summary title="Donner mon avis" aria-label="Donner mon avis">💬</summary>'
            '<div class="cutterlab-feedback-menu">'
            f'<a href="{mailto}">Écrire par e-mail</a>'
            f'<a href="{form_url}" target="_blank" rel="noopener">Formulaire</a>'
            "</div></details>"
        )
    else:
        bubble_html = (
            f'<a class="cutterlab-feedback-link" href="{mailto}" '
            'title="Donner mon avis" aria-label="Donner mon avis">💬</a>'
        )

    st.markdown(
        '<div class="cutterlab-feedback-fab">'
        '<p class="cutterlab-feedback-text">'
        "Un bug, une idée&nbsp;?"
        "</p>"
        f"{bubble_html}</div>",
        unsafe_allow_html=True,
    )


def _apply_tool_selection(selected_id: str) -> None:
    """Met à jour l'outil choisi et invalide la génération si besoin."""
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
    st.markdown('<div class="cutterlab-tool-chips">', unsafe_allow_html=True)
    cols = st.columns(len(TOOL_OPTIONS), gap="small")
    for column, tool in zip(cols, TOOL_OPTIONS):
        with column:
            is_selected = tool.id == current_id
            label = f"{tool.icon}\n{tool.label}"
            if not tool.available:
                st.button(
                    f"{label}\nBientôt",
                    key=f"tool_soon_{tool.id}",
                    use_container_width=True,
                    disabled=True,
                )
            elif is_selected:
                st.button(
                    label,
                    key=f"tool_active_{tool.id}",
                    use_container_width=True,
                    type="primary",
                    disabled=True,
                )
            elif st.button(
                label,
                key=f"tool_pick_{tool.id}",
                use_container_width=True,
            ):
                _apply_tool_selection(tool.id)
                st.rerun()
    st.markdown("</div>", unsafe_allow_html=True)
    selected_tool = get_tool_by_id(current_id)
    if selected_tool:
        st.markdown(
            f'<p class="cutterlab-tool-selected-desc">{selected_tool.why}</p>',
            unsafe_allow_html=True,
        )


def _render_import_bar() -> None:
    import_method = st.session_state.get("import_method", "upload")
    if import_method == "upload":
        uploaded = st.file_uploader(
            "Importer un dessin",
            type=["svg", "png", "jpg", "jpeg"],
            label_visibility="collapsed",
            key="main_file_uploader",
        )
        _handle_file_upload(uploaded)
        if st.button("Prendre une photo", use_container_width=True, key="switch_camera"):
            st.session_state.import_method = "camera"
            st.rerun()
    else:
        if st.button("Choisir un fichier", use_container_width=True, key="switch_upload"):
            st.session_state.import_method = "upload"
            st.rerun()
        camera_photo = st.camera_input(
            "Appareil photo", label_visibility="collapsed", key="main_camera"
        )
        if camera_photo is not None and _apply_camera_photo(camera_photo.getvalue()):
            st.rerun()


def _render_quick_settings() -> None:
    if st.session_state.product_type == "cutter":
        c1, c2, c3 = st.columns(3)
        with c1:
            _param_number_input(
                LABEL_SIZE,
                config.CUTTER_WIDTH_MIN,
                config.CUTTER_WIDTH_MAX,
                config.CUTTER_WIDTH_DEFAULT,
                1.0,
                key="cutter_width_mm",
            )
        with c2:
            _param_selectbox(
                LABEL_CUT_DEPTH,
                CUT_DEPTH_OPTIONS,
                DEFAULT_DEPTH_INDEX,
                key="cutter_depth_ui",
            )
        with c3:
            _param_selectbox(
                LABEL_RESISTANCE,
                RESISTANCE_OPTIONS,
                DEFAULT_SOLIDITY_INDEX,
                key="cutter_resistance_ui",
            )
    else:
        c1, c2, c3 = st.columns(3)
        with c1:
            _param_number_input(
                LABEL_SIZE,
                config.STAMP_WIDTH_MIN,
                config.STAMP_WIDTH_MAX,
                config.STAMP_WIDTH_DEFAULT,
                1.0,
                key="stamp_width_mm",
            )
        with c2:
            _param_selectbox(
                LABEL_STAMP_RELIEF,
                RELIEF_OPTIONS,
                DEFAULT_RELIEF_INDEX,
                key="stamp_relief",
            )
        with c3:
            _param_selectbox(
                "Poignée",
                HANDLE_SIZE_OPTIONS,
                DEFAULT_HANDLE_INDEX,
                key="stamp_handle_size",
            )


def _on_advanced_settings_toggle() -> None:
    enabled = bool(st.session_state.get("advanced_settings_toggle", False))
    st.session_state.correction_mode = enabled
    st.session_state.use_manual_crop = enabled
    if not enabled:
        st.session_state.pop("vector_crop_box", None)


def _render_advanced_settings_toggle() -> None:
    if "advanced_settings_toggle" not in st.session_state:
        st.session_state.advanced_settings_toggle = bool(
            st.session_state.get("correction_mode")
        )
    st.toggle(
        LABEL_ADJUST_DRAWING,
        key="advanced_settings_toggle",
        on_change=_on_advanced_settings_toggle,
        help="Recadrer la photo, ajuster la détection du trait, le lissage…",
    )
    if not st.session_state.get("advanced_settings_toggle"):
        st.caption("Affinez le cadrage si la forme détectée n'est pas la bonne.")


def _render_advanced_settings(is_mobile: bool) -> None:
    """Recadrage et réglages de détection — panneau gauche."""
    if st.session_state.get("source_type") == "svg":
        _param_toggle(
            LABEL_FINE_DETAILS,
            FINE_DETAILS_DEFAULT,
            key="fine_details",
        )
        if st.session_state.product_type == "stamp":
            stamp_type_options = list(STAMP_TYPE_OPTIONS.keys())
            _param_radio(
                "Style d'empreinte",
                stamp_type_options,
                0,
                key="stamp_type",
                horizontal=True,
            )
        return

    st.markdown(
        '<span class="cutterlab-advanced-panel" aria-hidden="true"></span>',
        unsafe_allow_html=True,
    )
    _render_correction_controls(is_mobile)


def _render_crop_detection_debug() -> None:
    """Debug cadrage — visible uniquement dans les réglages avancés."""
    method = st.session_state.get("crop_detection_method")
    if not method:
        return
    with st.expander("Debug cadrage automatique", expanded=False):
        st.markdown(f"**Méthode :** {method}")
        box = st.session_state.get("crop_detection_box")
        if box:
            st.markdown(
                f"**Box :** left={box['left']}, top={box['top']}, "
                f"width={box['width']}, height={box['height']}"
            )
        mask_bgr = st.session_state.get("crop_detection_mask_bgr")
        if mask_bgr is not None:
            st.image(
                mask_bgr,
                caption="Masque de détection (blanc = encre)",
                use_container_width=True,
                clamp=True,
            )


def _render_correction_controls(is_mobile: bool) -> None:
    _render_crop_detection_debug()
    if st.session_state.source_type != "svg":
        try:
            pil_full = _load_pil_raster(
                st.session_state.file_bytes, max_side=VECTORIZE_MAX_SIDE
            )
        except Exception:
            pil_full = None
        if pil_full is not None:
            crop_key = st.session_state.file_key or "motif"
            cropped_pil, crop_box = _visual_crop(
                pil_full,
                crop_key,
                max_side=_crop_display_max_side(is_mobile),
            )
            vector_key = crop_key
            style_params = _contour_style_params()
            s1, s2 = st.columns(2)
            current_style = st.session_state.get("contour_style", "detailed")
            with s1:
                if st.button(
                    "Contours simples",
                    use_container_width=True,
                    type="primary"
                    if current_style == "simple"
                    else "secondary",
                    key=f"style_simple_{vector_key}",
                ):
                    st.session_state.contour_style = "simple"
                    st.rerun()
            with s2:
                if st.button(
                    "Plus de détails",
                    use_container_width=True,
                    type="primary"
                    if current_style in ("detailed", "default")
                    else "secondary",
                    key=f"style_detailed_{vector_key}",
                ):
                    st.session_state.contour_style = "detailed"
                    st.rerun()

            use_otsu = _param_checkbox(
                "Détection automatique",
                True,
                key=f"vector_use_otsu_{vector_key}",
            )
            _param_slider(
                "Sensibilité",
                0,
                255,
                config.VECTORIZE_THRESHOLD_DEFAULT,
                key=f"vector_threshold_{vector_key}",
                step=1,
                disabled=use_otsu,
            )
            denoise = _param_slider(
                "Nettoyage",
                0,
                8,
                style_params.denoise,
                key=f"denoise_{vector_key}",
                step=1,
            )
            contour_cleanup = _param_slider(
                "Lissage",
                0,
                8,
                style_params.contour_cleanup,
                key=f"vector_cleanup_{vector_key}",
                step=1,
            )
            settings = VectorizeSettings(
                threshold=int(
                    st.session_state.get(
                        f"vector_threshold_{vector_key}",
                        config.VECTORIZE_THRESHOLD_DEFAULT,
                    )
                ),
                use_otsu=use_otsu,
                invert=False,
                denoise=denoise,
                contour_cleanup=contour_cleanup,
                auto_trim=False,
                min_area_px=max(
                    80, int(cropped_pil.size[0] * cropped_pil.size[1] * 0.001)
                ),
            )
            settings_fp = _vector_settings_fingerprint(vector_key, settings)
            try:
                result = vectorize_cropped_image(pil_to_bgr(cropped_pil), settings)
                _sync_raster_motif(result.polygons, crop_box, settings_fp)
            except Exception:
                pass

    _param_toggle(
        LABEL_FINE_DETAILS,
        FINE_DETAILS_DEFAULT,
        key="fine_details",
    )
    if st.session_state.product_type == "stamp":
        stamp_type_options = list(STAMP_TYPE_OPTIONS.keys())
        _param_radio(
            "Style d'empreinte",
            stamp_type_options,
            0,
            key="stamp_type",
            horizontal=True,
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


def _render_hero_preview(is_mobile: bool) -> None:
    summary = _get_preview()
    preview_height = (
        PREVIEW_STAGE_HEIGHT_MOBILE if is_mobile else PREVIEW_STAGE_HEIGHT_DESKTOP
    )
    hero_classes = "cutterlab-hero-slot"
    if not is_mobile:
        hero_classes += " cutterlab-preview-sticky-marker"
    with st.container(border=True):
        st.markdown(
            f'<span class="{hero_classes}" aria-hidden="true"></span>',
            unsafe_allow_html=True,
        )
        if summary and (summary.mesh is not None or summary.preview_figure):
            _render_product_preview(summary, height=preview_height)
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


def _render_left_panel_header() -> None:
    _render_tool_chips()
    st.markdown('<div class="cutterlab-panel-divider"></div>', unsafe_allow_html=True)
    _render_import_bar()
    if _has_uploaded_motif():
        st.markdown(
            '<div class="cutterlab-panel-divider"></div>', unsafe_allow_html=True
        )
        _render_quick_settings()


def _render_left_panel_pre_pipeline(is_mobile: bool) -> None:
    """Réglages manuels (crop, sliders) avant regénération du motif."""
    if (
        _configurator_ready()
        and st.session_state.get("advanced_settings_toggle")
        and st.session_state.get("source_type") != "svg"
    ):
        st.markdown(
            '<div class="cutterlab-panel-divider"></div>', unsafe_allow_html=True
        )
        _render_advanced_settings(is_mobile)


def _render_left_panel_post_pipeline(
    is_mobile: bool, *, advanced_controls_shown: bool
) -> None:
    """Réglages avancés — une fois le motif / la preview prêt."""
    if not _configurator_ready():
        return
    st.markdown(
        '<div class="cutterlab-panel-divider"></div>', unsafe_allow_html=True
    )
    if st.session_state.get("source_type") == "svg":
        _render_advanced_settings(is_mobile)
    else:
        _render_advanced_settings_toggle()
        if (
            st.session_state.get("advanced_settings_toggle")
            and not advanced_controls_shown
        ):
            _render_advanced_settings(is_mobile)


def _render_right_panel(is_mobile: bool) -> None:
    if _get_preview():
        _render_price_strip()
        render_order_form()
        _render_stl_download()
        _render_structure_toggle()


def _render_right_column(is_mobile: bool) -> None:
    """Colonne droite : preview 3D puis commande."""
    _run_pipeline(is_mobile)
    _render_hero_preview(is_mobile)
    _render_right_panel(is_mobile)


def _render_structure_toggle() -> None:
    tertiary_class = "cutterlab-btn-tertiary"
    if st.session_state.get("show_structure"):
        tertiary_class += " is-active"
    st.markdown(f'<div class="{tertiary_class}">', unsafe_allow_html=True)
    structure_label = (
        LABEL_HIDE_STRUCTURE
        if st.session_state.get("show_structure")
        else LABEL_VIEW_STRUCTURE
    )
    st.button(
        structure_label,
        key="toggle_structure_view",
        use_container_width=True,
        on_click=_toggle_show_structure,
    )
    st.markdown("</div>", unsafe_allow_html=True)


def _run_pipeline(is_mobile: bool) -> None:
    _process_motif_automatic(is_mobile)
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
    advanced_controls_shown = (
        _configurator_ready()
        and bool(st.session_state.get("advanced_settings_toggle"))
        and st.session_state.get("source_type") != "svg"
    )

    if is_mobile:
        _render_left_panel_header()
        _render_left_panel_pre_pipeline(is_mobile)
        _run_pipeline(is_mobile)
        _render_left_panel_post_pipeline(
            is_mobile, advanced_controls_shown=advanced_controls_shown
        )
        _render_right_column(is_mobile)
    else:
        left_col, right_col = st.columns([2, 1], gap="medium")
        with left_col:
            _render_left_panel_header()
            _render_left_panel_pre_pipeline(is_mobile)
        _run_pipeline(is_mobile)
        with left_col:
            _render_left_panel_post_pipeline(
                is_mobile, advanced_controls_shown=advanced_controls_shown
            )
        with right_col:
            _render_right_column(is_mobile)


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
                polygons = load_scaled_polygons_from_bytes(
                    svg_bytes, summary.width_mm, summary.product_type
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


@st.fragment
def _render_product_preview(
    summary: GenerationSummary, *, height: int = PREVIEW_FIGURE_HEIGHT
) -> None:
    """Preview 3D interactive — produit propre ou structure technique."""
    if summary.mesh is None and summary.preview_figure is None:
        return

    show_internal = bool(st.session_state.get("show_structure", False))
    preview_fig = _build_tool_preview(summary, show_internal, height=height)
    if not preview_fig:
        return

    preview_key = st.session_state.get("generated_fingerprint", "preview")
    st.plotly_chart(
        preview_fig,
        use_container_width=True,
        key=f"preview_{preview_key}_{'debug' if show_internal else 'clean'}",
    )

    if show_internal:
        mesh, info = _preview_mesh_and_info(summary)
        if mesh is not None and info is not None:
            if summary.product_type == "cutter":
                from cutter_engine import prepare_mesh_for_preview

                frame_origin = info.cutting_frame_origin
            else:
                from stamp_engine import prepare_mesh_for_preview

                frame_origin = info.imprint_frame_origin
            dbg = collect_preview_mesh_debug(
                mesh, frame_origin, prepare_mesh_for_preview
            )
            st.caption(
                f"Mesh debug — composants : {dbg.components_before} → "
                f"{dbg.components_after} · faces : {dbg.faces_before} → "
                f"{dbg.faces_after} · étanche : "
                f"{'oui' if dbg.watertight else 'non'} · "
                f"nervures exclues : {dbg.ribs_excluded} · "
                f"méthode : {dbg.method}"
            )


def _render_stl_download() -> None:
    """Téléchargement STL — action secondaire, depuis la preview en mémoire."""
    summary = _get_preview()
    if not summary or not summary.stl_bytes:
        return
    st.markdown('<div class="cutterlab-btn-secondary">', unsafe_allow_html=True)
    st.download_button(
        "Télécharger le fichier 3D",
        data=summary.stl_bytes,
        file_name="cutterlab.stl",
        mime="model/stl",
        use_container_width=True,
    )
    st.markdown("</div>", unsafe_allow_html=True)


def render_order_form() -> None:
    """Commande — crée le dossier order_xxxx uniquement à la validation."""
    if not _get_preview():
        return
    if st.session_state.get("order_confirmed"):
        st.success(
            f"Merci {st.session_state.get('customer_prenom', '')} ! "
            "Nous vous recontactons très bientôt."
        )
        return

    with st.form("order_form"):
        prenom = st.text_input("Prénom")
        email = st.text_input("E-mail")
        submitted = st.form_submit_button(
            "Commander cet outil",
            type="primary",
            use_container_width=True,
        )

    if submitted:
        if not prenom.strip() or not email.strip() or "@" not in email:
            st.error("Indiquez votre prénom et une adresse e-mail valide.")
        else:
            try:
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
                update_order_customer(order.order_dir, prenom, email)
                st.session_state.saved_order_dir = order.order_dir
                st.session_state.order_confirmed = True
                st.session_state.customer_prenom = prenom.strip()
                st.rerun()
            except Exception as err:
                st.error(f"Impossible d'enregistrer la commande : {err}")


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
_inject_feedback_bubble()
is_mobile = _is_mobile_client()

st.markdown(
    f'<div class="cutterlab-header">'
    f"<h1>{config.APP_TITLE}</h1>"
    f"</div>",
    unsafe_allow_html=True,
)

_run_instant_configurator(is_mobile)
