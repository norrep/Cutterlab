"""
Vectorisation d'images PNG/JPG en contours pour Cutterlab.

Pipeline : chargement → recadrage → prétraitement → contours OpenCV → Polygon Shapely → SVG.
Séparé du moteur géométrique (cutter_engine.py).
"""

from __future__ import annotations

from dataclasses import dataclass
from io import BytesIO

import cv2
import numpy as np
from PIL import Image, ImageOps
from shapely.geometry import GeometryCollection, MultiPolygon, Polygon
from shapely.ops import unary_union

from core.orientation_convention import cms_y_to_pixel, pixel_y_to_cms


@dataclass
class VectorizeResult:
    """Résultat de la vectorisation (contours + images de debug)."""

    main_polygon: Polygon
    polygons: list[Polygon]
    cropped_bgr: np.ndarray
    binary: np.ndarray
    preview_contour_bgr: np.ndarray
    preview_comparison_bgr: np.ndarray
    contour_area_px: float
    point_count: int


@dataclass
class CropDetectionResult:
    """Résultat du cadrage automatique (box + méthode + masque debug)."""

    box: dict | None
    method: str
    mask: np.ndarray | None = None


# Seuils cadrage auto — fond clair + dessin sombre au centre
HIGH_CONTRAST_WHITE_THRESHOLD = 235
CROP_PADDING_PCT = 12.0
CROP_PADDING_MIN_PX = 20
CROP_GREEDY_GROW_PCT = 0.10
CROP_MAX_BOX_COVERAGE = 0.45
CROP_MIN_AREA_RATIO = 0.0005
CROP_MAX_AREA_RATIO = 0.85
CROP_SMALL_CLUSTER_RATIO = 0.003
CROP_MARGIN_IGNORE_PCT = 0.07
CROP_MIN_PAPER_LEVEL = 155


@dataclass
class VectorizeSettings:
    """Réglages utilisateur pour la vectorisation."""

    threshold: int = 128
    use_otsu: bool = True
    invert: bool = False
    denoise: int = 0
    contour_cleanup: int = 0
    min_area_px: int = 500
    auto_trim: bool = True
    ignore_border_px: int = 8
    strict_denoise: bool = False


def _clamp_cleanup(cleanup) -> int:
    """Niveau de lissage 0–8 (les sliders Streamlit renvoient des float)."""
    return max(0, min(8, int(round(float(cleanup)))))


def _contour_chain_mode(cleanup: int) -> int:
    """Préserve les détails à bas niveau ; simplifie les points seulement si besoin."""
    if _clamp_cleanup(cleanup) >= 5:
        return cv2.CHAIN_APPROX_SIMPLE
    return cv2.CHAIN_APPROX_NONE


def load_image(file_bytes: bytes) -> np.ndarray:
    """
    Charge une image depuis des octets (upload Streamlit).
    Retourne un tableau OpenCV BGR.
    """
    if not file_bytes:
        raise ValueError("Fichier image vide.")

    try:
        pil_image = Image.open(BytesIO(file_bytes))
        pil_image = ImageOps.exif_transpose(pil_image)
        pil_image = pil_image.convert("RGB")
    except Exception as error:
        raise ValueError(
            "Impossible de lire cette image. Formats acceptés : PNG, JPG ou JPEG. "
            "Sur iPhone, évitez le format HEIC."
        ) from error

    rgb = np.array(pil_image)
    return cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)


def pil_to_bgr(pil_image: Image.Image) -> np.ndarray:
    """Convertit une image Pillow (RGB) en BGR OpenCV."""
    rgb = np.array(pil_image.convert("RGB"))
    return cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)


