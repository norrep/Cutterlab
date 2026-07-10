#!/usr/bin/env python3
"""Validation visuelle Structure Solver — paliers 40→220 mm (Sprint 6.5.2 ter)."""

from __future__ import annotations

import argparse
import json
import sys
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

SIZES_MM = (40.0, 90.0, 120.0, 150.0, 220.0)
DEFAULT_FIXTURE = ROOT / "fixtures" / "test-star.svg"
DEFAULT_OUTPUT = ROOT / "docs" / "product" / "structure-validation"


def _configure_stdout_utf8() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")


def _render_preview_png(mesh, output_path: Path) -> bool:
    try:
        import trimesh

        scene = trimesh.Scene(mesh)
        png_bytes = scene.save_image(resolution=(800, 600))
        if png_bytes:
            output_path.write_bytes(png_bytes)
            return True
    except Exception:
        pass
    return False


def _render_preview_svg(mesh, output_path: Path) -> bool:
    """Vue de dessus en SVG — fallback sans pyglet/PIL."""
    try:
        import numpy as np

        vertices = np.asarray(mesh.vertices, dtype=float)
        faces = np.asarray(mesh.faces, dtype=int)
        if vertices.size == 0 or faces.size == 0:
            return False

        xy = vertices[:, :2]
        min_xy = xy.min(axis=0)
        max_xy = xy.max(axis=0)
        span = np.maximum(max_xy - min_xy, 1e-6)
        size = 480.0
        margin = 24.0
        scale = (size - 2 * margin) / float(max(span))

        def project(point: np.ndarray) -> tuple[float, float]:
            x = margin + float((point[0] - min_xy[0]) * scale)
            y = margin + float((max_xy[1] - point[1]) * scale)
            return x, y

        lines: list[str] = []
        for face in faces:
            ring = [project(vertices[index]) for index in face]
            ring.append(ring[0])
            path = "M " + " L ".join(f"{x:.2f} {y:.2f}" for x, y in ring)
            lines.append(
                f'<path d="{path}" fill="none" stroke="#2f6fed" stroke-width="0.8" />'
            )

        svg = (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{int(size)}" '
            f'height="{int(size)}" viewBox="0 0 {int(size)} {int(size)}">'
            f'<rect width="100%" height="100%" fill="#f7f7f7"/>'
            + "".join(lines)
            + "</svg>"
        )
        output_path.write_text(svg, encoding="utf-8")
        return True
    except Exception:
        return False


