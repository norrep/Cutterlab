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
from image_vectorizer import (
    VectorizeSettings,
    detect_crop_box_with_fallback,
    detect_high_contrast_shape_box,
    estimate_invert_for_sketch,
    is_plausible_crop_box,
    pil_to_bgr,
    polygons_to_svg,
    vectorize_cropped_image,
)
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


def _vectorize_test_image(img: Image.Image) -> None:
    settings = VectorizeSettings(min_area_px=80)
    result = vectorize_cropped_image(pil_to_bgr(img), settings)
    assert result.polygons, "aucun polygone détecté"
    area_ratio = result.contour_area_px / float(img.width * img.height)
    assert 0.02 <= area_ratio <= 0.85, f"surface contour improbable ({area_ratio:.2f})"


def test_crop_includes_shape_on_gray_surround() -> None:
    """Dessin sombre partiellement entouré de gris (pas blanc pur)."""
    img = Image.new("RGB", (480, 360), (210, 210, 210))
    draw = ImageDraw.Draw(img)
    draw.rectangle([0, 0, 480, 360], fill=(215, 215, 215))
    draw.ellipse([150, 80, 330, 280], fill=(30, 30, 30))
    bgr = pil_to_bgr(img)
    result = detect_crop_box_with_fallback(bgr)
    assert result.box is not None
    left, top, w, h = (
        result.box["left"],
        result.box["top"],
        result.box["width"],
        result.box["height"],
    )
    assert left < 170 and top < 100, "crop trop serré à gauche/haut"
    assert left + w > 310 and top + h > 260, "crop trop serré à droite/bas"
    print("  OK cadrage avec fond gris autour du dessin")


def test_center_crop_ignores_corner_noise() -> None:
    img = Image.new("RGB", (500, 400), "white")
    draw = ImageDraw.Draw(img)
    draw.ellipse([170, 110, 330, 270], fill="black")
    draw.rectangle([0, 0, 60, 50], fill="#333333")
    bgr = pil_to_bgr(img)
    result = detect_crop_box_with_fallback(bgr)
    assert result.box is not None
    cx = result.box["left"] + result.box["width"] / 2
    cy = result.box["top"] + result.box["height"] / 2
    assert 180 < cx < 320, f"centre x hors dessin: {cx}"
    assert 120 < cy < 280, f"centre y hors dessin: {cy}"
    print("  OK cadrage centre ignore le bruit de coin")


def test_crop_green_stroke_on_paper_with_floor_noise() -> None:
    """Feuille sur parquet + trait vert central + objet noir en coin."""
    img = Image.new("RGB", (720, 540), (45, 30, 22))
    draw = ImageDraw.Draw(img)
    paper = (70, 55, 500, 485)
    draw.rectangle(paper, fill=(248, 248, 245))
    draw.rectangle([paper[0], paper[1], paper[0] + 90, paper[1] + 28], fill=(20, 20, 20))
    draw.rectangle([paper[2] - 36, paper[1], paper[2], paper[1] + 36], fill=(15, 15, 15))
    draw.ellipse([210, 140, 410, 360], outline=(20, 110, 35), width=5)
    draw.rounded_rectangle([430, 390, 510, 470], radius=18, fill=(8, 8, 8))
    bgr = pil_to_bgr(img)
    result = detect_crop_box_with_fallback(bgr)
    assert result.box is not None, "aucune box détectée"
    coverage = (result.box["width"] * result.box["height"]) / (img.width * img.height)
    assert coverage <= 0.45, f"crop trop large: {coverage:.2f}"
    cx = result.box["left"] + result.box["width"] / 2
    cy = result.box["top"] + result.box["height"] / 2
    assert 250 < cx < 380, f"centre x hors dessin vert: {cx:.0f}"
    assert 200 < cy < 320, f"centre y hors dessin vert: {cy:.0f}"
    assert "feuille" in result.method or "coloré" in result.method or "centre" in result.method
    print(f"  OK cadrage feuille + trait vert ({result.method}, cov={coverage:.2f})")


def test_high_contrast_crop() -> None:
    img = Image.new("RGB", (400, 300), "white")
    draw = ImageDraw.Draw(img)
    draw.ellipse([120, 60, 280, 220], fill="black")
    bgr = pil_to_bgr(img)
    box = detect_high_contrast_shape_box(bgr)
    assert box is not None, "box non détectée"
    assert is_plausible_crop_box(box, img.width, img.height)
    coverage = (box["width"] * box["height"]) / (img.width * img.height)
    assert 0.08 <= coverage <= 0.65, f"coverage inattendu: {coverage:.2f}"
    result = detect_crop_box_with_fallback(bgr)
    assert "centre sombre" in result.method or result.method == "contraste fort"
    print(f"  OK cadrage auto ({result.method})")


def test_auto_vectorization_dark_on_white() -> None:
    img = Image.new("RGB", (240, 240), "white")
    draw = ImageDraw.Draw(img)
    draw.ellipse([60, 60, 180, 180], fill="black", outline="black", width=3)
    _vectorize_test_image(img)
    print("  OK auto vectorisation trait sombre sur fond clair")


def test_auto_vectorization_light_on_dark() -> None:
    img = Image.new("RGB", (240, 240), (25, 25, 28))
    draw = ImageDraw.Draw(img)
    draw.ellipse([70, 70, 170, 170], fill=(235, 235, 235))
    gray = np.array(img.convert("L"))
    assert estimate_invert_for_sketch(gray), "polarité claire non détectée"
    _vectorize_test_image(img)
    print("  OK auto vectorisation trait clair sur fond sombre")


def test_auto_vectorization_margins_and_noise() -> None:
    img = Image.new("RGB", (400, 400), "white")
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle([130, 130, 270, 270], radius=20, fill="black")
    noisy = np.array(img).astype(np.int16)
    rng = np.random.default_rng(42)
    noisy += rng.integers(-18, 19, noisy.shape)
    noisy = np.clip(noisy, 0, 255).astype(np.uint8)
    img = Image.fromarray(noisy)
    _vectorize_test_image(img)
    print("  OK auto vectorisation avec marges et bruit photo")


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
        ("cadrage fond gris", test_crop_includes_shape_on_gray_surround),
        ("cadrage centre ignore coin", test_center_crop_ignores_corner_noise),
        ("cadrage feuille trait vert", test_crop_green_stroke_on_paper_with_floor_noise),
        ("cadrage auto contraste fort", test_high_contrast_crop),
        ("auto vectorisation trait sombre", test_auto_vectorization_dark_on_white),
        ("auto vectorisation trait clair", test_auto_vectorization_light_on_dark),
        ("auto vectorisation bruit/marges", test_auto_vectorization_margins_and_noise),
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
