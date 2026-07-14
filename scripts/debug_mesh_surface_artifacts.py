#!/usr/bin/env python3
"""Exporte les étapes intermédiaires du pipeline cutter et analyse les surfaces.

Usage:
  python scripts/debug_mesh_surface_artifacts.py
  python scripts/debug_mesh_surface_artifacts.py fixtures/test-star.svg --width 80
  python scripts/debug_mesh_surface_artifacts.py path/to/bigfoot.svg --width 90 --comfort
  python scripts/debug_mesh_surface_artifacts.py fixtures/test-star.svg --resolved
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import replace
from pathlib import Path

import trimesh

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from core.artifacts_paths import artifacts_subdir, resolve_script_output

from core.mesh_surface_quality import (
    analyze_mesh_surface_quality,
    verify_annular_hollow,
    verify_central_opening,
)
from cutter_engine import (
    CutterParams,
    apply_contour_fidelity_to_shapes,
    build_handle,
    build_ribs,
    build_wall,
    concatenate_meshes,
    flip_for_printing,
    is_viable_cutter_shape,
    load_polygons,
    make_ring,
    make_watertight,
    mesh_to_stl_bytes,
    scale_shapes_to_max_dimension,
    union_meshes,
    _assemble_main_shell,
    _wall_total_height,
)
from presets import build_cutter_preset


def _params_legacy(*, comfort: bool = False) -> CutterParams:
    """Preset direct — mode legacy force les chanfreins à zéro."""
    base = build_cutter_preset("Standard", "Renforcée", fine_details=True)
    if comfort:
        return replace(
            base,
            handle_top_chamfer_mm=0.85,
            handle_transition_chamfer_mm=0.75,
        )
    return replace(
        base,
        handle_top_chamfer_mm=0.0,
        handle_transition_chamfer_mm=0.0,
    )


def _params_resolved(width_mm: float) -> tuple[CutterParams, dict]:
    """Pipeline Engineering complet — poignée et chanfreins résolus."""
    from core.engineering_intelligence import resolve_cutter_engineering

    resolved = resolve_cutter_engineering(
        material_intent=None,
        context_id="debug-mesh-surface",
        width_mm=width_mm,
        fine_details=True,
    )
    params = resolved.cutter_params
    trace = {
        "paramSource": "engineering_resolver",
        "rim_thickness": params.rim_thickness,
        "rim_height": params.rim_height,
        "handle_top_chamfer_mm": params.handle_top_chamfer_mm,
        "handle_transition_chamfer_mm": params.handle_transition_chamfer_mm,
        "ergonomicsApplied": resolved.ergonomics_applied,
        "ergonomicsHadVisibleEffect": resolved.ergonomics_had_visible_effect,
    }
    return params, trace


def _params_for_run(
    *,
    comfort: bool,
    resolved: bool,
    width_mm: float,
) -> tuple[CutterParams, dict]:
    if resolved:
        return _params_resolved(width_mm)
    params = _params_legacy(comfort=comfort)
    trace = {
        "paramSource": "build_cutter_preset_direct",
        "rim_thickness": params.rim_thickness,
        "rim_height": params.rim_height,
        "handle_top_chamfer_mm": params.handle_top_chamfer_mm,
        "handle_transition_chamfer_mm": params.handle_transition_chamfer_mm,
        "comfortOverride": comfort,
        "note": (
            "Mode legacy : chanfreins forcés à 0 sauf --comfort. "
            "apply_ergonomics_physical() non appelé."
        ),
    }
    return params, trace


def _export_stl(mesh: trimesh.Trimesh, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(mesh_to_stl_bytes(mesh))


def _step_report(
    name: str,
    mesh: trimesh.Trimesh,
    *,
    hollow_check: dict | None = None,
) -> dict:
    report = analyze_mesh_surface_quality(mesh)
    report["step"] = name
    if hollow_check is not None:
        report["hollow"] = hollow_check
        if not hollow_check.get("hollowOk", True):
            report["issues"] = list(report.get("issues", [])) + hollow_check.get("issues", [])
            report["surfaceOk"] = False
    return report


def build_pipeline_steps(
    svg_path: Path,
    width_mm: float,
    *,
    comfort: bool,
    resolved: bool,
) -> tuple[list[tuple[str, trimesh.Trimesh]], dict, object, float, tuple[float, float]]:
    params, param_trace = _params_for_run(
        comfort=comfort,
        resolved=resolved,
        width_mm=width_mm,
    )
    main, islands = load_polygons(str(svg_path), params)
    main, islands, _ = scale_shapes_to_max_dimension(main, islands, width_mm)
    islands = [
        island
        for island in islands
        if is_viable_cutter_shape(island, params) or island.area > 0
    ]
    main, islands = apply_contour_fidelity_to_shapes(main, islands, params, "inside")

    wall = build_wall(main, params)
    handle = build_handle(main, params)
    ring = make_ring(main, params.blade_thickness)
    center_xy = (float(main.centroid.x), float(main.centroid.y))
    wall_height = _wall_total_height(params)

    def _hollow(mesh: trimesh.Trimesh) -> dict:
        return verify_annular_hollow(
            mesh,
            ring,
            height=wall_height,
            center_xy=center_xy,
            volume_ratio_tol=0.25,
            area_ratio_tol=0.25,
        )

    steps: list[tuple[str, trimesh.Trimesh]] = [
        ("wall_only", wall.copy()),
        ("handle_only", handle.copy()),
    ]

    wall_handle_concat = concatenate_meshes([wall.copy(), handle.copy()])
    steps.append(("wall_and_handle_before_union", wall_handle_concat))

    try:
        wall_handle_union = union_meshes([wall.copy(), handle.copy()])
        steps.append(("wall_and_handle_after_union", wall_handle_union))
    except Exception:
        steps.append(("wall_and_handle_after_union_FAILED", wall_handle_concat))

    ribs, _, _, _ = build_ribs(main, params, islands)
    if ribs:
        rib_mesh = concatenate_meshes([r.copy() for r in ribs])
        with_ribs = union_meshes([wall.copy(), handle.copy()] + [r.copy() for r in ribs])
        steps.append(("with_ribs", with_ribs))

    main_shell = _assemble_main_shell(wall, handle, ribs)
    steps.append(("final_before_cleanup", main_shell.copy()))

    post_watertight = make_watertight(main_shell.copy())
    steps.append(("final_after_cleanup", post_watertight))

    final = flip_for_printing(post_watertight.copy(), params)
    steps.append(("final_flipped", final))

    mode_label = "resolved" if resolved else ("comfort" if comfort else "legacy")
    meta = {
        "svg": str(svg_path.relative_to(ROOT)) if svg_path.is_relative_to(ROOT) else str(svg_path),
        "widthMm": width_mm,
        "mode": mode_label,
        "ribCount": len(ribs),
        "parameters": param_trace,
        "hollowProbe": {
            "centerXy": list(center_xy),
            "wallHeightMm": wall_height,
            "ringAreaMm2": float(ring.area),
        },
    }
    return steps, meta, ring, wall_height, center_xy


def find_first_defective_step(reports: list[dict]) -> dict | None:
    for report in reports:
        if not report.get("surfaceOk", True):
            return report
    return None


def main() -> int:
    parser = argparse.ArgumentParser(description="Debug surfaces mesh fabrication")
    parser.add_argument("svg", nargs="?", default=str(ROOT / "fixtures" / "test-star.svg"))
    parser.add_argument("--width", type=float, default=80.0)
    parser.add_argument("--comfort", action="store_true", help="Chanfreins poignée codés en dur (0.85/0.75)")
    parser.add_argument(
        "--resolved",
        action="store_true",
        help="Paramètres via resolve_cutter_engineering (chanfreins/poignée résolus)",
    )
    parser.add_argument(
        "--out",
        default=str(artifacts_subdir("mesh-surface-debug")),
        help="Dossier sortie STL + rapport JSON",
    )
    args = parser.parse_args()

    svg_path = Path(args.svg)
    if not svg_path.is_file():
        print(f"SVG introuvable: {svg_path}", file=sys.stderr)
        return 1

    mode_label = "resolved" if args.resolved else ("comfort" if args.comfort else "legacy")
    out_dir = resolve_script_output(args.out) / svg_path.stem / mode_label
    steps, meta, ring, wall_height, center_xy = build_pipeline_steps(
        svg_path,
        args.width,
        comfort=args.comfort,
        resolved=args.resolved,
    )

    params = meta["parameters"]
    master_params_path = out_dir / "parameters.json"
    master_params_path.parent.mkdir(parents=True, exist_ok=True)
    master_params_path.write_text(
        json.dumps(meta, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    reports: list[dict] = []
    for name, mesh in steps:
        stl_path = out_dir / f"{name}.stl"
        _export_stl(mesh, stl_path)

        step_params = {**params, "step": name}
        step_params_path = out_dir / f"{name}.parameters.json"
        step_params_path.write_text(
            json.dumps(step_params, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )

        hollow_check = None
        if name == "wall_only":
            hollow_check = verify_annular_hollow(
                mesh,
                ring,
                height=wall_height,
                center_xy=center_xy,
            )
        elif name in {
            "wall_and_handle_before_union",
            "wall_and_handle_after_union",
            "with_ribs",
            "final_before_cleanup",
            "final_after_cleanup",
            "final_flipped",
        }:
            opening = verify_central_opening(mesh, center_xy=center_xy)
            hollow_check = {
                "hollowOk": opening["openingOk"],
                "issues": opening["issues"],
                "centerInMaterial": opening["centerInMaterial"],
                "centerInCavity": opening["centerInCavity"],
                "hasInteriorContour": opening["hasInteriorContour"],
            }

        report = _step_report(name, mesh, hollow_check=hollow_check)
        report["stlPath"] = str(stl_path.relative_to(ROOT))
        report["parametersPath"] = str(step_params_path.relative_to(ROOT))
        reports.append(report)

    first_defect = find_first_defective_step(reports)
    hollow_failures = [r["step"] for r in reports if r.get("hollow") and not r["hollow"]["hollowOk"]]

    payload = {
        **meta,
        "outputDir": str(out_dir.relative_to(ROOT)),
        "parametersJson": str(master_params_path.relative_to(ROOT)),
        "steps": reports,
        "firstDefectiveStep": first_defect["step"] if first_defect else None,
        "firstDefectiveIssues": first_defect["issues"] if first_defect else [],
        "hollowFailures": hollow_failures,
        "baselineWallOk": reports[0]["surfaceOk"] if reports else None,
        "baselineWallHollowOk": reports[0].get("hollow", {}).get("hollowOk") if reports else None,
        "allStepsOk": all(r["surfaceOk"] for r in reports),
        "allHollowOk": len(hollow_failures) == 0,
    }

    report_path = out_dir / "surface-quality-report.json"
    report_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print(json.dumps(payload, indent=2))
    return 0 if payload["allStepsOk"] and payload["allHollowOk"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
