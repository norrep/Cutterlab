#!/usr/bin/env python3
"""Export Baseline 2 — union volumique legacy nervures + poignée.

Génère mesh-baseline-b2/ (CUTTERLAB_ARTIFACTS_DIR ou tmp/) avec STLs intermédiaires et rapport de validation.
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict, is_dataclass, replace
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from core.mesh_boolean_union import BOOLEAN_ENGINE, union_two_meshes_strict
from core.mesh_external_validation import compare_trimesh_vs_external
from core.mesh_surface_quality import verify_central_opening
from cutter_engine import (
    HANDLE_Z_OVERLAP_MM,
    _build_wall_and_handle,
    apply_contour_fidelity_to_shapes,
    build_ribs,
    flip_for_printing,
    is_viable_cutter_shape,
    load_polygons,
    make_watertight,
    scale_shapes_to_max_dimension,
)
from presets import build_cutter_preset

from core.artifacts_paths import artifacts_subdir

DEFAULT_FIXTURE = ROOT / "fixtures" / "test-star.svg"
DEFAULT_OUT = artifacts_subdir("mesh-baseline-b2")
DEFAULT_WIDTH_MM = 80.0


def _params_to_dict(params) -> dict:
    if is_dataclass(params):
        return asdict(params)
    return dict(vars(params))


def _write_stl(mesh, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(mesh.export(file_type="stl"))


def export_baseline_b2(
    *,
    fixture: Path = DEFAULT_FIXTURE,
    out_dir: Path = DEFAULT_OUT,
    width_mm: float = DEFAULT_WIDTH_MM,
) -> dict:
    params = build_cutter_preset("Standard", "Renforcée", fine_details=True)
    main, islands = load_polygons(str(fixture), params)
    main, islands, scale_factor = scale_shapes_to_max_dimension(main, islands, width_mm)
    islands = [i for i in islands if is_viable_cutter_shape(i, params) or i.area > 0]
    main, islands = apply_contour_fidelity_to_shapes(main, islands, params, "inside")

    wall, handle = _build_wall_and_handle(main, params)
    ribs, main_rib_count, bridge_rib_count, rib_messages = build_ribs(
        main, params, islands
    )

    ribs_dir = out_dir / "ribs"
    ribs_dir.mkdir(parents=True, exist_ok=True)
    _write_stl(wall, out_dir / "wall.stl")
    _write_stl(handle, out_dir / "handle.stl")
    for index, rib in enumerate(ribs):
        _write_stl(rib, ribs_dir / f"rib_{index:02d}.stl")

    acc = wall
    for index, rib in enumerate(ribs):
        acc = union_two_meshes_strict(
            acc,
            rib,
            operation=f"export_wall_plus_rib_{index}",
            left_label="wall_or_shell",
            right_label=f"rib_{index}",
            export_dir=out_dir / "boolean-failures",
        )
    _write_stl(acc, out_dir / "wall_plus_ribs.stl")

    final_pre_flip = union_two_meshes_strict(
        acc,
        handle,
        operation="export_shell_plus_handle",
        left_label="wall_plus_ribs",
        right_label="handle",
        export_dir=out_dir / "boolean-failures",
    )
    final = make_watertight(final_pre_flip.copy())
    final = flip_for_printing(final, params)
    _write_stl(final, out_dir / "final.stl")

    center_xy = (float(main.centroid.x), float(main.centroid.y))
    external = compare_trimesh_vs_external(final)
    opening = verify_central_opening(final, center_xy=center_xy)

    parameters = {
        "baseline": "B2",
        "sourceCommit": "3cc70d4",
        "fixture": str(fixture.relative_to(ROOT)) if fixture.is_relative_to(ROOT) else str(fixture),
        "widthMm": width_mm,
        "scaleFactor": scale_factor,
        "handleZOverlapMm": HANDLE_Z_OVERLAP_MM,
        "booleanEngine": BOOLEAN_ENGINE,
        "booleanOrder": "sequential: wall → rib[i] → handle",
        "booleanOrderRationale": (
            "Union séquentielle paire-à-paire : plus stable avec manifold "
            "que union N-aire wall+ribs+handle."
        ),
        "params": _params_to_dict(params),
        "ribCounts": {
            "main": main_rib_count,
            "bridge": bridge_rib_count,
            "meshes": len(ribs),
        },
        "ribMessages": rib_messages,
        "partFaceCounts": {
            "wall": len(wall.faces),
            "handle": len(handle.faces),
            "ribsTotal": sum(len(r.faces) for r in ribs),
            "wallPlusRibs": len(acc.faces),
            "final": len(final.faces),
        },
    }

    validation = {
        "external": external,
        "opening": opening,
        "slicerReady": (
            external["external"]["nonManifoldEdges"] == 0
            and external["external"]["duplicateFaces"] == 0
            and opening["openingOk"]
        ),
        "notes": [
            "Les arêtes frontière Trimesh incluent l'ouverture annulaire intentionnelle.",
            "Critère Bambu : 0 non-manifold — validation manuelle requise.",
        ],
        "manualChecksRequired": [
            "Bambu Studio — 0 non-manifold, slicing cohérent",
            "Validateur externe (admesh / Blender / MeshLab) si disponible",
        ],
    }

    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "parameters.json").write_text(
        json.dumps(parameters, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    (out_dir / "validation-report.json").write_text(
        json.dumps(validation, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    return {
        "outDir": str(out_dir),
        "parameters": parameters,
        "validation": validation,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Export mesh Baseline 2")
    parser.add_argument("--fixture", type=Path, default=DEFAULT_FIXTURE)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--width-mm", type=float, default=DEFAULT_WIDTH_MM)
    args = parser.parse_args()

    result = export_baseline_b2(
        fixture=args.fixture,
        out_dir=args.out,
        width_mm=args.width_mm,
    )
    validation = result["validation"]
    print(json.dumps(validation, indent=2, ensure_ascii=False))
    return 0 if validation["slicerReady"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
