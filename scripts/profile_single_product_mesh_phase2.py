#!/usr/bin/env python3
"""Phase 2 — profilage single_product_mesh vs legacy vs single_source."""

from __future__ import annotations

import json
import sys
import time
from html import escape
from pathlib import Path

import trimesh

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from core.artifacts_paths import artifacts_subdir

OUTPUT = ROOT / "docs" / "product" / "single-mesh-source-validation"
DEV_COMPARE_OUT = artifacts_subdir("dev-compare")

CASES = [
    ("test-star", ROOT / "fixtures" / "test-star.svg", 80.0, "Référence étoile"),
    ("coeur", ROOT / "examples" / "coeur.svg", 70.0, "Forme courbe"),
    ("rib-visible", ROOT / "fixtures" / "test-star.svg", 120.0, "Grand cutter 2 nervures"),
]


def _profile_product_mesh_build(summary, params, frame_origin) -> dict:
    from preview_asset import (
        build_functional_band_descriptor,
        build_preview_asset_from_product,
        build_single_product_mesh_regions,
    )

    semantic = summary.info.semantic_regions
    steps: list[dict] = []

    t0 = time.perf_counter()
    regions = build_single_product_mesh_regions(summary.mesh, frame_origin)
    steps.append(
        {
            "step": "translate_product",
            "ms": round((time.perf_counter() - t0) * 1000, 2),
            "faces": len(regions["product"].faces),
        }
    )

    t0 = time.perf_counter()
    band = build_functional_band_descriptor(semantic, params, frame_origin)
    steps.append(
        {
            "step": "functional_band_descriptor",
            "ms": round((time.perf_counter() - t0) * 1000, 2),
            "faces": 0,
        }
    )

    t0 = time.perf_counter()
    result = build_preview_asset_from_product(
        regions["product"],
        frame_origin,
        "cutter",
        fixture_id="profile",
        model_url="/preview/profile.glb",
        functional_band=band,
        preview_geometry={
            "source": "production_mesh",
            "pipelineVersion": "single_product_mesh_v2",
            "regionStrategy": "shader",
            "faceCount": len(regions["product"].faces),
        },
        enforce_face_budget=False,
    )
    export_ms = (time.perf_counter() - t0) * 1000
    steps.append(
        {
            "step": "build_scene_and_export_glb",
            "ms": round(export_ms, 2),
            "faces": len(result.preview_mesh.faces),
        }
    )

    prep_ms = sum(s["ms"] for s in steps if s["step"] != "build_scene_and_export_glb")
    return {
        "steps": steps,
        "prepMs": round(prep_ms, 1),
        "exportMs": round(export_ms, 1),
        "totalMs": round(prep_ms + export_ms, 1),
        "faceCount": len(result.preview_mesh.faces),
        "glbBytes": len(result.glb_bytes),
        "result": result,
    }


def main() -> int:
    from cutter_engine import mesh_to_stl_bytes
    from order_system import generate_preview_tool
    from presets import build_cutter_preset
    from preview_asset import (
        build_hero_presentation_regions,
        build_preview_asset_from_regions,
        build_single_mesh_source_regions,
    )
    from svg_utils import load_scaled_polygons_from_bytes

    reports = []
    for name, svg_path, width_mm, description in CASES:
        if not svg_path.is_file():
            continue
        params = build_cutter_preset("Standard", "Renforcée", fine_details=True)
        t0 = time.perf_counter()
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
        mesh_ms = (time.perf_counter() - t0) * 1000
        frame_origin = tuple(float(v) for v in summary.info.cutting_frame_origin)
        main = load_scaled_polygons_from_bytes(svg_path.read_bytes(), width_mm, "cutter")[0]
        semantic = summary.info.semantic_regions

        t1 = time.perf_counter()
        legacy_regions = build_hero_presentation_regions(
            summary.mesh, main, params, frame_origin
        )
        legacy_prep_ms = (time.perf_counter() - t1) * 1000

        t2 = time.perf_counter()
        single_regions = build_single_mesh_source_regions(
            summary.mesh, semantic, params, frame_origin
        )
        single_prep_ms = (time.perf_counter() - t2) * 1000

        product_profile = _profile_product_mesh_build(summary, params, frame_origin)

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
            enforce_face_budget=False,
        )
        single_glb_ms = (time.perf_counter() - t4) * 1000

        out_dir = DEV_COMPARE_OUT / name
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "production.stl").write_bytes(mesh_to_stl_bytes(summary.mesh))
        (out_dir / "legacy-preview.glb").write_bytes(legacy_result.glb_bytes)
        (out_dir / "single-source-preview.glb").write_bytes(single_result.glb_bytes)
        (out_dir / "single-product-preview.glb").write_bytes(
            product_profile["result"].glb_bytes
        )

        reports.append(
            {
                "name": name,
                "description": description,
                "widthMm": width_mm,
                "timingMs": {
                    "meshGeneration": round(mesh_ms, 1),
                    "legacyRegionPrep": round(legacy_prep_ms, 1),
                    "legacyGlbExport": round(legacy_glb_ms, 1),
                    "singleSourceRegionPrep": round(single_prep_ms, 1),
                    "singleGlbExport": round(single_glb_ms, 1),
                    "singleProductPrep": product_profile["prepMs"],
                    "singleProductExport": product_profile["exportMs"],
                    "singleProductTotal": product_profile["totalMs"],
                },
                "singleProductProfileSteps": product_profile["steps"],
                "glbBytes": {
                    "legacy": len(legacy_result.glb_bytes),
                    "singleSource": len(single_result.glb_bytes),
                    "singleProduct": product_profile["glbBytes"],
                },
                "productionFaces": len(summary.mesh.faces),
            }
        )

    report_path = OUTPUT / "phase-2-report.json"
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(
        json.dumps({"phase": "2", "cases": reports}, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    html_sections = []
    for case in reports:
        html_sections.append(
            f"<article><h2>{escape(case['name'])}</h2>"
            f"<p>{escape(case['description'])}</p>"
            f"<ul>"
            f"<li>Mesh gen: {case['timingMs']['meshGeneration']} ms</li>"
            f"<li>Legacy prep: {case['timingMs']['legacyRegionPrep']} ms</li>"
            f"<li>Single source prep: {case['timingMs']['singleSourceRegionPrep']} ms</li>"
            f"<li><strong>Single product prep: {case['timingMs']['singleProductPrep']} ms</strong></li>"
            f"<li>GLB single product: {case['glbBytes']['singleProduct']:,} o</li>"
            f"</ul></article>"
        )
    (OUTPUT / "phase-2-report.html").write_text(
        "<!DOCTYPE html><html><head><meta charset='utf-8'>"
        "<title>Phase 2 — Single Product Mesh</title></head><body>"
        "<h1>Hero Runtime Phase 2</h1>"
        + "".join(html_sections)
        + "</body></html>",
        encoding="utf-8",
    )
    print(json.dumps(reports, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