def _sample_border_pixels(gray: np.ndarray, margin: int) -> np.ndarray:
    """Pixels du pourtour (cadre photo, marges de feuille)."""
    height, width = gray.shape[:2]
    margin = max(2, min(margin, height // 4, width // 4))
    return np.concatenate(
        [
            gray[:margin, :].ravel(),
            gray[-margin:, :].ravel(),
            gray[margin:-margin, :margin].ravel(),
            gray[margin:-margin, -margin:].ravel(),
        ]
    )


def adaptive_white_threshold(gray: np.ndarray) -> int:
    """Seuil de fond clair adapté à la photo (papier, lumière ambiante)."""
    border = _sample_border_pixels(gray, max(3, int(min(gray.shape) * 0.08)))
    border_mean = float(np.mean(border)) if border.size else 240.0
    otsu_val, _ = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    # Permissif : inclure les traits clairs sans confondre avec le fond blanc.
    return int(min(252, max(float(otsu_val) + 8, border_mean - 28)))


def estimate_invert_for_sketch(gray: np.ndarray) -> bool:
    """
    True si le trait est plus clair que le fond (craie, crayon clair sur papier foncé).
    """
    height, width = gray.shape[:2]
    margin = max(3, int(min(height, width) * 0.08))
    border = _sample_border_pixels(gray, margin)
    center = gray[margin : height - margin, margin : width - margin]
    if center.size == 0 or border.size == 0:
        return False

    border_mean = float(np.mean(border))
    center_mean = float(np.mean(center))
    if center_mean > border_mean + 10:
        return True
    if center_mean < border_mean - 10:
        return False

    _, binary_std = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    _, binary_inv = cv2.threshold(
        gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU
    )
    ink_std = float(np.count_nonzero(cv2.bitwise_not(binary_std)))
    ink_inv = float(np.count_nonzero(cv2.bitwise_not(binary_inv)))
    img_area = float(height * width)
    ratio_std = ink_std / img_area
    ratio_inv = ink_inv / img_area
    if 0.01 <= ratio_std <= 0.65 and not (0.01 <= ratio_inv <= 0.65):
        return False
    if 0.01 <= ratio_inv <= 0.65 and not (0.01 <= ratio_std <= 0.65):
        return True
    return ratio_inv < ratio_std


def _clahe_gray(gray: np.ndarray) -> np.ndarray:
    """Renforce le contraste local (ombres sur feuille, photos mobiles)."""
    tile = max(4, min(gray.shape) // 64)
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(tile, tile))
    return clahe.apply(gray)


def _score_vectorization_binary(binary: np.ndarray, min_area_px: int) -> float:
    """Note un masque binaire — plus haut = dessin principal bien isolé."""
    height, width = binary.shape[:2]
    img_area = height * width
    ink_mask = cv2.bitwise_not(binary)
    num_labels, _, stats, _ = cv2.connectedComponentsWithStats(
        ink_mask, connectivity=8
    )

    significant: list[tuple[float, bool]] = []
    tiny_noise = 0
    frame_penalty = 0.0

    for label in range(1, num_labels):
        x, y, bw, bh, area = stats[label]
        if area < max(16, min_area_px // 6):
            tiny_noise += 1
            continue
        if area < min_area_px:
            continue
        if area > img_area * 0.92:
            frame_penalty += 120.0
            continue

        touches = _component_touches_border(x, y, bw, bh, width, height, 8)
        if touches and area > img_area * 0.45:
            frame_penalty += 90.0
        significant.append((float(area), touches))

    if not significant:
        return -1000.0

    total_ink = sum(area for area, _ in significant)
    ink_ratio = total_ink / img_area
    ratio_penalty = 0.0
    if ink_ratio < 0.006:
        ratio_penalty = 40.0 + (0.006 - ink_ratio) * 5000.0
    elif ink_ratio > 0.72:
        ratio_penalty = 40.0 + (ink_ratio - 0.72) * 200.0

    count = len(significant)
    count_penalty = 0.0
    if count > 20:
        count_penalty = (count - 20) * 4.0
    elif count == 1 and ink_ratio < 0.02:
        count_penalty = 8.0

    interior_bonus = sum(
        area for area, touches in significant if not touches
    ) / max(total_ink, 1.0)

    return (
        60.0
        + np.log1p(total_ink)
        + interior_bonus * 25.0
        - tiny_noise * 4.0
        - frame_penalty
        - ratio_penalty
        - count_penalty
    )


def _adaptive_binary_from_gray(
    gray: np.ndarray, invert: bool, denoise: int
) -> np.ndarray:
    height, width = gray.shape[:2]
    block = max(11, min(height, width) // 16)
    if block % 2 == 0:
        block += 1
    block = min(block, 151)
    constant = max(2, block // 8)
    blurred = cv2.GaussianBlur(gray, (3, 3), 0)
    flags = cv2.THRESH_BINARY_INV if invert else cv2.THRESH_BINARY
    binary = cv2.adaptiveThreshold(
        blurred,
        255,
        cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        flags,
        block,
        constant,
    )
    if denoise > 0:
        k = max(1, min(int(denoise), 3)) * 2 + 1
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))
        binary = cv2.morphologyEx(binary, cv2.MORPH_OPEN, kernel)
        binary = cv2.morphologyEx(binary, cv2.MORPH_CLOSE, kernel)
    return binary


def preprocess_image_auto(
    image_bgr: np.ndarray,
    *,
    denoise: int = 0,
    min_area_px: int = 500,
    force_invert: bool | None = None,
    strict_denoise: bool = False,
) -> tuple[np.ndarray, bool]:
    """
    Choisit automatiquement polarité et binarisation (Otsu, CLAHE, adaptatif).
    Objectif : bon contour dès le premier import, sans réglages manuels.
    """
    gray = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2GRAY)
    hint = estimate_invert_for_sketch(gray) if force_invert is None else force_invert
    invert_options = [hint] if force_invert is not None else [hint, not hint]
    denoise_options = (
        [max(0, int(denoise))]
        if strict_denoise
        else sorted({max(0, int(denoise)), 1} if denoise <= 0 else {int(denoise)})
    )

    candidates: list[tuple[float, np.ndarray, bool]] = []

    for invert in invert_options:
        for den in denoise_options:
            for smooth in (0, 1):
                binary = preprocess_image(
                    image_bgr, 128, invert, den, smooth, use_otsu=True
                )
                score = _score_vectorization_binary(binary, min_area_px)
                candidates.append((score, binary, invert))

            enhanced = _clahe_gray(gray)
            enhanced_bgr = cv2.cvtColor(enhanced, cv2.COLOR_GRAY2BGR)
            binary = preprocess_image(
                enhanced_bgr, 128, invert, den, 1, use_otsu=True
            )
            score = _score_vectorization_binary(binary, min_area_px)
            candidates.append((score, binary, invert))

            binary = _adaptive_binary_from_gray(enhanced, invert, den)
            score = _score_vectorization_binary(binary, min_area_px)
            candidates.append((score, binary, invert))

    if not candidates:
        binary = preprocess_image(image_bgr, 128, hint, denoise, 1, True)
        return binary, hint

    score, binary, invert = max(candidates, key=lambda item: item[0])
    if score < -400.0:
        binary = preprocess_image(image_bgr, 128, hint, max(1, denoise), 1, True)
        return binary, hint
    return binary, invert


def is_plausible_crop_box(
    box: dict,
    image_width: int,
    image_height: int,
) -> bool:
    """Valide une boîte de recadrage avant utilisation."""
    box_w = int(box.get("width", 0))
    box_h = int(box.get("height", 0))
    if box_w <= 24 or box_h <= 24:
        return False

    img_area = float(image_width * image_height)
    coverage = (box_w * box_h) / img_area
    if coverage < 0.006 or coverage > 0.90:
        return False

    ratio = box_w / max(box_h, 1)
    if ratio < 0.05 or ratio > 20.0:
        return False

    if (
        box_w >= image_width - 2
        and box_h >= image_height - 2
        and coverage > 0.98
    ):
        return False

    left = int(box.get("left", 0))
    top = int(box.get("top", 0))
    if left < 0 or top < 0 or left + box_w > image_width or top + box_h > image_height:
        return False

    return True


def _clamp_crop_box(box: dict, width: int, height: int) -> dict:
    left = max(0, min(int(box["left"]), max(0, width - 1)))
    top = max(0, min(int(box["top"]), max(0, height - 1)))
    box_w = max(1, min(int(box["width"]), width - left))
    box_h = max(1, min(int(box["height"]), height - top))
    return {"left": left, "top": top, "width": box_w, "height": box_h}


def _crop_border_margin(width: int, height: int) -> int:
    return max(4, min(12, min(width, height) // 40))


def _estimate_paper_level(gray: np.ndarray) -> float:
    """Niveau de gris typique du fond clair (feuille ou bords clairs)."""
    height, width = gray.shape[:2]
    margin = max(4, int(min(height, width) * 0.10))
    border = _sample_border_pixels(gray, margin)
    if border.size == 0:
        return 240.0
    border_mean = float(np.mean(border))
    center = gray[margin : height - margin, margin : width - margin]
    if center.size and border_mean < float(np.mean(center)) - 12:
        return float(np.percentile(center, 88))
    return float(np.percentile(border, 80))


def _translate_box(box: dict, offset_x: int, offset_y: int) -> dict:
    return {
        "left": int(box["left"]) + offset_x,
        "top": int(box["top"]) + offset_y,
        "width": int(box["width"]),
        "height": int(box["height"]),
    }


def _inset_box(box: dict, width: int, height: int, inset_pct: float) -> dict:
    pad_x = max(2, int(box["width"] * inset_pct))
    pad_y = max(2, int(box["height"] * inset_pct))
    left = int(box["left"]) + pad_x
    top = int(box["top"]) + pad_y
    box_w = max(16, int(box["width"]) - 2 * pad_x)
    box_h = max(16, int(box["height"]) - 2 * pad_y)
    return _clamp_crop_box(
        {"left": left, "top": top, "width": box_w, "height": box_h},
        width,
        height,
    )


def _border_is_darker_than_center(gray: np.ndarray) -> bool:
    margin = max(4, int(min(gray.shape) * 0.06))
    border = _sample_border_pixels(gray, margin)
    height, width = gray.shape[:2]
    center = gray[margin : height - margin, margin : width - margin]
    if border.size == 0 or center.size == 0:
        return False
    return float(np.mean(border)) < float(np.mean(center)) - 12


def _detect_paper_sheet_box(gray: np.ndarray) -> dict | None:
    """
    Feuille claire sur fond sombre (table, parquet) — ignore le cadre extérieur.
    """
    height, width = gray.shape[:2]
    img_area = height * width
    if not _border_is_darker_than_center(gray):
        return None

    blurred = cv2.GaussianBlur(gray, (7, 7), 0)
    _, bright = cv2.threshold(
        blurred, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU
    )
    num_labels, _, stats, _ = cv2.connectedComponentsWithStats(bright, connectivity=8)

    best_score = -1.0
    best_box: dict | None = None
    for label in range(1, num_labels):
        x, y, bw, bh, area = stats[label]
        area = int(area)
        if area < img_area * 0.18:
            continue
        if area > img_area * 0.97:
            continue
        bbox_area = max(int(bw) * int(bh), 1)
        if area / bbox_area < 0.45:
            continue
        cx = float(x) + float(bw) / 2.0
        cy = float(y) + float(bh) / 2.0
        centrality = _component_centrality(cx, cy, width, height)
        score = area * (0.35 + centrality)
        if score > best_score:
            best_score = score
            pad = max(3, int(min(bw, bh) * 0.008))
            best_box = _clamp_crop_box(
                {
                    "left": int(x) - pad,
                    "top": int(y) - pad,
                    "width": int(bw) + 2 * pad,
                    "height": int(bh) + 2 * pad,
                },
                width,
                height,
            )
    return best_box


def _colored_drawing_mask(image_bgr: np.ndarray, paper_level: float) -> np.ndarray:
    """Traits colorés (feutre vert, bleu…) sur feuille blanche."""
    del paper_level  # réservé pour affiner plus tard si besoin
    hsv = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2HSV)
    green = cv2.inRange(hsv, (32, 38, 32), (98, 255, 215))
    height, width = image_bgr.shape[:2]
    min_green_px = max(48, int(width * height * 0.00008))
    if int(np.count_nonzero(green)) >= min_green_px:
        return green

    blue = cv2.inRange(hsv, (95, 80, 35), (130, 255, 200))
    red_lo = cv2.inRange(hsv, (0, 55, 32), (10, 255, 215))
    red_hi = cv2.inRange(hsv, (170, 55, 32), (180, 255, 215))
    colored = cv2.bitwise_or(blue, red_lo)
    return cv2.bitwise_or(colored, red_hi)


def _mask_ignore_sheet_corners(
    ink_mask: np.ndarray, width: int, height: int
) -> np.ndarray:
    """Masque les coins de feuille (objets posés, codes, texte imprimé)."""
    masked = ink_mask.copy()
    corner_w = max(8, int(width * 0.26))
    corner_h = max(8, int(height * 0.26))
    top_h = max(6, int(height * 0.11))
    side_w = max(6, int(width * 0.14))
    masked[-corner_h:, -corner_w:] = 0
    masked[:top_h, :side_w] = 0
    masked[:top_h, -side_w:] = 0
    return masked


def _component_is_solid_blob(area: int, bw: int, bh: int) -> bool:
    bbox_area = max(int(bw) * int(bh), 1)
    return (float(area) / bbox_area) > 0.40


def _component_corner_penalty(cx: float, cy: float, width: int, height: int) -> float:
    corners = (
        (0.0, 0.0),
        (float(width), 0.0),
        (0.0, float(height)),
        (float(width), float(height)),
    )
    max_diag = float(np.hypot(width, height))
    min_corner_dist = min(float(np.hypot(cx - x, cy - y)) for x, y in corners)
    ratio = min_corner_dist / max(max_diag, 1.0)
    if ratio < 0.20:
        return -9.0
    if ratio < 0.30:
        return -4.0
    return ratio * 2.0


def _is_light_paper_background(gray: np.ndarray) -> bool:
    return _estimate_paper_level(gray) >= CROP_MIN_PAPER_LEVEL


def _mask_ignore_image_margins(
    ink_mask: np.ndarray,
    width: int,
    height: int,
    margin_pct: float = CROP_MARGIN_IGNORE_PCT,
) -> np.ndarray:
    """Ignore l'encre collée au bord (cadre photo, ombres de bord)."""
    margin_x = max(2, int(width * margin_pct))
    margin_y = max(2, int(height * margin_pct))
    masked = ink_mask.copy()
    masked[:margin_y, :] = 0
    masked[-margin_y:, :] = 0
    masked[:, :margin_x] = 0
    masked[:, -margin_x:] = 0
    return masked


def _morph_clean_ink_mask_light(mask: np.ndarray) -> np.ndarray:
    """Fermeture légère seulement — préserve les traits fins."""
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
    return cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)


def _dilate_ink_mask_for_crop(
    mask: np.ndarray, image_width: int, image_height: int
) -> np.ndarray:
    """Élargit légèrement l'encre pour inclure bords adoucis et traits proches."""
    k = max(3, min(11, min(image_width, image_height) // 100)) * 2 + 1
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))
    return cv2.dilate(mask, kernel, iterations=1)


def _box_from_sparse_ink_mask(
    ink_mask: np.ndarray,
    image_width: int,
    image_height: int,
    *,
    padding_pct: float = 16.0,
    trim_pct: float = 1.5,
) -> dict | None:
    """
    Enveloppe robuste pour traits colorés fragmentés (feutre fin sur photo).
    """
    ys, xs = np.where(ink_mask > 0)
    if xs.size < 12:
        return None

    cx = float(np.mean(xs))
    cy = float(np.mean(ys))
    dists = np.hypot(xs.astype(np.float64) - cx, ys.astype(np.float64) - cy)
    dist_cut = float(np.percentile(dists, 88.0))
    keep = dists <= dist_cut
    xs = xs[keep]
    ys = ys[keep]
    if xs.size < 12:
        return None

    x0 = float(np.percentile(xs, trim_pct))
    x1 = float(np.percentile(xs, 100.0 - trim_pct))
    y0 = float(np.percentile(ys, trim_pct))
    y1 = float(np.percentile(ys, 100.0 - trim_pct))
    if x1 <= x0 or y1 <= y0:
        return None

    inner_w = max(8, int(x1 - x0) + 1)
    inner_h = max(8, int(y1 - y0) + 1)
    pad_x = max(CROP_PADDING_MIN_PX, int(inner_w * padding_pct / 100.0))
    pad_y = max(CROP_PADDING_MIN_PX, int(inner_h * padding_pct / 100.0))
    return _clamp_crop_box(
        {
            "left": int(x0) - pad_x,
            "top": int(y0) - pad_y,
            "width": inner_w + 2 * pad_x,
            "height": inner_h + 2 * pad_y,
        },
        image_width,
        image_height,
    )


def _inclusive_ink_mask_for_crop(
    gray: np.ndarray,
    ink_mask: np.ndarray,
    paper_level: float,
) -> np.ndarray:
    """
    Étend le masque aux zones grises autour du trait même sans fond blanc uniforme.
    """
    height, width = gray.shape[:2]
    if not np.any(ink_mask):
        return ink_mask

    dilated = _dilate_ink_mask_for_crop(ink_mask, width, height)
    soft_limit = max(40, int(paper_level - 20))
    relaxed = ((gray < soft_limit).astype(np.uint8)) * 255
    reach = max(5, min(15, min(width, height) // 80)) * 2 + 1
    reach_kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (reach, reach))
    seed = cv2.dilate(dilated, reach_kernel, iterations=1)
    relaxed_near = cv2.bitwise_and(relaxed, seed)
    return cv2.bitwise_or(dilated, relaxed_near)


def _expand_crop_box_for_imperfect_background(
    gray: np.ndarray,
    box: dict,
    paper_level: float,
    image_width: int,
    image_height: int,
    *,
    padding_pct: float = CROP_PADDING_PCT,
) -> dict:
    """
    Marge confortable même si le dessin n'est pas entouré de blanc pur :
    padding de base puis extension tant que le voisinage reste clair.
    """
    left = int(box["left"])
    top = int(box["top"])
    box_w = int(box["width"])
    box_h = int(box["height"])
    light_floor = max(45, int(paper_level - 38))

    pad_x = max(CROP_PADDING_MIN_PX, int(box_w * padding_pct / 100.0))
    pad_y = max(CROP_PADDING_MIN_PX, int(box_h * padding_pct / 100.0))
    x0 = max(0, left - pad_x)
    y0 = max(0, top - pad_y)
    x1 = min(image_width, left + box_w + pad_x)
    y1 = min(image_height, top + box_h + pad_y)

    max_grow_x = max(CROP_PADDING_MIN_PX, int(box_w * CROP_GREEDY_GROW_PCT))
    max_grow_y = max(CROP_PADDING_MIN_PX, int(box_h * CROP_GREEDY_GROW_PCT))
    img_area = float(image_width * image_height)

    for _ in range(max(max_grow_x, max_grow_y)):
        if (x1 - x0) * (y1 - y0) / img_area > CROP_MAX_BOX_COVERAGE:
            break
        grown = False
        if x0 > 0:
            strip = gray[y0:y1, x0 - 1]
            if strip.size and float(np.mean(strip)) >= light_floor:
                x0 -= 1
                grown = True
        if x1 < image_width:
            strip = gray[y0:y1, x1]
            if strip.size and float(np.mean(strip)) >= light_floor:
                x1 += 1
                grown = True
        if y0 > 0:
            strip = gray[y0 - 1, x0:x1]
            if strip.size and float(np.mean(strip)) >= light_floor:
                y0 -= 1
                grown = True
        if y1 < image_height:
            strip = gray[y1, x0:x1]
            if strip.size and float(np.mean(strip)) >= light_floor:
                y1 += 1
                grown = True
        if not grown:
            break
        if (x1 - x0) - box_w > 2 * (pad_x + max_grow_x):
            break
        if (y1 - y0) - box_h > 2 * (pad_y + max_grow_y):
            break

    return _clamp_crop_box(
        {"left": x0, "top": y0, "width": x1 - x0, "height": y1 - y0},
        image_width,
        image_height,
    )


def _component_centrality(
    cx: float, cy: float, width: int, height: int
) -> float:
    dist = float(np.hypot(cx - width / 2.0, cy - height / 2.0))
    max_dist = float(np.hypot(width / 2.0, height / 2.0))
    if max_dist <= 0:
        return 1.0
    return 1.0 - min(1.0, dist / max_dist)


def _score_crop_detection(
    box: dict,
    gray: np.ndarray,
    ink_mask: np.ndarray,
    paper_level: float,
    image_width: int,
    image_height: int,
) -> float:
    if not is_plausible_crop_box(box, image_width, image_height):
        return -1e9

    left = int(box["left"])
    top = int(box["top"])
    box_w = int(box["width"])
    box_h = int(box["height"])
    roi_gray = gray[top : top + box_h, left : left + box_w]
    roi_ink = ink_mask[top : top + box_h, left : left + box_w]
    if roi_gray.size == 0:
        return -1e9

    ink_ratio = float(np.count_nonzero(roi_ink)) / float(box_w * box_h)
    if ink_ratio < 0.0015 or ink_ratio > 0.72:
        return -1e9

    box_cx = left + box_w / 2.0
    box_cy = top + box_h / 2.0
    centrality = _component_centrality(box_cx, box_cy, image_width, image_height)

    mean_roi = float(np.mean(roi_gray))
    contrast = (paper_level - mean_roi) / max(paper_level, 40.0)

    coverage = (box_w * box_h) / float(image_width * image_height)
    if coverage > 0.35:
        coverage_penalty = (coverage - 0.22) * 14.0
    else:
        coverage_penalty = abs(coverage - 0.22) * 3.5

    return (
        centrality * 6.0
        + min(5.0, contrast * 7.0)
        + np.log1p(ink_ratio * 200.0)
        - coverage_penalty
    )


def _is_border_frame_component(
    x: int,
    y: int,
    bw: int,
    bh: int,
    area: int,
    width: int,
    height: int,
    border_margin: int,
    img_area: int,
) -> bool:
    if not _component_touches_border(x, y, bw, bh, width, height, border_margin):
        return False
    bbox_cover = (bw * bh) / img_area
    return bbox_cover > 0.88 or area > img_area * CROP_MAX_AREA_RATIO


def _morph_clean_ink_mask(mask: np.ndarray) -> np.ndarray:
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
    cleaned = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
    return cv2.morphologyEx(cleaned, cv2.MORPH_CLOSE, kernel)


def _box_from_ink_mask(
    ink_mask: np.ndarray,
    gray: np.ndarray,
    image_width: int,
    image_height: int,
    paper_level: float,
    *,
    padding_pct: float = CROP_PADDING_PCT,
) -> dict | None:
    """
    Sélectionne la forme sombre la plus centrale sur fond clair,
    puis regroupe les composantes proches du même dessin.
    """
    img_area = image_width * image_height
    min_area_px = max(16, int(img_area * CROP_MIN_AREA_RATIO))
    max_area_px = int(img_area * CROP_MAX_AREA_RATIO)
    cluster_min_px = max(min_area_px, int(img_area * CROP_SMALL_CLUSTER_RATIO))
    border_margin = _crop_border_margin(image_width, image_height)

    num_labels, labels, stats, centroids = cv2.connectedComponentsWithStats(
        ink_mask, connectivity=8
    )

    scored: list[tuple[float, int, int, int, int, int]] = []
    small_parts: list[tuple[int, int]] = []

    for label in range(1, num_labels):
        x, y, bw, bh, area = stats[label]
        area = int(area)
        if area <= 0 or area > max_area_px:
            continue
        if _is_border_frame_component(
            x, y, bw, bh, area, image_width, image_height, border_margin, img_area
        ):
            continue

        comp_pixels = gray[labels == label]
        if comp_pixels.size == 0:
            continue
        mean_gray = float(np.mean(comp_pixels))
        contrast = (paper_level - mean_gray) / max(paper_level, 40.0)
        if contrast < 0.04:
            continue

        cx, cy = float(centroids[label][0]), float(centroids[label][1])
        centrality = _component_centrality(cx, cy, image_width, image_height)
        fill_ratio = float(area) / float(max(int(bw) * int(bh), 1))
        if _component_is_solid_blob(area, bw, bh) and centrality < 0.50:
            continue
        touches = _component_touches_border(
            x, y, bw, bh, image_width, image_height, border_margin
        )

        touch_penalty = -5.0 if touches and area > img_area * 0.12 else (-1.5 if touches else 0.0)
        score = (
            centrality * 6.0
            + _component_corner_penalty(cx, cy, image_width, image_height)
            + (3.5 + touch_penalty)
            + min(5.0, contrast * 7.0)
            + np.log1p(area / max(min_area_px, 1))
        )
        if fill_ratio > 0.40:
            score -= 5.0 * (1.0 - centrality)
        elif fill_ratio < 0.22:
            score += 2.0

        if area >= min_area_px:
            scored.append((score, label, int(x), int(y), int(bw), int(bh)))
        elif centrality >= 0.35 and contrast >= 0.08:
            small_parts.append((label, area))

    if not scored and small_parts:
        if sum(area for _, area in small_parts) >= cluster_min_px:
            for label, area in small_parts:
                x, y, bw, bh, _ = stats[label]
                cx, cy = float(centroids[label][0]), float(centroids[label][1])
                centrality = _component_centrality(cx, cy, image_width, image_height)
                scored.append(
                    (centrality * 3.0, label, int(x), int(y), int(bw), int(bh))
                )

    if not scored:
        return None

    scored.sort(key=lambda item: item[0], reverse=True)
    best_score, seed_label, sx, sy, sbw, sbh = scored[0]
    if best_score < 0.8:
        return None

    x0, y0, x1, y1 = sx, sy, sx + sbw, sy + sbh
    expand_x = max(8.0, sbw * 0.22)
    expand_y = max(8.0, sbh * 0.22)

    for score, label, x, y, bw, bh in scored[1:]:
        if score < best_score * 0.22:
            continue
        comp_area = int(stats[label][4])
        cx = x + bw / 2.0
        cy = y + bh / 2.0
        if _component_is_solid_blob(comp_area, bw, bh):
            if _component_centrality(cx, cy, image_width, image_height) < 0.45:
                continue
        if (
            sx - expand_x <= cx <= sx + sbw + expand_x
            and sy - expand_y <= cy <= sy + sbh + expand_y
        ):
            x0 = min(x0, x)
            y0 = min(y0, y)
            x1 = max(x1, x + bw)
            y1 = max(y1, y + bh)

    inner_w = max(1, x1 - x0)
    inner_h = max(1, y1 - y0)
    tight_box = _clamp_crop_box(
        {
            "left": x0,
            "top": y0,
            "width": inner_w,
            "height": inner_h,
        },
        image_width,
        image_height,
    )
    return _expand_crop_box_for_imperfect_background(
        gray,
        tight_box,
        paper_level,
        image_width,
        image_height,
        padding_pct=padding_pct,
    )


def _detect_shape_box_from_gray(
    gray: np.ndarray,
    *,
    ink_mask: np.ndarray,
    paper_level: float,
    padding_pct: float = CROP_PADDING_PCT,
    light_morph: bool = True,
) -> dict | None:
    height, width = gray.shape[:2]
    cleaned = (
        _morph_clean_ink_mask_light(ink_mask)
        if light_morph
        else _morph_clean_ink_mask(ink_mask)
    )
    inclusive = _inclusive_ink_mask_for_crop(gray, cleaned, paper_level)
    box = _box_from_ink_mask(
        inclusive,
        gray,
        width,
        height,
        paper_level,
        padding_pct=padding_pct,
    )
    if box is None:
        return None
    if not is_plausible_crop_box(box, width, height):
        return None
    return box


def _adaptive_ink_thresholds(paper_level: float) -> list[int]:
    thresholds: list[int] = []
    for delta in (8, 12, 18, 26, 34, 44, 58, 72):
        thresholds.append(max(35, int(paper_level - delta)))
    thresholds.append(HIGH_CONTRAST_WHITE_THRESHOLD)
    unique: list[int] = []
    for value in thresholds:
        if value not in unique:
            unique.append(value)
    return unique


def _detect_drawing_in_roi(roi_bgr: np.ndarray) -> CropDetectionResult:
    """Détecte le dessin à l'intérieur d'une feuille déjà isolée."""
    gray = cv2.cvtColor(roi_bgr, cv2.COLOR_BGR2GRAY)
    height, width = gray.shape[:2]
    paper_level = _estimate_paper_level(gray)
    min_ink_px = max(24, int(width * height * 0.00025))

    colored = _colored_drawing_mask(roi_bgr, paper_level)
    if np.count_nonzero(colored) >= min_ink_px:
        corner_masked = _mask_ignore_sheet_corners(colored, width, height)
        cleaned = _morph_clean_ink_mask_light(corner_masked)
        linked = _dilate_ink_mask_for_crop(cleaned, width, height)
        link_kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
        linked = cv2.dilate(linked, link_kernel, iterations=1)
        box = _box_from_sparse_ink_mask(
            linked, width, height, padding_pct=16.0
        )
        if box is None:
            box = _box_from_ink_mask(
                linked,
                gray,
                width,
                height,
                paper_level,
                padding_pct=14.0,
            )
        if box is not None and is_plausible_crop_box(box, width, height):
            coverage = (box["width"] * box["height"]) / float(width * height)
            if coverage <= CROP_MAX_BOX_COVERAGE:
                return CropDetectionResult(
                    box=box, method="trait coloré", mask=cleaned
                )

    box, mask, method = detect_center_dark_shape_box(roi_bgr)
    if box is not None and is_plausible_crop_box(box, width, height):
        coverage = (box["width"] * box["height"]) / float(width * height)
        if coverage <= 0.72:
            return CropDetectionResult(box=box, method=method, mask=mask)

    box = detect_high_contrast_shape_box(roi_bgr)
    if box is not None and is_plausible_crop_box(box, width, height):
        raw = ((gray < HIGH_CONTRAST_WHITE_THRESHOLD).astype(np.uint8)) * 255
        return CropDetectionResult(
            box=box,
            method="contraste fort",
            mask=_morph_clean_ink_mask_light(
                _mask_ignore_sheet_corners(raw, width, height)
            ),
        )

    return CropDetectionResult(box=None, method="", mask=None)


def detect_center_dark_shape_box(
    image_bgr: np.ndarray,
) -> tuple[dict | None, np.ndarray | None, str]:
    """
    Forme foncée au centre d'une surface claire.
    Essaie plusieurs seuils relatifs au fond et garde le meilleur score.
    """
    gray = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2GRAY)
    height, width = gray.shape[:2]
    if not _is_light_paper_background(gray):
        return None, None, ""

    paper_level = _estimate_paper_level(gray)
    blurred = cv2.GaussianBlur(gray, (5, 5), 0)

    candidates: list[tuple[str, np.ndarray]] = []
    colored = _colored_drawing_mask(image_bgr, paper_level)
    if np.count_nonzero(colored) >= max(16, int(width * height * 0.0002)):
        candidates.append(
            (
                "couleur",
                _mask_ignore_sheet_corners(colored, width, height),
            )
        )
    for threshold in _adaptive_ink_thresholds(paper_level):
        raw = ((blurred < threshold).astype(np.uint8)) * 255
        candidates.append((f"seuil-{threshold}", raw))

    _, otsu_mask = cv2.threshold(
        blurred, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU
    )
    candidates.append(("otsu", otsu_mask))

    best_score = -1e9
    best_box: dict | None = None
    best_mask: np.ndarray | None = None
    best_tag = ""

    for tag, raw_mask in candidates:
        masked = _mask_ignore_image_margins(raw_mask, width, height)
        cleaned = _morph_clean_ink_mask_light(masked)
        inclusive = _inclusive_ink_mask_for_crop(gray, cleaned, paper_level)
        box = _box_from_ink_mask(
            inclusive, gray, width, height, paper_level
        )
        if box is None:
            continue
        score = _score_crop_detection(
            box, gray, inclusive, paper_level, width, height
        )
        if score > best_score:
            best_score = score
            best_box = box
            best_mask = inclusive
            best_tag = tag

    if best_box is not None and best_score > 1.0:
        return best_box, best_mask, f"centre sombre ({best_tag})"
    return None, None, ""


def detect_high_contrast_shape_box(
    image_bgr: np.ndarray,
    *,
    white_threshold: int | None = None,
    padding_pct: float = CROP_PADDING_PCT,
) -> dict | None:
    """Détecte une forme sombre sur fond blanc."""
    gray = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2GRAY)
    paper_level = _estimate_paper_level(gray)
    if white_threshold is None:
        white_threshold = max(
            35, int(paper_level - 22), HIGH_CONTRAST_WHITE_THRESHOLD - 15
        )
        white_threshold = min(white_threshold, int(paper_level - 8))
    ink_mask = ((gray < white_threshold).astype(np.uint8)) * 255
    height, width = gray.shape[:2]
    ink_mask = _mask_ignore_image_margins(ink_mask, width, height)
    return _detect_shape_box_from_gray(
        gray,
        ink_mask=ink_mask,
        paper_level=paper_level,
        padding_pct=padding_pct,
    )


def _detect_high_contrast_shape_box_otsu(
    image_bgr: np.ndarray,
    *,
    padding_pct: float = CROP_PADDING_PCT,
) -> dict | None:
    """Fallback Otsu — fond clair, encre sombre."""
    gray = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2GRAY)
    paper_level = _estimate_paper_level(gray)
    _, ink_mask = cv2.threshold(
        gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU
    )
    height, width = gray.shape[:2]
    ink_mask = _mask_ignore_image_margins(ink_mask, width, height)
    return _detect_shape_box_from_gray(
        gray,
        ink_mask=ink_mask,
        paper_level=paper_level,
        padding_pct=padding_pct,
    )


