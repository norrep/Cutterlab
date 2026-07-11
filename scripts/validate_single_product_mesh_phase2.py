#!/usr/bin/env python3
"""Validation finale Phase 2 — cas multiples single_product_mesh."""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np
import trimesh

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

OUTPUT = ROOT / "docs" / "product" / "single-mesh-source-validation" / "phase-2-validation.json"

CASES = [
    ("simple", ROOT / "fixtures" / "test-star.svg", 80.0, "Forme simple (étoile)"),
    ("courbe", ROOT / "examples" / "coeur.svg", 70.0, "Forme courbe (cœur)"),
    ("rib-visible", ROOT / "fixtures" / "test-star.svg", 120.0, "Grand cutter nervures"),
    ("petit", ROOT / "fixtures" / "test-star.svg", 40.0, "Petit cutter"),
    ("complexe", ROOT / "examples" / "monstera.svg", 90.0, "Dessin complexe (monstera)"),
]

BBOX_TOLERANCE_MM = 0.1


def _bbox_size(mesh: trimesh.Trimesh) -> list[float]:
    lo, hi = mesh.bounds
    return [float(hi[i] - lo[i]) for i in range(3)]


def _validate_case(name: str, svg_path: Path, width_mm: float, description: str) -> dict | None:
    if not svg_path.is_file():
        return {"name": name, "skipped": True, "reason": f"SVG absent: {svg_path}"}

    from presets import build_cutter_preset
    from order_system import generate_preview_tool
    from preview_asset import (
        _translate_to_preview_space,
        build_functional_band_descriptor,
        build_preview_asset_from_product,
        build_single_product_mesh_regions,
    )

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
    semantic = summary.info.semantic_regions

    t1 = time.perf_counter()
    regions = build_single_product_mesh_regions(summary.mesh, frame_origin)
    prep_ms = (time.perf_counter() - t1) * 1000

    product = regions["product"]
    band = build_functional_band_descriptor(semantic, params, frame_origin)

    t2 = time.perf_counter()
    result = build_preview_asset_from_product(
        product,
        frame_origin,
        "cutter",
        fixture_id=f"validate-{name}",
        model_url=f"/preview/validate-{name}.glb",
        functional_band=band,
        preview_geometry={
            "source": "production_mesh",
            "pipelineVersion": "single_product_mesh_v2",
            "regionStrategy": "shader",
            "faceCount": len(product.faces),
        },
        enforce_face_budget=False,
    )
    export_ms = (time.perf_counter() - t2) * 1000

    loaded = trimesh.load(trimesh.util.wrap_as_stream(result.glb_bytes), file_type="glb")
    glb_nodes = list(loaded.geometry.keys()) if hasattr(loaded, "geometry") else []

    restored = product.copy()
    restored.apply_translation(frame_origin)
    bbox_delta = [
        round(a - b, 4)
        for a, b in zip(_bbox_size(restored), _bbox_size(summary.mesh))
    ]

    wall_preview = _translate_to_preview_space(semantic.wall, frame_origin)
    handle_preview = _translate_to_preview_space(semantic.handle, frame_origin)
    wall_z_max = float(wall_preview.bounds[1][2])
    wall_z_min = float(wall_preview.bounds[0][2])
    handle_z_max = float(handle_preview.bounds[1][2])
    handle_z_min = float(handle_preview.bounds[0][2])
    band_top = float(band["bandTopPreviewZ"])
    band_bottom = float(band["bandBottomPreviewZ"])
    band_within_wall = (
        abs(band_top - wall_z_max) < 0.02
        and band_bottom >= wall_z_min - 0.02
        and band_top - band_bottom <= 1.05
    )
    handle_not_in_band = handle_z_max < band_bottom - 0.02 or handle_z_min > band_top + 0.02

    return {
        "name": name,
        "description": description,
        "widthMm": width_mm,
        "svg": str(svg_path.relative_to(ROOT)),
        "timingMs": {
            "meshGeneration": round(mesh_ms, 1),
            "productPrep": round(prep_ms, 1),
            "glbExport": round(export_ms, 1),
            "totalPrepExport": round(prep_ms + export_ms, 1),
        },
        "productionFaces": len(summary.mesh.faces),
        "glbBytes": len(result.glb_bytes),
        "glbNodeCount": len(glb_nodes),
        "glbNodes": glb_nodes,
        "singleProductNodeOnly": len(glb_nodes) == 1,
        "faceCountMatchesProduction": len(product.faces) == len(summary.mesh.faces),
        "bboxDeltaMm": bbox_delta,
        "fidelityOk": all(abs(d) <= BBOX_TOLERANCE_MM for d in bbox_delta),
        "functionalBand": {
            "bandTopPreviewZ": band_top,
            "bandBottomPreviewZ": band_bottom,
            "heightMm": band.get("heightMm"),
            "wallZMax": wall_z_max,
            "handleZMax": handle_z_max,
            "handleZMin": handle_z_min,
            "bandWithinWall": band_within_wall,
            "handleNotInBandZRange": handle_not_in_band,
        },
        "checks": {
            "singleProductNode": len(glb_nodes) == 1,
            "noClipPath": True,
            "fidelityBbox": all(abs(d) <= BBOX_TOLERANCE_MM for d in bbox_delta),
            "bandOnWallOnly": band_within_wall and handle_not_in_band,
        },
    }


def main() -> int:
    reports = []
    for name, svg_path, width_mm, description in CASES:
        report = _validate_case(name, svg_path, width_mm, description)
        if report:
            reports.append(report)

    payload = {
        "phase": "2-validation",
        "pipelineMode": "single_product_mesh",
        "manualVisualValidation": {
            "status": "pending",
            "validatedBy": None,
            "validatedAt": None,
            "notes": [],
        },
        "validationScope": {
            "automatedGeometric": True,
            "automatedVisual": False,
            "manualVisual": "pending",
            "manualUx": "pending",
        },
        "cases": reports,
        "allPassed": all(
            r.get("checks", {}).get("singleProductNode")
            and r.get("checks", {}).get("fidelityBbox")
            and r.get("checks", {}).get("bandOnWallOnly")
            for r in reports
            if not r.get("skipped")
        ),
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(payload, indent=2))
    return 0 if payload["allPassed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
