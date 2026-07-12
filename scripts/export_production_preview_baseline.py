#!/usr/bin/env python3
"""
Export Production Preview Baseline — mesh B3 → production.glb + production.stl + parité.

Usage (depuis la racine) :
  python scripts/export_production_preview_baseline.py
  python scripts/export_production_preview_baseline.py fixtures/test-star.svg --width 80

Sorties (par fixture) :
  tmp/production-preview-baseline/<fixture-id>/
  apps/web/public/preview/dev-production/<fixture-id>/
    production.glb
    production.stl
    parity-report.json
    parameters.json
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

DEFAULT_SVG = ROOT / "fixtures" / "test-star.svg"
TMP_OUT = ROOT / "tmp" / "production-preview-baseline"
WEB_OUT = ROOT / "apps" / "web" / "public" / "preview" / "dev-production"


def _write_json(path: Path, payload: dict) -> None:
    path.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


def _write_fixture_assets(
    *,
    tmp_dir: Path,
    web_dir: Path,
    glb_bytes: bytes,
    stl_bytes: bytes,
    manifest: dict,
    parity: dict,
    parameters: dict,
) -> None:
    for directory in (tmp_dir, web_dir):
        directory.mkdir(parents=True, exist_ok=True)
        (directory / "production.glb").write_bytes(glb_bytes)
        (directory / "production.stl").write_bytes(stl_bytes)
        _write_json(directory / "manifest.preview.json", manifest)
        _write_json(directory / "parity-report.json", parity)
        _write_json(directory / "parameters.json", parameters)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Export baseline Preview production (mesh B3 fidèle, GLB + STL).",
    )
    parser.add_argument(
        "svg",
        nargs="?",
        default=str(DEFAULT_SVG),
        help=f"SVG source (défaut : {DEFAULT_SVG.relative_to(ROOT)})",
    )
    parser.add_argument("--width", type=float, default=80.0, help="Largeur cible mm")
    parser.add_argument(
        "--fixture-id",
        default="test-star",
        help="Identifiant fixture (dossier de sortie)",
    )
    parser.add_argument(
        "--depth",
        default="Standard",
        choices=["Faible", "Standard", "Profonde"],
    )
    parser.add_argument(
        "--solidity",
        default="Renforcée",
        choices=["Fine", "Standard", "Renforcée"],
    )
    args = parser.parse_args()

    svg_path = Path(args.svg)
    if not svg_path.is_file():
        print(f"SVG introuvable : {svg_path}", file=sys.stderr)
        return 1

    from core.mesh_parity import build_parity_report, load_glb_product_mesh, load_stl_mesh
    from core.mesh_stl_export import export_production_stl_bytes
    from order_system import generate_preview_tool
    from presets import build_cutter_preset
    from preview_asset import (
        PREVIEW_PRODUCTION_BASELINE_VERSION,
        build_production_preview_asset,
    )

    params = build_cutter_preset(args.depth, args.solidity, fine_details=True)
    summary = generate_preview_tool(
        product_type="cutter",
        svg_bytes=svg_path.read_bytes(),
        params=params,
        width_mm=args.width,
        fine_details=True,
        source_type="svg",
        file_name=svg_path.name,
        depth=args.depth,
        solidity=args.solidity,
        contour_fidelity="inside",
        workshop_fast=True,
    )

    if summary.mesh is None or summary.info is None:
        print("Échec : mesh ou info absent.", file=sys.stderr)
        return 1

    production_mesh = summary.mesh
    frame_origin = tuple(float(v) for v in summary.info.cutting_frame_origin)
    model_url = f"/preview/dev-production/{args.fixture_id}/production.glb"

    preview_result = build_production_preview_asset(
        production_mesh,
        frame_origin,
        fixture_id=args.fixture_id,
        model_url=model_url,
    )

    stl_bytes = export_production_stl_bytes(production_mesh)
    if not stl_bytes or len(stl_bytes) < 100:
        print("Échec : export STL fabrication vide.", file=sys.stderr)
        return 1

    stl_mesh = load_stl_mesh(stl_bytes)
    glb_mesh = load_glb_product_mesh(preview_result.glb_bytes)

    parity = build_parity_report(
        production_mesh,
        stl_mesh,
        glb_mesh,
        frame_origin,
    )
    parity["fixtureId"] = args.fixture_id
    parity["pipelineVersion"] = PREVIEW_PRODUCTION_BASELINE_VERSION
    parity["sourceSvg"] = (
        str(svg_path.relative_to(ROOT)) if svg_path.is_relative_to(ROOT) else str(svg_path)
    )
    parity["widthMm"] = args.width

    parameters = {
        "fixtureId": args.fixture_id,
        "pipelineVersion": PREVIEW_PRODUCTION_BASELINE_VERSION,
        "sourceSvg": parity["sourceSvg"],
        "widthMm": args.width,
        "depth": args.depth,
        "solidity": args.solidity,
        "cutterParams": asdict(params),
        "meshSource": {
            "type": "summary.mesh",
            "singleGeneration": True,
            "faceCount": int(len(production_mesh.faces)),
            "significantFaceCount": parity["production"]["significantFaceCount"],
            "bodyCount": parity["production"]["bodyCount"],
        },
        "exports": {
            "productionGlb": "production.glb",
            "productionStl": "production.stl",
            "parityReport": "parity-report.json",
            "fromSameMesh": True,
            "stlCleanup": parity["stlCleanup"],
        },
    }

    manifest = dict(preview_result.manifest)
    manifest["modelUrl"] = model_url
    manifest["productionStlUrl"] = f"/preview/dev-production/{args.fixture_id}/production.stl"
    manifest["parityReportUrl"] = f"/preview/dev-production/{args.fixture_id}/parity-report.json"

    tmp_dir = TMP_OUT / args.fixture_id
    web_dir = WEB_OUT / args.fixture_id
    _write_fixture_assets(
        tmp_dir=tmp_dir,
        web_dir=web_dir,
        glb_bytes=preview_result.glb_bytes,
        stl_bytes=stl_bytes,
        manifest=manifest,
        parity=parity,
        parameters=parameters,
    )

    print(f"Fixture      : {args.fixture_id}")
    print(f"Pipeline     : {PREVIEW_PRODUCTION_BASELINE_VERSION}")
    print(f"Mesh source  : summary.mesh (single generation)")
    print(f"Faces mesh   : {parity['production']['faceCount']:,}")
    print(f"Faces STL    : {parity['stl']['faceCount']:,}")
    print(f"Faces GLB    : {parity['glbPrintSpace']['faceCount']:,}")
    print(f"Body count   : {parity['production']['bodyCount']}")
    print(f"Surface mm²  : {parity['production']['surfaceAreaMm2']:.2f}")
    print(f"Volume mm³   : {parity['production']['volumeMm3']}")
    print(f"Bbox size    : {parity['production']['bboxSize']}")
    print(f"Parité OK    : {parity['allIdentical']}")
    if not parity["allIdentical"]:
        for comp in parity["comparisons"]:
            if not comp["identical"]:
                print(f"  {comp['label']}: {comp['issues']}")
        return 2
    print(f"GLB web      : {web_dir / 'production.glb'}")
    print(f"STL web      : {web_dir / 'production.stl'}")
    print(f"Rapport      : {web_dir / 'parity-report.json'}")
    print(f"Page dev     : /workshop/dev-production-preview")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