def detect_crop_box_with_fallback(
    image_bgr: np.ndarray,
) -> CropDetectionResult:
    """
    Chaîne de détection :
    feuille sur fond sombre → dessin dans la feuille → centre sombre →
    contraste fort → Otsu → vectorisation.
    """
    height, width = image_bgr.shape[:2]
    gray = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2GRAY)

    paper_box = _detect_paper_sheet_box(gray)
    if paper_box is not None:
        inset = _inset_box(paper_box, width, height, 0.025)
        px = int(inset["left"])
        py = int(inset["top"])
        pw = int(inset["width"])
        ph = int(inset["height"])
        roi = image_bgr[py : py + ph, px : px + pw]
        if roi.size > 0:
            roi_result = _detect_drawing_in_roi(roi)
            if roi_result.box is not None:
                box = _translate_box(roi_result.box, px, py)
                if is_plausible_crop_box(box, width, height):
                    coverage = (box["width"] * box["height"]) / float(
                        width * height
                    )
                    if coverage <= CROP_MAX_BOX_COVERAGE:
                        return CropDetectionResult(
                            box=box,
                            method=f"feuille + {roi_result.method}",
                            mask=roi_result.mask,
                        )

    box, mask, method = detect_center_dark_shape_box(image_bgr)
    if box is not None and is_plausible_crop_box(box, width, height):
        coverage = (box["width"] * box["height"]) / float(width * height)
        if coverage <= CROP_MAX_BOX_COVERAGE:
            return CropDetectionResult(box=box, method=method, mask=mask)

    box = detect_high_contrast_shape_box(image_bgr)
    if box is not None:
        gray = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2GRAY)
        raw = ((gray < HIGH_CONTRAST_WHITE_THRESHOLD).astype(np.uint8)) * 255
        return CropDetectionResult(
            box=box,
            method="contraste fort",
            mask=_morph_clean_ink_mask_light(
                _mask_ignore_image_margins(raw, width, height)
            ),
        )

    box = _detect_high_contrast_shape_box_otsu(image_bgr)
    if box is not None:
        gray = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2GRAY)
        _, raw = cv2.threshold(
            gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU
        )
        return CropDetectionResult(
            box=box,
            method="otsu",
            mask=_morph_clean_ink_mask_light(
                _mask_ignore_image_margins(raw, width, height)
            ),
        )

    box = detect_drawing_bounding_box(image_bgr)
    if box is not None and is_plausible_crop_box(box, width, height):
        return CropDetectionResult(box=box, method="fallback", mask=None)

    return CropDetectionResult(box=None, method="centré", mask=None)


