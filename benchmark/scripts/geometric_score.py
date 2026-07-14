"""
Scoring géométrique CBG — Sprint M2

Compare detected vs ground_truth via Shapely (IoU normalisé).
Pas de modification du moteur de détection.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from shapely.affinity import scale, translate
from shapely.geometry import Polygon
from shapely.ops import unary_union

from svg_utils import load_all_closed_polygons, load_scaled_polygons_from_bytes

SCORE_WEIGHTS = {
    "cropScore": 0.15,
    "contourScore": 0.25,
    "holesScore": 0.10,
    "internalDetailsScore": 0.10,
    "toolReadinessScore": 0.15,
    "manufacturingScore": 0.10,
}


@dataclass
class GeometryMetrics:
    iou: float
    detected_area: float
    reference_area: float
    hole_count_detected: int
    hole_count_reference: int
    is_closed: bool
    polygon_count: int


from svg_utils import load_scaled_polygons_from_bytes

REFERENCE_WIDTH_MM = 80.0


def _load_polygons(svg_path: Path, samples: int = 128) -> list[Polygon]:
    """Charge les polygones en espace cutter normalisé (comparable au motif)."""
    try:
        polys = load_scaled_polygons_from_bytes(
            svg_path.read_bytes(), REFERENCE_WIDTH_MM, "cutter"
        )
        if polys:
            return [p for p in polys if not p.is_empty]
    except Exception:
        pass
    polys = load_all_closed_polygons(str(svg_path), samples=samples, min_area=0.01)
    return [p for p in polys if not p.is_empty]


def _normalize_shape(geom):
    if geom.is_empty:
        return geom
    minx, miny, maxx, maxy = geom.bounds
    w = max(maxx - minx, 1e-9)
    h = max(maxy - miny, 1e-9)
    s = max(w, h)
    g = translate(geom, xoff=-minx, yoff=-miny)
    return scale(g, xfact=1.0 / s, yfact=1.0 / s, origin=(0, 0))


def _count_holes(polygons: list[Polygon]) -> int:
    if not polygons:
        return 0
    main = max(polygons, key=lambda p: p.area)
    return len(main.interiors)


def compute_geometry_metrics(
    detected_polygons: list[Polygon],
    reference_svg: Path | None,
) -> GeometryMetrics:
    detected_union = unary_union(detected_polygons) if detected_polygons else Polygon()
    if detected_union.is_empty:
        return GeometryMetrics(
            iou=0.0,
            detected_area=0.0,
            reference_area=0.0,
            hole_count_detected=0,
            hole_count_reference=0,
            is_closed=False,
            polygon_count=0,
        )

    is_closed = all(getattr(p.exterior, "is_ring", True) for p in detected_polygons if not p.is_empty)
    hole_det = _count_holes(detected_polygons)

    if reference_svg and reference_svg.exists():
        ref_polys = _load_polygons(reference_svg)
        ref_union = unary_union(ref_polys) if ref_polys else Polygon()
        ref_area = float(ref_union.area) if not ref_union.is_empty else 0.0
        hole_ref = _count_holes(ref_polys)

        norm_det = _normalize_shape(detected_union)
        norm_ref = _normalize_shape(ref_union)
        if norm_det.is_empty or norm_ref.is_empty:
            iou = 0.0
        else:
            inter = norm_det.intersection(norm_ref).area
            union = norm_det.union(norm_ref).area
            iou = float(inter / union) if union > 1e-12 else 0.0
    else:
        ref_area = 0.0
        hole_ref = 0
        iou = 1.0 if is_closed and detected_union.area > 0 else 0.0

    return GeometryMetrics(
        iou=max(0.0, min(1.0, iou)),
        detected_area=float(detected_union.area),
        reference_area=ref_area,
        hole_count_detected=hole_det,
        hole_count_reference=hole_ref,
        is_closed=is_closed,
        polygon_count=len(detected_polygons),
    )


def _hole_score(metrics: GeometryMetrics) -> float:
    if metrics.hole_count_reference == 0:
        return 100.0 if metrics.hole_count_detected == 0 else 85.0
    if metrics.hole_count_detected == metrics.hole_count_reference:
        return 100.0
    diff = abs(metrics.hole_count_detected - metrics.hole_count_reference)
    return max(0.0, 100.0 - diff * 25.0)


def _human_correction_from_scores(
    engine_error: str | None,
    metrics: GeometryMetrics,
    contour_score: float,
    tool_readiness: float,
) -> int:
    if engine_error:
        return 4
    if contour_score >= 92 and tool_readiness >= 90:
        return 0
    if contour_score >= 80:
        return 1
    if contour_score >= 55:
        return 2
    if contour_score >= 25:
        return 3
    if not metrics.is_closed:
        return 3
    return 4


def compute_geometric_score(
    *,
    fixture_id: str,
    engine_version: str,
    annotation_status: str,
    detected_polygons: list[Polygon],
    ground_truth_path: Path | None,
    engine_error: str | None = None,
    interpretation: dict[str, Any] | None = None,
) -> dict[str, Any]:
    metrics = compute_geometry_metrics(
        detected_polygons,
        ground_truth_path if ground_truth_path and ground_truth_path.exists() else None,
    )

    has_gold = ground_truth_path is not None and ground_truth_path.exists()

    if engine_error:
        scores = {k: 0.0 for k in SCORE_WEIGHTS}
        scores["humanCorrectionNeeded"] = 4
        scores["finalScore"] = 0.0
        return _pack_score(
            fixture_id,
            engine_version,
            annotation_status,
            scores,
            metrics,
            engine_error,
            "geometric_v1",
        )

    crop_score = 100.0 if detected_polygons else 0.0
    contour_score = round(metrics.iou * 100.0, 1) if has_gold else (100.0 if metrics.is_closed else 30.0)
    holes_score = round(_hole_score(metrics), 1)
    internal_score = round(min(100.0, 60.0 + metrics.polygon_count * 10.0), 1) if not has_gold else round(
        contour_score * 0.9, 1
    )

    tool_readiness = 100.0 if metrics.is_closed and contour_score >= 70 else max(0.0, contour_score - 10.0)
    if interpretation:
        warnings = interpretation.get("warnings") or []
        for w in warnings:
            if w.get("severity") == "blocking":
                tool_readiness = min(tool_readiness, 20.0)
    manufacturing = tool_readiness if metrics.is_closed else max(0.0, tool_readiness - 30.0)

    hcn = _human_correction_from_scores(engine_error, metrics, contour_score, tool_readiness)

    weighted = (
        crop_score * SCORE_WEIGHTS["cropScore"]
        + contour_score * SCORE_WEIGHTS["contourScore"]
        + holes_score * SCORE_WEIGHTS["holesScore"]
        + internal_score * SCORE_WEIGHTS["internalDetailsScore"]
        + tool_readiness * SCORE_WEIGHTS["toolReadinessScore"]
        + manufacturing * SCORE_WEIGHTS["manufacturingScore"]
    )
    weight_sum = sum(SCORE_WEIGHTS.values())
    final_score = round(weighted / weight_sum, 1)

    scores = {
        "cropScore": round(crop_score, 1),
        "contourScore": round(contour_score, 1),
        "holesScore": round(holes_score, 1),
        "internalDetailsScore": round(internal_score, 1),
        "toolReadinessScore": round(tool_readiness, 1),
        "manufacturingScore": round(manufacturing, 1),
        "humanCorrectionNeeded": hcn,
        "finalScore": final_score,
    }

    return _pack_score(
        fixture_id,
        engine_version,
        annotation_status,
        scores,
        metrics,
        None,
        "geometric_v1",
    )


def _pack_score(
    fixture_id: str,
    engine_version: str,
    annotation_status: str,
    scores: dict[str, Any],
    metrics: GeometryMetrics,
    error: str | None,
    method: str,
) -> dict[str, Any]:
    from datetime import datetime, timezone

    return {
        "schemaVersion": "1.0.0",
        "engineVersion": engine_version,
        "fixtureId": fixture_id,
        "scoredAt": datetime.now(timezone.utc).isoformat(),
        "scoreMethod": method,
        "annotationStatusAtScore": annotation_status,
        "scores": scores,
        "geometryMetrics": {
            "iou": round(metrics.iou, 4),
            "detectedArea": round(metrics.detected_area, 2),
            "referenceArea": round(metrics.reference_area, 2),
            "holeCountDetected": metrics.hole_count_detected,
            "holeCountReference": metrics.hole_count_reference,
            "isClosed": metrics.is_closed,
            "polygonCount": metrics.polygon_count,
        },
        "error": error,
        "notes": "geometric_v1 — IoU normalisé vs ground_truth.svg",
    }


def compute_final_score_from_dict(scores: dict[str, Any]) -> float | None:
    vals = []
    for key, weight in SCORE_WEIGHTS.items():
        v = scores.get(key)
        if v is not None:
            vals.append(float(v) * weight)
    if not vals:
        return None
    return round(sum(vals) / sum(SCORE_WEIGHTS.values()), 1)
