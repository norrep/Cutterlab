"""
Exécution moteur sur fixtures CBG — Sprint M2

Appelle le pipeline existant (workshop_import_service / image_vectorizer).
Ne modifie pas le moteur.
"""

from __future__ import annotations

import json
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from benchmark_lib import (  # noqa: E402
    BENCHMARK_RESULTS_DIR,
    BENCHMARK_ROOT,
    detect_annotation_status,
    load_fixture,
    resolve_source_file,
    write_json,
)
from geometric_score import compute_geometric_score  # noqa: E402

from core.workshop_import_service import (  # noqa: E402
    WorkshopCleaningSettings,
    analyze_raster_to_svg,
    analyze_svg_bytes,
    polygons_to_contour_outline_svg,
)


DEFAULT_ENGINE_ID = "engine_v0"


@dataclass
class RunOutcome:
    fixture_id: str
    status: str  # ok | skipped | failed
    message: str = ""
    output_dir: Path | None = None


def build_interpretation(
    *,
    fixture_id: str,
    engine_version: str,
    source_type: str,
    polygons: list,
    error: str | None,
    meta: dict[str, Any],
) -> dict[str, Any]:
    warnings: list[dict[str, Any]] = []
    if error:
        warnings.append(
            {
                "code": "analyze_failed",
                "severity": "blocking",
                "message": error,
            }
        )

    area = 0.0
    hole_count = 0
    is_closed = False
    if polygons:
        main = max(polygons, key=lambda p: p.area)
        area = float(main.area)
        hole_count = len(main.interiors)
        is_closed = True

    confidence = 0.0 if error else min(0.95, 0.55 + 0.05 * len(polygons))

    return {
        "schemaVersion": "1.0.0",
        "sourceType": source_type,
        "enginePipeline": "workshop_import_service.analyze_*",
        "engineVersion": engine_version,
        "fixtureId": fixture_id,
        "interpretedAt": datetime.now(timezone.utc).isoformat(),
        "selectedCandidateId": "cand_0",
        "candidateCount": 1,
        "confidence": round(confidence, 3),
        "warnings": warnings,
        "metrics": {
            "polygonCount": len(polygons),
            "holeCount": hole_count,
            "mainAreaUnits": round(area, 2),
            "isClosed": is_closed,
        },
        "drawingInterpretation": {
            "confidence": round(confidence, 3),
            "selectedCandidateId": "cand_0",
            "candidateCount": 1,
            "warnings": warnings,
        },
        "fixtureMeta": {
            "category": meta.get("category"),
            "difficulty": meta.get("difficulty"),
        },
    }


def run_fixture(
    fixture_directory: Path,
    *,
    engine_version: str = DEFAULT_ENGINE_ID,
    cleaning: WorkshopCleaningSettings | None = None,
    write_preview: bool = True,
) -> RunOutcome:
    fixture_directory = fixture_directory.resolve()
    meta_path = fixture_directory / "meta.json"
    if not meta_path.exists():
        return RunOutcome(fixture_directory.name, "failed", "meta.json absent")

    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    fixture_id = meta.get("id", fixture_directory.name)
    source = resolve_source_file(fixture_directory)

    if source is None:
        return RunOutcome(fixture_id, "skipped", "source.png / source.svg absent")

    clean = (cleaning or WorkshopCleaningSettings()).clamped()
    file_bytes = source.read_bytes()
    suffix = source.suffix.lower()

    if suffix == ".svg":
        analyze = analyze_svg_bytes(file_bytes, clean)
        source_type = "svg"
    else:
        analyze = analyze_raster_to_svg(file_bytes, clean)
        source_type = "raster"

    svg_bytes = analyze.motif_svg_bytes
    polygons = analyze.prepared_polygons
    error = analyze.error

    out_dir = BENCHMARK_RESULTS_DIR / engine_version / fixture_id
    out_dir.mkdir(parents=True, exist_ok=True)

    run_meta = {
        "fixtureId": fixture_id,
        "engineVersion": engine_version,
        "ranAt": datetime.now(timezone.utc).isoformat(),
        "sourceFile": source.name,
        "sourceType": source_type,
        "status": "failed" if error else "ok",
        "error": error,
    }
    write_json(out_dir / "run.json", run_meta)

    if error:
        write_json(
            out_dir / "interpretation.json",
            build_interpretation(
                fixture_id=fixture_id,
                engine_version=engine_version,
                source_type=source_type,
                polygons=[],
                error=error,
                meta=meta,
            ),
        )
        expected = json.loads((fixture_directory / "expected.json").read_text(encoding="utf-8"))
        ann = detect_annotation_status(fixture_directory, expected)
        gt = fixture_directory / "ground_truth.svg"
        score = compute_geometric_score(
            fixture_id=fixture_id,
            engine_version=engine_version,
            annotation_status=ann,
            detected_polygons=[],
            ground_truth_path=gt if gt.exists() else None,
            engine_error=error,
        )
        write_json(out_dir / "score.json", score)
        return RunOutcome(fixture_id, "failed", error, out_dir)

    contour_svg = polygons_to_contour_outline_svg(polygons)
    (out_dir / "detected_contour.svg").write_text(contour_svg, encoding="utf-8")
    (out_dir / "motif.svg").write_bytes(svg_bytes)

    if write_preview and suffix != ".svg":
        try:
            import cv2

            from image_vectorizer import load_image, vectorize_cropped_image
            from core.workshop_import_service import (
                _default_vectorize_settings,
                _resize_bgr_if_needed,
                _resolve_raster_crop,
                VECTORIZE_MAX_SIDE,
            )

            image_bgr = load_image(file_bytes)
            image_bgr = _resize_bgr_if_needed(image_bgr, VECTORIZE_MAX_SIDE)
            cropped = _resolve_raster_crop(image_bgr, clean)
            crop_h, crop_w = cropped.shape[:2]
            settings = _default_vectorize_settings(crop_w, crop_h, clean)
            result = vectorize_cropped_image(cropped, settings)
            preview_path = out_dir / "preview.png"
            cv2.imwrite(str(preview_path), result.preview_contour_bgr)
        except Exception:
            pass

    interpretation = build_interpretation(
        fixture_id=fixture_id,
        engine_version=engine_version,
        source_type=source_type,
        polygons=polygons,
        error=None,
        meta=meta,
    )
    write_json(out_dir / "interpretation.json", interpretation)

    expected = json.loads((fixture_directory / "expected.json").read_text(encoding="utf-8"))
    ann = detect_annotation_status(fixture_directory, expected)
    gt_path = fixture_directory / "ground_truth.svg"
    score_polys = polygons
    try:
        score_polys = load_scaled_polygons_from_bytes(svg_bytes, 80.0, "cutter")
    except Exception:
        pass

    score = compute_geometric_score(
        fixture_id=fixture_id,
        engine_version=engine_version,
        annotation_status=ann,
        detected_polygons=score_polys,
        ground_truth_path=gt_path if gt_path.exists() else None,
        interpretation=interpretation,
    )
    write_json(out_dir / "score.json", score)

    return RunOutcome(fixture_id, "ok", "", out_dir)
