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
    bgr_to_rgb,
    extract_all_drawing_contours_from_binary,
    pil_to_bgr,
    polygons_to_svg,
    prepare_polygons_for_product,
    preprocess_image,
    render_polygons_on_white,
    vectorize_cropped_image,
)
from order_system import (
    GenerationSummary,
    create_tool_order,
    update_order_customer,
)
from preview_helpers import (
    PREVIEW_FIGURE_HEIGHT,
    build_clean_preview_figure,
    build_debug_preview_figure,
)
from svg_utils import load_scaled_polygons_from_bytes
from presets import (
    DEPTH_OPTIONS,
    DEFAULT_DEPTH_INDEX,
    DEFAULT_HANDLE_INDEX,
    DEFAULT_RELIEF_INDEX,
    DEFAULT_SOLIDITY_INDEX,
    FINE_DETAILS_DEFAULT,
    HANDLE_SIZE_OPTIONS,
    RELIEF_OPTIONS,
    SOLIDITY_OPTIONS,
    STAMP_TYPE_OPTIONS,
    TOOL_OPTIONS,
    ToolOption,
    build_cutter_preset,
    build_stamp_preset,
    get_tool_by_id,
    product_type_label,
)
from stamp_engine import StampParams

# Vectorisation : résolution max avant détection du contour.
VECTORIZE_MAX_SIDE = 1600
PHOTO_PREVIEW_MAX_SIDE = 720
CROP_DISPLAY_MAX_SIDE_MOBILE = 320
CROP_DISPLAY_MAX_SIDE_DESKTOP = 700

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
        "technical_preview": False,
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def _clear_generation() -> None:
    """Efface le résultat de génération quand la config change."""
    for key in (
        "generation",
        "generated_fingerprint",
        "order_confirmed",
        "customer_prenom",
    ):
        st.session_state.pop(key, None)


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
    _clear_generation()


def _apply_confirmed_contour(
    polygons: list[Polygon],
    crop_box: dict | None,
    settings_fp: str,
) -> None:
    """Enregistre le contour validé et débloque l'étape Personnaliser."""
    st.session_state.vector_polygons_wkt = _polygons_to_wkt(polygons)
    st.session_state.vector_crop_box = crop_box
    st.session_state.vector_fingerprint = settings_fp
    st.session_state.contour_ready = True
    st.session_state.motif_unlocked = True
    _sync_motif_svg_from_polygons()
    _clear_generation()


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


def _trim_bounding_box(bgr: np.ndarray, *, white_threshold: int = 235) -> dict | None:
    """Boîte englobante du dessin (pixels sombres), sans recadrer l'image."""
    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    mask = gray < white_threshold
    return _bounds_from_mask(mask, padding_pct=10.0)


def _box_coverage(box: dict, img_area: int) -> float:
    return (box["width"] * box["height"]) / img_area


def _pick_best_box(candidates: list[dict], img_area: int) -> dict | None:
    """Choisit la boîte la plus serrée parmi les candidats plausibles."""
    valid: list[tuple[float, dict]] = []
    for box in candidates:
        if box is None:
            continue
        coverage = _box_coverage(box, img_area)
        if 0.03 <= coverage <= 0.88:
            valid.append((coverage, box))
    if not valid:
        return None
    valid.sort(key=lambda item: item[0])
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
    smooth: int = 1,
) -> dict | None:
    """Boîte autour de tous les éléments du dessin détectés."""
    height, width = bgr.shape[:2]
    img_area = width * height
    min_area = max(60, int(img_area * 0.0008))
    binary = preprocess_image(bgr, 128, False, denoise, smooth, True)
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

    candidates = [
        _contour_bounding_box(bgr, denoise=0, smooth=1),
        _contour_bounding_box(bgr, denoise=0, smooth=0),
        _trim_bounding_box(bgr),
        _trim_bounding_box(bgr, white_threshold=220),
    ]

    best = _pick_best_box(candidates, img_area)
    if best is not None:
        return best

    return _default_centered_box(img, coverage=0.50)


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


