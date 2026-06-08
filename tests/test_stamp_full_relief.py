"""Tests du mode tampon « motif plein »."""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from image_vectorizer import (
    fill_stroke_annuli_for_full_relief,
    pil_to_bgr,
    polygons_to_svg,
    prepare_stamp_polygons,
    vectorize_cropped_image,
    VectorizeSettings,
)
from PIL import Image, ImageDraw

from stamp_engine import (
    STAMP_MODE_FULL,
    STAMP_MODE_OUTLINE,
    build_embossed_relief,
    build_outline_relief,
    build_params_from_simple,
    compute_stack,
    load_svg_as_flat_polygons,
    motif_layout,
    build_stem_neck_and_subbase,
    head_radii,
)


def test_full_relief_has_more_volume_than_outline_on_stroke() -> None:
    img = Image.new("RGB", (220, 220), "white")
    draw = ImageDraw.Draw(img)
    draw.ellipse([50, 50, 170, 170], outline="black", width=18)
    settings = VectorizeSettings(
        threshold=128,
        use_otsu=True,
        invert=False,
        denoise=0,
        contour_cleanup=0,
        auto_trim=False,
        min_area_px=50,
    )
    result = vectorize_cropped_image(pil_to_bgr(img), settings)
    polys_full = prepare_stamp_polygons(result.polygons, STAMP_MODE_FULL, 0)
    polys_outline = prepare_stamp_polygons(result.polygons, STAMP_MODE_OUTLINE, 0)
    full_area = sum(poly.area for poly in polys_full)
    outline_area = sum(poly.area for poly in polys_outline)
    assert full_area > outline_area * 1.3

    svg = polygons_to_svg(polys_full).encode("utf-8")
    with tempfile.NamedTemporaryFile(suffix=".svg", delete=False) as tmp:
        tmp.write(svg)
        path = tmp.name

    params_full = build_params_from_simple(
        STAMP_MODE_FULL, "Standard", "Standard", False
    )
    params_outline = build_params_from_simple(
        STAMP_MODE_OUTLINE, "Standard", "Standard", False
    )
    polys_full = load_svg_as_flat_polygons(path, params_full)
    polys_full = fill_stroke_annuli_for_full_relief(polys_full)
    polys_outline = prepare_stamp_polygons(result.polygons, STAMP_MODE_OUTLINE, 0)

    layout = motif_layout(polys_full)
    cx, cy = layout["center"]
    handle_r = params_full.handle_diameter / 2.0
    rx, ry = head_radii(layout, params_full)
    _, _, neck_info = build_stem_neck_and_subbase(
        cx, cy, layout, params_full, handle_r
    )
    head_bottom = neck_info.z_top - params_full.part_overlap
    stack, _, _ = compute_stack(
        params_full, rx, ry, handle_r, head_bottom=head_bottom
    )

    relief_full = build_embossed_relief(polys_full, stack, params_full)
    relief_outline = build_outline_relief(polys_outline, stack, params_outline)
    assert relief_full.volume > relief_outline.volume


if __name__ == "__main__":
    test_full_relief_has_more_volume_than_outline_on_stroke()
    print("OK stamp full relief")
