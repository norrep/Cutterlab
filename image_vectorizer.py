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
from shapely.geometry import GeometryCollection, MultiPolygon, Polygon
from shapely.ops import unary_union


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
    """Douglas-Peucker topologique sur un anneau fermé."""
    if ring.is_empty:
        return None
    simplified = ring.simplify(tolerance, preserve_topology=True)
    if isinstance(simplified, Polygon) and not simplified.is_empty:
        return simplified
    return None


def _smooth_polygon_exterior(
    polygon: Polygon,
    cleanup: int,
    *,
    preserve_holes: bool = False,
) -> Polygon:
    """Adoucit un polygone sans recréer de trous parasites."""
    cleanup = _clamp_cleanup(cleanup)
    if cleanup == 0 or polygon.is_empty:
        return polygon

    tolerance = min(3.0, 0.2 + cleanup * 0.38)
    shell = _simplify_ring(Polygon(polygon.exterior.coords), tolerance)
    if shell is None:
        return polygon

    if cleanup >= 7:
        shell = _simplify_ring(shell, tolerance * 0.35) or shell

    if not preserve_holes or not polygon.interiors:
        return _exterior_only(shell)

    outer_area = max(float(Polygon(polygon.exterior.coords).area), 1.0)
    hole_tol = max(0.35, tolerance * 0.65)
    hole_rings: list[list[tuple[float, float]]] = []
    for ring in polygon.interiors:
        hole_poly = Polygon(ring)
        if hole_poly.area / outer_area < 0.10:
            continue
        smoothed_hole = _simplify_ring(hole_poly, hole_tol)
        if smoothed_hole is not None and len(smoothed_hole.exterior.coords) >= 4:
            hole_rings.append(list(smoothed_hole.exterior.coords))

    if not hole_rings:
        return _exterior_only(shell)

    rebuilt = Polygon(shell.exterior.coords, hole_rings)
    if rebuilt.is_valid and not rebuilt.is_empty:
        return _filter_tiny_holes(rebuilt)
    return _exterior_only(shell)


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
        return _resample_closed_contour(contour, max(2.0, arc / 160))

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
) -> Polygon:
    """Convertit un contour extérieur et ses trous en Polygon Shapely."""
    cleanup = _clamp_cleanup(cleanup)
    if not holes:
        return contour_to_polygon(outer, cleanup)

    # Avec trous : le lissage binaire suffit (évite Chaikin × N anneaux).
    shell = _contour_points(_process_contour(outer, 0))
    if len(shell) < 3:
        raise ValueError("Contour extérieur trop simplifié.")

    hole_rings: list[list[tuple[float, float]]] = []
    for hole in holes:
        ring = _contour_points(_process_contour(hole, 0))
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
                contour_to_polygon_with_holes(contour, hole_contours, cleanup)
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
            polygons = [contour_to_polygon(fallback, 0)]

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


def contour_to_polygon(contour: np.ndarray, cleanup: int) -> Polygon:
    """Convertit un contour OpenCV en Polygon Shapely."""
    processed = _process_contour(contour, cleanup)
    if len(processed) < 3:
        raise ValueError(
            "Contour trop simplifié. Réduisez le lissage ou recadrez plus près du dessin."
        )

    points = [(float(pt[0][0]), float(pt[0][1])) for pt in processed]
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

    return [contour_to_polygon(main, cleanup)]


def _contour_int32(contour: np.ndarray) -> np.ndarray:
    return contour.reshape(-1, 1, 2).astype(np.int32)


def _coords_to_contour(coords) -> np.ndarray:
    points = [(float(x), float(y)) for x, y in coords]
    if len(points) > 1 and points[0] == points[-1]:
        points = points[:-1]
    return np.array(points, dtype=np.int32).reshape(-1, 1, 2)


def render_polygons_on_white(
    height: int,
    width: int,
    polygons: list[Polygon],
) -> np.ndarray:
    """Aperçu de polygones avec trous sur fond clair."""
    canvas = np.full((height, width, 3), 248, dtype=np.uint8)
    for polygon in polygons:
        if polygon.is_empty:
            continue
        exterior = _coords_to_contour(polygon.exterior.coords)
        cv2.drawContours(canvas, [exterior], -1, (235, 235, 235), cv2.FILLED)
        for interior in polygon.interiors:
            hole = _coords_to_contour(interior.coords)
            cv2.drawContours(canvas, [hole], -1, (248, 248, 248), cv2.FILLED)
        cv2.drawContours(canvas, [exterior], -1, (200, 0, 200), 2, cv2.LINE_AA)
        for interior in polygon.interiors:
            hole = _coords_to_contour(interior.coords)
            cv2.drawContours(canvas, [hole], -1, (200, 0, 200), 2, cv2.LINE_AA)
    return canvas


def render_polygons_comparison_preview(
    image_bgr: np.ndarray,
    polygons: list[Polygon],
) -> np.ndarray:
    """Superposition atténuée avec polygones (trous visibles)."""
    faded = (image_bgr.astype(np.float32) * 0.35 + 200.0).astype(np.uint8)
    for polygon in polygons:
        if polygon.is_empty:
            continue
        exterior = _coords_to_contour(polygon.exterior.coords)
        cv2.drawContours(
            faded, [exterior], -1, (220, 0, 220), 2, cv2.LINE_AA
        )
        for interior in polygon.interiors:
            hole = _coords_to_contour(interior.coords)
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


def prepare_polygons_for_product(
    polygons: list[Polygon],
    product_type: str,
    cleanup: int = 0,
) -> list[Polygon]:
    """
    Adapte les polygones vectorisés selon l'outil choisi.

    - tampon : fidèle au dessin (trous et double trait conservés)
    - emporte-pièce : contour médian unique (trait épais → une seule ligne)
    """
    cleanup = _clamp_cleanup(cleanup)
    merged = [_filter_tiny_holes(poly) for poly in _merge_nested_polygons(polygons)]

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
        centerline = _exterior_only(_polygon_to_centerline(polygon))
        if cleanup > 0 and not centerline.is_empty:
            centerline = _smooth_polygon_exterior(
                centerline, cleanup, preserve_holes=False
            )
        if not centerline.is_empty:
            simplified.append(_exterior_only(centerline))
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


def _polygon_path_d(polygon: Polygon, minx: float, miny: float) -> str | None:
    coords = list(polygon.exterior.coords)
    if len(coords) < 3:
        return None
    parts = [
        "M "
        + " ".join(f"{x - minx:.3f},{y - miny:.3f}" for x, y in coords)
        + " Z"
    ]
    for interior in polygon.interiors:
        ring = list(interior.coords)
        if len(ring) >= 3:
            parts.append(
                "M "
                + " ".join(f"{x - minx:.3f},{y - miny:.3f}" for x, y in ring)
                + " Z"
            )
    return " ".join(parts)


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
        path_d = _polygon_path_d(polygon, minx, miny)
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