def _visual_crop(
    pil_full: Image.Image,
    session_key: str,
    *,
    is_mobile: bool,
) -> tuple[Image.Image, dict]:
    """Recadrage visuel (cadre vert) — retourne l'image recadrée et la boîte de crop."""
    max_side = (
        CROP_DISPLAY_MAX_SIDE_MOBILE if is_mobile else CROP_DISPLAY_MAX_SIDE_DESKTOP
    )
    pil_display, scale_x, scale_y = _display_crop_image(pil_full, max_side)
    full_box = _detect_drawing_box(pil_full)
    display_box = _scale_box_to_display(
        full_box,
        scale_x,
        scale_y,
        pil_display.width,
        pil_display.height,
    )
    st.caption(
        "Cadre pré-positionné sur le dessin — ajustez les coins du cadre vert si besoin."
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


def _invalidate_generation_if_config_changed(fp: str) -> None:
    if (
        st.session_state.get("generated_fingerprint")
        and fp != st.session_state.generated_fingerprint
    ):
        _clear_generation()


def _inject_mobile_styles() -> None:
    """CSS responsive — n'affecte le desktop qu'au-delà de 769px."""
    st.markdown(
        """
<style>
@media (max-width: 768px) {
  .block-container {
    padding-top: 1rem;
    padding-left: 1rem;
    padding-right: 1rem;
    overflow-x: hidden !important;
    max-width: 100% !important;
  }
  .main .block-container { max-width: 100% !important; }
  [data-testid="stCustomComponentV1"] {
    max-width: 100% !important;
    overflow: hidden !important;
  }
  [data-testid="stCustomComponentV1"] iframe {
    max-width: 100% !important;
  }
  [data-testid="stImage"] img {
    max-width: 100% !important;
    width: 100% !important;
    height: auto !important;
    object-fit: contain !important;
  }
  .cutterlab-step-desktop { display: none !important; }
  h1 { font-size: 1.65rem !important; }
  h2, h3, h4 { font-size: 1.1rem !important; }
  [data-testid="stHorizontalBlock"] {
    flex-direction: column !important;
    gap: 0.5rem !important;
  }
  [data-testid="column"] {
    width: 100% !important;
    flex: 1 1 100% !important;
    min-width: 0 !important;
  }
  .cutterlab-tool-selector [data-testid="column"] button {
    min-height: 48px !important;
  }
  [data-testid="stFileUploader"] {
    border: 2px dashed rgba(49, 51, 63, 0.25);
    border-radius: 12px;
    padding: 0.75rem;
  }
  [data-testid="stFileUploader"] section[data-testid="stFileUploadDropzone"] {
    min-height: 110px;
  }
  [data-testid="stFileUploader"] button {
    width: 100% !important;
    min-height: 44px !important;
  }
  [data-testid="stCameraInput"] {
    width: 100% !important;
  }
  [data-testid="stCameraInput"] video {
    width: 100% !important;
    max-height: 320px;
    object-fit: cover;
    border-radius: 12px;
  }
  .cutterlab-camera-live-caption,
  [data-testid="stCameraInput"] { display: none !important; }
  .stButton > button,
  [data-testid="stFormSubmitButton"] button {
    width: 100% !important;
    min-height: 48px !important;
    font-size: 1rem !important;
  }
  [data-testid="stPlotlyChart"],
  [data-testid="stPlotlyChart"] > div,
  [data-testid="stPlotlyChart"] .js-plotly-plot {
    max-height: 280px !important;
  }
  .cutterlab-summary-mobile { display: block !important; }
  .cutterlab-summary-desktop [data-testid="stMetric"] {
    display: none !important;
  }
  .cutterlab-step {
    display: block;
    background: rgba(151, 166, 195, 0.12);
    border-radius: 10px;
    padding: 0.65rem 0.85rem;
    margin: 0.75rem 0 0.35rem 0;
    font-weight: 600;
    font-size: 0.95rem;
  }
  .cutterlab-step-num {
    display: inline-block;
    background: rgba(255, 75, 75, 0.85);
    color: white;
    border-radius: 999px;
    width: 1.4rem;
    height: 1.4rem;
    line-height: 1.4rem;
    text-align: center;
    font-size: 0.75rem;
    margin-right: 0.45rem;
  }
}
@media (min-width: 769px) {
  .cutterlab-summary-mobile { display: none !important; }
  .cutterlab-step { display: none !important; }
  .cutterlab-mobile-only { display: none !important; }
  .cutterlab-step-desktop h3 {
    font-size: 1.25rem !important;
    margin: 0.75rem 0 0.35rem 0;
    padding: 0;
  }
}
.cutterlab-step-desktop h3 { margin: 0; padding: 0; }
.cutterlab-tool-selector [data-testid="stHorizontalBlock"] {
  width: 100%;
  gap: 0.45rem !important;
}
.cutterlab-tool-selector [data-testid="column"] {
  min-width: 0 !important;
}
.cutterlab-tool-selector [data-testid="stButton"] {
  width: 100%;
}
.cutterlab-tool-selector [data-testid="stButton"] button {
  width: 100% !important;
  min-height: 2.75rem !important;
  padding: 0.4rem 0.45rem !important;
  border-radius: 10px !important;
  font-weight: 500 !important;
  white-space: normal !important;
  text-align: center !important;
  line-height: 1.25 !important;
  box-sizing: border-box !important;
}
.cutterlab-summary-mobile {
  display: none;
  border: 1px solid rgba(49, 51, 63, 0.12);
  border-radius: 12px;
  padding: 0.85rem 1rem;
  margin: 0.5rem 0 1rem 0;
  background: rgba(151, 166, 195, 0.08);
}
.cutterlab-summary-mobile .summary-row {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  padding: 0.45rem 0;
  border-bottom: 1px solid rgba(49, 51, 63, 0.08);
  font-size: 0.95rem;
}
.cutterlab-summary-mobile .summary-row:last-child { border-bottom: none; }
.cutterlab-summary-mobile .summary-label { color: rgba(49, 51, 63, 0.72); }
.cutterlab-summary-mobile .summary-value { font-weight: 600; }
.cutterlab-param-reset [data-testid="stButton"] {
  margin-top: 1.85rem;
}
.cutterlab-param-reset--compact [data-testid="stButton"] {
  margin-top: 0.15rem;
}
.cutterlab-param-reset [data-testid="stButton"] button {
  min-height: 2rem !important;
  padding: 0.15rem 0.35rem !important;
  font-size: 0.95rem !important;
}
@media (max-width: 768px) {
  .cutterlab-param-reset [data-testid="stButton"] {
    margin-top: 1.55rem;
  }
}
[data-testid="stSidebar"],
[data-testid="stSidebarCollapsedControl"] {
  display: none !important;
}
.cutterlab-feedback-fab {
  position: fixed;
  bottom: 1.15rem;
  right: 1.15rem;
  z-index: 1000;
  display: flex;
  align-items: center;
  gap: 0.6rem;
}
.cutterlab-feedback-text {
  margin: 0;
  padding: 0.45rem 0.75rem;
  font-size: 0.82rem;
  line-height: 1.3;
  color: rgba(49, 51, 63, 0.78);
  background: rgba(255, 255, 255, 0.94);
  border: 1px solid rgba(49, 51, 63, 0.1);
  border-radius: 999px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.08);
  white-space: nowrap;
}
.cutterlab-feedback-fab a.cutterlab-feedback-link,
.cutterlab-feedback-fab summary {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 3rem;
  height: 3rem;
  border-radius: 999px;
  background: rgba(255, 75, 75, 0.92);
  color: #fff !important;
  text-decoration: none;
  font-size: 1.25rem;
  line-height: 1;
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.2);
  cursor: pointer;
  border: none;
  list-style: none;
}
.cutterlab-feedback-fab summary::-webkit-details-marker { display: none; }
.cutterlab-feedback-fab details { position: relative; }
.cutterlab-feedback-fab details[open] summary {
  box-shadow: 0 2px 10px rgba(0, 0, 0, 0.16);
}
.cutterlab-feedback-menu {
  position: absolute;
  right: 0;
  bottom: calc(100% + 0.55rem);
  min-width: 11rem;
  padding: 0.35rem;
  border-radius: 12px;
  background: #fff;
  border: 1px solid rgba(49, 51, 63, 0.12);
  box-shadow: 0 6px 24px rgba(0, 0, 0, 0.14);
}
.cutterlab-feedback-menu a {
  display: block;
  padding: 0.55rem 0.7rem;
  border-radius: 8px;
  color: rgba(49, 51, 63, 0.92) !important;
  text-decoration: none;
  font-size: 0.9rem;
  white-space: nowrap;
}
.cutterlab-feedback-menu a:hover {
  background: rgba(151, 166, 195, 0.18);
}
@media (max-width: 768px) {
  .cutterlab-feedback-fab {
    bottom: 0.85rem;
    right: 0.85rem;
    gap: 0.45rem;
  }
  .cutterlab-feedback-text {
    font-size: 0.75rem;
    padding: 0.35rem 0.6rem;
    max-width: 9.5rem;
    white-space: normal;
    text-align: right;
  }
  .cutterlab-feedback-fab a.cutterlab-feedback-link,
  .cutterlab-feedback-fab summary {
    width: 2.75rem;
    height: 2.75rem;
    font-size: 1.15rem;
  }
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


def _tool_button_label(tool: ToolOption) -> str:
    suffix = "" if tool.available else " — bientôt"
    return f"{tool.label}{suffix}"


def _render_tool_selector() -> bool:
    """
    Étape 1 : choix de l'outil.
    Retourne True si l'utilisateur peut poursuivre le parcours.
    """
    _render_step(1, "Choisir votre outil")
    st.markdown("#### Que voulez-vous créer ?")

    tool_ids = [tool.id for tool in TOOL_OPTIONS]
    current_id = st.session_state.get("selected_tool_id", config.DEFAULT_TOOL_ID)
    if current_id not in tool_ids:
        current_id = config.DEFAULT_TOOL_ID

    st.markdown('<div class="cutterlab-tool-selector">', unsafe_allow_html=True)
    cols = st.columns(len(TOOL_OPTIONS), gap="small")
    for column, tool in zip(cols, TOOL_OPTIONS):
        with column:
            if st.button(
                _tool_button_label(tool),
                key=f"tool_selector_{tool.id}",
                use_container_width=True,
                type="primary" if tool.id == current_id else "secondary",
            ):
                if tool.id != current_id:
                    _apply_tool_selection(tool.id)
    st.markdown("</div>", unsafe_allow_html=True)

    tool = get_tool_by_id(st.session_state.selected_tool_id)
    if tool is None:
        st.error("Outil inconnu.")
        return False

    st.caption(tool.short_description)

    if not tool.available:
        st.info(config.COMING_SOON_MESSAGE)
        return False

    if tool.product_type:
        st.session_state.product_type = tool.product_type
    return True


def _render_step(step_num: int, title: str) -> None:
    """Repère d'étape : badge mobile, titre classique desktop."""
    st.markdown(
        f'<div class="cutterlab-step">'
        f'<span class="cutterlab-step-num">{step_num}</span>{title}</div>'
        f'<div class="cutterlab-step-desktop"><h3>{title}</h3></div>',
        unsafe_allow_html=True,
    )


@st.fragment
def _render_personalize_and_build() -> None:
    """Étapes 4–5 isolées : les réglages ne relancent pas la préparation du contour."""
    _render_step(4, "Personnaliser")

    stamp_mode = relief = handle_size = None
    depth = solidity = None

    if st.session_state.product_type == "cutter":
        width_mm = _param_number_input(
            "Largeur (mm)",
            config.CUTTER_WIDTH_MIN,
            config.CUTTER_WIDTH_MAX,
            config.CUTTER_WIDTH_DEFAULT,
            1.0,
            key="cutter_width_mm",
            help="La taille finale de votre outil.",
        )
        depth = _param_selectbox(
            "Profondeur",
            DEPTH_OPTIONS,
            DEFAULT_DEPTH_INDEX,
            key="cutter_depth",
            help="Plus c'est profond, plus l'outil marque ou coupe loin dans la terre.",
        )
        solidity = _param_selectbox(
            "Solidité",
            SOLIDITY_OPTIONS,
            DEFAULT_SOLIDITY_INDEX,
            key="cutter_solidity",
            help="Choisissez renforcé pour les grandes formes ou les dessins fragiles.",
        )
    else:
        width_mm = _param_number_input(
            "Largeur (mm)",
            config.STAMP_WIDTH_MIN,
            config.STAMP_WIDTH_MAX,
            config.STAMP_WIDTH_DEFAULT,
            1.0,
            key="stamp_width_mm",
            help="La taille finale de votre outil.",
        )
        stamp_type_options = list(STAMP_TYPE_OPTIONS.keys())
        stamp_type = _param_radio(
            "Type de tampon",
            stamp_type_options,
            0,
            key="stamp_type",
            horizontal=True,
            help="Motif plein : le dessin ressort en relief. Contour : seul le contour est marqué.",
        )
        stamp_mode = STAMP_TYPE_OPTIONS[stamp_type]
        relief = _param_selectbox(
            "Relief",
            RELIEF_OPTIONS,
            DEFAULT_RELIEF_INDEX,
            key="stamp_relief",
            help="Plus le relief est fort, plus le tampon marque la terre.",
        )
        handle_size = _param_selectbox(
            "Poignée",
            HANDLE_SIZE_OPTIONS,
            DEFAULT_HANDLE_INDEX,
            key="stamp_handle_size",
            help="Large ou standard selon ce qui est le plus confortable pour vous.",
        )

    with st.expander("Réglages avancés", key="product_advanced_settings"):
        _param_toggle(
            "Motif très détaillé",
            FINE_DETAILS_DEFAULT,
            key="fine_details",
            help="À activer seulement pour les dessins avec beaucoup de petits détails.",
        )
        _param_toggle(
            "Aperçu technique",
            False,
            key="technical_preview",
            help="Après création, affiche les parties internes de l'outil en couleurs.",
        )

    fine_details = bool(st.session_state.get("fine_details", FINE_DETAILS_DEFAULT))

    if st.session_state.product_type == "cutter":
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
    else:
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

    st.session_state.config_fingerprint = config_fp
    _invalidate_generation_if_config_changed(config_fp)

    st.divider()
    _render_step(5, "Votre outil")

    if st.button("Créer mon outil", type="primary", use_container_width=True):
        try:
            with st.spinner("Fabrication de votre outil en cours…"):
                summary = create_tool_order(
                    product_type=st.session_state.product_type,
                    svg_bytes=st.session_state.motif_svg_bytes,
                    params=params,
                    width_mm=width_mm,
                    fine_details=fine_details,
                    source_type=st.session_state.source_type,
                    file_name=st.session_state.file_name or "motif",
                    depth=depth,
                    solidity=solidity,
                    stamp_mode=stamp_mode,
                    relief=relief,
                    handle_size=handle_size,
                )
                st.session_state.generation = summary
                st.session_state.generated_fingerprint = config_fp
                st.session_state.order_confirmed = False
        except Exception as err:
            st.error(f"Impossible de créer l'outil : {err}")

    if "generation" not in st.session_state:
        return

    summary: GenerationSummary = st.session_state.generation
    render_generation_summary(summary)
    st.divider()
    render_order_form(summary.order_dir)


def _summary_mobile_card(
    *,
    width_mm: float,
    height_mm: float,
    price_eur: float,
    tool_label: str,
    valid_label: str,
) -> str:
    return f"""
<div class="cutterlab-summary-mobile">
  <div class="summary-row">
    <span class="summary-label">Largeur</span>
    <span class="summary-value">{width_mm:.0f} mm</span>
  </div>
  <div class="summary-row">
    <span class="summary-label">Hauteur</span>
    <span class="summary-value">{height_mm:.0f} mm</span>
  </div>
  <div class="summary-row">
    <span class="summary-label">Prix estimé</span>
    <span class="summary-value">{price_eur:.2f} €</span>
  </div>
  <div class="summary-row">
    <span class="summary-label">Type</span>
    <span class="summary-value">{tool_label}</span>
  </div>
  <div class="summary-row">
    <span class="summary-label">Validité</span>
    <span class="summary-value">{valid_label}</span>
  </div>
</div>
"""


# ---------------------------------------------------------------------------
# Composants UI réutilisables
# ---------------------------------------------------------------------------


def _build_tool_preview(summary: GenerationSummary, show_internal: bool):
    """Vue produit (défaut) ou vue technique avec composants séparés."""
    if summary.mesh is None or summary.info is None:
        return summary.preview_figure

    if summary.product_type == "cutter":
        from cutter_engine import prepare_mesh_for_preview

        frame_origin = summary.info.cutting_frame_origin
        flip_y = True
    else:
        from stamp_engine import prepare_mesh_for_preview

        frame_origin = summary.info.imprint_frame_origin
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
            summary.mesh,
            frame_origin,
            prepare_mesh_for_preview,
            overlay_polygons=overlays,
            flip_y=flip_y,
            height=PREVIEW_FIGURE_HEIGHT,
        )

    return build_clean_preview_figure(
        summary.mesh,
        frame_origin,
        prepare_mesh_for_preview,
        height=PREVIEW_FIGURE_HEIGHT,
    )


def render_generation_summary(summary: GenerationSummary) -> None:
    """Carte résumé affichée après « Créer mon outil »."""
    st.markdown("#### Votre outil est prêt")

    valid_label = "Prêt à fabriquer ✓" if summary.watertight else "À vérifier"
    tool_label = product_type_label(summary.product_type)

    st.markdown(
        _summary_mobile_card(
            width_mm=summary.width_mm,
            height_mm=summary.height_mm,
            price_eur=summary.price_eur,
            tool_label=tool_label,
            valid_label=valid_label,
        ),
        unsafe_allow_html=True,
    )

    st.markdown('<div class="cutterlab-summary-desktop">', unsafe_allow_html=True)
    c1, c2, c3 = st.columns(3)
    with c1:
        st.metric("Largeur", f"{summary.width_mm:.0f} mm")
    with c2:
        st.metric("Hauteur", f"{summary.height_mm:.0f} mm")
    with c3:
        st.metric("Prix estimé", f"{summary.price_eur:.2f} €")

    c4, c5 = st.columns(2)
    with c4:
        st.metric("Type d'outil", tool_label)
    with c5:
        st.metric("Validité", valid_label)
    st.markdown("</div>", unsafe_allow_html=True)

    if summary.watertight:
        st.success("Prêt à fabriquer.")
    else:
        st.warning("À vérifier avant fabrication.")

    if summary.mesh is not None or summary.preview_figure:
        show_internal = bool(st.session_state.get("technical_preview", False))
        preview_fig = _build_tool_preview(summary, show_internal)
        if preview_fig:
            st.plotly_chart(preview_fig, use_container_width=True)


def render_order_form(order_dir: Path) -> None:
    """Formulaire de commande (email + prénom)."""
    if st.session_state.get("order_confirmed"):
        st.success(
            f"Commande enregistrée — merci {st.session_state.get('customer_prenom', '')} ! "
            "Nous vous recontacterons par e-mail."
        )
        return

    st.subheader("Commander cet outil")
    st.caption("Laissez vos coordonnées pour que nous préparions votre outil.")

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
            update_order_customer(order_dir, prenom, email)
            st.session_state.order_confirmed = True
            st.session_state.customer_prenom = prenom.strip()
            st.rerun()


# ---------------------------------------------------------------------------
# Page principale
# ---------------------------------------------------------------------------

config.ensure_data_dirs()

st.set_page_config(
    page_title=config.APP_TITLE,
    page_icon=config.APP_ICON,
    layout="centered",
    initial_sidebar_state="collapsed",
)
_init_session()
_flush_param_resets()
_inject_mobile_styles()
_inject_feedback_bubble()
is_mobile = _is_mobile_client()

if not is_mobile:
    st.session_state.import_method = "upload"

st.title(config.APP_TITLE)
st.caption(config.APP_CAPTION)

if not _render_tool_selector():
    st.stop()

st.divider()

# ── 2. Importer ──────────────────────────────────────────────────────────

_render_step(2, "Importer le motif")

if is_mobile:
    import_choice = st.radio(
        "Source du motif",
        ["Importer un dessin", "Prendre une photo"],
        horizontal=True,
        index=0 if st.session_state.import_method == "upload" else 1,
        label_visibility="collapsed",
    )
    new_import_method = (
        "upload" if import_choice == "Importer un dessin" else "camera"
    )
    if new_import_method != st.session_state.import_method:
        st.session_state.import_method = new_import_method
        st.session_state.file_key = None
        st.session_state.file_name = None
        st.session_state.file_bytes = None
        st.session_state.source_type = None
        _reset_all()
else:
    st.session_state.import_method = "upload"

if st.session_state.import_method == "upload":
    uploaded = st.file_uploader(
        "Choisissez un fichier",
        type=["svg", "png", "jpg", "jpeg"],
        help="Formats acceptés : SVG, PNG ou JPG.",
    )

    if uploaded is not None:
        data = uploaded.getvalue()
        if len(data) < 64:
            st.error("Fichier vide ou illisible.")
            st.stop()
        key = f"{uploaded.name}_{len(data)}"
        if key != st.session_state.file_key:
            detected = detect_uploaded_file_type(uploaded)
            if detected == "unknown":
                st.error("Format non reconnu. Choisissez un SVG, PNG ou JPG.")
                st.stop()
            if detected == "image":
                try:
                    data = _normalize_photo_bytes(data)
                except ValueError as err:
                    st.error(str(err))
                    st.stop()
                key = f"{uploaded.name}_{hashlib.md5(data).hexdigest()}"
            st.session_state.file_key = key
            st.session_state.file_name = uploaded.name
            st.session_state.file_bytes = data
            st.session_state.source_type = detected
            _reset_all()

    if not st.session_state.file_bytes:
        st.info("Choisissez un fichier pour commencer.")
        st.stop()

else:
    st.markdown('<div class="cutterlab-mobile-only">', unsafe_allow_html=True)
    st.markdown("#### Prendre une photo de mon dessin")
    st.caption("Posez votre dessin à plat, sur fond clair, avec une bonne lumière.")

    mobile_photo = st.file_uploader(
        "Prendre une photo",
        type=["png", "jpg", "jpeg"],
        help="Touchez ici, puis « Appareil photo » ou « Prendre une photo ».",
        key="camera_mobile_photo",
    )
    photo_imported = False
    if mobile_photo is not None:
        photo_imported = _apply_camera_photo(mobile_photo.getvalue())

    st.markdown(
        '<p class="cutterlab-camera-live-caption">'
        "Flux vidéo en direct — nécessite une adresse https://."
        "</p>",
        unsafe_allow_html=True,
    )
    camera_photo = st.camera_input("Prenez votre dessin en photo")

    if camera_photo is not None:
        photo_imported = _apply_camera_photo(camera_photo.getvalue()) or photo_imported

    if photo_imported:
        st.success("Photo importée.")

    if not st.session_state.file_bytes:
        st.info(
            "Prenez une photo pour continuer. "
            "Utilisez le bouton **Prendre une photo** ci-dessus."
        )
        st.markdown("</div>", unsafe_allow_html=True)
        st.stop()

    if st.button("Reprendre une photo", use_container_width=True):
        _clear_camera_photo()
        st.rerun()
    st.markdown("</div>", unsafe_allow_html=True)

if not st.session_state.source_type:
    st.session_state.source_type = _infer_source_type_from_name(
        st.session_state.file_name
    )

if st.session_state.source_type not in ("svg", "image", "camera"):
    st.error("Format non reconnu. Choisissez un SVG, PNG ou JPG.")
    st.stop()

file_bytes = st.session_state.file_bytes

# ── 3. Préparer ──────────────────────────────────────────────────────────

_render_step(3, "Préparer le contour")

if st.session_state.source_type == "svg":
    st.success("Dessin vectoriel détecté")
    st.markdown(_svg_preview_html(file_bytes), unsafe_allow_html=True)
    st.session_state.motif_svg_bytes = file_bytes
    st.session_state.contour_ready = True
    st.session_state.motif_unlocked = True
    st.success("Motif prêt")

else:
    if st.session_state.source_type == "camera":
        st.info("Photo reçue — préparation du contour")
    else:
        st.info("Image détectée — préparation du contour")
    try:
        pil_full = _load_pil_raster(file_bytes, max_side=VECTORIZE_MAX_SIDE)
    except Exception as err:
        st.error(f"Impossible de lire l'image : {err}")
        st.stop()

    crop_session_key = st.session_state.file_key or "motif"
    crop_box: dict | None = None
    if st.session_state.contour_ready and st.session_state.get("vector_crop_box"):
        max_side = (
            CROP_DISPLAY_MAX_SIDE_MOBILE
            if is_mobile
            else CROP_DISPLAY_MAX_SIDE_DESKTOP
        )
        _, scale_x, scale_y = _display_crop_image(pil_full, max_side)
        cropped_pil = _crop_full_from_box(
            pil_full,
            st.session_state.vector_crop_box,
            scale_x,
            scale_y,
        )
        if st.button(
            "Modifier le recadrage",
            key=f"reset_crop_{crop_session_key}",
            use_container_width=True,
        ):
            st.session_state.contour_ready = False
            st.session_state.motif_unlocked = False
            st.session_state.motif_svg_bytes = None
            st.session_state.vector_polygons_wkt = None
            st.session_state.vector_fingerprint = None
            st.session_state.vector_crop_box = None
            _clear_generation()
            st.rerun()
    else:
        cropped_pil, crop_box = _visual_crop(
            pil_full,
            crop_session_key,
            is_mobile=is_mobile,
        )

    st.markdown('<div class="cutterlab-raster-settings">', unsafe_allow_html=True)
    vector_key = st.session_state.file_key or "motif"
    with st.expander(
        "Réglages avancés — détection du dessin",
        expanded=st.session_state.source_type == "camera",
        key=f"vector_advanced_{vector_key}",
    ):
        use_otsu = _param_checkbox(
            "Détection automatique du trait",
            True,
            key=f"vector_use_otsu_{vector_key}",
            help="Laissez activé : l'app trouve le meilleur contraste sur votre photo.",
        )
        threshold = _param_slider(
            "Seuil de détection",
            0,
            255,
            config.VECTORIZE_THRESHOLD_DEFAULT,
            key=f"vector_threshold_{vector_key}",
            step=1,
            disabled=use_otsu,
            help="Si la détection auto est désactivée : plus bas = plus de dessin détecté.",
        )
        denoise_default = _default_denoise(st.session_state.source_type, is_mobile)
        denoise = _param_slider(
            "Nettoyer les petits défauts",
            0,
            8,
            denoise_default,
            key=f"denoise_{vector_key}",
            step=1,
            help="À 0 par défaut. Augmentez seulement si l'aperçu montre des petits points parasites.",
            default_factory=lambda: _default_denoise(
                st.session_state.source_type, is_mobile
            ),
        )
        contour_cleanup = _param_slider(
            "Lisser le contour",
            0,
            8,
            config.VECTORIZE_CONTOUR_CLEANUP_DEFAULT,
            key=f"vector_cleanup_{vector_key}",
            step=1,
            help="Adoucit le contour. 2–4 = visible, 6+ = très lisse. 0 = trait fidèle.",
        )
    st.markdown("</div>", unsafe_allow_html=True)

    crop_w, crop_h = cropped_pil.size
    min_area_px = max(80, int(crop_w * crop_h * 0.001))

    settings = VectorizeSettings(
        threshold=threshold,
        use_otsu=use_otsu,
        invert=False,
        denoise=denoise,
        contour_cleanup=contour_cleanup,
        auto_trim=True,
        min_area_px=min_area_px,
    )
    st.session_state.vector_contour_cleanup = contour_cleanup
    settings_fp = _vector_settings_fingerprint(
        st.session_state.file_key or "motif",
        settings,
    )
    if (
        st.session_state.motif_unlocked
        and st.session_state.vector_fingerprint
        and settings_fp != st.session_state.vector_fingerprint
    ):
        st.session_state.contour_ready = False
        st.session_state.motif_unlocked = False
        st.session_state.motif_svg_bytes = None
        st.session_state.vector_polygons_wkt = None
        st.session_state.vector_crop_box = None
        _clear_generation()

    try:
        result = vectorize_cropped_image(pil_to_bgr(cropped_pil), settings)
    except Exception as err:
        st.error(f"Vectorisation impossible : {err}")
        st.info(
            "Conseils : serrez le cadre vert autour du dessin, laissez "
            "« Nettoyer les petits défauts » à 0, ou désactivez "
            "la détection automatique pour ajuster le seuil."
        )
        st.stop()

    preview_polys = prepare_polygons_for_product(
        result.polygons, st.session_state.product_type, contour_cleanup
    )
    preview_h, preview_w = result.cropped_bgr.shape[:2]
    preview_contour = render_polygons_on_white(
        preview_h, preview_w, preview_polys
    )
    display_w, display_h = _raster_contour_preview_size(
        pil_full, preview_w, preview_h, is_mobile=is_mobile
    )
    if (display_w, display_h) != (preview_w, preview_h):
        preview_contour = cv2.resize(
            preview_contour,
            (display_w, display_h),
            interpolation=cv2.INTER_AREA,
        )

    preview_label = (
        "Aperçu du contour (emporte-pièce)"
        if st.session_state.product_type == "cutter"
        else "Aperçu du contour (tampon)"
    )
    st.caption(preview_label)
    st.image(preview_contour, use_container_width=False)
    if st.session_state.product_type == "cutter":
        st.caption(
            "Un seul contour par forme pour l'emporte-pièce. "
            "Le tampon conserverait l'épaisseur du trait."
        )
    else:
        st.caption(
            "Le tampon conserve l'épaisseur du trait et les détails du dessin."
        )

    if not result.polygons:
        st.warning(
            "Aucun contour détecté. Serrez le cadre vert autour du dessin "
            "ou ajustez les réglages de détection."
        )
    elif st.session_state.motif_unlocked:
        st.success("Contour prêt")
    elif st.button(
        "Utiliser ce contour",
        type="primary",
        use_container_width=True,
        key=f"use_contour_{crop_session_key}",
    ):
        _apply_confirmed_contour(result.polygons, crop_box, settings_fp)

    if len(result.polygons) > 1:
        st.caption(
            f"{len(result.polygons)} éléments détectés — "
            "ils seront reliés automatiquement à la fabrication."
        )

if not st.session_state.motif_unlocked:
    if _is_raster_source(st.session_state.source_type):
        st.warning("Cliquez sur **Utiliser ce contour** pour continuer.")
    st.stop()

st.divider()

_render_personalize_and_build()

if "generation" not in st.session_state:
    st.stop()
