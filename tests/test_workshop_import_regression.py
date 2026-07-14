"""Régression import Atelier — diagnostic et parité SVG/PNG/JPG."""

from __future__ import annotations

import sys
from pathlib import Path
from unittest.mock import patch

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
FIXTURES = ROOT / "fixtures"


@pytest.fixture
def star_svg() -> bytes:
    return (FIXTURES / "test-star.svg").read_bytes()


@pytest.fixture
def star_png() -> bytes:
    path = FIXTURES / "test-star.png"
    if not path.is_file():
        pytest.skip("fixtures/test-star.png absent")
    return path.read_bytes()


def test_ergonomics_bridge_tolerates_b3_cutter_params() -> None:
    from cutter_engine import CutterParams
    from core.engineering_intelligence.ergonomics_bridge import apply_ergonomics_physical
    from core.manufacturing_intelligence.ergonomics_mapping import ErgonomicsPhysicalParameters

    params = CutterParams()
    physical = ErgonomicsPhysicalParameters(
        handle_width_mm=5.0,
        handle_height_mm=4.5,
        handle_top_chamfer_mm=0.85,
        handle_transition_chamfer_mm=0.75,
        upper_edge_radius_mm=1.0,
        lower_transition_radius_mm=0.8,
        lower_chamfer_mm=0.6,
        grip_relief_depth_mm=0.0,
        grip_relief_enabled=False,
        cleaning_clearance_mm=1.0,
        open_handle=False,
        pressure_spread_factor=1.0,
        source="test",
        profile_version="test",
        assumptions=(),
    )

    result = apply_ergonomics_physical(params, physical)
    assert result.cutter_params.rim_thickness == 5.0
    assert result.cutter_params.rim_height == 4.5
    assert not hasattr(result.cutter_params, "handle_top_chamfer_mm")


def test_import_svg_success(star_svg, tmp_path: Path) -> None:
    from core.workshop_import_service import WorkshopImportRequest, import_workshop_drawing

    result = import_workshop_drawing(
        WorkshopImportRequest(
            file_name="test-star.svg",
            file_bytes=star_svg,
            mime_type="image/svg+xml",
            output_dir=tmp_path,
            session_id="reg-svg",
            width_mm=80.0,
        )
    )

    assert result.ok, (result.error_code, result.stage, result.debug_message, result.error)
    assert result.manifest is not None
    assert (tmp_path / "model.glb").is_file()
    assert (tmp_path / "manifest.preview.json").is_file()


def test_import_png_success(star_png, tmp_path: Path) -> None:
    from core.workshop_import_service import WorkshopImportRequest, import_workshop_drawing

    result = import_workshop_drawing(
        WorkshopImportRequest(
            file_name="test-star.png",
            file_bytes=star_png,
            mime_type="image/png",
            output_dir=tmp_path,
            session_id="reg-png",
            width_mm=80.0,
        )
    )

    assert result.ok, (result.error_code, result.stage, result.debug_message, result.error)
    assert result.source_type == "image"
    assert (tmp_path / "model.glb").is_file()


def test_mesh_failure_is_not_analyze_failed(star_svg, tmp_path: Path) -> None:
    from core.workshop_import_service import WorkshopImportRequest, import_workshop_drawing

    with patch(
        "core.workshop_import_service.generate_preview_tool",
        side_effect=__import__(
            "core.mesh_rib_anchor_validation", fromlist=["RibAnchorValidationError"]
        ).RibAnchorValidationError("rib anchor test"),
    ):
        result = import_workshop_drawing(
            WorkshopImportRequest(
                file_name="test-star.svg",
                file_bytes=star_svg,
                output_dir=tmp_path,
                session_id="reg-mesh-fail",
                width_mm=80.0,
            )
        )

    assert result.ok is False
    assert result.error_code == "mesh_failed"
    assert result.stage == "preview_asset"
    assert "rib anchor test" in (result.debug_message or "")


def test_invalid_file_returns_analyze_failed(tmp_path: Path) -> None:
    from core.workshop_import_service import WorkshopImportRequest, import_workshop_drawing

    result = import_workshop_drawing(
        WorkshopImportRequest(
            file_name="empty.svg",
            file_bytes=b"   ",
            mime_type="image/svg+xml",
            output_dir=tmp_path,
            session_id="reg-empty",
            width_mm=80.0,
        )
    )

    assert result.ok is False
    assert result.error_code == "analyze_failed"
    assert result.stage == "contour_extract"


def test_import_result_exposes_stage_on_failure(star_svg, tmp_path: Path) -> None:
    from core.workshop_import_service import WorkshopImportRequest, import_workshop_drawing

    with patch(
        "core.workshop_import_service.write_preview_asset_files",
        side_effect=ValueError("GLB export broken"),
    ):
        result = import_workshop_drawing(
            WorkshopImportRequest(
                file_name="test-star.svg",
                file_bytes=star_svg,
                output_dir=tmp_path,
                session_id="reg-glb-fail",
                width_mm=80.0,
            )
        )

    assert result.ok is False
    assert result.error_code == "preview_failed"
    assert result.stage == "preview_asset"
    assert "GLB export broken" in (result.error or "")


def test_production_preview_baseline_not_used_by_workshop_import_legacy(star_svg, tmp_path: Path) -> None:
    """En mode legacy, le chemin production_mesh_static ne doit pas s'exécuter."""
    import config
    from core.workshop_import_service import WorkshopImportRequest, import_workshop_drawing
    from preview_asset import PREVIEW_PRODUCTION_MESH_STATIC_VERSION

    with patch.object(config, "PREVIEW_PIPELINE_MODE", "legacy"):
        with patch(
            "preview_asset.build_production_mesh_static_preview_asset",
            side_effect=AssertionError("production static must not run in legacy"),
        ):
            result = import_workshop_drawing(
                WorkshopImportRequest(
                    file_name="test-star.svg",
                    file_bytes=star_svg,
                    output_dir=tmp_path,
                    session_id="reg-no-baseline",
                    width_mm=80.0,
                )
            )

    assert result.ok, result.error
    assert (
        result.manifest.get("previewGeometry", {}).get("pipelineVersion")
        != PREVIEW_PRODUCTION_MESH_STATIC_VERSION
    )
