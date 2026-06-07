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
from PIL import Image
from shapely.geometry import Polygon
from shapely.ops import unary_union


@dataclass
class VectorizeResult:
    """Résultat de la vectorisation (contour principal + images de debug)."""

    main_polygon: Polygon
    cropped_bgr: np.ndarray
    binary: np.ndarray
    preview_contour_bgr: np.ndarray
    preview_comparison_bgr: np.ndarray
    contour_area_px: float
    point_count: int


@dataclass
class VectorizeSettings:
    """Réglages utilisateur pour la vectorisation."""

    threshold: int = 128
    use_otsu: bool = True
    invert: bool = False
    denoise: int = 2
    smooth: int = 3
    simplify: float = 1.0
    min_area_px: int = 500
    auto_trim: bool = True
    ignore_border_px: int = 8


def load_image(file_bytes: bytes) -> np.ndarray:
    """
    Charge une image depuis des octets (upload Streamlit).
    Retourne un tableau OpenCV BGR.
    """
    if not file_bytes:
        raise ValueError("Fichier image vide.")

    try:
        pil_image = Image.open(BytesIO(file_bytes))
        pil_image = pil_image.convert("RGB")
    except Exception as error:
        raise ValueError(
            "Impossible de lire l'image. Formats acceptés : PNG, JPG, JPEG."
        ) from error

    rgb = np.array(pil_image)
    return cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)


def pil_to_bgr(pil_image: Image.Image) -> np.ndarray:
    """Convertit une image Pillow (RGB) en BGR OpenCV."""
    rgb = np.array(pil_image.convert("RGB"))
    return cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)


def auto_trim_to_drawing(
    image_bgr: np.ndarray,
    white_threshold: int = 235,
    padding_pct: float = 4.0,
) -> np.ndarray:
    """
    Recadre automatiquement sur la zone du dessin (pixels sombres).
    Utile pour ignorer les grandes marges blanches autour du croquis.
    """
    gray = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2GRAY)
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
        kernel = smooth * 2 + 1
        gray = cv2.GaussianBlur(gray, (kernel, kernel), 0)

    if use_otsu:
        thresh_flags = cv2.THRESH_BINARY_INV if invert else cv2.THRESH_BINARY
        _, binary = cv2.threshold(gray, 0, 255, thresh_flags | cv2.THRESH_OTSU)
    else:
        thresh_type = cv2.THRESH_BINARY_INV if invert else cv2.THRESH_BINARY
        _, binary = cv2.threshold(gray, threshold, 255, thresh_type)

    if denoise > 0:
        k = max(1, int(denoise))
        morph_kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))
        binary = cv2.morphologyEx(binary, cv2.MORPH_OPEN, morph_kernel)
        binary = cv2.morphologyEx(binary, cv2.MORPH_CLOSE, morph_kernel)

    return binary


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

    new_pts: list[np.ndarray] = []
    count = len(points)
    for i in range(count):
        p0 = points[i]
        p1 = points[(i + 1) % count]
        new_pts.append(0.75 * p0 + 0.25 * p1)
        new_pts.append(0.25 * p0 + 0.75 * p1)

    return np.array(new_pts, dtype=np.float32).reshape(-1, 1, 2)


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


