#!/usr/bin/env python3
"""
Export fixtures validation production_mesh_static — une géométrie par cas.

Usage:
  CUTTERLAB_PREVIEW_PIPELINE_MODE=production_mesh_static python scripts/export_production_validation_fixtures.py
  python scripts/export_production_validation_fixtures.py --sync-public

Sorties par défaut : CUTTERLAB_ARTIFACTS_DIR/production-validation-fixtures/ (ou tmp/).
Option --sync-public : copie vers apps/web/public/preview/dev-production/ et dev-compare/.
"""

from __future__ import annotations

import json
import os
import sys
import time
from dataclasses import asdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

os.environ.setdefault("CUTTERLAB_PREVIEW_PIPELINE_MODE", "production_mesh_static")

from core.artifacts_paths import artifacts_subdir, dev_artifacts_url, public_preview_dir

WEB_PRODUCTION = public_preview_dir("dev-production")
WEB_COMPARE = public_preview_dir("dev-compare")
ARTIFACTS_OUT = artifacts_subdir("production-validation-fixtures")

FIXTURES = [
    {
        "id": "test-star",
        "label": "Étoile 80 mm",
        "svg": ROOT / "fixtures" / "test-star.svg",
        "width_mm": 80.0,
    },
    {
        "id": "coeur",
        "label": "Cœur 70 mm",
        "svg": ROOT / "fixtures" / "baseline-b3" / "test-heart.svg",
        "width_mm": 70.0,
    },
    {
        "id": "rib-visible",
        "label": "Grand cutter 2 nervures 120 mm",
        "svg": ROOT / "fixtures" / "test-star.svg",
        "width_mm": 120.0,
    },
    {
        "id": "petit",
        "label": "Petit cutter 40 mm",
        "svg": ROOT / "fixtures" / "test-star.svg",
        "width_mm": 40.0,
    },
    {
        "id": "elongated",
        "label": "Forme allongée 90 mm",
        "svg": ROOT / "fixtures" / "baseline-b3" / "test-elongated.svg",
        "width_mm": 90.0,
    },
    {
        "id": "complexe",
        "label": "Motif complexe concave 80 mm",
        "svg": ROOT / "fixtures" / "baseline-b3" / "test-concave.svg",
        "width_mm": 80.0,
    },
]

SCALE_FIXTURES = [
    {"id": "scale-40", "svg": ROOT / "fixtures" / "test-star.svg", "width_mm": 40.0},
    {"id": "scale-80", "svg": ROOT / "fixtures" / "test-star.svg", "width_mm": 80.0},
    {"id": "scale-150", "svg": ROOT / "fixtures" / "test-star.svg", "width_mm": 150.0},
]


