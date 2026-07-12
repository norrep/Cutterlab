"""Production Preview Baseline — mesh B3 fidèle, parité mesh/STL/GLB."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

import pytest

from core.mesh_parity import (
    build_parity_report,
    compare_mesh_metrics,
    load_glb_product_mesh,
    load_stl_mesh,
    mesh_body_count,
    restore_print_space,
)
from core.mesh_stl_export import export_production_stl_bytes, significant_face_count
from order_system import generate_preview_tool
from presets import build_cutter_preset
from preview_asset import (
    PREVIEW_PRODUCTION_BASELINE_VERSION,
    build_production_preview_asset,
)

ROOT = Path(__file__).resolve().parent.parent
FIXTURE_STAR = ROOT / "fixtures" / "test-star.svg"


def _generate_summary(svg_path: Path = FIXTURE_STAR, *, width_mm: float = 80.0):
    params = build_cutter_preset("Standard", "Renforcée", fine_details=True)
    return generate_preview_tool(
        product_type="cutter",
        svg_bytes=svg_path.read_bytes(),
        params=params,
        width_mm=width_mm,
        fine_details=True,
        source_type="svg",
        file_name=svg_path.name,
        depth="Standard",
        solidity="Renforcée",
        contour_fidelity="inside",
        workshop_fast=True,
    )


@pytest.fixture
def star_summary():
    return _generate_summary()


def test_production_preview_asset_manifest(star_summary) -> None:
    summary = star_summary
    frame_origin = tuple(float(v) for v in summary.info.cutting_frame_origin)

    result = build_production_preview_asset(
        summary.mesh,
        frame_origin,
        fixture_id="baseline",
        model_url="/preview/dev-production/baseline/model.glb",
    )

    assert result.manifest["previewGeometry"]["pipelineVersion"] == PREVIEW_PRODUCTION_BASELINE_VERSION
    assert result.manifest["previewGeometry"]["regionStrategy"] == "none"
    assert result.manifest["previewGeometry"]["source"] == "production_mesh"
    assert "functionalBand" not in result.manifest
    assert result.manifest["metrics"]["faceCount"] == len(summary.mesh.faces)
    assert set(result.manifest["geometryRegions"].keys()) == {"product"}


def test_production_preview_no_rebuild(star_summary) -> None:
    summary = star_summary
    frame_origin = tuple(float(v) for v in summary.info.cutting_frame_origin)

    with (
        patch("cutter_engine.split_prepared_wall_at_cutting_zone") as mock_clip,
        patch("cutter_engine.build_handle") as mock_handle,
        patch("cutter_engine.build_wall_presentation_parts") as mock_wall_parts,
        patch("preview_asset.build_preview_presentation_regions") as mock_regions,
    ):
        build_production_preview_asset(
            summary.mesh,
            frame_origin,
            fixture_id="no-rebuild",
            model_url="/preview/no-rebuild.glb",
        )
        mock_clip.assert_not_called()
        mock_handle.assert_not_called()
        mock_wall_parts.assert_not_called()
        mock_regions.assert_not_called()


def test_mesh_stl_glb_parity(star_summary) -> None:
    summary = star_summary
    frame_origin = tuple(float(v) for v in summary.info.cutting_frame_origin)

    result = build_production_preview_asset(
        summary.mesh,
        frame_origin,
        fixture_id="parity",
        model_url="/preview/parity.glb",
    )

    stl_mesh = load_stl_mesh(export_production_stl_bytes(summary.mesh))
    glb_mesh = load_glb_product_mesh(result.glb_bytes)

    report = build_parity_report(summary.mesh, stl_mesh, glb_mesh, frame_origin)
    assert report["allIdentical"] is True
    assert report["production"]["significantFaceCount"] == report["stl"]["significantFaceCount"]
    assert report["stl"]["bodyCount"] == 1
    assert report["stl"]["watertight"] is True
    assert report["stlCleanup"]["removedReloadIslands"] == 0
    assert report["meshSourceProof"]["stlFromSameMesh"] is True
    for comp in report["comparisons"]:
        assert comp["identical"] is True, comp["issues"]


def test_stl_and_glb_from_same_mesh_object(star_summary) -> None:
    summary = star_summary
    frame_origin = tuple(float(v) for v in summary.info.cutting_frame_origin)

    result = build_production_preview_asset(
        summary.mesh,
        frame_origin,
        fixture_id="same-mesh",
        model_url="/preview/same-mesh.glb",
    )
    stl_mesh = load_stl_mesh(export_production_stl_bytes(summary.mesh))
    glb_mesh = load_glb_product_mesh(result.glb_bytes)
    restored = restore_print_space(glb_mesh, frame_origin)

    assert significant_face_count(stl_mesh) == significant_face_count(summary.mesh)
    assert len(restored.faces) == len(summary.mesh.faces)
    assert mesh_body_count(stl_mesh) == 1
    assert stl_mesh.is_watertight


def test_export_script_writes_production_assets(tmp_path) -> None:
    """Le script d'export écrit production.glb, production.stl, parameters.json."""
    import json
    import subprocess
    import sys

    web_out = tmp_path / "web" / "preview" / "dev-production"
    tmp_out = tmp_path / "tmp" / "production-preview-baseline"
    script = ROOT / "scripts" / "export_production_preview_baseline.py"

    env = {
        **__import__("os").environ,
        "PYTHONPATH": str(ROOT),
    }
    # Patch output dirs via monkeypatching module constants is hard from subprocess;
    # run script then verify default web output exists after run.
    result = subprocess.run(
        [sys.executable, str(script), "--fixture-id", "export-test"],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        env=env,
        timeout=180,
    )
    assert result.returncode == 0, result.stderr or result.stdout

    fixture_dir = ROOT / "apps" / "web" / "public" / "preview" / "dev-production" / "export-test"
    assert (fixture_dir / "production.glb").is_file()
    assert (fixture_dir / "production.stl").is_file()
    assert (fixture_dir / "parity-report.json").is_file()
    assert (fixture_dir / "parameters.json").is_file()

    parity = json.loads((fixture_dir / "parity-report.json").read_text(encoding="utf-8"))
    params = json.loads((fixture_dir / "parameters.json").read_text(encoding="utf-8"))
    assert parity["allIdentical"] is True
    assert params["exports"]["fromSameMesh"] is True
    assert params["meshSource"]["singleGeneration"] is True