def detect_drawing_bounding_box(
    image_bgr: np.ndarray,
    *,
    padding_pct: float = 10.0,
) -> dict | None:
    """
    Boîte englobante du dessin — même binarisation que la vectorisation.
    Retourne {left, top, width, height} ou None si rien de plausible.
    """
    height, width = image_bgr.shape[:2]
    img_area = height * width
    min_area = max(60, int(img_area * 0.0008))
    border_margin = _effective_border_margin(width, height, 8)

    binary, _ = preprocess_image_auto(
        image_bgr, denoise=0, min_area_px=min_area
    )
    ink_mask = cv2.bitwise_not(binary)

    num_labels, _, stats, _ = cv2.connectedComponentsWithStats(
        ink_mask, connectivity=8
    )

    x0, y0, x1, y1 = width, height, 0, 0
    found = False
    for label in range(1, num_labels):
        x, y, bw, bh, area = stats[label]
        if area < min_area:
            continue
        if area > img_area * 0.92:
            continue
        if (
            _component_touches_border(x, y, bw, bh, width, height, border_margin)
            and area > img_area * 0.45
        ):
            continue
        found = True
        x0 = min(x0, x)
        y0 = min(y0, y)
        x1 = max(x1, x + bw)
        y1 = max(y1, y + bh)

    if not found:
        ys, xs = np.where(ink_mask > 0)
        if xs.size == 0:
            return None
        x0, x1 = int(xs.min()), int(xs.max())
        y0, y1 = int(ys.min()), int(ys.max())

    box_w = x1 - x0
    box_h = y1 - y0
    if box_w < 16 or box_h < 16:
        return None

    pad_x = max(12, int(box_w * padding_pct / 100.0))
    pad_y = max(12, int(box_h * padding_pct / 100.0))
    left = max(0, x0 - pad_x)
    top = max(0, y0 - pad_y)
    right = min(width, x1 + pad_x)
    bottom = min(height, y1 + pad_y)
    box = {
        "left": left,
        "top": top,
        "width": right - left,
        "height": bottom - top,
    }
    coverage = (box["width"] * box["height"]) / img_area
    if coverage < 0.02 or coverage > 0.96:
        return None
    return box


