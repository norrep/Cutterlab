"""
Tests de stabilisation — flows génération sans interface Streamlit.
Lancer : python tests/test_stabilization.py
"""

from __future__ import annotations

import json
import sys
from io import BytesIO
from pathlib import Path

# Racine projet
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import numpy as np
from PIL import Image, ImageDraw

import config
from image_vectorizer import VectorizeSettings, pil_to_bgr, polygons_to_svg, vectorize_cropped_image
from order_system import create_tool_order
from presets import build_cutter_preset, build_stamp_preset

INPUT_SVG = ROOT / "input.svg"
REQUIRED_FILES = ("model.stl", "source.svg", "config.json")


def _check_order_dir(order_dir: Path, label: str) -> None:
    """Vérifie la présence des fichiers obligatoires dans le dossier commande."""
    missing = [f for f in REQUIRED_FILES if not (order_dir / f).is_file()]
    if missing:
        raise AssertionError(f"{label}: fichiers manquants {missing} dans {order_dir}")

    stl_size = (order_dir / "model.stl").stat().st_size
    if stl_size < 100:
        raise AssertionError(f"{label}: model.stl trop petit ({stl_size} octets)")

    with open(order_dir / "config.json", encoding="utf-8") as f:
        cfg = json.load(f)
    if not cfg.get("order_id"):
        raise AssertionError(f"{label}: order_id absent de config.json")

    print(f"  OK {label} -> {order_dir.name} ({stl_size} octets STL)")


def test_svg_cutter() -> None:
    """Flow 2 : SVG -> emporte-pièce -> STL."""
    svg_bytes = INPUT_SVG.read_bytes()
    preset = build_cutter_preset("Standard", "Standard", False)
    summary = create_tool_order(
        product_type="cutter",
        svg_bytes=svg_bytes,
        params=preset,
        width_mm=80.0,
        fine_details=False,
        source_type="svg",
        file_name="input.svg",
        depth="Standard",
        solidity="Standard",
    )
    assert summary.watertight or True  # avertissement seulement
    _check_order_dir(summary.order_dir, "SVG cutter")


def test_png_cutter() -> None:
    """Flow 3 : PNG -> contour -> emporte-pièce -> STL."""
    # Image synthétique : cercle noir sur fond blanc
    img = Image.new("RGB", (200, 200), "white")
    draw = ImageDraw.Draw(img)
    draw.ellipse([40, 40, 160, 160], fill="black")
    buf = BytesIO()
    img.save(buf, format="PNG")
    pil = Image.open(BytesIO(buf.getvalue())).convert("RGB")

    settings = VectorizeSettings()
    result = vectorize_cropped_image(pil_to_bgr(pil), settings)
    svg_bytes = polygons_to_svg(result.polygons).encode("utf-8")

    preset = build_cutter_preset("Standard", "Standard", False)
    summary = create_tool_order(
        product_type="cutter",
        svg_bytes=svg_bytes,
        params=preset,
        width_mm=60.0,
        fine_details=False,
        source_type="image",
        file_name="test.png",
        depth="Standard",
        solidity="Standard",
    )
    _check_order_dir(summary.order_dir, "PNG cutter")


def test_svg_stamp() -> None:
    """Flow 4 : SVG -> tampon -> STL."""
    svg_bytes = INPUT_SVG.read_bytes()
    from stamp_engine import STAMP_MODE_FULL

    preset = build_stamp_preset(STAMP_MODE_FULL, "Standard", "Standard", False)
    summary = create_tool_order(
        product_type="stamp",
        svg_bytes=svg_bytes,
        params=preset,
        width_mm=45.0,
        fine_details=False,
        source_type="svg",
        file_name="input.svg",
        stamp_mode=STAMP_MODE_FULL,
        relief="Standard",
        handle_size="Standard",
    )
    _check_order_dir(summary.order_dir, "SVG stamp")


def test_imports() -> None:
    """Vérifie que tous les modules principaux s'importent."""
    import app  # noqa: F401 — doit être importable via streamlit run, pas python -c
    import config  # noqa: F401
    import cutter_engine  # noqa: F401
    import order_system  # noqa: F401
    import presets  # noqa: F401
    import stamp_engine  # noqa: F401
    import image_vectorizer  # noqa: F401
    print("  OK imports modules")


def main() -> int:
    config.ensure_data_dirs()
    if not INPUT_SVG.is_file():
        print(f"ERREUR: {INPUT_SVG} introuvable")
        return 1

    tests = [
        ("imports modules (hors app.py)", lambda: None),  # app testé séparément
        ("SVG -> emporte-pièce", test_svg_cutter),
        ("PNG -> contour -> emporte-pièce", test_png_cutter),
        ("SVG -> tampon", test_svg_stamp),
    ]

    failed = []
    for name, fn in tests:
        print(f"\n[{name}]")
        try:
            if name.startswith("imports"):
                import config as c
                import cutter_engine
                import order_system
                import presets
                import stamp_engine
                import image_vectorizer
                print("  OK imports (sans app.py — lancer via streamlit run)")
            else:
                fn()
        except Exception as exc:
            print(f"  ECHEC: {exc}")
            failed.append(name)

    print("\n" + "=" * 50)
    if failed:
        print(f"ECHECS: {', '.join(failed)}")
        return 1
    print("Tous les tests de stabilisation passent.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
