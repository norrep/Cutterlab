"""Tests needs_crop — déclencheur recadrage raster (FE3)."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def _blank_bgr(width: int = 400, height: int = 300) -> np.ndarray:
    image = np.full((height, width, 3), 245, dtype=np.uint8)
    return image


def _draw_rect(image: np.ndarray, x0: int, y0: int, x1: int, y1: int) -> None:
    image[y0:y1, x0:x1] = (20, 20, 20)


def test_manual_crop_confirmed_skips_needs_crop() -> None:
    from core.raster_crop_assessment import assess_raster_crop_confirmation
    from core.workshop_import_service import WorkshopCleaningSettings

    image = _blank_bgr()
    _draw_rect(image, 120, 80, 280, 220)
    clean = WorkshopCleaningSettings(
        use_manual_crop=True,
        manual_crop={"x": 0.2, "y": 0.2, "width": 0.5, "height": 0.5},
        auto_crop=False,
    )
    assessment = assess_raster_crop_confirmation(image, clean)
    assert assessment.needs_crop is False
    assert "manual_crop_confirmed" in assessment.reasons


def test_edge_drawing_triggers_needs_crop() -> None:
    from core.raster_crop_assessment import (
        AUTO_CROP_CONFIDENCE_THRESHOLD,
        assess_raster_crop_confirmation,
    )
    from core.workshop_import_service import WorkshopCleaningSettings

    image = _blank_bgr(320, 240)
    _draw_rect(image, 2, 90, 42, 150)
    clean = WorkshopCleaningSettings(auto_crop=True, use_manual_crop=False)
    assessment = assess_raster_crop_confirmation(image, clean)
    assert assessment.needs_crop is True
    assert assessment.confidence < AUTO_CROP_CONFIDENCE_THRESHOLD
    assert 0.0 <= assessment.proposed_crop["x"] <= 1.0
    assert assessment.proposed_crop["width"] >= 0.08


def test_analyze_raster_returns_crop_confirmation_without_silent_crop() -> None:
    from core.workshop_import_service import (
        WorkshopCleaningSettings,
        analyze_raster_to_svg,
    )

    image = _blank_bgr(320, 240)
    _draw_rect(image, 2, 90, 42, 150)
    _, encoded = __import__("cv2").imencode(".png", image)
    result = analyze_raster_to_svg(
        encoded.tobytes(),
        WorkshopCleaningSettings(auto_crop=True, use_manual_crop=False),
        product_type="cutter",
    )
    assert not result.ok
    assert result.error_code == "crop_confirmation_required"
    assert result.drawing.topology_decision is not None
    assert result.drawing.topology_decision["needsCrop"] is True
    assert result.drawing.topology_decision.get("proposedCropRect")


def test_confident_center_drawing_auto_crop_allowed() -> None:
    from core.raster_crop_assessment import assess_raster_crop_confirmation
    from core.workshop_import_service import WorkshopCleaningSettings

    image = _blank_bgr(400, 400)
    _draw_rect(image, 140, 140, 260, 260)
    clean = WorkshopCleaningSettings(auto_crop=True, use_manual_crop=False)
    assessment = assess_raster_crop_confirmation(image, clean)
    assert assessment.needs_crop is False
    assert assessment.confidence >= 0.85