def auto_trim_to_drawing(
    image_bgr: np.ndarray,
    white_threshold: int | None = None,
    padding_pct: float = 4.0,
) -> np.ndarray:
    """
    Recadre automatiquement sur la zone du dessin (pixels sombres).
    Utile pour ignorer les grandes marges blanches autour du croquis.
    """
    height, width = image_bgr.shape[:2]
    min_area = max(60, int(height * width * 0.0008))
    binary, _ = preprocess_image_auto(
        image_bgr, denoise=0, min_area_px=min_area
    )
    mask = cv2.bitwise_not(binary) > 0
    if not np.any(mask):
        gray = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2GRAY)
        if white_threshold is None:
            white_threshold = adaptive_white_threshold(gray)
        mask = gray < white_threshold
        if not np.any(mask):
            return image_bgr

    ys, xs = np.where(mask)
    x0, x1 = int(xs.min()), int(xs.max())
    y0, y1 = int(ys.min()), int(ys.max())

    pad_x = max(4, int((x1 - x0) * padding_pct / 100.0))
    pad_y = max(4, int((y1 - y0) * padding_pct / 100.0))
    height, width = image_bgr.shape[:2]

    x0 = max(0, x0 - pad_x)
    y0 = max(0, y0 - pad_y)
    x1 = min(width - 1, x1 + pad_x)
    y1 = min(height - 1, y1 + pad_y)

    if x1 - x0 < 10 or y1 - y0 < 10:
        return image_bgr

    return image_bgr[y0 : y1 + 1, x0 : x1 + 1].copy()


