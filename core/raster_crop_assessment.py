"""Évaluation recadrage raster — alignée sur le seuil FE (0.85).

Déclenche ``needs_crop`` lorsque l'auto-crop backend n'est pas assez fiable
pour être appliqué sans confirmation utilisateur.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np

from image_vectorizer import detect_crop_box_with_fallback

# Même seuil que ``AUTO_CROP_CONFIDENCE_THRESHOLD`` (detect-drawing-bbox.ts).
AUTO_CROP_CONFIDENCE_THRESHOLD = 0.85


@dataclass
class RasterCropAssessment:
    needs_crop: bool
    proposed_crop: dict[str, float]
    confidence: float
    reasons: list[str]


def _clamp_normalized_crop(raw: dict[str, float]) -> dict[str, float]:
    width = max(0.08, min(1.0, float(raw.get("width", 0.5))))
    height = max(0.08, min(1.0, float(raw.get("height", 0.5))))
    x = max(0.0, min(1.0 - width, float(raw.get("x", 0.0))))
    y = max(0.0, min(1.0 - height, float(raw.get("y", 0.0))))
    return {
        "x": round(x, 6),
        "y": round(y, 6),
        "width": round(width, 6),
        "height": round(height, 6),
    }


def _pixels_to_normalized(box: dict[str, float], width: int, height: int) -> dict[str, float]:
    left = float(box["left"])
    top = float(box["top"])
    crop_w = float(box["width"])
    crop_h = float(box["height"])
    return _clamp_normalized_crop(
        {
            "x": left / max(1, width),
            "y": top / max(1, height),
            "width": crop_w / max(1, width),
            "height": crop_h / max(1, height),
        }
    )


def _score_crop_confidence(
    image_bgr: np.ndarray,
    box: dict[str, float],
    *,
    method: str,
) -> tuple[float, list[str]]:
    height, width = image_bgr.shape[:2]
    reasons: list[str] = []
    score = 1.0

    left = int(box["left"])
    top = int(box["top"])
    crop_w = int(box["width"])
    crop_h = int(box["height"])

    margin_left = left / max(1, width)
    margin_top = top / max(1, height)
    margin_right = 1.0 - (left + crop_w) / max(1, width)
    margin_bottom = 1.0 - (top + crop_h) / max(1, height)
    min_margin = min(margin_left, margin_top, margin_right, margin_bottom)

    if min_margin < 0.02 or left <= 1 or top <= 1:
        score -= 0.32
        reasons.append("edge_touching")
    elif min_margin < 0.05:
        score -= 0.14
        reasons.append("content_near_edge")
    else:
        reasons.append("content_clear_of_edges")

    fill_ratio = (crop_w * crop_h) / float(max(1, width * height))
    if fill_ratio > 0.7:
        score -= 0.25
        reasons.append("oversized_content")
    elif fill_ratio < 0.03:
        score -= 0.28
        reasons.append("tiny_content")

    if method in ("fallback", "centré", ""):
        score -= 0.35
        reasons.append("fallback_detection")
    elif method == "otsu":
        score -= 0.08
        reasons.append("otsu_detection")

    clipped = (
        left <= 0
        or top <= 0
        or left + crop_w >= width - 1
        or top + crop_h >= height - 1
    )
    if clipped:
        score -= 0.18
        reasons.append("content_clipped")

    confidence = max(0.0, min(1.0, round(score, 2)))
    return confidence, reasons


def assess_raster_crop_confirmation(
    image_bgr: np.ndarray,
    clean: Any,
) -> RasterCropAssessment:
    """
    Déclencheur minimal : auto-crop prévu sans recadrage manuel confirmé
    ET confiance < ``AUTO_CROP_CONFIDENCE_THRESHOLD`` (0.85).

    Recadrage manuel déjà confirmé (``use_manual_crop`` + ``manual_crop``)
    → ``needs_crop=False`` (pas de re-demande silencieuse).
    """
    clamped = clean.clamped() if hasattr(clean, "clamped") else clean
    if bool(getattr(clamped, "use_manual_crop", False)) and getattr(
        clamped, "manual_crop", None
    ):
        manual = clamped.manual_crop
        return RasterCropAssessment(
            needs_crop=False,
            proposed_crop=_clamp_normalized_crop(manual),
            confidence=1.0,
            reasons=["manual_crop_confirmed"],
        )

    height, width = image_bgr.shape[:2]
    detection = detect_crop_box_with_fallback(image_bgr)

    if detection.box is None or detection.method == "centré":
        return RasterCropAssessment(
            needs_crop=True,
            proposed_crop=_clamp_normalized_crop(
                {"x": 0.1, "y": 0.1, "width": 0.8, "height": 0.8}
            ),
            confidence=0.22,
            reasons=["no_reliable_auto_crop"],
        )

    proposed = _pixels_to_normalized(detection.box, width, height)
    confidence, reasons = _score_crop_confidence(
        image_bgr,
        detection.box,
        method=detection.method,
    )
    needs_crop = confidence < AUTO_CROP_CONFIDENCE_THRESHOLD
    if needs_crop:
        reasons.append("crop_confirmation_required")
    else:
        reasons.append("auto_crop_confident")

    return RasterCropAssessment(
        needs_crop=needs_crop,
        proposed_crop=proposed,
        confidence=confidence,
        reasons=reasons,
    )


def build_crop_topology_decision(assessment: RasterCropAssessment) -> Any:
    """TopologyDecision minimale — recadrage requis avant analyse complète."""
    from core.topology_decision import TopologyDecision

    return TopologyDecision(
        decision="auto",
        confidence=assessment.confidence,
        reasons=list(assessment.reasons),
        proposals=[],
        proposed_component_mode=None,
        proposed_connection="none",
        needs_crop=True,
        proposed_crop_rect=assessment.proposed_crop,
        diagnostics=["crop_confirmation_required"],
    )
