#!/usr/bin/env python3
"""Audit Single Mesh Source — mesures STL vs GLB sans modifier le code."""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from core.artifacts_paths import artifacts_subdir
from core.engineering_intelligence.cutter_engineering_resolver import resolve_cutter_engineering
from cutter_engine import mesh_to_stl_bytes, prepare_mesh_for_preview
from order_system import generate_preview_tool
from preview_asset import (
    _concat_prepared_product,
    build_hero_presentation_regions,
    build_preview_asset_from_regions,
)
from preview_helpers import _is_preview_rib
from svg_utils import load_scaled_polygons_from_bytes


def mesh_stats(mesh, label: str) -> dict:
    return {
        "label": label,
        "vertices": int(len(mesh.vertices)),
        "faces": int(len(mesh.faces)),
        "watertight": bool(mesh.is_watertight),
        "bounds_min": [float(x) for x in mesh.bounds[0]],
        "bounds_max": [float(x) for x in mesh.bounds[1]],
        "bbox_size": [float(b - a) for a, b in zip(mesh.bounds[0], mesh.bounds[1])],
        "volume": float(mesh.volume) if mesh.is_watertight else None,
        "components": len(mesh.split(only_watertight=False)),
    }


def compare_bounds(a, b) -> dict:
    amin, amax = np.asarray(a.bounds[0]), np.asarray(a.bounds[1])
    bmin, bmax = np.asarray(b.bounds[0]), np.asarray(b.bounds[1])
    return {
        "delta_min_mm": [float(x) for x in (bmin - amin)],
        "delta_max_mm": [float(x) for x in (bmax - amax)],
        "delta_size_mm": [float(x) for x in (bmax - bmin) - (amax - amin)],
    }


def session_glb_stats() -> dict:
    sessions_dir = ROOT / "apps" / "web" / "public" / "preview" / "sessions"
    glb_sizes: list[dict] = []
    for manifest_path in sessions_dir.glob("*/manifest.preview.json"):
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            glb_path = manifest_path.parent / "model.glb"
            if not glb_path.is_file():
                continue
            glb_sizes.append(
                {
                    "session": manifest_path.parent.name[:8],
                    "bytes": glb_path.stat().st_size,
                    "faces": manifest.get("metrics", {}).get("faceCount"),
                }
            )
        except Exception:
            continue
    if not glb_sizes:
        return {"count": 0}
    bytes_list = [g["bytes"] for g in glb_sizes]
    return {
        "count": len(glb_sizes),
        "bytes_min": min(bytes_list),
        "bytes_max": max(bytes_list),
        "bytes_avg": round(sum(bytes_list) / len(bytes_list), 1),
        "bytes_median": int(sorted(bytes_list)[len(bytes_list) // 2]),
        "top5_largest": sorted(glb_sizes, key=lambda x: -x["bytes"])[:5],
    }


def main() -> int:
    svg_path = ROOT / "fixtures" / "test-star.svg"
    svg_bytes = svg_path.read_bytes()
    width_mm = 80.0

    resolution = resolve_cutter_engineering(
        material_intent="clay",
        context_id="audit-single-mesh",
        width_mm=width_mm,
        fine_details=True,
    )
    params = resolution.cutter_params

    t_mesh = time.perf_counter()
    summary = generate_preview_tool(
        product_type="cutter",
        svg_bytes=svg_bytes,
        params=params,
        width_mm=width_mm,
        fine_details=True,
        source_type="svg",
        file_name="test-star.svg",
        contour_fidelity="inside",
        workshop_fast=True,
    )
    mesh_ms = (time.perf_counter() - t_mesh) * 1000

    t_stl = time.perf_counter()
    stl_bytes = mesh_to_stl_bytes(summary.mesh)
    stl_ms = (time.perf_counter() - t_stl) * 1000

    frame_origin = tuple(float(v) for v in summary.info.cutting_frame_origin)
    polygons = load_scaled_polygons_from_bytes(svg_bytes, width_mm, "cutter")
    main = polygons[0]

    t_regions = time.perf_counter()
    regions = build_hero_presentation_regions(summary.mesh, main, params, frame_origin)
    regions_ms = (time.perf_counter() - t_regions) * 1000

    t_glb = time.perf_counter()
    preview_result = build_preview_asset_from_regions(
        regions,
        frame_origin,
        "cutter",
        fixture_id="audit-sample",
        model_url="/preview/audit-sample.glb",
    )
    glb_ms = (time.perf_counter() - t_glb) * 1000

    product_mesh = _concat_prepared_product({k: v for k, v in regions.items() if v is not None})
    preview_copy = prepare_mesh_for_preview(summary.mesh.copy(), frame_origin, simplify=False)
    rib_parts = [p for p in preview_copy.split(only_watertight=False) if _is_preview_rib(p)]

    report = {
        "fixture": "test-star.svg 80mm clay inside",
        "timing_ms": {
            "mesh_generation": round(mesh_ms, 1),
            "stl_export": round(stl_ms, 1),
            "hero_regions_rebuild": round(regions_ms, 1),
            "glb_export": round(glb_ms, 1),
            "total_python": round(mesh_ms + stl_ms + regions_ms + glb_ms, 1),
        },
        "stl": {"bytes": len(stl_bytes), **mesh_stats(summary.mesh, "manufacturing")},
        "glb": {
            "bytes": len(preview_result.glb_bytes),
            **mesh_stats(preview_result.preview_mesh, "glb_product"),
        },
        "fidelity": {
            "stl_vs_glb_product_bounds": compare_bounds(summary.mesh, product_mesh),
            "stl_vs_glb_export_bounds": compare_bounds(summary.mesh, preview_result.preview_mesh),
            "volume_delta_mm3": (
                float(product_mesh.volume - summary.mesh.volume)
                if summary.mesh.is_watertight and product_mesh.is_watertight
                else None
            ),
            "rib_count_stl_split": len(rib_parts),
            "rib_count_glb": sum(1 for k in regions if k.startswith("rib_")),
        },
        "glb_regions": {
            k: {"faces": len(v.faces), "vertices": len(v.vertices)}
            for k, v in regions.items()
            if v is not None
        },
        "session_glb_stats": session_glb_stats(),
        "architecture": {
            "shared_generator": True,
            "same_export_object": False,
            "workshop_produces_stl": False,
            "glb_rebuilds_wall_handle": True,
            "glb_extracts_ribs_from_mesh": True,
        },
    }

    out = artifacts_subdir("audits") / "single-mesh-source-audit.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