def preprocess_image(
    image_bgr: np.ndarray,
    threshold: int,
    invert: bool,
    denoise: int,
    smooth: int,
    use_otsu: bool = True,
) -> np.ndarray:
    """
    Convertit l'image en noir et blanc (masque binaire).
    Par défaut : seuil automatique Otsu (meilleur pour les photos de croquis).
    """
    gray = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2GRAY)

    if smooth > 0:
        kernel = int(smooth) * 2 + 1
        gray = cv2.GaussianBlur(gray, (kernel, kernel), 0)

    if use_otsu:
        thresh_flags = cv2.THRESH_BINARY_INV if invert else cv2.THRESH_BINARY
        _, binary = cv2.threshold(gray, 0, 255, thresh_flags | cv2.THRESH_OTSU)
    else:
        thresh_type = cv2.THRESH_BINARY_INV if invert else cv2.THRESH_BINARY
        _, binary = cv2.threshold(gray, int(threshold), 255, thresh_type)

    if denoise > 0:
        min_side = min(image_bgr.shape[:2])
        # Photos haute résolution : limite le noyau pour ne pas effacer le trait fin.
        k = max(1, min(int(denoise), max(1, min_side // 450)))
        morph_kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))
        binary = cv2.morphologyEx(binary, cv2.MORPH_OPEN, morph_kernel)
        binary = cv2.morphologyEx(binary, cv2.MORPH_CLOSE, morph_kernel)

    return binary


def _effective_border_margin(width: int, height: int, margin: int) -> int:
    """Limite la marge pour ne pas grignoter un motif déjà recadré serré."""
    if margin <= 0:
        return 0
    short_side = min(width, height)
    return min(margin, max(2, short_side // 40))


def _mask_image_border(binary: np.ndarray, margin: int) -> np.ndarray:
    """Ignore les pixels collés au bord (souvent le cadre de la photo)."""
    if margin <= 0:
        return binary
    masked = binary.copy()
    masked[:margin, :] = 0
    masked[-margin:, :] = 0
    masked[:, :margin] = 0
    masked[:, -margin:] = 0
    return masked


def _smooth_binary_for_vectorization(binary: np.ndarray, cleanup: int) -> np.ndarray:
    """Ne modifie plus la topologie du masque (lissage sur le polygone final)."""
    del cleanup
    return binary


def extract_contours(binary: np.ndarray) -> list[np.ndarray]:
    """Extrait les contours fermés depuis une image binaire."""
    contours, _ = cv2.findContours(
        binary, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE
    )
    if not contours:
        return []
    return list(contours)


def _contour_touches_border(
    contour: np.ndarray,
    width: int,
    height: int,
    margin: int,
) -> bool:
    xs = contour[:, 0, 0]
    ys = contour[:, 0, 1]
    return bool(
        xs.min() <= margin
        or ys.min() <= margin
        or xs.max() >= width - margin - 1
        or ys.max() >= height - margin - 1
    )


def _is_image_frame_contour(
    contour: np.ndarray,
    width: int,
    height: int,
    margin: int,
) -> bool:
    """
    Détecte un contour qui épouse le cadre de l'image (pas le dessin).
    Ex. : rectangle de la photo entière.
    """
    area = cv2.contourArea(contour)
    img_area = width * height
    if area < img_area * 0.55:
        return False

    if not _contour_touches_border(contour, width, height, margin):
        return False

    peri = cv2.arcLength(contour, True)
    frame_peri = 2.0 * (width + height)
    return peri >= frame_peri * 0.75 or area >= img_area * 0.82


def _component_touches_border(
    x: int,
    y: int,
    bw: int,
    bh: int,
    width: int,
    height: int,
    margin: int,
) -> bool:
    return (
        x <= margin
        or y <= margin
        or x + bw >= width - margin
        or y + bh >= height - margin
    )


def extract_drawing_contour_from_binary(
    binary: np.ndarray,
    min_area_px: int,
    border_margin: int,
) -> np.ndarray | None:
    """
    Isole le dessin via composantes connexes.
    Ignore les grandes zones collées au bord (cadre de photo, bordures).
    """
    height, width = binary.shape[:2]
    img_area = width * height
    margin = max(3, border_margin)

    # Le masque binaire a le fond en blanc : on inverse pour analyser l'encre du dessin.
    ink_mask = cv2.bitwise_not(binary)
    num_labels, labels, stats, _ = cv2.connectedComponentsWithStats(
        ink_mask, connectivity=8
    )

    interior_label = -1
    interior_area = 0
    border_label = -1
    border_area = 0

    for label in range(1, num_labels):
        x, y, bw, bh, area = stats[label]
        if area < min_area_px:
            continue
        if area > img_area * 0.92:
            continue

        touches = _component_touches_border(x, y, bw, bh, width, height, margin)
        if touches:
            if area > border_area:
                border_area = area
                border_label = label
        elif area > interior_area:
            interior_area = area
            interior_label = label

    best_label = interior_label if interior_label >= 0 else border_label

    if best_label < 0:
        contours = extract_contours(binary)
        return select_drawing_contour(
            contours, width, height, min_area_px, border_margin
        )

    mask = np.zeros_like(binary)
    mask[labels == best_label] = 255
    comp_contours, _ = cv2.findContours(
        mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE
    )
    if not comp_contours:
        return None
    return max(comp_contours, key=cv2.contourArea)


def _contour_solidity(contour: np.ndarray) -> float:
    area = cv2.contourArea(contour)
    if area <= 0:
        return 1.0
    hull = cv2.convexHull(contour)
    hull_area = cv2.contourArea(hull)
    return area / hull_area if hull_area > 0 else 1.0


def _contour_centroid(contour: np.ndarray) -> tuple[float, float]:
    moments = cv2.moments(contour)
    if abs(moments["m00"]) < 1e-6:
        pts = contour.reshape(-1, 2)
        return float(pts[:, 0].mean()), float(pts[:, 1].mean())
    return (
        float(moments["m10"] / moments["m00"]),
        float(moments["m01"] / moments["m00"]),
    )


def _is_spurious_ring_contour(
    contour: np.ndarray,
    width: int,
    height: int,
    other_contours: list[np.ndarray],
) -> bool:
    """
    Filtre les anneaux parasites (ombre, bord de feuille) autour du dessin.
    """
    img_area = width * height
    area = cv2.contourArea(contour)
    x, y, bw, bh = cv2.boundingRect(contour)
    bbox_area = max(bw * bh, 1)
    solidity = _contour_solidity(contour)

    if _is_image_frame_contour(contour, width, height, 8):
        return True

    if bbox_area >= img_area * 0.20 and solidity < 0.42:
        return True

    if (
        bbox_area >= img_area * 0.15
        and area >= img_area * 0.04
        and solidity < 0.55
        and len(other_contours) >= 2
    ):
        enclosed = 0
        for other in other_contours:
            if other is contour:
                continue
            cx, cy = _contour_centroid(other)
            if cv2.pointPolygonTest(contour, (cx, cy), False) >= 0:
                enclosed += 1
        if enclosed >= max(2, int(len(other_contours) * 0.45)):
            return True

    return False


def _filter_spurious_contours(
    contours: list[np.ndarray], width: int, height: int
) -> list[np.ndarray]:
    kept: list[np.ndarray] = []
    for contour in contours:
        if not _is_spurious_ring_contour(contour, width, height, contours):
            kept.append(contour)
    return kept


def _contour_points(contour: np.ndarray) -> list[tuple[float, float]]:
    processed = contour.reshape(-1, 2)
    return [(float(x), float(y)) for x, y in processed]


def _rebuild_annulus_or_largest(geoms: list[Polygon]) -> Polygon:
    """Reconstruit un anneau (trait épais) si le lissage a séparé extérieur et trou."""
    polygons = [geom for geom in geoms if isinstance(geom, Polygon) and not geom.is_empty]
    if not polygons:
        raise ValueError("Le contour vectorisé est invalide.")
    polygons.sort(key=lambda shape: shape.area, reverse=True)
    if len(polygons) == 1:
        return polygons[0]

    outer = polygons[0]
    for inner in polygons[1:]:
        try:
            if not outer.contains(inner.representative_point()):
                continue
            rebuilt = Polygon(
                list(outer.exterior.coords),
                [list(inner.exterior.coords)],
            )
            if rebuilt.is_valid and not rebuilt.is_empty:
                return rebuilt
            fixed = rebuilt.buffer(0)
            if isinstance(fixed, Polygon) and not fixed.is_empty:
                return fixed
            if isinstance(fixed, MultiPolygon) and len(fixed.geoms) == 1:
                return fixed.geoms[0]
        except Exception:
            continue
    return outer


def _normalize_polygon(geometry) -> Polygon:
    """Garantit un Polygon unique (buffer(0) peut produire un MultiPolygon)."""
    if geometry.is_empty:
        raise ValueError("Le contour vectorisé est invalide.")
    if isinstance(geometry, Polygon):
        return geometry
    if isinstance(geometry, MultiPolygon):
        return _rebuild_annulus_or_largest(list(geometry.geoms))
    if isinstance(geometry, GeometryCollection):
        polygons = [
            geom
            for geom in geometry.geoms
            if isinstance(geom, Polygon) and not geom.is_empty
        ]
        if not polygons:
            raise ValueError("Le contour vectorisé est invalide.")
        if len(polygons) == 1:
            return polygons[0]
        return _rebuild_annulus_or_largest(polygons)
    raise ValueError(f"Géométrie non supportée : {geometry.geom_type}")


def _contour_chaikin_iterations(cleanup: int) -> int:
    """Complément Chaikin après extraction (sur le contour médian pour l'emporte-pièce)."""
    cleanup = _clamp_cleanup(cleanup)
    if cleanup == 0:
        return 0
    return min(3, max(1, cleanup // 2))


def _exterior_only(polygon: Polygon) -> Polygon:
    """Contour sans trou — pour l'emporte-pièce après lissage."""
    if polygon.is_empty:
        return polygon
    return Polygon(polygon.exterior.coords)


def _filter_tiny_holes(
    polygon: Polygon,
    min_outer_ratio: float = 0.10,
) -> Polygon:
    """Retire les micro-trous créés par le lissage binaire (pas les vrais trous du dessin)."""
    if not polygon.interiors or polygon.is_empty:
        return polygon

    outer = Polygon(polygon.exterior.coords)
    outer_area = max(float(outer.area), 1.0)
    kept: list[list[tuple[float, float]]] = []
    for ring in polygon.interiors:
        if Polygon(ring).area / outer_area >= min_outer_ratio:
            kept.append(list(ring.coords))

    if not kept:
        return Polygon(polygon.exterior.coords)
    return Polygon(polygon.exterior.coords, kept)


def _is_stroke_annulus(polygon: Polygon) -> bool:
    """Vrai anneau (trait épais), pas une forme pleine avec un point parasite."""
    if not polygon.interiors:
        return False

    outer = Polygon(polygon.exterior.coords)
    hole = Polygon(
        max(polygon.interiors, key=lambda ring: Polygon(ring).area)
    )
    outer_area = max(float(outer.area), 1.0)
    hole_area = float(hole.area)
    if hole_area < outer_area * 0.08:
        return False

    ring_area = float(polygon.area)
    if ring_area <= 0:
        return False
    return hole_area >= ring_area * 0.2


def _simplify_ring(ring: Polygon, tolerance: float) -> Polygon | None:
    """Douglas-Peucker léger : uniquement pour retirer le bruit pixel (tolerance faible)."""
    if ring.is_empty:
        return None
    simplified = ring.simplify(tolerance, preserve_topology=True)
    if isinstance(simplified, Polygon) and not simplified.is_empty:
        return simplified
    return None


def _chaikin_polygon_ring(
    coords: list[tuple[float, float]],
    iterations: int,
) -> list[tuple[float, float]]:
    """Lissage Chaikin sur un anneau fermé (coordonnées Shapely)."""
    pts = list(coords)
    # Retirer le doublon final si l'anneau est fermé
    if len(pts) >= 2 and pts[0] == pts[-1]:
        pts = pts[:-1]
    if len(pts) < 3:
        return coords

    for _ in range(iterations):
        new_pts: list[tuple[float, float]] = []
        n = len(pts)
        for i in range(n):
            p0 = pts[i]
            p1 = pts[(i + 1) % n]
            q = (0.75 * p0[0] + 0.25 * p1[0], 0.75 * p0[1] + 0.25 * p1[1])
            r = (0.25 * p0[0] + 0.75 * p1[0], 0.25 * p0[1] + 0.75 * p1[1])
            new_pts.extend([q, r])
        pts = new_pts

    return pts


def _smooth_ring_chaikin(
    ring_coords: list[tuple[float, float]],
    cleanup: int,
) -> list[tuple[float, float]] | None:
    """Simplifie progressivement (D-P) puis arrondit les coins (Chaikin).

    Le paramètre `cleanup` contrôle les deux étapes :
    - faible (1-2) : légère réduction du bruit, coins légèrement arrondis
    - élevé (7-8) : forme générale préservée, contours très lissés
    """
    if len(ring_coords) < 4:
        return None

    raw_poly = Polygon(ring_coords)
    if raw_poly.is_empty:
        return None

    # 1. Douglas-Peucker dont la tolérance croît avec le niveau de lissage.
    #    cleanup=1 → tol≈1.5 px  |  cleanup=4 → tol≈5 px  |  cleanup=8 → tol≈10 px
    dp_tolerance = 0.5 + cleanup * 1.2
    simplified = raw_poly.simplify(dp_tolerance, preserve_topology=True)
    if not isinstance(simplified, Polygon) or simplified.is_empty:
        simplified = raw_poly
    coords = list(simplified.exterior.coords)

    # 2. Chaikin : arrondir les coins des segments simplifiés.
    #    cleanup=1 → 1 iter  |  cleanup=4 → 3 iter  |  cleanup=8 → 5 iter
    iterations = min(5, max(1, (cleanup + 1) // 2))
    smoothed = _chaikin_polygon_ring(coords, iterations)
    if len(smoothed) < 3:
        return None
    return smoothed


def _smooth_polygon_exterior(
    polygon: Polygon,
    cleanup: int,
    *,
    preserve_holes: bool = False,
) -> Polygon:
    """Lisse un polygone par Chaikin (courbes douces) sans distordre la forme."""
    cleanup = _clamp_cleanup(cleanup)
    if cleanup == 0 or polygon.is_empty:
        return polygon

    smoothed_shell = _smooth_ring_chaikin(list(polygon.exterior.coords), cleanup)
    if smoothed_shell is None:
        return polygon

    shell_poly = Polygon(smoothed_shell)
    if shell_poly.is_empty or not shell_poly.is_valid:
        shell_poly = Polygon(smoothed_shell).buffer(0)
    if shell_poly.is_empty:
        return polygon

    if not preserve_holes or not polygon.interiors:
        return _exterior_only(shell_poly)

    outer_area = max(float(Polygon(polygon.exterior.coords).area), 1.0)
    hole_rings: list[list[tuple[float, float]]] = []
    for ring in polygon.interiors:
        if Polygon(ring).area / outer_area < 0.10:
            continue
        smoothed_hole = _smooth_ring_chaikin(list(ring.coords), cleanup)
        if smoothed_hole is not None and len(smoothed_hole) >= 3:
            hole_rings.append(smoothed_hole)

    if not hole_rings:
        return _exterior_only(shell_poly)

    rebuilt = Polygon(shell_poly.exterior.coords, hole_rings)
    if rebuilt.is_valid and not rebuilt.is_empty:
        return _filter_tiny_holes(rebuilt)
    return _exterior_only(shell_poly)


def _merge_nested_polygons(polygons: list[Polygon]) -> list[Polygon]:
    """
    Reconstitue les anneaux (trait épais) quand le lissage a séparé
    le bord extérieur et le bord intérieur en deux polygones.
    """
    if len(polygons) < 2:
        return polygons

    ordered = sorted(polygons, key=lambda shape: shape.area, reverse=True)
    used = [False] * len(ordered)
    merged: list[Polygon] = []

    for index, outer in enumerate(ordered):
        if used[index]:
            continue
        paired = False
        for inner_index in range(index + 1, len(ordered)):
            if used[inner_index]:
                continue
            inner = ordered[inner_index]
            try:
                if not outer.contains(inner.representative_point()):
                    continue
                outer_shell = Polygon(outer.exterior.coords)
                inner_area = float(inner.area)
                outer_area = max(float(outer_shell.area), 1.0)
                if inner_area < outer_area * 0.08 or inner_area > outer_area * 0.97:
                    continue
                rebuilt = Polygon(
                    list(outer.exterior.coords),
                    [list(inner.exterior.coords)],
                )
                band_ratio = float(rebuilt.area) / outer_area
                if band_ratio > 0.55:
                    continue
                if rebuilt.is_valid and not rebuilt.is_empty:
                    merged.append(_normalize_polygon(rebuilt))
                    used[index] = True
                    used[inner_index] = True
                    paired = True
                    break
            except Exception:
                continue
        if not paired and not used[index]:
            merged.append(outer)
            used[index] = True

    return merged if merged else polygons


def _smooth_closed_contour(contour: np.ndarray, cleanup: int) -> np.ndarray:
    """Complément Chaikin sur formes simples (le gros du lissage est sur le binaire)."""
    cleanup = _clamp_cleanup(cleanup)
    arc = cv2.arcLength(contour, True)

    if cleanup == 0:
        # Fidélité maximale : conserver tous les points du contour (CHAIN_APPROX_NONE).
        return contour.astype(np.float32)

    max_points = min(600, 120 + cleanup * 80)
    target_spacing = max(1.5, arc / max_points)
    working = _resample_closed_contour(contour, target_spacing)
    for iteration in range(_contour_chaikin_iterations(cleanup)):
        working = _chaikin_step(working)
        if len(working) > max_points:
            arc = cv2.arcLength(working, True)
            working = _resample_closed_contour(
                working, max(1.2, arc / max_points)
            )

    return _resample_closed_contour(working, max(1.0, 3.5 - cleanup * 0.3))


def contour_to_polygon_with_holes(
    outer: np.ndarray,
    holes: list[np.ndarray],
    cleanup: int,
    image_height: float,
) -> Polygon:
    """Convertit un contour extérieur et ses trous en Polygon Shapely (CMS)."""
    cleanup = _clamp_cleanup(cleanup)
    if not holes:
        return contour_to_polygon(outer, cleanup, image_height)

    # Avec trous : le lissage binaire suffit (évite Chaikin × N anneaux).
    shell = [
        (x, pixel_y_to_cms(y, image_height))
        for x, y in _contour_points(_process_contour(outer, 0))
    ]
    if len(shell) < 3:
        raise ValueError("Contour extérieur trop simplifié.")

    hole_rings: list[list[tuple[float, float]]] = []
    for hole in holes:
        ring = [
            (x, pixel_y_to_cms(y, image_height))
            for x, y in _contour_points(_process_contour(hole, 0))
        ]
        if len(ring) >= 3:
            hole_rings.append(ring)

    polygon = Polygon(shell, hole_rings)
    if not polygon.is_valid:
        polygon = _normalize_polygon(polygon.buffer(0))
    if polygon.is_empty:
        raise ValueError("Le contour vectorisé est invalide.")
    return _normalize_polygon(polygon)


def _polygons_from_component_mask(
    mask: np.ndarray,
    *,
    cleanup: int,
    min_area_px: int,
    min_hole_area_px: int,
) -> list[Polygon]:
    """Extrait polygones avec trous (ex. lettres O) d'une composante d'encre."""
    image_height = float(mask.shape[0])
    contours, hierarchy = cv2.findContours(
        mask, cv2.RETR_CCOMP, _contour_chain_mode(cleanup)
    )
    if hierarchy is None or not contours:
        return []

    hierarchy = hierarchy[0]
    polygons: list[Polygon] = []
    for index, contour in enumerate(contours):
        if hierarchy[index][3] != -1:
            continue
        if cv2.contourArea(contour) < min_area_px:
            continue

        hole_contours: list[np.ndarray] = []
        child = hierarchy[index][2]
        while child >= 0:
            hole = contours[child]
            if cv2.contourArea(hole) >= min_hole_area_px:
                hole_contours.append(hole)
            child = hierarchy[child][0]

        try:
            polygons.append(
                contour_to_polygon_with_holes(
                    contour, hole_contours, cleanup, image_height
                )
            )
        except ValueError:
            continue
    return polygons


def extract_all_drawing_polygons_from_binary(
    binary: np.ndarray,
    min_area_px: int,
    border_margin: int,
    cleanup: int = 0,
) -> list[Polygon]:
    """
    Retourne tous les polygones du dessin (plusieurs éléments, trous conservés).
    """
    height, width = binary.shape[:2]
    img_area = width * height
    margin = max(3, border_margin)
    min_hole_area_px = max(40, int(min_area_px * 0.04))

    ink_mask = cv2.bitwise_not(binary)
    num_labels, labels, stats, _ = cv2.connectedComponentsWithStats(
        ink_mask, connectivity=8
    )

    polygons: list[Polygon] = []
    for label in range(1, num_labels):
        x, y, bw, bh, area = stats[label]
        if area < min_area_px:
            continue
        if area > img_area * 0.92:
            continue
        if (
            _component_touches_border(x, y, bw, bh, width, height, margin)
            and area > img_area * 0.5
        ):
            continue

        mask = np.zeros_like(binary)
        mask[labels == label] = 255
        for polygon in _polygons_from_component_mask(
            mask,
            cleanup=0,
            min_area_px=min_area_px,
            min_hole_area_px=min_hole_area_px,
        ):
            poly_area = float(polygon.area)
            if poly_area < min_area_px:
                continue
            minx, miny, maxx, maxy = polygon.bounds
            bbox_cover = ((maxx - minx) * (maxy - miny)) / img_area
            touches_border = (
                minx <= margin
                or miny <= margin
                or maxx >= width - margin
                or maxy >= height - margin
            )
            if touches_border and not polygon.interiors and poly_area > img_area * 0.3:
                continue
            if touches_border and polygon.interiors and bbox_cover > 0.90:
                continue
            if (
                touches_border
                and polygon.interiors
                and poly_area < img_area * 0.05
            ):
                continue
            polygons.append(_filter_tiny_holes(polygon))

    if not polygons:
        fallback = extract_drawing_contour_from_binary(
            binary, min_area_px, border_margin
        )
        if fallback is not None:
            polygons = [contour_to_polygon(fallback, 0, float(height))]

    polygons = [_filter_tiny_holes(poly) for poly in _merge_nested_polygons(polygons)]
    polygons.sort(key=lambda shape: shape.area, reverse=True)
    return polygons


def extract_all_drawing_contours_from_binary(
    binary: np.ndarray,
    min_area_px: int,
    border_margin: int,
) -> list[np.ndarray]:
    """
    Retourne tous les contours significatifs du dessin (plusieurs éléments séparés).
    Ignore uniquement les composantes type cadre de photo (> 50 % de l'image au bord).
    """
    height, width = binary.shape[:2]
    img_area = width * height
    margin = max(3, border_margin)

    ink_mask = cv2.bitwise_not(binary)
    num_labels, labels, stats, _ = cv2.connectedComponentsWithStats(
        ink_mask, connectivity=8
    )

    contours: list[np.ndarray] = []
    for label in range(1, num_labels):
        x, y, bw, bh, area = stats[label]
        if area < min_area_px:
            continue
        if area > img_area * 0.92:
            continue
        if (
            _component_touches_border(x, y, bw, bh, width, height, margin)
            and area > img_area * 0.5
        ):
            continue

        mask = np.zeros_like(binary)
        mask[labels == label] = 255
        comp_contours, _ = cv2.findContours(
            mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE
        )
        if comp_contours:
            contours.append(max(comp_contours, key=cv2.contourArea))

    contours = _filter_spurious_contours(contours, width, height)
    if contours:
        return sorted(contours, key=cv2.contourArea, reverse=True)

    fallback = extract_drawing_contour_from_binary(
        binary, min_area_px, border_margin
    )
    return [fallback] if fallback is not None else []


def select_drawing_contour(
    contours: list[np.ndarray],
    width: int,
    height: int,
    min_area_px: int,
    border_margin: int,
) -> np.ndarray | None:
    """
    Choisit le contour du dessin parmi une liste (secours si composantes échouent).
    """
    if not contours:
        return None

    img_area = width * height
    margin = max(3, border_margin)
    candidates: list[np.ndarray] = []

    for contour in contours:
        area = cv2.contourArea(contour)
        if area < min_area_px:
            continue
        if _is_image_frame_contour(contour, width, height, margin):
            continue
        if area > img_area * 0.92:
            continue
        candidates.append(contour)

    if candidates:
        return max(candidates, key=cv2.contourArea)

    for contour in sorted(contours, key=cv2.contourArea, reverse=True):
        area = cv2.contourArea(contour)
        if area < min_area_px:
            continue
        if area < img_area * 0.95:
            return contour

    return max(contours, key=cv2.contourArea)


def _chaikin_step(contour: np.ndarray) -> np.ndarray:
    """Une passe de lissage Chaikin (courbe plus douce, plus de points)."""
    points = contour.reshape(-1, 2).astype(np.float64)
    if len(points) < 3:
        return contour

    p1 = np.roll(points, -1, axis=0)
    q = 0.75 * points + 0.25 * p1
    r = 0.25 * points + 0.75 * p1
    new_pts = np.empty((len(points) * 2, 2), dtype=np.float64)
    new_pts[0::2] = q
    new_pts[1::2] = r
    return new_pts.astype(np.float32).reshape(-1, 1, 2)


def _resample_closed_contour(
    contour: np.ndarray,
    max_segment_length: float,
) -> np.ndarray:
    """Ré-échantillonne le contour pour garder des points régulièrement espacés."""
    points = contour.reshape(-1, 2).astype(np.float64)
    if len(points) < 2:
        return contour

    if np.allclose(points[0], points[-1]):
        points = points[:-1]

    resampled: list[np.ndarray] = []
    count = len(points)
    for i in range(count):
        p0 = points[i]
        p1 = points[(i + 1) % count]
        seg_len = float(np.linalg.norm(p1 - p0))
        steps = max(1, int(np.ceil(seg_len / max(max_segment_length, 0.5))))
        for step in range(steps):
            alpha = step / steps
            resampled.append(p0 * (1.0 - alpha) + p1 * alpha)

    return np.array(resampled, dtype=np.float32).reshape(-1, 1, 2)


def _process_contour(contour: np.ndarray, cleanup: int) -> np.ndarray:
    """Lisse le contour (courbes douces via Chaikin)."""
    return _smooth_closed_contour(contour, cleanup)


def contour_to_polygon(
    contour: np.ndarray, cleanup: int, image_height: float
) -> Polygon:
    """Convertit un contour OpenCV en Polygon Shapely (CMS, Y↑)."""
    processed = _process_contour(contour, cleanup)
    if len(processed) < 3:
        raise ValueError(
            "Contour trop simplifié. Réduisez le lissage ou recadrez plus près du dessin."
        )

    points = [
        (float(pt[0][0]), pixel_y_to_cms(float(pt[0][1]), image_height))
        for pt in processed
    ]
    polygon = Polygon(points)
    if not polygon.is_valid:
        polygon = _normalize_polygon(polygon.buffer(0))
    if polygon.is_empty:
        raise ValueError("Le contour vectorisé est invalide.")
    return _normalize_polygon(polygon)


def contours_to_polygons(
    contours: list[np.ndarray],
    width: int,
    height: int,
    min_area_px: int = 500,
    cleanup: int = 3,
    border_margin: int = 8,
) -> list[Polygon]:
    """Contour principal du dessin → Polygon Shapely."""
    main = select_drawing_contour(
        contours, width, height, min_area_px, border_margin
    )
    if main is None:
        raise ValueError(
            "Aucun contour trouvé. Essayez d'ajuster la détection du trait "
            "ou d'inverser les couleurs."
        )

    area = cv2.contourArea(main)
    if area < min_area_px:
        raise ValueError(
            f"Contour trop petit ({area:.0f} px²). "
            "Recadrez plus près du dessin ou réduisez le nettoyage."
        )

    return [contour_to_polygon(main, cleanup, float(height))]


def _contour_int32(contour: np.ndarray) -> np.ndarray:
    return contour.reshape(-1, 1, 2).astype(np.int32)


def _coords_to_contour(coords, image_height: float) -> np.ndarray:
    points = [
        (float(x), cms_y_to_pixel(y, image_height)) for x, y in coords
    ]
    if len(points) > 1 and points[0] == points[-1]:
        points = points[:-1]
    return np.array(points, dtype=np.int32).reshape(-1, 1, 2)


def render_polygons_on_white(
    height: int,
    width: int,
    polygons: list[Polygon],
) -> np.ndarray:
    """Aperçu de polygones CMS avec trous sur fond clair (palette Cutterlab, BGR)."""
    bg_soft = (234, 239, 243)  # #F3EFEA
    fill_tone = (220, 226, 231)  # #E7E2DC
    stroke = (23, 25, 28)  # #1C1917
    canvas = np.full((height, width, 3), bg_soft, dtype=np.uint8)
    for polygon in polygons:
        if polygon.is_empty:
            continue
        exterior = _coords_to_contour(polygon.exterior.coords, float(height))
        cv2.drawContours(canvas, [exterior], -1, fill_tone, cv2.FILLED)
        for interior in polygon.interiors:
            hole = _coords_to_contour(interior.coords, float(height))
            cv2.drawContours(canvas, [hole], -1, bg_soft, cv2.FILLED)
        cv2.drawContours(canvas, [exterior], -1, stroke, 2, cv2.LINE_AA)
        for interior in polygon.interiors:
            hole = _coords_to_contour(interior.coords, float(height))
            cv2.drawContours(canvas, [hole], -1, stroke, 2, cv2.LINE_AA)
    return canvas


def render_polygons_comparison_preview(
    image_bgr: np.ndarray,
    polygons: list[Polygon],
) -> np.ndarray:
    """Superposition atténuée avec polygones CMS (trous visibles)."""
    faded = (image_bgr.astype(np.float32) * 0.35 + 200.0).astype(np.uint8)
    img_h = float(image_bgr.shape[0])
    for polygon in polygons:
        if polygon.is_empty:
            continue
        exterior = _coords_to_contour(polygon.exterior.coords, img_h)
        cv2.drawContours(
            faded, [exterior], -1, (220, 0, 220), 2, cv2.LINE_AA
        )
        for interior in polygon.interiors:
            hole = _coords_to_contour(interior.coords, img_h)
            cv2.drawContours(faded, [hole], -1, (220, 0, 220), 2, cv2.LINE_AA)
    return faded


def render_contour_on_white(
    height: int,
    width: int,
    contour: np.ndarray,
) -> np.ndarray:
    """Aperçu d'un contour seul sur fond clair."""
    return render_contours_on_white(height, width, [contour])


def render_contours_on_white(
    height: int,
    width: int,
    contours: list[np.ndarray],
) -> np.ndarray:
    """Aperçu de plusieurs contours sur fond clair."""
    canvas = np.full((height, width, 3), 248, dtype=np.uint8)
    for contour in contours:
        contour_i = _contour_int32(contour)
        cv2.drawContours(canvas, [contour_i], -1, (235, 235, 235), cv2.FILLED)
        cv2.drawContours(canvas, [contour_i], -1, (200, 0, 200), 2, cv2.LINE_AA)
        for pt in contour.reshape(-1, 2):
            cv2.circle(
                canvas,
                (int(pt[0]), int(pt[1])),
                2,
                (0, 0, 220),
                -1,
                lineType=cv2.LINE_AA,
            )
    return canvas


def render_comparison_preview(
    image_bgr: np.ndarray,
    contour: np.ndarray,
) -> np.ndarray:
    """Superposition atténuée : dessin en fond clair + contour magenta."""
    return render_contours_comparison_preview(image_bgr, [contour])


def render_contours_comparison_preview(
    image_bgr: np.ndarray,
    contours: list[np.ndarray],
) -> np.ndarray:
    """Superposition atténuée avec plusieurs contours."""
    faded = (image_bgr.astype(np.float32) * 0.35 + 200.0).astype(np.uint8)
    for contour in contours:
        cv2.drawContours(
            faded, [_contour_int32(contour)], -1, (220, 0, 220), 2, cv2.LINE_AA
        )
    return faded


def bgr_to_rgb(image_bgr: np.ndarray) -> np.ndarray:
    """Convertit BGR OpenCV en RGB pour Streamlit."""
    return cv2.cvtColor(image_bgr, cv2.COLOR_BGR2RGB)


def fill_stroke_annuli_for_full_relief(polygons: list[Polygon]) -> list[Polygon]:
    """
    Mode tampon « motif plein » : traits épais vectorisés (anneaux) → surfaces remplies.
    Les trous intentionnels (lettres O, etc.) ne sont pas modifiés s'ils ne ressemblent
    pas à un trait marqueur.
    """
    filled: list[Polygon] = []
    for polygon in polygons:
        if polygon.is_empty:
            continue
        if polygon.interiors and _is_stroke_annulus(polygon):
            outer = Polygon(polygon.exterior.coords)
            if not outer.is_valid:
                outer = outer.buffer(0)
            filled.append(_exterior_only(outer))
        else:
            filled.append(polygon)
    return filled


def prepare_stamp_polygons(
    polygons: list[Polygon],
    stamp_mode: str,
    cleanup: int = 0,
) -> list[Polygon]:
    """Prépare les polygones tampon selon le mode d'empreinte (plein / contour)."""
    prepared = prepare_polygons_for_product(polygons, "stamp", cleanup)
    if stamp_mode == "full_relief":
        return fill_stroke_annuli_for_full_relief(prepared)
    return prepared


def prepare_polygons_for_product(
    polygons: list[Polygon],
    product_type: str,
    cleanup: int = 0,
    *,
    preserve_counter_holes: bool = False,
) -> list[Polygon]:
    """
    Adapte les polygones vectorisés selon l'outil choisi.

    - tampon : fidèle au dessin (trous et double trait conservés)
    - emporte-pièce (défaut ``preserve_counter_holes=False``) : comportement
      legacy — contour médian / strip des trous (``_exterior_only`` + centerline)
    - emporte-pièce (``preserve_counter_holes=True``) : conserve tous les trous
      utilisables (contrat fabrication). Intention fournie par l'appelant —
      jamais déduite du nombre de trous, de leur aire ou du nom de fichier.
    """
    cleanup = _clamp_cleanup(cleanup)
    if preserve_counter_holes:
        from core.contour_fabrication import preserve_usable_holes

        merged = [
            preserve_usable_holes(poly)
            for poly in _merge_nested_polygons(polygons)
        ]
    else:
        merged = [
            _filter_tiny_holes(poly) for poly in _merge_nested_polygons(polygons)
        ]

    if product_type == "stamp":
        if cleanup == 0:
            return merged
        return [
            _smooth_polygon_exterior(poly, cleanup, preserve_holes=True)
            for poly in merged
        ]

    simplified: list[Polygon] = []
    for polygon in merged:
        if polygon.is_empty:
            continue
        if preserve_counter_holes:
            # Politique explicite topology / resolved motif : pas d'heuristique
            # ``_is_stroke_annulus`` — les trous utilisables restent.
            prepared = polygon
        else:
            # Legacy : centerline historique (strip des trous).
            prepared = _exterior_only(_polygon_to_centerline(polygon))
        if cleanup > 0 and not prepared.is_empty:
            prepared = _smooth_polygon_exterior(
                prepared,
                cleanup,
                preserve_holes=bool(
                    preserve_counter_holes and prepared.interiors
                ),
            )
        if not prepared.is_empty:
            if preserve_counter_holes and prepared.interiors:
                simplified.append(prepared)
            else:
                simplified.append(_exterior_only(prepared))
    return simplified


def _annulus_half_width(outer: Polygon, hole: Polygon) -> float:
    """Estime la demi-épaisseur d'un trait marqueur (anneau extérieur/trou)."""
    distance = outer.exterior.distance(hole.exterior)
    if distance > 0:
        return distance / 2.0
    annulus_area = max(outer.area - hole.area, 0.0)
    perimeter = outer.exterior.length + hole.exterior.length
    return annulus_area / perimeter if perimeter > 0 else 0.0


def _polygon_to_centerline(polygon: Polygon) -> Polygon:
    """Réduit un anneau (trait épais) à son contour médian pour l'emporte-pièce."""
    if isinstance(polygon, MultiPolygon):
        polygon = _rebuild_annulus_or_largest(list(polygon.geoms))
    polygon = _filter_tiny_holes(polygon)
    if not polygon.interiors or not _is_stroke_annulus(polygon):
        return polygon

    outer = Polygon(polygon.exterior.coords)
    if not outer.is_valid:
        outer = outer.buffer(0)

    main_hole_ring = max(polygon.interiors, key=lambda ring: Polygon(ring).area)
    hole = Polygon(main_hole_ring.coords)
    half_width = _annulus_half_width(outer, hole)
    if half_width <= 0.5:
        return outer

    centerline = outer.buffer(-half_width)
    if centerline.is_empty:
        return outer
    if centerline.geom_type == "MultiPolygon":
        centerline = max(centerline.geoms, key=lambda shape: shape.area)
    elif centerline.geom_type != "Polygon":
        return outer
    if not centerline.is_valid:
        centerline = centerline.buffer(0)
    return centerline if not centerline.is_empty else outer


def simplify_polygons_for_cutter(
    polygons: list[Polygon],
    cleanup: int = 0,
) -> list[Polygon]:
    """Emporte-pièce : contour médian unique (trait épais → une seule ligne)."""
    return prepare_polygons_for_product(polygons, "cutter", cleanup)


def _polygon_path_d(
    polygon: Polygon, minx: float, miny: float, maxy: float
) -> str | None:
    from core.orientation_convention import polygon_path_d_cds

    return polygon_path_d_cds(polygon, minx, miny, maxy)


def polygons_to_svg(polygons: list[Polygon]) -> str:
    """Génère un SVG minimal pour le moteur cutter existant."""
    if not polygons:
        raise ValueError("Aucun polygone à exporter en SVG.")

    union = unary_union(polygons)
    minx, miny, maxx, maxy = union.bounds
    width = max(maxx - minx, 1.0)
    height = max(maxy - miny, 1.0)

    path_parts = []
    for polygon in polygons:
        if polygon.is_empty:
            continue
        path_d = _polygon_path_d(polygon, minx, miny, maxy)
        if path_d:
            has_holes = len(polygon.interiors) > 0
            fill_rule = ' fill-rule="evenodd"' if has_holes else ""
            path_parts.append(
                f'<path d="{path_d}" fill="#000000"{fill_rule}/>'
            )

    if not path_parts:
        raise ValueError("Impossible de créer le SVG : contour vide.")

    paths_xml = "\n  ".join(path_parts)
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<svg xmlns="http://www.w3.org/2000/svg" '
        f'viewBox="0 0 {width:.3f} {height:.3f}" '
        f'width="{width:.3f}" height="{height:.3f}">\n'
        f"  {paths_xml}\n"
        "</svg>"
    )


def polygon_to_svg_or_geometry(
    polygon: Polygon,
) -> tuple[str, Polygon]:
    """Retourne le SVG et le polygone prêt pour le moteur cutter."""
    return polygons_to_svg([polygon]), polygon


def vectorize_cropped_image(
    cropped_bgr: np.ndarray,
    settings: VectorizeSettings,
) -> VectorizeResult:
    """Vectorise une image déjà recadrée (workflow crop visuel)."""
    working = cropped_bgr.copy()
    if settings.auto_trim:
        working = auto_trim_to_drawing(working)

    height, width = working.shape[:2]
    contour_cleanup = _clamp_cleanup(settings.contour_cleanup)
    border_margin = _effective_border_margin(
        width, height, settings.ignore_border_px
    )
    if settings.use_otsu:
        binary, _ = preprocess_image_auto(
            working,
            denoise=settings.denoise,
            min_area_px=settings.min_area_px,
            force_invert=settings.invert if settings.invert else None,
            strict_denoise=settings.strict_denoise,
        )
    else:
        binary = preprocess_image(
            working,
            settings.threshold,
            settings.invert,
            settings.denoise,
            0,
            settings.use_otsu,
        )
    binary = _mask_image_border(binary, border_margin)

    polygons = extract_all_drawing_polygons_from_binary(
        binary,
        settings.min_area_px,
        border_margin,
        contour_cleanup,
    )
    if not polygons:
        raise ValueError(
            "Aucun contour du dessin détecté. Recadrez plus serré autour du motif."
        )

    main = polygons[0]

    return VectorizeResult(
        main_polygon=main,
        polygons=polygons,
        cropped_bgr=working,
        binary=binary,
        preview_contour_bgr=render_polygons_on_white(height, width, polygons),
        preview_comparison_bgr=render_polygons_comparison_preview(
            working, polygons
        ),
        contour_area_px=float(sum(p.area for p in polygons)),
        point_count=sum(
            len(p.exterior.coords)
            + sum(len(ring.coords) for ring in p.interiors)
            for p in polygons
        ),
    )


def vectorize_image(
    file_bytes: bytes,
    settings: VectorizeSettings,
) -> VectorizeResult:
    """Pipeline complet depuis des octets (sans crop visuel)."""
    image = load_image(file_bytes)
    return vectorize_cropped_image(image, settings)
