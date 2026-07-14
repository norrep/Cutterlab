#!/usr/bin/env python3
"""Export Baseline 3 — nervures ancrées traversant la lame."""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict, is_dataclass
from pathlib import Path

import numpy as np
import trimesh

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from core.mesh_boolean_union import BOOLEAN_ENGINE, union_two_meshes_strict
from core.mesh_external_validation import compare_trimesh_vs_external
from core.mesh_surface_quality import verify_central_opening
from cutter_engine import (
    HANDLE_Z_OVERLAP_MM,
    RIB_ANCHOR_OVERLAP_MM,
    _assemble_baseline2_shell,
    _build_wall_and_handle,
    apply_contour_fidelity_to_shapes,
    build_ribs,
    evaluate_rib_anchor_reports,
    flip_for_printing,
    is_viable_cutter_shape,
    load_polygons,
    make_watertight,
    rim_z_start,
    scale_shapes_to_max_dimension,
)
from presets import build_cutter_preset

from core.artifacts_paths import artifacts_subdir

DEFAULT_OUT = artifacts_subdir("mesh-baseline-b3")

CASES = [
    {"id": "star-80", "fixture": ROOT / "fixtures" / "test-star.svg", "width_mm": 80.0, "main_ribs_max": 2},
    {"id": "star-120", "fixture": ROOT / "fixtures" / "test-star.svg", "width_mm": 120.0, "main_ribs_max": 2},
    {"id": "heart-70", "fixture": ROOT / "fixtures" / "baseline-b3" / "test-heart.svg", "width_mm": 70.0, "main_ribs_max": 2},
    {"id": "elongated-90", "fixture": ROOT / "fixtures" / "baseline-b3" / "test-elongated.svg", "width_mm": 90.0, "main_ribs_max": 2},
    {"id": "concave-80", "fixture": ROOT / "fixtures" / "baseline-b3" / "test-concave.svg", "width_mm": 80.0, "main_ribs_max": 2},
    {"id": "star-80-one-rib", "fixture": ROOT / "fixtures" / "test-star.svg", "width_mm": 80.0, "main_ribs_max": 1},
    {"id": "star-80-two-ribs", "fixture": ROOT / "fixtures" / "test-star.svg", "width_mm": 80.0, "main_ribs_max": 2},
]


def _params_to_dict(params) -> dict:
    if is_dataclass(params):
        return asdict(params)
    return dict(vars(params))


def _write_stl(mesh, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(mesh.export(file_type="stl"))


def _section_to_svg(mesh: trimesh.Trimesh, origin, normal, path: Path) -> bool:
    section = mesh.section(plane_origin=origin, plane_normal=normal)
    if section is None:
        return False
    path_2d, _ = section.to_planar()
    if path_2d is None or path_2d.is_empty:
        return False
    lines: list[str] = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="-60 -60 120 120">',
        '<g transform="scale(1,-1)">',
    ]
    for entity in path_2d.entities:
        pts = path_2d.vertices[entity.points]
        coords = " ".join(f"{p[0]:.3f},{p[1]:.3f}" for p in pts)
        lines.append(f'<polyline fill="none" stroke="#111" stroke-width="0.15" points="{coords}"/>')
    lines.extend(["</g>", "</svg>"])
    path.write_text("\n".join(lines), encoding="utf-8")
    return True


