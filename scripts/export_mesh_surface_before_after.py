#!/usr/bin/env python3
"""Exporte STL avant/après correctif extrusion — comparaison visuelle."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from cutter_engine import mesh_to_stl_bytes
from order_system import generate_preview_tool
from presets import build_cutter_preset

from core.artifacts_paths import artifacts_subdir

OUT = artifacts_subdir("mesh-surface-before-after")
CASES = [
    ("test-star", ROOT / "fixtures" / "test-star.svg", 80.0),
    ("coeur", ROOT / "examples" / "coeur.svg", 70.0),
]


def main() -> int:
    params = build_cutter_preset("Standard", "Renforcée", fine_details=True)
    report = {"cases": []}

    for name, svg_path, width in CASES:
        if not svg_path.is_file():
            continue
        summary = generate_preview_tool(
            product_type="cutter",
            svg_bytes=svg_path.read_bytes(),
            params=params,
            width_mm=width,
            fine_details=True,
            source_type="svg",
            file_name=svg_path.name,
            depth="Standard",
            solidity="Renforcée",
            contour_fidelity="inside",
            workshop_fast=True,
        )
        mesh = summary.mesh
        out_dir = OUT / name
        out_dir.mkdir(parents=True, exist_ok=True)
        stl_path = out_dir / "after_extrude_fix.stl"
        stl_path.write_bytes(mesh_to_stl_bytes(mesh))

        before_path = artifacts_subdir("mesh-surface-debug") / name / "legacy" / "09_final_flip_for_printing.stl"
        report["cases"].append(
            {
                "name": name,
                "afterStl": str(stl_path.relative_to(ROOT)),
                "beforeStl": str(before_path.relative_to(ROOT)) if before_path.is_file() else None,
                "faces": len(mesh.faces),
                "vertices": len(mesh.vertices),
                "watertight": bool(mesh.is_watertight),
            }
        )

    (OUT / "export-report.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
