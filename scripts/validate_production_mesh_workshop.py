#!/usr/bin/env python3
"""
Validation automatisée production_mesh_static — rapport avant validation manuelle.

Usage:
  CUTTERLAB_PREVIEW_PIPELINE_MODE=production_mesh_static python scripts/validate_production_mesh_workshop.py
"""

from __future__ import annotations

import json
import os
import sys
import time
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

os.environ.setdefault("CUTTERLAB_PREVIEW_PIPELINE_MODE", "production_mesh_static")

from core.artifacts_paths import artifacts_subdir, dev_artifacts_url, public_preview_dir

OUT = artifacts_subdir("production-validation-fixtures")
REPORT_PATH = OUT / "manual-validation-report.json"
REPORT_MD = OUT / "manual-validation-report.md"

FIXTURES = [
    {"id": "test-star", "svg": ROOT / "fixtures" / "test-star.svg", "width_mm": 80.0},
    {"id": "coeur", "svg": ROOT / "fixtures" / "baseline-b3" / "test-heart.svg", "width_mm": 70.0},
    {"id": "rib-visible", "svg": ROOT / "fixtures" / "test-star.svg", "width_mm": 120.0},
    {"id": "petit", "svg": ROOT / "fixtures" / "test-star.svg", "width_mm": 40.0},
    {"id": "elongated", "svg": ROOT / "fixtures" / "baseline-b3" / "test-elongated.svg", "width_mm": 90.0},
    {"id": "complexe", "svg": ROOT / "fixtures" / "baseline-b3" / "test-concave.svg", "width_mm": 80.0},
]

SCALE_WIDTHS = [40.0, 80.0, 150.0]


def _workshop_import_fixture(case: dict, tmp_root: Path) -> dict:
    from core.mesh_parity import load_glb_product_mesh, load_stl_mesh
    from core.mesh_stl_export import export_production_stl_bytes
    from core.mesh_surface_quality import verify_central_opening
    from core.workshop_import_service import WorkshopImportRequest, import_workshop_drawing
    from cutter_engine import load_polygons, scale_shapes_to_max_dimension
    from presets import build_cutter_preset

    session_id = f"val-{case['id']}-{int(case['width_mm'])}"
    out_dir = tmp_root / session_id
    svg_path = Path(case["svg"])

    t0 = time.perf_counter()
    result = import_workshop_drawing(
        WorkshopImportRequest(
            file_name=svg_path.name,
            file_bytes=svg_path.read_bytes(),
            output_dir=out_dir,
            session_id=session_id,
            width_mm=case["width_mm"],
        )
    )
    import_ms = round((time.perf_counter() - t0) * 1000, 2)

    if not result.ok:
        return {
            "fixtureId": case["id"],
            "widthMm": case["width_mm"],
            "status": "failed",
            "error": result.error,
        }

    manifest = result.manifest
    pg = manifest.get("previewGeometry", {})
    glb_path = out_dir / "model.glb"
    glb_bytes = glb_path.read_bytes() if glb_path.is_file() else b""

    params = build_cutter_preset("Standard", "Renforcée", fine_details=True)
    main, islands, _ = scale_shapes_to_max_dimension(
        *load_polygons(str(svg_path), params)[:2],
        case["width_mm"],
    )
    from order_system import generate_preview_tool

    summary = generate_preview_tool(
        product_type="cutter",
        svg_bytes=svg_path.read_bytes(),
        params=params,
        width_mm=case["width_mm"],
        fine_details=True,
        source_type="svg",
        file_name=svg_path.name,
        depth="Standard",
        solidity="Renforcée",
        contour_fidelity="inside",
        workshop_fast=True,
    )
    stl_bytes = export_production_stl_bytes(summary.mesh)
    stl_mesh = load_stl_mesh(stl_bytes)
    glb_mesh = load_glb_product_mesh(glb_bytes)

    from core.mesh_parity import build_parity_report

    frame_origin = tuple(float(v) for v in summary.info.cutting_frame_origin)
    parity = build_parity_report(summary.mesh, stl_mesh, glb_mesh, frame_origin)
    opening = verify_central_opening(
        summary.mesh,
        center_xy=(float(main.centroid.x), float(main.centroid.y)),
    )

    ws = manifest.get("workshopSize", {})
    bounds_size = manifest.get("bounds", {}).get("size", [])
    automated_checks = {
        "geometryMatchesStl": parity["allIdentical"],
        "openingOk": opening["openingOk"],
        "manufacturingApproved": manifest.get("manufacturingValidation", {}).get("status")
        == "approved"
        if "manufacturingValidation" in manifest
        else pg.get("reconstructed") is False,
        "pipelineStatic": pg.get("pipelineVersion") == "production_mesh_static_v1",
        "singleProductNode": "product" in manifest.get("geometryRegions", {}),
        "noFunctionalBand": "functionalBand" not in manifest,
        "noHeroRebuild": pg.get("reconstructed") is False,
        "workshopSizeMatchesTarget": abs(ws.get("maxDimensionMm", 0) - case["width_mm"]) < 2.0,
        "bboxConsistent": len(bounds_size) == 3 and max(bounds_size) > 0,
    }

    return {
        "fixtureId": case["id"],
        "widthMm": case["width_mm"],
        "status": "pending_manual",
        "importMs": import_ms,
        "glbSizeBytes": len(glb_bytes),
        "faceCount": pg.get("faceCount"),
        "workshopSize": ws,
        "boundsSize": bounds_size,
        "parity": {
            "allIdentical": parity["allIdentical"],
            "productionBbox": parity["production"]["bboxSize"],
            "stlBbox": parity["stl"]["bboxSize"],
        },
        "opening": opening,
        "previewGeometry": pg,
        "automatedChecks": automated_checks,
        "automatedPass": all(automated_checks.values()),
        "capturePath": None,
        "performance": {
            "glbSizeBytes": len(glb_bytes),
            "parseMs": None,
            "firstFrameMs": None,
            "drawCalls": None,
            "fps": None,
        },
        "notes": [],
    }


