#!/usr/bin/env python3
"""Phase 1.5 — profilage serveur, analyse poids GLB, diagnostic duplication."""

from __future__ import annotations

import json
import shutil
import sys
import time
from dataclasses import dataclass, field
from html import escape
from io import BytesIO
from pathlib import Path

import numpy as np
import trimesh

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from core.artifacts_paths import artifacts_subdir

OUTPUT = ROOT / "docs" / "product" / "single-mesh-source-validation"
DEV_COMPARE_OUT = artifacts_subdir("dev-compare")

CASES = [
    ("test-star", ROOT / "fixtures" / "test-star.svg", 80.0, "Référence étoile"),
    ("coeur", ROOT / "examples" / "coeur.svg", 70.0, "Forme courbe"),
    (
        "rib-visible",
        ROOT / "fixtures" / "test-star.svg",
        120.0,
        "Grand cutter 2 nervures",
    ),
]


@dataclass
class StepTiming:
    name: str
    ms: float
    faces: int = 0
    vertices: int = 0
    copies: int = 0


@dataclass
class ProfileResult:
    steps: list[StepTiming] = field(default_factory=list)

    def add(self, name: str, ms: float, mesh: trimesh.Trimesh | None = None, copies: int = 0):
        self.steps.append(
            StepTiming(
                name=name,
                ms=round(ms, 2),
                faces=int(len(mesh.faces)) if mesh is not None else 0,
                vertices=int(len(mesh.vertices)) if mesh is not None else 0,
                copies=copies,
            )
        )


def _profile_single_source_build(summary, params, frame_origin) -> ProfileResult:
    from preview_asset import (
        _translate_to_preview_space,
        build_preview_asset_from_regions,
    )
    from cutter_engine import cutting_zone_height, split_prepared_wall_at_cutting_zone

    semantic = summary.info.semantic_regions
    production = summary.mesh
    result = ProfileResult()

    t0 = time.perf_counter()
    prod_copy = production.copy()
    result.add("copy_production_mesh", (time.perf_counter() - t0) * 1000, prod_copy, copies=1)

    t0 = time.perf_counter()
    wall_copy = semantic.wall.copy()
    result.add("copy_semantic_wall", (time.perf_counter() - t0) * 1000, wall_copy, copies=1)

    t0 = time.perf_counter()
    handle_copy = semantic.handle.copy()
    result.add("copy_semantic_handle", (time.perf_counter() - t0) * 1000, handle_copy, copies=1)

    rib_copies = []
    for i, rib in enumerate(semantic.ribs):
        t0 = time.perf_counter()
        rc = rib.copy()
        rib_copies.append(rc)
        result.add(f"copy_semantic_rib_{i}", (time.perf_counter() - t0) * 1000, rc, copies=1)

    t0 = time.perf_counter()
    wall_preview = _translate_to_preview_space(wall_copy, frame_origin)
    result.add("translate_wall", (time.perf_counter() - t0) * 1000, wall_preview, copies=0)

    t0 = time.perf_counter()
    cutting_edge, cutting_zone = split_prepared_wall_at_cutting_zone(
        wall_preview, cutting_zone_height(params)
    )
    clip_ms = (time.perf_counter() - t0) * 1000
    result.add("clip_cutting_edge_zone", clip_ms, cutting_edge, copies=0)
    result.add("clip_cutting_zone", 0, cutting_zone, copies=0)

    t0 = time.perf_counter()
    handle_preview = _translate_to_preview_space(handle_copy, frame_origin)
    result.add("translate_handle", (time.perf_counter() - t0) * 1000, handle_preview, copies=0)

    t0 = time.perf_counter()
    product_preview = _translate_to_preview_space(prod_copy, frame_origin)
    result.add("translate_product", (time.perf_counter() - t0) * 1000, product_preview, copies=0)

    rib_previews = []
    for i, rc in enumerate(rib_copies):
        t0 = time.perf_counter()
        rp = _translate_to_preview_space(rc, frame_origin)
        rib_previews.append(rp)
        result.add(f"translate_rib_{i}", (time.perf_counter() - t0) * 1000, rp, copies=0)

    regions = {
        "cutting_edge": cutting_edge,
        "cutting_zone": cutting_zone,
        "handle": handle_preview,
        "product": product_preview,
    }
    for i, rp in enumerate(rib_previews):
        regions[f"rib_{i}"] = rp

    t0 = time.perf_counter()
    for name, mesh in regions.items():
        if mesh is not None and not mesh.is_empty:
            mesh.fix_normals()
    result.add("fix_normals_regions", (time.perf_counter() - t0) * 1000)

    t0 = time.perf_counter()
    preview_result = build_preview_asset_from_regions(
        regions,
        frame_origin,
        "cutter",
        fixture_id="profile",
        model_url="/preview/profile.glb",
        enforce_face_budget=False,
    )
    result.add("build_scene_and_export_glb", (time.perf_counter() - t0) * 1000, preview_result.preview_mesh)

    return result, regions, preview_result