def test_glb_face_count_matches_production(star_summary) -> None:
    summary = star_summary
    frame_origin = tuple(float(v) for v in summary.info.cutting_frame_origin)

    result = build_production_preview_asset(
        summary.mesh,
        frame_origin,
        fixture_id="faces",
        model_url="/preview/faces.glb",
    )

    glb_mesh = load_glb_product_mesh(result.glb_bytes)
    restored = restore_print_space(glb_mesh, frame_origin)

    assert len(glb_mesh.faces) == len(summary.mesh.faces)
    comp = compare_mesh_metrics(summary.mesh, restored, label="prod_vs_glb")
    assert comp["identical"] is True


def test_production_preview_export_deterministic(star_summary) -> None:
    summary = star_summary
    frame_origin = tuple(float(v) for v in summary.info.cutting_frame_origin)

    def _export() -> bytes:
        return build_production_preview_asset(
            summary.mesh,
            frame_origin,
            fixture_id="det",
            model_url="/preview/det.glb",
        ).glb_bytes

    assert _export() == _export()


def test_production_baseline_independent_of_pipeline_mode(star_summary) -> None:
    """La baseline production n'utilise pas PREVIEW_PIPELINE_MODE."""
    import config
    from preview_asset import preview_pipeline_mode

    summary = star_summary
    frame_origin = tuple(float(v) for v in summary.info.cutting_frame_origin)

    with patch.object(config, "PREVIEW_PIPELINE_MODE", "legacy"):
        result = build_production_preview_asset(
            summary.mesh,
            frame_origin,
            fixture_id="mode",
            model_url="/preview/mode.glb",
        )

    assert preview_pipeline_mode() == "legacy"
    assert result.manifest["previewGeometry"]["pipelineVersion"] == PREVIEW_PRODUCTION_BASELINE_VERSION
