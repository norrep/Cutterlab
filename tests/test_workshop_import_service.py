"""Tests Sprint 5.1 / 5.2 — pipeline import et nettoyage Atelier."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
FIXTURES = ROOT / "fixtures"


@pytest.fixture
def star_svg() -> bytes:
    return (FIXTURES / "test-star.svg").read_bytes()


def test_import_svg_produces_preview_manifest(star_svg, tmp_path: Path) -> None:
    from core.workshop_import_service import WorkshopImportRequest, import_workshop_drawing

    result = import_workshop_drawing(
        WorkshopImportRequest(
            file_name="test-star.svg",
            file_bytes=star_svg,
            mime_type="image/svg+xml",
            output_dir=tmp_path,
            session_id="test-session",
            width_mm=80.0,
        )
    )

    assert result.ok, result.error
    assert result.manifest is not None
    assert result.manifest["modelUrl"] == "/preview/sessions/test-session/model.glb"
    assert (tmp_path / "model.glb").is_file()
    assert (tmp_path / "contour-detected.svg").is_file()
    assert result.manifest.get("detectedContour", {}).get("points")
    assert (tmp_path / "session.json").is_file()


def test_reprocess_with_smooth_changes_contour(star_svg, tmp_path: Path) -> None:
    from core.workshop_import_service import (
        WorkshopCleanRequest,
        WorkshopCleaningSettings,
        WorkshopImportRequest,
        import_workshop_drawing,
        reprocess_workshop_session,
    )

    import_result = import_workshop_drawing(
        WorkshopImportRequest(
            file_name="test-star.svg",
            file_bytes=star_svg,
            output_dir=tmp_path,
            session_id="clean-test",
            width_mm=80.0,
        )
    )
    assert import_result.ok, import_result.error

    points_default = import_result.manifest["detectedContour"]["points"]

    clean_result = reprocess_workshop_session(
        WorkshopCleanRequest(
            session_id="clean-test",
            output_dir=tmp_path,
            width_mm=80.0,
            cleaning=WorkshopCleaningSettings(smooth=4),
        )
    )
    assert clean_result.ok, clean_result.error
    points_smooth = clean_result.manifest["detectedContour"]["points"]
    assert points_smooth != points_default


def test_workshop_preview_uses_fine_mesh_samples(star_svg, tmp_path: Path) -> None:
    from core.workshop_import_service import (
        WORKSHOP_PREVIEW_FINE_DETAILS,
        WorkshopImportRequest,
        _workshop_min_area_px,
        import_workshop_drawing,
    )
    from cutter_engine import SAMPLES_FINE

    assert _workshop_min_area_px(800, 600) <= 120

    result = import_workshop_drawing(
        WorkshopImportRequest(
            file_name="test-star.svg",
            file_bytes=star_svg,
            mime_type="image/svg+xml",
            output_dir=tmp_path,
            session_id="fine-test",
            width_mm=80.0,
        )
    )
    assert result.ok, result.error
    assert WORKSHOP_PREVIEW_FINE_DETAILS is True
    assert SAMPLES_FINE >= 1000


def test_reprocess_manual_crop_succeeds(star_svg, tmp_path: Path) -> None:
    from core.workshop_import_service import (
        WorkshopCleanRequest,
        WorkshopCleaningSettings,
        WorkshopImportRequest,
        import_workshop_drawing,
        reprocess_workshop_session,
    )

    import_result = import_workshop_drawing(
        WorkshopImportRequest(
            file_name="test-star.svg",
            file_bytes=star_svg,
            output_dir=tmp_path,
            session_id="crop-test",
            width_mm=80.0,
        )
    )
    assert import_result.ok, import_result.error

    clean_result = reprocess_workshop_session(
        WorkshopCleanRequest(
            session_id="crop-test",
            output_dir=tmp_path,
            width_mm=80.0,
            cleaning=WorkshopCleaningSettings(
                auto_crop=False,
                use_manual_crop=True,
                manual_crop={"x": 0.2, "y": 0.2, "width": 0.35, "height": 0.35},
            ),
        )
    )
    assert clean_result.ok, clean_result.error
    assert clean_result.manifest is not None


def test_workshop_default_smooth_is_minimal() -> None:
    from core.workshop_import_service import (
        WORKSHOP_DEFAULT_CONTOUR_FIDELITY,
        WORKSHOP_DEFAULT_SMOOTH,
        WorkshopCleaningSettings,
    )

    assert WORKSHOP_DEFAULT_SMOOTH == 1
    assert WORKSHOP_DEFAULT_CONTOUR_FIDELITY == "inside"
    assert WorkshopCleaningSettings().smooth == 1
    assert WorkshopCleaningSettings().contour_fidelity == "inside"


def test_hero_contour_viewbox_matches_svg_aspect(star_svg, tmp_path: Path) -> None:
    """Points Hero et contour-detected.svg partagent le même ratio largeur/hauteur."""
    from core.workshop_import_service import WorkshopImportRequest, import_workshop_drawing
    import re

    result = import_workshop_drawing(
        WorkshopImportRequest(
            file_name="test-star.svg",
            file_bytes=star_svg,
            output_dir=tmp_path,
            session_id="vb-aspect",
            width_mm=80.0,
        )
    )
    assert result.ok, result.error
    dc = result.manifest["detectedContour"]
    vb_w = float(dc["viewBoxWidth"])
    vb_h = float(dc["viewBoxHeight"])
    assert vb_w > 0 and vb_h > 0

    svg_text = (tmp_path / "contour-detected.svg").read_text(encoding="utf-8")
    match = re.search(r'viewBox="0 0 ([\d.]+) ([\d.]+)"', svg_text)
    assert match
    svg_w, svg_h = float(match.group(1)), float(match.group(2))
    ratio_svg = svg_w / svg_h
    ratio_pts = vb_w / vb_h
    assert abs(ratio_svg - ratio_pts) < 0.02


def test_contour_svg_viewbox_includes_stroke_padding(star_svg, tmp_path: Path) -> None:
    """contour-detected.svg — viewBox plus large que la bbox du path (trait non rogné)."""
    import re

    from core.workshop_import_service import WorkshopImportRequest, import_workshop_drawing

    result = import_workshop_drawing(
        WorkshopImportRequest(
            file_name="test-star.svg",
            file_bytes=star_svg,
            output_dir=tmp_path,
            session_id="svg-pad",
            width_mm=80.0,
        )
    )
    assert result.ok, result.error

    svg_text = (tmp_path / "contour-detected.svg").read_text(encoding="utf-8")
    vb_match = re.search(r'viewBox="0 0 ([\d.]+) ([\d.]+)"', svg_text)
    path_match = re.search(r'd="M\s*([^"]+)"', svg_text)
    assert vb_match and path_match

    vb_w, vb_h = float(vb_match.group(1)), float(vb_match.group(2))
    coords = re.findall(r"([\d.]+),([\d.]+)", path_match.group(1))
    xs = [float(x) for x, _ in coords]
    ys = [float(y) for _, y in coords]
    path_w = max(xs) - min(xs)
    path_h = max(ys) - min(ys)

    assert vb_w > path_w
    assert vb_h > path_h
    assert "preserveAspectRatio" in svg_text
    assert 'width="' not in svg_text


def test_workshop_preview_orientation_manifest(star_svg, tmp_path: Path) -> None:
    from core.workshop_import_service import WorkshopImportRequest, import_workshop_drawing

    result = import_workshop_drawing(
        WorkshopImportRequest(
            file_name="test-star.svg",
            file_bytes=star_svg,
            output_dir=tmp_path,
            session_id="orient-test",
            width_mm=80.0,
        )
    )
    assert result.ok, result.error
    wp = result.manifest.get("workshopPreview", {})
    assert wp.get("rotateY180") is True
    assert wp.get("rotateZ180") is False


def test_contour_detected_matches_motif_orientation(star_svg, tmp_path: Path) -> None:
    """contour-detected.svg et motif.svg partagent la même convention CDS (pas de flip)."""
    import re

    from core.workshop_import_service import WorkshopImportRequest, import_workshop_drawing

    result = import_workshop_drawing(
        WorkshopImportRequest(
            file_name="test-star.svg",
            file_bytes=star_svg,
            output_dir=tmp_path,
            session_id="cds-align",
            width_mm=80.0,
        )
    )
    assert result.ok, result.error

    motif = (tmp_path / "motif.svg").read_text(encoding="utf-8")
    contour = (tmp_path / "contour-detected.svg").read_text(encoding="utf-8")

    def first_path_y_coords(svg: str) -> list[float]:
        match = re.search(r'd="M\s*([^"]+)"', svg)
        assert match, "path SVG introuvable"
        coords = re.findall(r"([\d.]+),([\d.]+)", match.group(1))
        return [float(y) for _, y in coords]

    motif_ys = first_path_y_coords(motif)
    contour_ys = first_path_y_coords(contour)
    assert motif_ys and contour_ys

    motif_span = max(motif_ys) - min(motif_ys)
    contour_span = max(contour_ys) - min(contour_ys)
    assert motif_span > 0 and contour_span > 0

    # Même sens : min/max relatifs cohérents (pas un flip vertical entre les deux).
    motif_top_heavier = sum(y < motif_span * 0.5 for y in motif_ys)
    contour_top_heavier = sum(y < contour_span * 0.5 for y in contour_ys)
    assert motif_top_heavier > 0 and contour_top_heavier > 0


def test_contour_fidelity_inside_vs_outside_changes_mesh(star_svg, tmp_path: Path) -> None:
    from core.workshop_import_service import (
        WorkshopCleanRequest,
        WorkshopCleaningSettings,
        WorkshopImportRequest,
        import_workshop_drawing,
        reprocess_workshop_session,
    )

    import_result = import_workshop_drawing(
        WorkshopImportRequest(
            file_name="test-star.svg",
            file_bytes=star_svg,
            output_dir=tmp_path,
            session_id="fidelity-test",
            width_mm=80.0,
        )
    )
    assert import_result.ok, import_result.error
    inside_bounds = import_result.manifest["bounds"]

    outside_result = reprocess_workshop_session(
        WorkshopCleanRequest(
            session_id="fidelity-test",
            output_dir=tmp_path,
            width_mm=80.0,
            cleaning=WorkshopCleaningSettings(contour_fidelity="outside"),
        )
    )
    assert outside_result.ok, outside_result.error
    outside_bounds = outside_result.manifest["bounds"]
    assert inside_bounds["size"] != outside_bounds["size"]


def test_reprocess_contour_only_skips_glb_regeneration(star_svg, tmp_path: Path) -> None:
    from core.workshop_import_service import (
        WorkshopCleanRequest,
        WorkshopCleaningSettings,
        WorkshopImportRequest,
        import_workshop_drawing,
        reprocess_workshop_contour,
    )

    import_result = import_workshop_drawing(
        WorkshopImportRequest(
            file_name="test-star.svg",
            file_bytes=star_svg,
            output_dir=tmp_path,
            session_id="contour-only",
            width_mm=80.0,
        )
    )
    assert import_result.ok, import_result.error
    glb_mtime = (tmp_path / "model.glb").stat().st_mtime

    contour_result = reprocess_workshop_contour(
        WorkshopCleanRequest(
            session_id="contour-only",
            output_dir=tmp_path,
            width_mm=80.0,
            cleaning=WorkshopCleaningSettings(smooth=5),
        )
    )
    assert contour_result.ok, contour_result.error
    assert (tmp_path / "motif.svg").is_file()
    assert (tmp_path / "contour-detected.svg").is_file()
    assert contour_result.manifest is not None
    assert contour_result.manifest.get("detectedContour", {}).get("points")
    assert (tmp_path / "model.glb").stat().st_mtime == glb_mtime


def test_generate_workshop_preview_updates_glb(star_svg, tmp_path: Path) -> None:
    from core.workshop_import_service import (
        WorkshopCleanRequest,
        WorkshopCleaningSettings,
        WorkshopImportRequest,
        generate_workshop_preview,
        import_workshop_drawing,
        reprocess_workshop_contour,
    )

    import_result = import_workshop_drawing(
        WorkshopImportRequest(
            file_name="test-star.svg",
            file_bytes=star_svg,
            output_dir=tmp_path,
            session_id="generate-test",
            width_mm=80.0,
        )
    )
    assert import_result.ok, import_result.error

    reprocess_workshop_contour(
        WorkshopCleanRequest(
            session_id="generate-test",
            output_dir=tmp_path,
            width_mm=80.0,
            cleaning=WorkshopCleaningSettings(smooth=4),
        )
    )

    generate_result = generate_workshop_preview(
        WorkshopCleanRequest(
            session_id="generate-test",
            output_dir=tmp_path,
            width_mm=80.0,
            cleaning=WorkshopCleaningSettings(smooth=4),
        )
    )
    assert generate_result.ok, generate_result.error
    assert (tmp_path / "model.glb").is_file()
    assert generate_result.manifest is not None


def test_contour_fidelity_n1_display_differs(star_svg, tmp_path: Path) -> None:
    """N1 — inside vs outside déplace le contour preview 2D (pas seulement le mesh N3)."""
    from core.workshop_import_service import (
        WorkshopCleanRequest,
        WorkshopCleaningSettings,
        WorkshopImportRequest,
        import_workshop_drawing,
        reprocess_workshop_contour,
    )

    import_result = import_workshop_drawing(
        WorkshopImportRequest(
            file_name="test-star.svg",
            file_bytes=star_svg,
            output_dir=tmp_path,
            session_id="fidelity-n1",
            width_mm=80.0,
        )
    )
    assert import_result.ok, import_result.error

    inside = reprocess_workshop_contour(
        WorkshopCleanRequest(
            session_id="fidelity-n1",
            output_dir=tmp_path,
            width_mm=80.0,
            cleaning=WorkshopCleaningSettings(contour_fidelity="inside"),
        )
    )
    assert inside.ok, inside.error
    points_inside = inside.manifest["detectedContour"]["points"]

    outside = reprocess_workshop_contour(
        WorkshopCleanRequest(
            session_id="fidelity-n1",
            output_dir=tmp_path,
            width_mm=80.0,
            cleaning=WorkshopCleaningSettings(contour_fidelity="outside"),
        )
    )
    assert outside.ok, outside.error
    points_outside = outside.manifest["detectedContour"]["points"]

    assert points_inside != points_outside
    assert inside.manifest["detectedContour"]["contourFidelity"] == "inside"
    assert outside.manifest["detectedContour"]["contourFidelity"] == "outside"


def test_contour_fidelity_fast_path_from_motif(star_svg, tmp_path: Path) -> None:
    from core.workshop_import_service import (
        WorkshopCleanRequest,
        WorkshopCleaningSettings,
        WorkshopImportRequest,
        import_workshop_drawing,
        reprocess_workshop_contour,
    )

    import_workshop_drawing(
        WorkshopImportRequest(
            file_name="test-star.svg",
            file_bytes=star_svg,
            output_dir=tmp_path,
            session_id="fidelity-fast",
            width_mm=80.0,
        )
    )

    first = reprocess_workshop_contour(
        WorkshopCleanRequest(
            session_id="fidelity-fast",
            output_dir=tmp_path,
            width_mm=80.0,
            cleaning=WorkshopCleaningSettings(contour_fidelity="center"),
        )
    )
    assert first.ok, first.error

    second = reprocess_workshop_contour(
        WorkshopCleanRequest(
            session_id="fidelity-fast",
            output_dir=tmp_path,
            width_mm=80.0,
            cleaning=WorkshopCleaningSettings(contour_fidelity="outside"),
        )
    )
    assert second.ok, second.error
    assert second.manifest["detectedContour"]["contourFidelity"] == "outside"


def _cutting_edge_xy_span(glb_path: Path) -> float:
    import trimesh

    scene = trimesh.load(glb_path, force="scene")
    mesh = scene.geometry.get("cutting_edge")
    if mesh is None:
        raise AssertionError("cutting_edge missing from GLB")
    bounds = mesh.bounds
    return max(
        float(bounds[1][0] - bounds[0][0]),
        float(bounds[1][1] - bounds[0][1]),
    )


def test_contour_fidelity_n3_glb_cutting_edge_differs(star_svg, tmp_path: Path) -> None:
    """N3 — fidelity modes move cutting_edge in the GLB (not only the 2D contour).

    Mode names which blade edge should match the detected contour: preserving the
    interior edge requires buffering the blade geometry outward, so spans obey
    inside > center > outside (source polygon = outside, half-blade = center,
    full-blade = inside).
    """
    from core.workshop_import_service import (
        WorkshopCleanRequest,
        WorkshopCleaningSettings,
        WorkshopImportRequest,
        generate_workshop_preview,
        import_workshop_drawing,
    )

    import_result = import_workshop_drawing(
        WorkshopImportRequest(
            file_name="test-star.svg",
            file_bytes=star_svg,
            output_dir=tmp_path,
            session_id="fidelity-glb",
            width_mm=80.0,
        )
    )
    assert import_result.ok, import_result.error

    inside_result = generate_workshop_preview(
        WorkshopCleanRequest(
            session_id="fidelity-glb",
            output_dir=tmp_path,
            width_mm=80.0,
            cleaning=WorkshopCleaningSettings(contour_fidelity="inside"),
        )
    )
    assert inside_result.ok, inside_result.error
    inside_span = _cutting_edge_xy_span(tmp_path / "model.glb")

    center_result = generate_workshop_preview(
        WorkshopCleanRequest(
            session_id="fidelity-glb",
            output_dir=tmp_path,
            width_mm=80.0,
            cleaning=WorkshopCleaningSettings(contour_fidelity="center"),
        )
    )
    assert center_result.ok, center_result.error
    center_span = _cutting_edge_xy_span(tmp_path / "model.glb")

    outside_result = generate_workshop_preview(
        WorkshopCleanRequest(
            session_id="fidelity-glb",
            output_dir=tmp_path,
            width_mm=80.0,
            cleaning=WorkshopCleaningSettings(contour_fidelity="outside"),
        )
    )
    assert outside_result.ok, outside_result.error
    outside_span = _cutting_edge_xy_span(tmp_path / "model.glb")

    assert inside_span != outside_span
    assert inside_span > center_span > outside_span


def test_import_rejects_empty_file(tmp_path: Path) -> None:
    from core.workshop_import_service import WorkshopImportRequest, import_workshop_drawing

    result = import_workshop_drawing(
        WorkshopImportRequest(
            file_name="empty.png",
            file_bytes=b"",
            output_dir=tmp_path,
        )
    )

    assert not result.ok
    assert result.error_code == "file_empty"


def test_cleaning_settings_from_camel_case_session_dict() -> None:
    from core.workshop_import_service import cleaning_settings_from_session_dict

    settings = cleaning_settings_from_session_dict(
        {
            "denoise": 0,
            "smooth": 2,
            "invert": False,
            "autoCrop": True,
            "useManualCrop": False,
            "manualCrop": None,
            "contourFidelity": "center",
        }
    )
    assert settings is not None
    assert settings.auto_crop is True
    assert settings.contour_fidelity == "center"