def _process_contour(
    contour: np.ndarray,
    simplify: float,
    smooth: int,
) -> np.ndarray:
    """
    Simplifie puis compense avec lissage + ré-échantillonnage.
    Plus le lissage est élevé, moins on sous-échantillonne la forme.
    """
    arc = cv2.arcLength(contour, True)
    smooth_factor = 1.0 + smooth * 0.6
    epsilon = max(0.3, (simplify / 100.0) * arc / smooth_factor)
    simplified = cv2.approxPolyDP(contour, epsilon, True)

    smoothed = simplified
    chaikin_passes = max(0, min(4, smooth // 2))
    for _ in range(chaikin_passes):
        smoothed = _chaikin_step(smoothed)

    max_segment = max(1.0, 5.5 - smooth * 0.5 - simplify * 0.06)
    resampled = _resample_closed_contour(smoothed, max_segment)

    min_points = max(64, int(arc / max(1.8, max_segment)))
    if len(resampled) < min_points:
        resampled = _resample_closed_contour(contour, arc / min_points)

    return resampled


def contour_to_polygon(
    contour: np.ndarray,
    simplify: float,
    smooth: int,
) -> Polygon:
    """Convertit un contour OpenCV en Polygon Shapely."""
    processed = _process_contour(contour, simplify, smooth)
    if len(processed) < 3:
        raise ValueError(
            "Contour trop simplifié. Augmentez le lissage ou réduisez la simplification."
        )

    points = [(float(pt[0][0]), float(pt[0][1])) for pt in processed]
    polygon = Polygon(points)
    if not polygon.is_valid:
        polygon = polygon.buffer(0)
    if polygon.is_empty:
        raise ValueError("Le contour vectorisé est invalide.")
    return polygon


def contours_to_polygons(
    contours: list[np.ndarray],
    width: int,
    height: int,
    min_area_px: int = 500,
    simplify: float = 1.0,
    smooth: int = 3,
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

    return [contour_to_polygon(main, simplify, smooth)]


def _contour_int32(contour: np.ndarray) -> np.ndarray:
    return contour.reshape(-1, 1, 2).astype(np.int32)


def render_contour_on_white(
    height: int,
    width: int,
    contour: np.ndarray,
) -> np.ndarray:
    """
    Aperçu de validation : contour seul sur fond clair.
    Les points de contrôle sont visibles en rouge.
    """
    canvas = np.full((height, width, 3), 248, dtype=np.uint8)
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
    faded = (image_bgr.astype(np.float32) * 0.35 + 200.0).astype(np.uint8)
    cv2.drawContours(
        faded, [_contour_int32(contour)], -1, (220, 0, 220), 2, cv2.LINE_AA
    )
    return faded


def bgr_to_rgb(image_bgr: np.ndarray) -> np.ndarray:
    """Convertit BGR OpenCV en RGB pour Streamlit."""
    return cv2.cvtColor(image_bgr, cv2.COLOR_BGR2RGB)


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
        coords = list(polygon.exterior.coords)
        if len(coords) < 3:
            continue
        points_str = " ".join(
            f"{x - minx:.3f},{y - miny:.3f}" for x, y in coords
        )
        path_parts.append(f'<path d="M {points_str} Z" fill="#000000"/>')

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
    binary = preprocess_image(
        working,
        settings.threshold,
        settings.invert,
        settings.denoise,
        settings.smooth,
        settings.use_otsu,
    )
    binary = _mask_image_border(binary, settings.ignore_border_px)

    main_contour = extract_drawing_contour_from_binary(
        binary,
        settings.min_area_px,
        settings.ignore_border_px,
    )
    if main_contour is None:
        raise ValueError(
            "Aucun contour du dessin détecté. Recadrez plus serré autour du motif."
        )

    processed_contour = _process_contour(
        main_contour, settings.simplify, settings.smooth
    )
    main = contour_to_polygon(main_contour, settings.simplify, settings.smooth)

    return VectorizeResult(
        main_polygon=main,
        cropped_bgr=working,
        binary=binary,
        preview_contour_bgr=render_contour_on_white(
            height, width, processed_contour
        ),
        preview_comparison_bgr=render_comparison_preview(
            working, processed_contour
        ),
        contour_area_px=float(main.area),
        point_count=len(main.exterior.coords),
    )


def vectorize_image(
    file_bytes: bytes,
    settings: VectorizeSettings,
) -> VectorizeResult:
    """Pipeline complet depuis des octets (sans crop visuel)."""
    image = load_image(file_bytes)
    return vectorize_cropped_image(image, settings)
