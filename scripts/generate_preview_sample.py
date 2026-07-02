#!/usr/bin/env python3
"""
Génère un STL d'exemple pour la preview Atelier (Next.js / R3F).

Utilise le moteur Python existant (order_system → cutter_engine) sans Streamlit
ni API.

Usage (depuis la racine du dépôt) :
  python scripts/generate_preview_sample.py
  python scripts/generate_preview_sample.py examples/coeur.svg --width 70

Sortie :
  apps/web/public/preview/sample-cutter.stl
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

DEFAULT_SVG = ROOT / "input.svg"
DEFAULT_OUTPUT = ROOT / "apps" / "web" / "public" / "preview" / "sample-cutter.stl"


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Génère un emporte-pièce STL d'exemple via le moteur Python.",
    )
    parser.add_argument(
        "svg",
        nargs="?",
        default=str(DEFAULT_SVG),
        help=f"SVG source (défaut : {DEFAULT_SVG.relative_to(ROOT)})",
    )
    parser.add_argument(
        "--width",
        type=float,
        default=80.0,
        help="Largeur de découpe cible en mm (défaut : 80, aligné Atelier)",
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
        "-o",
        "--output",
        default=str(DEFAULT_OUTPUT),
        help="Chemin du STL de sortie",
    )
    args = parser.parse_args()

    svg_path = Path(args.svg)
    if not svg_path.is_file():
        print(f"SVG introuvable : {svg_path}", file=sys.stderr)
        return 1

    from order_system import generate_preview_tool
    from presets import build_cutter_preset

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

    if not summary.stl_bytes or len(summary.stl_bytes) < 100:
        print("Échec : STL vide ou trop petit.", file=sys.stderr)
        return 1

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_bytes(summary.stl_bytes)

    print(f"STL écrit : {output_path}")
    print(f"  Source SVG : {svg_path.relative_to(ROOT)}")
    print(f"  Taille fichier : {len(summary.stl_bytes):,} octets")
    print(f"  Hauteur pièce : {summary.height_mm:.1f} mm")
    print(f"  Maillage étanche : {summary.watertight}")
    if summary.info and summary.info.messages:
        for message in summary.info.messages:
            print(f"  - {message}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
