#!/usr/bin/env python3
"""Artefacts de comparaison Single Mesh Source Phase 1."""

from __future__ import annotations

import json
import sys
import time
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

OUTPUT = ROOT / "docs" / "product" / "single-mesh-source-validation"
FIXTURES = [
    ("test-star", ROOT / "fixtures" / "test-star.svg", 80.0),
    ("coeur", ROOT / "examples" / "coeur.svg", 70.0),
]


def _bbox_size(mesh) -> list[float]:
    lo, hi = mesh.bounds
    return [float(hi[i] - lo[i]) for i in range(3)]


def _mesh_report(mesh, label: str) -> dict:
    return {
        "label": label,
        "vertices": int(len(mesh.vertices)),
        "faces": int(len(mesh.faces)),
        "watertight": bool(mesh.is_watertight),
        "components": len(mesh.split(only_watertight=False)),
        "bboxSize": _bbox_size(mesh),
        "volume": float(mesh.volume) if mesh.is_watertight else None,
    }


def _generate_fixture(name: str, svg_path: Path, width_mm: float) -> dict | None:
    if not svg_path.is_file():
        return None

    import config
    from cutter_engine import mesh_to_stl_bytes, prepare_mesh_for_preview
    from order_system import generate_preview_tool
    from presets import build_cutter_preset
    from preview_asset import (
        PREVIEW_GEOMETRY_PIPELINE_VERSION,
        build_hero_presentation_regions,
        build_preview_asset_from_regions,
        build_single_mesh_source_regions,
    )
    from svg_utils import load_scaled_polygons_from_bytes

    params = build_cutter_preset("Standard", "Renforcée", fine_details=True)
    svg_bytes = svg_path.read_bytes()

    t0 = time.perf_counter()
    summary = generate_preview_tool(
        product_type="cutter",
        svg_bytes=svg_bytes,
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
    mesh_ms = (time.perf_counter() - t0) * 1000

    frame_origin = tuple(float(v) for v in summary.info.cutting_frame_origin)
    main = load_scaled_polygons_from_bytes(svg_bytes, width_mm, "cutter")[0]
    semantic = summary.info.semantic_regions

    t1 = time.perf_counter()
    legacy_regions = build_hero_presentation_regions(
        summary.mesh, main, params, frame_origin
    )
    legacy_ms = (time.perf_counter() - t1) * 1000

    t2 = time.perf_counter()
    single_regions = build_single_mesh_source_regions(
        summary.mesh, semantic, params, frame_origin
    )
    single_ms = (time.perf_counter() - t2) * 1000

    t3 = time.perf_counter()
    legacy_result = build_preview_asset_from_regions(
        legacy_regions,
        frame_origin,
        "cutter",
        fixture_id=f"{name}-legacy",
        model_url=f"/preview/{name}-legacy.glb",
        enforce_face_budget=True,
    )
    legacy_glb_ms = (time.perf_counter() - t3) * 1000

    t4 = time.perf_counter()
    single_result = build_preview_asset_from_regions(
        single_regions,
        frame_origin,
        "cutter",
        fixture_id=f"{name}-single",
        model_url=f"/preview/{name}-single.glb",
        preview_geometry={
            "source": "production_mesh",
            "pipelineVersion": PREVIEW_GEOMETRY_PIPELINE_VERSION,
            "optimized": False,
            "faceCount": len(single_regions["product"].faces),
        },
        enforce_face_budget=False,
    )
    single_glb_ms = (time.perf_counter() - t4) * 1000

    out_dir = OUTPUT / name
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "production.stl").write_bytes(mesh_to_stl_bytes(summary.mesh))
    (out_dir / "legacy-preview.glb").write_bytes(legacy_result.glb_bytes)
    (out_dir / "single-source-preview.glb").write_bytes(single_result.glb_bytes)

    legacy_rib_faces = max(
        (len(m.faces) for k, m in legacy_regions.items() if k.startswith("rib_") and m),
        default=0,
    )
    single_rib_faces = max(
        (len(m.faces) for k, m in single_regions.items() if k.startswith("rib_") and m),
        default=0,
    )

    product_restored = single_regions["product"].copy()
    product_restored.apply_translation(frame_origin)

    report = {
        "fixture": name,
        "svg": str(svg_path.relative_to(ROOT)),
        "widthMm": width_mm,
        "timingMs": {
            "meshGeneration": round(mesh_ms, 1),
            "legacyRegionRebuild": round(legacy_ms, 1),
            "singleSourceRegionPrep": round(single_ms, 1),
            "legacyGlbExport": round(legacy_glb_ms, 1),
            "singleGlbExport": round(single_glb_ms, 1),
            "legacyTotal": round(mesh_ms + legacy_ms + legacy_glb_ms, 1),
            "singleTotal": round(mesh_ms + single_ms + single_glb_ms, 1),
        },
        "production": _mesh_report(summary.mesh, "production"),
        "legacyGlb": {
            **_mesh_report(legacy_result.preview_mesh, "legacy"),
            "bytes": len(legacy_result.glb_bytes),
        },
        "singleGlb": {
            **_mesh_report(single_result.preview_mesh, "single"),
            "bytes": len(single_result.glb_bytes),
        },
        "fidelity": {
            "bboxSizeDeltaMm": [
                round(a - b, 4)
                for a, b in zip(
                    _bbox_size(product_restored),
                    _bbox_size(summary.mesh),
                )
            ],
            "legacyRibFaces": legacy_rib_faces,
            "singleRibFaces": single_rib_faces,
            "productFaceCountMatchesProduction": len(single_regions["product"].faces)
            == len(summary.mesh.faces),
        },
        "featureFlag": config.PREVIEW_SINGLE_MESH_SOURCE,
    }
    (out_dir / "report.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return report


def _write_index(reports: list[dict]) -> None:
    sections = []
    for report in reports:
        name = report["fixture"]
        sections.append(
            f"<article><h2>{escape(name)}</h2>"
            f"<p>Legacy rebuild : {report['timingMs']['legacyRegionRebuild']} ms régions · "
            f"Single source : {report['timingMs']['singleSourceRegionPrep']} ms régions</p>"
            f"<ul>"
            f"<li>STL : <a href=\"{name}/production.stl\">production.stl</a> "
            f"({report['production']['faces']:,} faces)</li>"
            f"<li>GLB legacy : <a href=\"{name}/legacy-preview.glb\">legacy-preview.glb</a> "
            f"({report['legacyGlb']['bytes']:,} o)</li>"
            f"<li>GLB single source : <a href=\"{name}/single-source-preview.glb\">single-source-preview.glb</a> "
            f"({report['singleGlb']['bytes']:,} o)</li>"
            f"</ul>"
            f"<p>Nervures — legacy : {report['fidelity']['legacyRibFaces']} faces · "
            f"single : {report['fidelity']['singleRibFaces']} faces</p>"
            f"<pre>{escape(json.dumps(report, indent=2, ensure_ascii=False))}</pre></article>"
        )

    html = f"""<!DOCTYPE html>
<html lang="fr">
<head>
  <meta charset="utf-8" />
  <title>Single Mesh Source — validation Phase 1</title>
  <style>
    body {{ font-family: system-ui, sans-serif; margin: 2rem; max-width: 960px; }}
    article {{ margin: 1.5rem 0; padding: 1rem; border: 1px solid #ddd; border-radius: 8px; }}
    pre {{ background: #f6f6f6; padding: 0.75rem; overflow-x: auto; font-size: 0.8rem; }}
  </style>
</head>
<body>
  <h1>Single Mesh Source — Phase 1</h1>
  <p>Comparaison legacy (rebuild Hero) vs single source (provenance fabrication).</p>
  {"".join(sections)}
</body>
</html>
"""
    (OUTPUT / "index.html").write_text(html, encoding="utf-8")


def main() -> int:
    reports: list[dict] = []
    for name, svg_path, width in FIXTURES:
        report = _generate_fixture(name, svg_path, width)
        if report is not None:
            reports.append(report)
            print(json.dumps(report, indent=2))
    if not reports:
        print("Aucun fixture disponible.", file=sys.stderr)
        return 1
    _write_index(reports)
    print(f"\nArtefacts : {OUTPUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
