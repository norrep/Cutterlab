#!/usr/bin/env python3
"""
Genere un Preview Asset local pour l'Atelier (GLB + manifest JSON).

Utilise le moteur Python existant sans Streamlit ni API.

Usage (depuis la racine du depot) :
  python scripts/generate_preview_sample.py
  python scripts/generate_preview_sample.py examples/coeur.svg --width 70

Sorties :
  apps/web/public/preview/sample-cutter.glb
  apps/web/public/preview/sample-cutter.preview.json
  apps/web/public/preview/sample-cutter.stl  (fabrication, debug)
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

PREVIEW_DIR = ROOT / "apps" / "web" / "public" / "preview"
DEFAULT_SVG = ROOT / "fixtures" / "test-star.svg"
FIXTURE_ID = "sample-cutter"
DEFAULT_GLB = PREVIEW_DIR / f"{FIXTURE_ID}.glb"
DEFAULT_MANIFEST = PREVIEW_DIR / f"{FIXTURE_ID}.preview.json"
DEFAULT_STL = PREVIEW_DIR / f"{FIXTURE_ID}.stl"
DEFAULT_PREVIEW_STL = PREVIEW_DIR / f"{FIXTURE_ID}-preview.stl"
WEB_MODEL_URL = f"/preview/{FIXTURE_ID}.glb"


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Genere un Preview Asset (GLB + manifest) via le moteur Python.",
    )
    parser.add_argument(
        "svg",
        nargs="?",
        default=str(DEFAULT_SVG),
        help=f"SVG source (defaut : {DEFAULT_SVG.relative_to(ROOT)})",
    )
    parser.add_argument(
        "--width",
        type=float,
        default=80.0,
        help="Largeur de decoupe cible en mm (defaut : 80)",
    )
    parser.add_argument(
        "--depth",
        default="Standard",
        choices=["Faible", "Standard", "Profonde"],
    )
    parser.add_argument(
        "--solidity",
        default="Standard",
        choices=["Fine", "Standard", "Renforcée"],
    )
    parser.add_argument(
        "--fine-details",
        action="store_true",
        help="Active le preset fine_details",
    )
    parser.add_argument(
        "--glb",
        default=str(DEFAULT_GLB),
        help="Chemin GLB preview",
    )
    parser.add_argument(
        "--manifest",
        default=str(DEFAULT_MANIFEST),
        help="Chemin manifest JSON",
    )
    parser.add_argument(
        "--stl",
        default=str(DEFAULT_STL),
        help="Chemin STL fabrication (debug)",
    )
    parser.add_argument(
        "--preview-stl",
        default=str(DEFAULT_PREVIEW_STL),
        help="Chemin STL preview mesh (debug, meme geometrie que GLB)",
    )
    args = parser.parse_args()

    svg_path = Path(args.svg)
    if not svg_path.is_file():
        print(f"SVG introuvable : {svg_path}", file=sys.stderr)
        return 1

    from order_system import generate_preview_tool
    from presets import build_cutter_preset
    from preview_asset import (
        PREVIEW_GEOMETRY_PIPELINE_VERSION,
        build_preview_asset_from_regions,
        build_preview_presentation_regions,
        write_preview_asset_files,
    )
    from svg_utils import load_scaled_polygons_from_bytes

    params = build_cutter_preset(args.depth, args.solidity, args.fine_details)

    summary = generate_preview_tool(
        product_type="cutter",
        svg_bytes=svg_path.read_bytes(),
        params=params,
        width_mm=args.width,
        fine_details=args.fine_details,
        source_type="svg",
        file_name=svg_path.name,
        depth=args.depth,
        solidity=args.solidity,
    )

    if summary.mesh is None or summary.info is None:
        print("Echec : mesh ou info absent.", file=sys.stderr)
        return 1

    if not summary.stl_bytes or len(summary.stl_bytes) < 100:
        print("Echec : STL fabrication vide ou trop petit.", file=sys.stderr)
        return 1

    stl_path = Path(args.stl)
    stl_path.parent.mkdir(parents=True, exist_ok=True)
    stl_path.write_bytes(summary.stl_bytes)

    frame_origin = tuple(float(v) for v in summary.info.cutting_frame_origin)

    try:
        polygons = load_scaled_polygons_from_bytes(
            svg_path.read_bytes(),
            args.width,
            "cutter",
        )
        main = polygons[0]
        regions = build_preview_presentation_regions(
            summary.mesh,
            main,
            params,
            frame_origin,
            semantic_regions=summary.info.semantic_regions,
        )
        import config

        preview_geometry = None
        if config.PREVIEW_SINGLE_MESH_SOURCE and summary.info.semantic_regions is not None:
            product_region = regions.get("product")
            preview_geometry = {
                "source": "production_mesh",
                "pipelineVersion": PREVIEW_GEOMETRY_PIPELINE_VERSION,
                "optimized": False,
                "faceCount": int(len(product_region.faces)) if product_region is not None else 0,
            }
        preview_result = build_preview_asset_from_regions(
            regions,
            frame_origin,
            "cutter",
            fixture_id=FIXTURE_ID,
            model_url=WEB_MODEL_URL,
            preview_geometry=preview_geometry,
            enforce_face_budget=not config.PREVIEW_SINGLE_MESH_SOURCE,
        )
    except ValueError as error:
        print(f"Echec build_preview_asset : {error}", file=sys.stderr)
        return 1

    write_preview_asset_files(preview_result, args.glb, args.manifest)

    preview_stl_path = Path(args.preview_stl)
    preview_stl_path.parent.mkdir(parents=True, exist_ok=True)
    preview_stl_path.write_bytes(preview_result.preview_mesh.export(file_type="stl"))

    manifest = preview_result.manifest
    print(f"GLB preview : {args.glb}")
    print(f"Manifest    : {args.manifest}")
    print(f"STL fab     : {stl_path}")
    print(f"STL preview : {preview_stl_path}")
    try:
        svg_label = svg_path.resolve().relative_to(ROOT.resolve())
    except ValueError:
        svg_label = svg_path
    print(f"  Source SVG : {svg_label}")
    print(f"  Faces GLB  : {manifest['metrics']['faceCount']:,}")
    print(f"  Taille GLB : {manifest['metrics']['fileSizeBytes']:,} octets")
    print(f"  Hauteur    : {summary.height_mm:.1f} mm")
    print(f"  Etanche    : {summary.watertight}")
    if summary.info.messages:
        for message in summary.info.messages:
            print(f"  - {message}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