def _write_json(path: Path, payload: dict) -> None:
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def export_fixture(case: dict, *, sync_public: bool) -> dict:
    from core.mesh_external_validation import analyze_external_mesh
    from core.mesh_parity import build_parity_report, load_glb_product_mesh, load_stl_mesh
    from core.mesh_stl_export import export_production_stl_bytes
    from core.mesh_surface_quality import verify_central_opening
    from cutter_engine import load_polygons, scale_shapes_to_max_dimension
    from order_system import generate_preview_tool
    from presets import build_cutter_preset
    from preview_asset import (
        PREVIEW_PRODUCTION_MESH_STATIC_VERSION,
        build_production_mesh_static_preview_asset,
    )

    svg_path = Path(case["svg"])
    width_mm = float(case["width_mm"])
    fixture_id = case["id"]

    t0 = time.perf_counter()
    params = build_cutter_preset("Standard", "Renforcée", fine_details=True)
    summary = generate_preview_tool(
        product_type="cutter",
        svg_bytes=svg_path.read_bytes(),
        params=params,
        width_mm=width_mm,
        fine_details=True,
        source_type="svg",
        file_name=svg_path.name,
        depth="Standard",
        solidity="Renforcée",
        contour_fidelity="inside",
        workshop_fast=True,
    )
    mesh_ms = round((time.perf_counter() - t0) * 1000, 2)

    if summary.mesh is None or summary.info is None:
        raise ValueError(f"{fixture_id}: mesh ou info absent")

    frame_origin = tuple(float(v) for v in summary.info.cutting_frame_origin)
    model_url = (
        f"/preview/dev-production/{fixture_id}/production.glb"
        if sync_public
        else dev_artifacts_url("production-validation-fixtures", fixture_id, "production.glb")
    )

    t1 = time.perf_counter()
    preview_result = build_production_mesh_static_preview_asset(
        summary.mesh,
        frame_origin,
        fixture_id=fixture_id,
        model_url=model_url,
    )
    glb_ms = round((time.perf_counter() - t1) * 1000, 2)

    stl_bytes = export_production_stl_bytes(summary.mesh)
    stl_mesh = load_stl_mesh(stl_bytes)
    glb_mesh = load_glb_product_mesh(preview_result.glb_bytes)

    parity = build_parity_report(summary.mesh, stl_mesh, glb_mesh, frame_origin)
    parity["fixtureId"] = fixture_id
    parity["widthMm"] = width_mm

    main, islands, _ = scale_shapes_to_max_dimension(
        *load_polygons(str(svg_path), params)[:2],
        width_mm,
    )
    opening = verify_central_opening(
        summary.mesh,
        center_xy=(float(main.centroid.x), float(main.centroid.y)),
    )
    validation = analyze_external_mesh(summary.mesh)

    manifest = dict(preview_result.manifest)
    manifest["modelUrl"] = model_url
    parameters = {
        "fixtureId": fixture_id,
        "label": case.get("label", fixture_id),
        "pipelineVersion": PREVIEW_PRODUCTION_MESH_STATIC_VERSION,
        "sourceSvg": str(svg_path.relative_to(ROOT)),
        "widthMm": width_mm,
        "meshGenerationMs": mesh_ms,
        "glbExportMs": glb_ms,
        "glbSizeBytes": len(preview_result.glb_bytes),
        "stlSizeBytes": len(stl_bytes),
    }

    artifact_dir = ARTIFACTS_OUT / fixture_id
    artifact_dir.mkdir(parents=True, exist_ok=True)
    for name, payload in (
        ("production.glb", preview_result.glb_bytes),
        ("production.stl", stl_bytes),
    ):
        (artifact_dir / name).write_bytes(payload)
    _write_json(artifact_dir / "manifest.preview.json", manifest)
    _write_json(artifact_dir / "parity-report.json", parity)
    _write_json(artifact_dir / "parameters.json", parameters)

    if sync_public:
        for base in (WEB_PRODUCTION / fixture_id,):
            base.mkdir(parents=True, exist_ok=True)
            (base / "production.glb").write_bytes(preview_result.glb_bytes)
            (base / "production.stl").write_bytes(stl_bytes)
            _write_json(base / "manifest.preview.json", manifest)
            _write_json(base / "parity-report.json", parity)
            _write_json(base / "parameters.json", parameters)

        compare_dir = WEB_COMPARE / fixture_id
        compare_dir.mkdir(parents=True, exist_ok=True)
        (compare_dir / "production-static.glb").write_bytes(preview_result.glb_bytes)
        (compare_dir / "production.stl").write_bytes(stl_bytes)
        _write_json(compare_dir / "production-static-manifest.json", manifest)

    bbox_size = parity["production"]["bboxSize"]
    max_bbox = max(bbox_size)
    return {
        "fixtureId": fixture_id,
        "label": case.get("label", fixture_id),
        "sourceSvg": parameters["sourceSvg"],
        "widthMm": width_mm,
        "faceCount": len(summary.mesh.faces),
        "glbSizeBytes": len(preview_result.glb_bytes),
        "stlSizeBytes": len(stl_bytes),
        "meshGenerationMs": mesh_ms,
        "glbExportMs": glb_ms,
        "parityOk": parity["allIdentical"],
        "openingOk": opening["openingOk"],
        "manufacturingApproved": validation["manufacturingValidation"]["status"] == "approved",
        "numericalWarning": validation["numericalQuality"]["status"] == "warning",
        "zeroAreaFaces": validation["numericalQuality"]["zeroAreaFaces"],
        "bboxSize": bbox_size,
        "maxBboxMm": max_bbox,
        "volumeMm3": parity["production"]["volumeMm3"],
        "pipelineVersion": manifest.get("previewGeometry", {}).get("pipelineVersion"),
    }


def main() -> int:
    import argparse
    import config

    parser = argparse.ArgumentParser(description="Export fixtures validation production_mesh_static")
    parser.add_argument(
        "--sync-public",
        action="store_true",
        help="Copie aussi vers apps/web/public/preview/ (pages dev /preview/...)",
    )
    args = parser.parse_args()

    print(f"PREVIEW_PIPELINE_MODE = {config.PREVIEW_PIPELINE_MODE}")
    print(f"Artifacts root        = {ARTIFACTS_OUT.parent}")
    if args.sync_public:
        print("Sync public           = oui (dev-production + dev-compare)")
    results = []
    for case in FIXTURES + SCALE_FIXTURES:
        label = case.get("label", case["id"])
        print(f"\n--- {case['id']} ({case['width_mm']} mm) — {label} ---")
        row = export_fixture(case, sync_public=args.sync_public)
        results.append(row)
        print(
            f"  faces={row['faceCount']} glb={row['glbSizeBytes']:,}B "
            f"parity={row['parityOk']} opening={row['openingOk']}"
        )

    summary = {
        "exportedAt": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "pipelineMode": config.PREVIEW_PIPELINE_MODE,
        "fixtures": results,
    }
    out = ARTIFACTS_OUT / "export-summary.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    _write_json(out, summary)
    if args.sync_public:
        _write_json(WEB_PRODUCTION / "fixtures-index.json", summary)
    print(f"\nIndex: {out}")
    return 0 if all(r["parityOk"] for r in results) else 2


if __name__ == "__main__":
    raise SystemExit(main())