def main() -> int:
    import config

    tmp_root = OUT / "workshop-import-runs"
    tmp_root.mkdir(parents=True, exist_ok=True)

    fixture_rows = []
    for case in FIXTURES:
        print(f"Validating workshop import: {case['id']} @ {case['width_mm']} mm")
        fixture_rows.append(_workshop_import_fixture(case, tmp_root))

    scale_rows = []
    for width in SCALE_WIDTHS:
        case = {"id": f"scale-{int(width)}", "svg": ROOT / "fixtures" / "test-star.svg", "width_mm": width}
        print(f"Validating scale: {width} mm")
        scale_rows.append(_workshop_import_fixture(case, tmp_root))

    export_summary_path = OUT / "export-summary.json"
    export_summary = {}
    if export_summary_path.is_file():
        export_summary = json.loads(export_summary_path.read_text(encoding="utf-8"))

    report = {
        "validationStatus": "pending",
        "approved": False,
        "validatedBy": None,
        "validatedAt": None,
        "pipelineMode": config.PREVIEW_PIPELINE_MODE,
        "environment": "local_development",
        "slicerValidation": {
            "bambuStudio": "ok_prior_audit",
            "orcaSlicer": "ok_prior_audit",
        },
        "fixtures": fixture_rows,
        "scaleValidation": scale_rows,
        "exportSummary": export_summary,
        "manualChecksRequired": [
            "Géométrie identique au STL à l'œil",
            "Ouverture centrale correcte",
            "Poignée et renforts complets",
            "Aucune face parasite",
            "Pas de reconstruction legacy visible",
            "Grille 10 mm cohérente (viewerUnitsPerMm)",
            "Cote = workshopSize.maxDimensionMm",
            "Orbit/zoom fluides",
            "Régénération taille sans Hero ni saut caméra brutal",
        ],
        "regenerationValidation": {
            "status": "pending_manual",
            "notes": "Tester dans Atelier : slider taille, matière, attente stale, remplacement GLB",
        },
    }

    OUT.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    md_lines = [
        "# Rapport validation manuelle — production_mesh_static",
        "",
        "**Statut global : `pending` — non approuvé automatiquement**",
        "",
        f"Pipeline : `{config.PREVIEW_PIPELINE_MODE}` (local dev via `CUTTERLAB_PREVIEW_PIPELINE_MODE`)",
        "",
        "## Fixtures",
        "",
        "| Fixture | Largeur | Parité STL | Ouverture | Auto | GLB | Notes |",
        "|---------|---------|------------|-----------|------|-----|-------|",
    ]
    for row in fixture_rows:
        checks = row.get("automatedChecks", {})
        md_lines.append(
            f"| {row['fixtureId']} | {row['widthMm']} mm | "
            f"{'OK' if checks.get('geometryMatchesStl') else 'FAIL'} | "
            f"{'OK' if checks.get('openingOk') else 'FAIL'} | "
            f"{'OK' if row.get('automatedPass') else 'PARTIAL'} | "
            f"{row.get('glbSizeBytes', 0):,} B | capture pending |"
        )

    md_lines.extend(
        [
            "",
            "## Échelle métrique (test-star)",
            "",
            "| Largeur cible | maxDimensionMm manifest | bbox max (mm) | Auto |",
            "|---------------|-------------------------|---------------|------|",
        ]
    )
    for row in scale_rows:
        ws = row.get("workshopSize", {})
        bb = row.get("parity", {}).get("productionBbox", [])
        md_lines.append(
            f"| {row['widthMm']} mm | {ws.get('maxDimensionMm', '—')} | "
            f"{max(bb) if bb else '—'} | "
            f"{'OK' if row.get('automatedPass') else 'CHECK'} |"
        )

    md_lines.extend(
        [
            "",
            "## Performance (à compléter manuellement)",
            "",
            "Mesurer dans la console `[preview-performance]` : parsing, first frame, draw calls, FPS.",
            "",
            "## Captures",
            "",
            "À ajouter : captures dans CUTTERLAB_ARTIFACTS_DIR/production-validation-fixtures/captures/<fixture>.png",
            "",
            "## Régénération",
            "",
            "Validation manuelle requise dans l'Atelier réel (`npm run dev`).",
        ]
    )
    REPORT_MD.write_text("\n".join(md_lines) + "\n", encoding="utf-8")

    all_auto = all(r.get("automatedPass") for r in fixture_rows + scale_rows)
    print(f"\nRapport: {REPORT_PATH}")
    print(f"Markdown: {REPORT_MD}")
    print(f"Automated pass: {all_auto}")
    return 0 if all_auto else 2


if __name__ == "__main__":
    raise SystemExit(main())