def export_case(case: dict, out_root: Path) -> dict:
    from dataclasses import replace

    params = build_cutter_preset("Standard", "Renforcée", fine_details=True)
    params = replace(params, main_ribs_max=case["main_ribs_max"])

    fixture = Path(case["fixture"])
    main, islands = load_polygons(str(fixture), params)
    main, islands, scale_factor = scale_shapes_to_max_dimension(
        main, islands, case["width_mm"]
    )
    islands = [i for i in islands if is_viable_cutter_shape(i, params) or i.area > 0]
    main, islands = apply_contour_fidelity_to_shapes(main, islands, params, "inside")

    wall, handle = _build_wall_and_handle(main, params)
    ribs, main_count, bridge_count, rib_messages = build_ribs(main, params, islands)
    anchor_reports = evaluate_rib_anchor_reports(main, params, islands)

    case_dir = out_root / case["id"]
    ribs_dir = case_dir / "ribs"
    sections_dir = case_dir / "sections"
    ribs_dir.mkdir(parents=True, exist_ok=True)
    sections_dir.mkdir(parents=True, exist_ok=True)

    _write_stl(wall, case_dir / "wall.stl")
    _write_stl(handle, case_dir / "handle.stl")
    for index, rib in enumerate(ribs):
        _write_stl(rib, ribs_dir / f"rib_{index:02d}.stl")

    acc = wall
    for index, rib in enumerate(ribs):
        acc = union_two_meshes_strict(
            acc,
            rib,
            operation=f"{case['id']}_wall_plus_rib_{index}",
            left_label="wall_or_shell",
            right_label=f"rib_{index}",
        )
    wall_plus_ribs = acc.copy()
    _write_stl(wall_plus_ribs, case_dir / "wall_plus_ribs.stl")

    shell = _assemble_baseline2_shell(wall, ribs, handle)
    final = make_watertight(flip_for_printing(shell.copy(), params))

    _write_stl(final, case_dir / "final.stl")

    z_mid = rim_z_start(params) + params.rim_height / 2.0
    center_xy = (float(main.centroid.x), float(main.centroid.y))
    _section_to_svg(
        shell,
        origin=[center_xy[0], center_xy[1], z_mid],
        normal=[0, 0, 1],
        path=sections_dir / "horizontal_mid_handle.svg",
    )
    _section_to_svg(
        shell,
        origin=[center_xy[0], center_xy[1], z_mid],
        normal=[1, 0, 0],
        path=sections_dir / "vertical_through_center.svg",
    )

    external = compare_trimesh_vs_external(final)
    opening = verify_central_opening(final, center_xy=center_xy)

    parameters = {
        "baseline": "B3",
        "caseId": case["id"],
        "fixture": str(fixture.relative_to(ROOT)) if fixture.is_relative_to(ROOT) else str(fixture),
        "widthMm": case["width_mm"],
        "scaleFactor": scale_factor,
        "handleZOverlapMm": HANDLE_Z_OVERLAP_MM,
        "ribAnchorOverlapMm": RIB_ANCHOR_OVERLAP_MM,
        "booleanEngine": BOOLEAN_ENGINE,
        "booleanOrder": "sequential: wall → rib[i] → handle",
        "params": _params_to_dict(params),
        "ribCounts": {"main": main_count, "bridge": bridge_count, "meshes": len(ribs)},
        "ribMessages": rib_messages,
        "partFaceCounts": {
            "wall": len(wall.faces),
            "handle": len(handle.faces),
            "ribsTotal": sum(len(r.faces) for r in ribs),
            "wallPlusRibs": len(wall_plus_ribs.faces),
            "final": len(final.faces),
        },
    }

    validation = {
        "external": external,
        "opening": opening,
        "manufacturingValidation": external["manufacturingValidation"],
        "numericalQuality": external["numericalQuality"],
        "slicerReady": external["slicerReady"],
        "manualChecksRequired": [
            "Bambu Studio — ancrage visible, 0 non-manifold, slicing cohérent",
            "Second slicer (OrcaSlicer ou PrusaSlicer) — couches, périmètres, jonctions",
        ],
    }

    case_dir.mkdir(parents=True, exist_ok=True)
    (case_dir / "parameters.json").write_text(
        json.dumps(parameters, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    (case_dir / "rib-anchor-report.json").write_text(
        json.dumps({"ribs": anchor_reports}, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    (case_dir / "validation-report.json").write_text(
        json.dumps(validation, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    return {
        "caseId": case["id"],
        "slicerReady": validation["slicerReady"],
        "ribCount": len(ribs),
        "anchorReports": anchor_reports,
    }


def export_baseline_b3(out_dir: Path = DEFAULT_OUT, case_ids: list[str] | None = None) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    selected = CASES
    if case_ids:
        selected = [c for c in CASES if c["id"] in case_ids]

    results = [export_case(case, out_dir) for case in selected]

    primary = out_dir / "star-80"
    if primary.exists():
        for name in ("final.stl", "wall_plus_ribs.stl", "parameters.json", "rib-anchor-report.json", "validation-report.json"):
            src = primary / name
            if src.exists():
                (out_dir / name).write_bytes(src.read_bytes()) if name.endswith(".stl") else (out_dir / name).write_text(src.read_text(encoding="utf-8"), encoding="utf-8")

    summary = {
        "outDir": str(out_dir),
        "cases": results,
        "allSlicerReady": all(r["slicerReady"] for r in results),
    }
    (out_dir / "summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description="Export mesh Baseline 3")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--cases", nargs="*", default=None)
    args = parser.parse_args()

    summary = export_baseline_b3(args.out, args.cases)
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return 0 if summary["allSlicerReady"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