def _validate_size(
    fixture: Path,
    size_mm: float,
    *,
    material_intent: str,
    output_dir: Path,
) -> dict:
    from core.engineering_intelligence.cutter_engineering_resolver import (
        resolve_cutter_engineering,
    )
    from cutter_engine import generate_cutter

    resolution = resolve_cutter_engineering(
        material_intent=material_intent,
        context_id=f"structure-validation-{int(size_mm)}",
        width_mm=size_mm,
        fine_details=True,
        max_dimension_mm=size_mm,
    )
    decision = resolution.structure_decision
    structure_manifest = resolution.engineering_intelligence.get("structure", {})

    mesh, info = generate_cutter(
        str(fixture),
        resolution.cutter_params,
        target_max_dimension_mm=size_mm,
        solidity_label=resolution.solidity_label,
    )

    size_dir = output_dir / f"{int(size_mm)}mm"
    size_dir.mkdir(parents=True, exist_ok=True)
    preview_rel = None
    preview_path = size_dir / "preview.png"
    if _render_preview_png(mesh, preview_path):
        preview_rel = f"{int(size_mm)}mm/preview.png"
    else:
        preview_svg = size_dir / "preview.svg"
        if _render_preview_svg(mesh, preview_svg):
            preview_rel = f"{int(size_mm)}mm/preview.svg"

    record = {
        "sizeMm": size_mm,
        "structureDecision": {
            "reinforcementProfile": (
                decision.reinforcement_profile.value if decision else None
            ),
            "handleProfile": decision.handle_profile.value if decision else None,
            "strategy": decision.strategy.value if decision else None,
            "orientation": decision.orientation.value if decision else None,
        },
        "fallbackUsed": structure_manifest.get("fallbackUsed", False),
        "mainRibsGenerated": info.main_ribs_count,
        "mainRibsMax": resolution.cutter_params.main_ribs_max,
        "ribOrientationMode": resolution.cutter_params.rib_orientation_mode,
        "previewImage": preview_rel,
    }
    (size_dir / "record.json").write_text(
        json.dumps(record, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return record


def _build_html_report(records: list[dict], output_dir: Path) -> None:
    rows = []
    for record in records:
        decision = record["structureDecision"]
        preview = record.get("previewImage")
        img_cell = (
            f'<img src="{escape(preview)}" alt="{int(record["sizeMm"])} mm" />'
            if preview
            else "<em>preview indisponible</em>"
        )
        rows.append(
            "<tr>"
            f"<td>{int(record['sizeMm'])} mm</td>"
            f"<td>{escape(str(decision.get('strategy') or '—'))}</td>"
            f"<td>{escape(str(decision.get('reinforcementProfile') or '—'))}</td>"
            f"<td>{escape(str(decision.get('orientation') or '—'))}</td>"
            f"<td>{record['mainRibsGenerated']}</td>"
            f"<td>{record['mainRibsMax']}</td>"
            f"<td>{img_cell}</td>"
            "</tr>"
        )

    html = f"""<!DOCTYPE html>
<html lang="fr">
<head>
  <meta charset="utf-8" />
  <title>Structure Validation — test-star</title>
  <style>
    body {{ font-family: system-ui, sans-serif; margin: 2rem; color: #1a1a1a; }}
    h1 {{ font-size: 1.25rem; }}
    table {{ border-collapse: collapse; width: 100%; }}
    th, td {{ border: 1px solid #ccc; padding: 0.5rem 0.75rem; vertical-align: top; }}
    th {{ background: #f4f4f4; text-align: left; }}
    img {{ max-width: 220px; height: auto; display: block; }}
    .checks {{ margin-top: 1.5rem; font-size: 0.95rem; }}
    .checks li {{ margin: 0.35rem 0; }}
  </style>
</head>
<body>
  <h1>Validation structure — motif test-star</h1>
  <table>
    <thead>
      <tr>
        <th>Taille</th>
        <th>Strategy</th>
        <th>ReinforcementProfile</th>
        <th>Orientation</th>
        <th>Nervures générées</th>
        <th>main_ribs_max</th>
        <th>Preview</th>
      </tr>
    </thead>
    <tbody>
      {''.join(rows)}
    </tbody>
  </table>
  <ul class="checks">
    <li>Petit format (40 mm) : pas de renfort inutile</li>
    <li>Progression cohérente des renforts avec la taille</li>
    <li>Nervures dans le contour (vérification visuelle)</li>
    <li>Orientation pertinente selon la stratégie</li>
    <li>Preview propre à chaque palier</li>
  </ul>
</body>
</html>
"""
    (output_dir / "index.html").write_text(html, encoding="utf-8")


def main() -> int:
    _configure_stdout_utf8()
    parser = argparse.ArgumentParser(
        description="Validation visuelle Structure Solver — paliers structurels.",
    )
    parser.add_argument("--fixture", type=Path, default=DEFAULT_FIXTURE)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--material-intent", default="clay")
    args = parser.parse_args()

    if not args.fixture.is_file():
        print(f"Fixture introuvable : {args.fixture}", file=sys.stderr)
        return 1

    args.output_dir.mkdir(parents=True, exist_ok=True)
    records: list[dict] = []
    for size_mm in SIZES_MM:
        records.append(
            _validate_size(
                args.fixture,
                size_mm,
                material_intent=args.material_intent,
                output_dir=args.output_dir,
            )
        )

    report = {
        "fixture": str(args.fixture.relative_to(ROOT)),
        "materialIntent": args.material_intent,
        "sizesMm": list(SIZES_MM),
        "records": records,
    }
    (args.output_dir / "report.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    _build_html_report(records, args.output_dir)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