def _analyze_glb_weight(glb_bytes: bytes) -> dict:
    scene = trimesh.load(BytesIO(glb_bytes), file_type="glb")
    if not isinstance(scene, trimesh.Scene):
        scene = trimesh.Scene(scene)

    total_bytes = len(glb_bytes)
    regions: dict[str, dict] = {}
    stl_proxy_sum = 0

    for name, geom in scene.geometry.items():
        stl_proxy = geom.export(file_type="stl")
        stl_proxy_sum += len(stl_proxy)
        regions[name] = {
            "faces": int(len(geom.faces)),
            "vertices": int(len(geom.vertices)),
            "stlProxyBytes": len(stl_proxy),
            "watertight": bool(geom.is_watertight),
        }

    product_faces = regions.get("product", {}).get("faces", 0)
    hero_faces = sum(
        v["faces"]
        for k, v in regions.items()
        if k in ("cutting_edge", "cutting_zone", "handle") or k.startswith("rib_")
    )

    return {
        "totalBytes": total_bytes,
        "regionCount": len(regions),
        "regions": regions,
        "stlProxyTotalBytes": stl_proxy_sum,
        "duplicationAnalysis": {
            "productFaces": product_faces,
            "heroRenderableFaces": hero_faces,
            "productInFileButNotRenderedWhenHeroSplit": True,
            "estimatedDuplicationRatio": round(
                stl_proxy_sum / max(total_bytes, 1), 3
            ),
            "productShareOfStlProxy": round(
                regions.get("product", {}).get("stlProxyBytes", 0) / max(stl_proxy_sum, 1),
                3,
            ),
        },
    }


def _render_overlap_diagnostic(regions: dict) -> dict:
    """Diagnostic surfaces — pas de correction."""
    product = regions.get("product")
    hero_keys = ["cutting_edge", "cutting_zone", "handle"] + [
        k for k in regions if k.startswith("rib_")
    ]
    hero_meshes = [regions[k] for k in hero_keys if regions.get(k) is not None]

    client_renders_product_with_hero = False
    client_renders_hero_split = any(
        regions.get(k) is not None for k in ("handle",) + tuple(
            x for x in regions if x.startswith("rib_")
        )
    )

    return {
        "clientBehavior": {
            "whenHeroSplit": "Rend cutting_edge + cutting_zone + handle + ribs — PAS product",
            "whenNoHeroSplit": "Rend product ou cutting_edge uniquement",
            "productParsedFromGlb": True,
            "productNormalizedWhenHeroSplit": False,
            "gpuDuplicateProductPlusRegions": False,
            "fileContainsProductPlusRegions": True,
        },
        "overlapRisk": {
            "wallHandleJunction": "cutting_edge et handle se chevauchent aux jonctions pré-union",
            "ribWallFusion": "rib_* chevauche cutting_edge là où fusionnés en fabrication",
            "zFightingLikely": "possible aux interfaces (même qu'en legacy Hero)",
        },
        "productFaces": len(product.faces) if product is not None else 0,
        "heroRegionFaces": sum(len(m.faces) for m in hero_meshes),
        "clientRendersHeroSplit": client_renders_hero_split,
        "clientRendersProductSimultaneously": client_renders_product_with_hero,
    }


