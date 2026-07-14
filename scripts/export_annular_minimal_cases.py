#!/usr/bin/env python3
"""Exporte les cas minimaux d'extrusion annulaire (cercle, rectangle, étoile, concave)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import trimesh
from shapely.affinity import rotate
from shapely.geometry import Point

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from core.mesh_surface_quality import analyze_mesh_surface_quality, verify_annular_hollow
from cutter_engine import extrude_shape, make_ring, mesh_to_stl_bytes

from core.artifacts_paths import artifacts_subdir

HEIGHT_MM = 10.0
WALL_MM = 2.0
OUT_DIR = artifacts_subdir("annular-minimal-cases")


def _export_case(name: str, outer, *, center: tuple[float, float]) -> dict:
    ring = make_ring(outer, WALL_MM)
    mesh = extrude_shape(ring, HEIGHT_MM, z_offset=0.0)
    hollow = verify_annular_hollow(
        mesh,
        ring,
        height=HEIGHT_MM,
        center_xy=center,
    )
    quality = analyze_mesh_surface_quality(mesh)
    case_dir = OUT_DIR / name
    case_dir.mkdir(parents=True, exist_ok=True)
    stl_path = case_dir / f"{name}.stl"
    stl_path.write_bytes(mesh_to_stl_bytes(mesh))
    params = {
        "case": name,
        "heightMm": HEIGHT_MM,
        "wallThicknessMm": WALL_MM,
        "ringAreaMm2": float(ring.area),
        "centerXy": list(center),
        "hollow": hollow,
        "quality": quality,
    }
    (case_dir / "parameters.json").write_text(
        json.dumps(params, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return params


def main() -> int:
    cases = {
        "circle": (Point(0, 0).buffer(20.0, resolution=64), (0.0, 0.0)),
        "rounded_rectangle": (
            Point(0, 0).buffer(18.0, resolution=4).buffer(4.0, join_style=2),
            (0.0, 0.0),
        ),
        "star": (
            rotate(Point(0, 0).buffer(22.0, resolution=5), 18.0, origin=(0, 0)),
            (0.0, 0.0),
        ),
        "concave": (
            Point(0, 0).buffer(24.0, resolution=6).difference(Point(12, 0).buffer(10.0)),
            (0.0, 0.0),
        ),
    }

    report: dict[str, object] = {"cases": {}, "allHollowOk": True}
    for name, (outer, center) in cases.items():
        payload = _export_case(name, outer, center=center)
        report["cases"][name] = {
            "hollowOk": payload["hollow"]["hollowOk"],
            "volumeRatio": payload["hollow"]["volumeRatio"],
            "stl": str((OUT_DIR / name / f"{name}.stl").relative_to(ROOT)),
        }
        if not payload["hollow"]["hollowOk"]:
            report["allHollowOk"] = False

    (OUT_DIR / "report.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(report, indent=2))
    return 0 if report["allHollowOk"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
