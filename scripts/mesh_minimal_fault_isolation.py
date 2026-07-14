#!/usr/bin/env python3
"""Isolation minimale — quelle opération introduit les défauts mesh."""

from __future__ import annotations

import json
import sys
from dataclasses import replace
from pathlib import Path

import trimesh

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from core.mesh_external_validation import analyze_external_mesh
from cutter_engine import (
    apply_contour_fidelity_to_shapes,
    build_handle,
    build_ribs,
    build_wall,
    concatenate_meshes,
    is_viable_cutter_shape,
    load_polygons,
    mesh_to_stl_bytes,
    scale_shapes_to_max_dimension,
    union_meshes,
)
from presets import build_cutter_preset

from core.artifacts_paths import artifacts_subdir

FIXTURE = ROOT / "fixtures" / "test-star.svg"
OUT = artifacts_subdir("mesh-minimal-fault-isolation")


def _legacy_params():
    base = build_cutter_preset("Standard", "Renforcée", fine_details=True)
    return replace(
        base,
        handle_top_chamfer_mm=0.0,
        handle_transition_chamfer_mm=0.0,
    )


def _shapes(params):
    main, islands = load_polygons(str(FIXTURE), params)
    main, islands, _ = scale_shapes_to_max_dimension(main, islands, 80.0)
    islands = [i for i in islands if is_viable_cutter_shape(i, params) or i.area > 0]
    return apply_contour_fidelity_to_shapes(main, islands, params, "inside")


def _export(name: str, mesh: trimesh.Trimesh) -> dict:
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"{name}.stl"
    path.write_bytes(mesh_to_stl_bytes(mesh))
    report = analyze_external_mesh(mesh)
    report["stlPath"] = str(path.relative_to(ROOT))
    return report


def main() -> int:
    params = _legacy_params()
    main_shape, islands = _shapes(params)

    wall = build_wall(main_shape, params)
    handle = build_handle(main_shape, params)
    ribs, _, _, _ = build_ribs(main_shape, params, islands)

    cases: dict[str, trimesh.Trimesh] = {
        "01_wall_only": wall,
        "02_handle_only": handle,
        "03_wall_plus_handle_concat": concatenate_meshes([wall.copy(), handle.copy()]),
        "04_wall_plus_handle_union": union_meshes([wall.copy(), handle.copy()]),
    }
    if ribs:
        cases["05_wall_plus_one_rib_concat"] = concatenate_meshes(
            [wall.copy(), ribs[0].copy()]
        )
        cases["06_wall_plus_one_rib_union"] = union_meshes([wall.copy(), ribs[0].copy()])
        cases["07_wall_handle_one_rib_union"] = union_meshes(
            [wall.copy(), handle.copy(), ribs[0].copy()]
        )

    reports = {name: _export(name, mesh) for name, mesh in cases.items()}
    first_bad = next((k for k, r in reports.items() if not r["slicerReady"]), None)

    payload = {
        "cases": reports,
        "firstFaultyCase": first_bad,
    }
    (OUT / "isolation-report.json").write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(payload, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