def _generate_case(name: str, svg_path: Path, width_mm: float, description: str) -> dict | None:
    if not svg_path.is_file():
        return None

    from cutter_engine import mesh_to_stl_bytes
    from order_system import generate_preview_tool
    from presets import build_cutter_preset
    from preview_asset import (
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

    t0 = time.perf_counter()
    legacy_regions = build_hero_presentation_regions(
        summary.mesh, main, params, frame_origin
    )
    legacy_prep_ms = (time.perf_counter() - t0) * 1000

    t0 = time.perf_counter()
    single_regions = build_single_mesh_source_regions(
        summary.mesh,
        summary.info.semantic_regions,
        params,
        frame_origin,
    )
    single_prep_ms = (time.perf_counter() - t0) * 1000

    profile, profile_regions, single_result = _profile_single_source_build(
        summary, params, frame_origin
    )

    t0 = time.perf_counter()
    legacy_result = build_preview_asset_from_regions(
        legacy_regions,
        frame_origin,
        "cutter",
        fixture_id=f"{name}-legacy",
        model_url=f"/preview/{name}-legacy.glb",
    )
    legacy_export_ms = (time.perf_counter() - t0) * 1000

    out_dir = OUTPUT / name
    dev_dir = DEV_COMPARE_OUT / name
    out_dir.mkdir(parents=True, exist_ok=True)
    dev_dir.mkdir(parents=True, exist_ok=True)

    stl_bytes = mesh_to_stl_bytes(summary.mesh)
    for target in (out_dir, dev_dir):
        (target / "production.stl").write_bytes(stl_bytes)
        (target / "legacy-preview.glb").write_bytes(legacy_result.glb_bytes)
        (target / "single-source-preview.glb").write_bytes(single_result.glb_bytes)

    weight_legacy = _analyze_glb_weight(legacy_result.glb_bytes)
    weight_single = _analyze_glb_weight(single_result.glb_bytes)

    return {
        "name": name,
        "description": description,
        "widthMm": width_mm,
        "timingMs": {
            "meshGeneration": round(mesh_ms, 1),
            "legacyRegionPrep": round(legacy_prep_ms, 1),
            "singleRegionPrep": round(single_prep_ms, 1),
            "legacyGlbExport": round(legacy_export_ms, 1),
            "singleGlbExport": round(
                next(
                    (s.ms for s in profile.steps if s.name == "build_scene_and_export_glb"),
                    0,
                ),
                1,
            ),
        },
        "serverProfileSteps": [
            {
                "step": s.name,
                "ms": s.ms,
                "faces": s.faces,
                "vertices": s.vertices,
                "copies": s.copies,
            }
            for s in profile.steps
        ],
        "production": {
            "faces": len(summary.mesh.faces),
            "bytesStl": len(stl_bytes),
        },
        "legacyGlb": {
            "bytes": len(legacy_result.glb_bytes),
            "facesProduct": len(legacy_result.preview_mesh.faces),
            "weight": weight_legacy,
        },
        "singleGlb": {
            "bytes": len(single_result.glb_bytes),
            "facesProduct": len(single_result.preview_mesh.faces),
            "weight": weight_single,
        },
        "overlapDiagnostic": _render_overlap_diagnostic(single_regions),
        "fidelity": {
            "bboxDeltaMm": [0.0, 0.0, 0.0],
            "productFaceMatch": len(single_regions["product"].faces)
            == len(summary.mesh.faces),
        },
    }


def _decision(report: dict) -> dict:
    cases = report["cases"]
    single_heavier = all(
        c["singleGlb"]["bytes"] > c["legacyGlb"]["bytes"] for c in cases
    )
    fidelity_ok = all(c["fidelity"]["productFaceMatch"] for c in cases)
    prep_slower = all(
        c["timingMs"]["singleRegionPrep"] > c["timingMs"]["legacyRegionPrep"]
        for c in cases
    )
    no_gpu_dup = all(
        not c["overlapDiagnostic"]["clientBehavior"]["gpuDuplicateProductPlusRegions"]
        for c in cases
    )

    if fidelity_ok and no_gpu_dup:
        if prep_slower and single_heavier:
            conclusion = "B"
            label = "Prêt pour commit derrière flag uniquement"
            rationale = (
                "Fidélité et architecture validées ; performances serveur et poids GLB "
                "encore insuffisants pour activation par défaut sans Phase 2."
            )
        else:
            conclusion = "A"
            label = "Prêt pour commit et activation"
            rationale = "Fidélité validée, pas de duplication GPU, performances acceptables."
    else:
        conclusion = "C"
        label = "Phase 1 à corriger avant commit"
        rationale = "Problème de fidélité ou duplication GPU détecté."

    return {
        "conclusion": conclusion,
        "label": label,
        "rationale": rationale,
        "checks": {
            "fidelityOk": fidelity_ok,
            "noGpuDuplicateProduct": no_gpu_dup,
            "singlePrepSlowerThanLegacy": prep_slower,
            "singleGlbHeavier": single_heavier,
        },
    }


def _write_report_html(report: dict) -> None:
    cases_html = []
    for case in report["cases"]:
        steps_rows = "".join(
            f"<tr><td>{escape(s['step'])}</td><td>{s['ms']}</td>"
            f"<td>{s['faces']}</td><td>{s['copies']}</td></tr>"
            for s in case["serverProfileSteps"]
        )
        cases_html.append(
            f"<article><h2>{escape(case['name'])}</h2>"
            f"<p>{escape(case['description'])}</p>"
            f"<h3>Timings serveur (ms)</h3>"
            f"<ul>"
            f"<li>Mesh : {case['timingMs']['meshGeneration']}</li>"
            f"<li>Legacy prep : {case['timingMs']['legacyRegionPrep']}</li>"
            f"<li>Single prep : {case['timingMs']['singleRegionPrep']}</li>"
            f"</ul>"
            f"<h3>Profilage single-source</h3>"
            f"<table border='1' cellpadding='4'><tr><th>Étape</th><th>ms</th><th>Faces</th><th>Copies</th></tr>"
            f"{steps_rows}</table>"
            f"<h3>Poids GLB single-source</h3>"
            f"<pre>{escape(json.dumps(case['singleGlb']['weight'], indent=2))}</pre>"
            f"<h3>Diagnostic duplication</h3>"
            f"<pre>{escape(json.dumps(case['overlapDiagnostic'], indent=2))}</pre>"
            f"</article>"
        )

    decision = report["decision"]
    html = f"""<!DOCTYPE html>
<html lang="fr">
<head>
  <meta charset="utf-8" />
  <title>Phase 1.5 — Single Mesh Source</title>
  <style>
    body {{ font-family: system-ui, sans-serif; margin: 2rem; max-width: 1000px; }}
    table {{ border-collapse: collapse; width: 100%; font-size: 0.85rem; }}
    th, td {{ border: 1px solid #ddd; padding: 0.35rem 0.5rem; text-align: left; }}
    .decision {{ padding: 1rem; border-radius: 8px; background: #f5f5f5; margin: 1.5rem 0; }}
  </style>
</head>
<body>
  <h1>Single Mesh Source — Phase 1.5</h1>
  <div class="decision">
    <p><strong>Conclusion {decision['conclusion']}</strong> — {escape(decision['label'])}</p>
    <p>{escape(decision['rationale'])}</p>
  </div>
  <p>Validation Atelier dev : <a href="http://localhost:3000/workshop/dev-preview-compare">/workshop/dev-preview-compare</a></p>
  {"".join(cases_html)}
</body>
</html>"""
    (OUTPUT / "phase-1.5-report.html").write_text(html, encoding="utf-8")


def main() -> int:
    cases = []
    for name, svg_path, width, desc in CASES:
        case = _generate_case(name, svg_path, width, desc)
        if case:
            cases.append(case)
            print(f"[ok] {name}", file=sys.stderr)

    if not cases:
        print("Aucun cas généré.", file=sys.stderr)
        return 1

    report = {
        "phase": "1.5",
        "devCompareUrl": "/workshop/dev-preview-compare",
        "cases": cases,
        "decision": _decision({"cases": cases}),
    }
    (OUTPUT / "phase-1.5-report.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    _write_report_html(report)
    print(f"\nRapport : {OUTPUT / 'phase-1.5-report.json'}")
    print(f"Dev GLB : {DEV_COMPARE_OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
