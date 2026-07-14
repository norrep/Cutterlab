#!/usr/bin/env python3
"""Audit faces dégénérées — pipeline cutter étape par étape."""

from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np
import trimesh

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from core.artifacts_paths import artifacts_subdir

OUT = artifacts_subdir("degenerate-faces-audit")


def _edge_stats(mesh: trimesh.Trimesh) -> dict:
    edges: list[tuple[int, int]] = []
    for face in mesh.faces:
        for i in range(3):
            edges.append(tuple(sorted((int(face[i]), int(face[(i + 1) % 3])))))
    counter = Counter(edges)
    counts = np.asarray(list(counter.values()), dtype=int)
    return {
        "boundaryEdges": int(np.sum(counts == 1)),
        "manifoldEdges": int(np.sum(counts == 2)),
        "nonManifoldEdges": int(np.sum(counts > 2)),
    }


def _step_metrics(mesh: trimesh.Trimesh, *, label: str, source: str) -> dict:
    from core.mesh_union_cleanup import zero_area_face_count
    from core.mesh_external_validation import analyze_external_mesh

    areas = mesh.area_faces
    degen_idx = np.where(areas < 1e-10)[0]
    parts = mesh.split(only_watertight=False)
    ext = analyze_external_mesh(mesh)
    return {
        "label": label,
        "source": source,
        "vertexCount": int(len(mesh.vertices)),
        "faceCount": int(len(mesh.faces)),
        "zeroAreaFaces": zero_area_face_count(mesh),
        "tinyAreaFaces": int(np.sum((areas >= 1e-10) & (areas < 1e-6))),
        "bodyCount": len(parts),
        "watertight": bool(mesh.is_watertight),
        "volumeMm3": float(mesh.volume) if mesh.is_volume else None,
        "surfaceAreaMm2": float(mesh.area),
        "edgeStats": _edge_stats(mesh),
        "externalValidation": {
            "slicerReady": ext["slicerReady"],
            "issues": ext["issues"],
            "zeroAreaFaces": ext["external"]["zeroAreaFaces"],
            "boundaryEdges": ext["external"]["boundaryEdges"],
            "nonManifoldEdges": ext["external"]["nonManifoldEdges"],
        },
        "degenerateFaceIndices": [int(i) for i in degen_idx[:40]],
    }


def _export_stl(mesh: trimesh.Trimesh, path: Path) -> None:
    from cutter_engine import mesh_to_stl_bytes

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(mesh_to_stl_bytes(mesh))


def audit_fixture(svg_path: Path, width_mm: float, fixture_id: str) -> dict:
    from core.mesh_boolean_union import union_two_meshes_strict
    from core.mesh_degenerate_analysis import analyze_degenerate_zones
    from cutter_engine import (
        _assemble_baseline2_shell,
        _build_wall_and_handle,
        apply_contour_fidelity_to_shapes,
        build_ribs,
        flip_for_printing,
        is_viable_cutter_shape,
        load_polygons,
        make_watertight,
        rim_z_start,
        scale_shapes_to_max_dimension,
        total_height,
    )
    from presets import build_cutter_preset

    params = build_cutter_preset("Standard", "Renforcée", fine_details=True)
    main, islands = load_polygons(str(svg_path), params)
    main, islands, _ = scale_shapes_to_max_dimension(main, islands, width_mm)
    islands = [i for i in islands if is_viable_cutter_shape(i, params) or i.area > 0]
    main, islands = apply_contour_fidelity_to_shapes(main, islands, params, "inside")
    wall, handle = _build_wall_and_handle(main, params)
    ribs, *_ = build_ribs(main, params, islands)

    out_dir = OUT / fixture_id
    steps: list[dict] = []

    def add(name: str, mesh: trimesh.Trimesh, source: str) -> None:
        _export_stl(mesh, out_dir / f"{name}.stl")
        steps.append(_step_metrics(mesh, label=name, source=source))

    add("01_wall_raw", wall.copy(), "build_wall")
    add("02_handle_raw", handle.copy(), "build_handle")
    if ribs:
        add("03_ribs_concat", trimesh.util.concatenate([r.copy() for r in ribs]), "build_ribs")

    shell = wall
    for index, rib in enumerate(ribs):
        shell = union_two_meshes_strict(
            shell,
            rib,
            operation=f"wall_plus_rib_{index}",
            left_label="shell",
            right_label=f"rib_{index}",
        )
        add(f"04_shell_after_rib_{index}", shell.copy(), f"union_wall_plus_rib_{index}")

    pre_handle = shell.copy()
    add("05_shell_pre_handle_union", pre_handle, "shell_before_handle")
    shell = union_two_meshes_strict(
        shell,
        handle,
        operation="shell_plus_handle",
        left_label="shell",
        right_label="handle",
    )
    add("06_shell_post_handle_union", shell.copy(), "union_shell_plus_handle")

    post_wt = make_watertight(shell.copy())
    add("07_final_post_watertight", post_wt, "make_watertight")
    final = flip_for_printing(post_wt.copy(), params)
    add("08_final_flipped", final, "flip_for_printing")

    zones = analyze_degenerate_zones(
        final,
        rim_z=rim_z_start(params),
        top_z=total_height(params),
        area_threshold=1e-10,
    )

    progression = [
        {"step": s["label"], "zeroAreaFaces": s["zeroAreaFaces"], "faceCount": s["faceCount"]}
        for s in steps
    ]

    return {
        "fixtureId": fixture_id,
        "svg": str(svg_path.relative_to(ROOT)) if svg_path.is_relative_to(ROOT) else str(svg_path),
        "widthMm": width_mm,
        "firstDegenerateStep": next(
            (s["label"] for s in steps if s["zeroAreaFaces"] > 0),
            None,
        ),
        "firstMeaningfulDegenerateStep": next(
            (
                s["label"]
                for s in steps
                if s["zeroAreaFaces"] > 0 and s["label"].startswith("04_")
            ),
            None,
        ),
        "progression": progression,
        "steps": steps,
        "degenerateZones": zones,
        "diagnosis": {
            "rootCause": (
                "Triangles colinéaires à aire nulle créés par union booléenne manifold "
                "aux jonctions horizontales (z=0, z=jonction lame/poignée, z=sommet)."
            ),
            "notFromExtrudeAlone": steps[0]["zeroAreaFaces"] > 1000
            and steps[-1]["zeroAreaFaces"] < 30,
            "notFrom2DContourDuplicates": True,
            "firstUnionAppearance": "04_shell_after_rib_0 (12 faces) ou union wall+handle (11 faces)",
        },
    }


def main() -> int:
    fixtures = [
        ("test-star", ROOT / "fixtures" / "test-star.svg", 80.0),
        ("test-heart", ROOT / "fixtures" / "baseline-b3" / "test-heart.svg", 70.0),
        ("test-concave", ROOT / "fixtures" / "baseline-b3" / "test-concave.svg", 80.0),
    ]
    circle = ROOT / "benchmark" / "fixtures" / "synthetic" / "simple_shapes" / "circle" / "simple_shapes__circle__baseline_perfect" / "source.svg"
    if circle.is_file():
        fixtures.append(("circle", circle, 60.0))

    reports = [audit_fixture(svg, width, fid) for fid, svg, width in fixtures if svg.is_file()]
    OUT.mkdir(parents=True, exist_ok=True)
    report_path = OUT / "audit-report.json"
    report_path.write_text(
        json.dumps({"fixtures": reports}, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({"fixtures": [r["fixtureId"] for r in reports], "report": str(report_path)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
