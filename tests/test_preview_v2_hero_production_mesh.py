"""Sprint Preview V2 — contrats Hero render-only sur production_mesh_static.

Ces tests vérifient que le pipeline géométrique V1 reste intact pendant
l'intégration Hero V2. Ils ciblent les interfaces attendues des agents 2–4.

Environnement :
- SVG fixtures : aucune dépendance PIL pour export/parity (6 tests passent sans PIL).
- semantic_regions : requis pour tests bande ; skip si absent sur workshop_fast.
- Import workshop : Pillow requis (`pip install pillow`) — skip sinon.
"""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from unittest.mock import patch

import pytest
import trimesh

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from core.mesh_parity import build_parity_report, load_glb_product_mesh, load_stl_mesh
from core.mesh_stl_export import export_production_stl_bytes
from order_system import generate_preview_tool
from presets import build_cutter_preset
from preview_asset import (
    PREVIEW_PRODUCTION_MESH_STATIC_VERSION,
    build_functional_band_descriptor,
    build_production_mesh_static_preview_asset,
    preview_pipeline_mode,
)

FIXTURE = ROOT / "fixtures" / "test-star.svg"

PIL_AVAILABLE = importlib.util.find_spec("PIL") is not None


def _generate_summary(width_mm: float = 80.0):
    params = build_cutter_preset("Standard", "Renforcée", fine_details=True)
    return generate_preview_tool(
        product_type="cutter",
        svg_bytes=FIXTURE.read_bytes(),
        params=params,
        width_mm=width_mm,
        fine_details=True,
        source_type="svg",
        file_name=FIXTURE.name,
        depth="Standard",
        solidity="Renforcée",
        contour_fidelity="inside",
        workshop_fast=True,
    )


def _face_count(mesh: trimesh.Trimesh) -> int:
    return int(len(mesh.faces))


def _glb_geometry_names(glb_bytes: bytes) -> list[str]:
    loaded = trimesh.load(trimesh.util.wrap_as_stream(glb_bytes), file_type="glb")
    scene = loaded if isinstance(loaded, trimesh.Scene) else trimesh.Scene(loaded)
    return sorted(scene.geometry.keys())


@pytest.fixture
def star_summary():
    return _generate_summary()


def test_v2_pipeline_mode_production_mesh_static_unchanged() -> None:
    import config

    with patch.object(config, "PREVIEW_PIPELINE_MODE", "production_mesh_static"):
        assert preview_pipeline_mode() == "production_mesh_static"


def test_v2_glb_single_product_node_only(star_summary) -> None:
    summary = star_summary
    frame_origin = tuple(float(v) for v in summary.info.cutting_frame_origin)
    result = build_production_mesh_static_preview_asset(
        summary.mesh,
        frame_origin,
        fixture_id="v2-single-node",
        model_url="/preview/v2-single-node.glb",
    )
    assert _glb_geometry_names(result.glb_bytes) == ["product"]


def test_v2_glb_face_count_matches_summary_mesh(star_summary) -> None:
    summary = star_summary
    frame_origin = tuple(float(v) for v in summary.info.cutting_frame_origin)
    source_faces = _face_count(summary.mesh)

    result = build_production_mesh_static_preview_asset(
        summary.mesh,
        frame_origin,
        fixture_id="v2-faces",
        model_url="/preview/v2-faces.glb",
    )

    loaded = trimesh.load(trimesh.util.wrap_as_stream(result.glb_bytes), file_type="glb")
    glb_faces = sum(len(g.faces) for g in loaded.geometry.values())

    assert glb_faces == source_faces
    assert result.manifest["previewGeometry"]["faceCount"] == source_faces
    assert result.manifest["previewGeometry"]["reconstructed"] is False
    assert result.manifest["previewGeometry"]["decimated"] is False


def test_v2_stl_glb_parity_unchanged(star_summary) -> None:
    summary = star_summary
    frame_origin = tuple(float(v) for v in summary.info.cutting_frame_origin)
    result = build_production_mesh_static_preview_asset(
        summary.mesh,
        frame_origin,
        fixture_id="v2-parity",
        model_url="/preview/v2-parity.glb",
    )
    stl_mesh = load_stl_mesh(export_production_stl_bytes(summary.mesh))
    glb_mesh = load_glb_product_mesh(result.glb_bytes)
    report = build_parity_report(summary.mesh, stl_mesh, glb_mesh, frame_origin)
    assert report["allIdentical"] is True


def test_v2_export_does_not_call_hero_rebuild(star_summary) -> None:
    summary = star_summary
    frame_origin = tuple(float(v) for v in summary.info.cutting_frame_origin)
    with patch(
        "preview_asset.build_hero_presentation_regions",
        side_effect=AssertionError("hero rebuild must not run for V2"),
    ):
        build_production_mesh_static_preview_asset(
            summary.mesh,
            frame_origin,
            fixture_id="v2-no-hero",
            model_url="/preview/v2-no-hero.glb",
        )


def test_v2_manifest_region_strategy_none(star_summary) -> None:
    summary = star_summary
    frame_origin = tuple(float(v) for v in summary.info.cutting_frame_origin)
    result = build_production_mesh_static_preview_asset(
        summary.mesh,
        frame_origin,
        fixture_id="v2-manifest",
        model_url="/preview/v2-manifest.glb",
    )
    pg = result.manifest["previewGeometry"]
    assert pg["pipelineVersion"] == PREVIEW_PRODUCTION_MESH_STATIC_VERSION
    assert pg["regionStrategy"] == "none"
    assert pg["source"] == "production_mesh"


def test_v2_functional_band_descriptor_available_without_geometry_change(star_summary) -> None:
    """Agent 2 — seuils bande depuis semantic_regions, sans clip ni GLB extra."""
    summary = star_summary
    frame_origin = tuple(float(v) for v in summary.info.cutting_frame_origin)
    params = build_cutter_preset("Standard", "Renforcée", fine_details=True)
    semantic = getattr(summary.info, "semantic_regions", None)
    if semantic is None:
        pytest.skip("semantic_regions absent sur ce chemin generate_preview_tool")

    band = build_functional_band_descriptor(semantic, params, frame_origin)
    assert band["enabled"] is True
    assert band["bandTopPreviewZ"] > band["bandBottomPreviewZ"]
    assert band["heightMm"] > 0
    assert band["color"] == "#c5ef00"

    export_result = build_production_mesh_static_preview_asset(
        summary.mesh,
        frame_origin,
        fixture_id="v2-band-export",
        model_url="/preview/v2-band-export.glb",
    )
    assert "functionalBand" not in export_result.manifest
    assert _face_count(summary.mesh) == sum(
        len(g.faces) for g in trimesh.load(
            trimesh.util.wrap_as_stream(export_result.glb_bytes),
            file_type="glb",
        ).geometry.values()
    )


def test_v2_manifest_functional_band_contract_when_agent2_lands(star_summary, tmp_path: Path) -> None:
    """Contrat Agent 2 — functionalBand dans manifest workshop, GLB inchangé."""
    if not PIL_AVAILABLE:
        pytest.skip("PIL requis pour import_workshop_drawing (image_vectorizer)")

    import config
    from core.workshop_import_service import WorkshopImportRequest, import_workshop_drawing

    summary = star_summary
    frame_origin = tuple(float(v) for v in summary.info.cutting_frame_origin)
    params = build_cutter_preset("Standard", "Renforcée", fine_details=True)
    semantic = getattr(summary.info, "semantic_regions", None)
    if semantic is None:
        pytest.skip("semantic_regions absent — bande contract non vérifiable")
    expected_band = build_functional_band_descriptor(
        semantic,
        params,
        frame_origin,
    )
    glb_faces_before = _face_count(summary.mesh)

    with patch.object(config, "PREVIEW_PIPELINE_MODE", "production_mesh_static"):
        result = import_workshop_drawing(
            WorkshopImportRequest(
                file_name="test-star.svg",
                file_bytes=FIXTURE.read_bytes(),
                output_dir=tmp_path,
                session_id="v2-band-contract",
                width_mm=80.0,
            )
        )

    assert result.ok, result.error
    manifest = result.manifest
    glb_bytes = (tmp_path / "model.glb").read_bytes()

    assert _glb_geometry_names(glb_bytes) == ["product"]
    loaded_faces = sum(
        len(g.faces)
        for g in trimesh.load(trimesh.util.wrap_as_stream(glb_bytes), file_type="glb").geometry.values()
    )
    assert loaded_faces == glb_faces_before

    band = manifest.get("functionalBand")
    if band is None:
        pytest.xfail(
            "Agent 2 — functionalBand attendu dans manifest production_mesh_static "
            "(viewer-only, sans modification GLB)"
        )

    assert band.get("enabled") is True
    assert band["bandTopPreviewZ"] == pytest.approx(expected_band["bandTopPreviewZ"], abs=0.02)
    assert band["bandBottomPreviewZ"] == pytest.approx(
        expected_band["bandBottomPreviewZ"],
        abs=0.02,
    )


@pytest.mark.skipif(not PIL_AVAILABLE, reason="PIL requis pour import workshop raster")
def test_v2_workshop_import_raster_still_single_product_node(tmp_path: Path) -> None:
    """Contrat étendu — PNG/JPG garde le nœud product unique (nécessite Pillow)."""
    import config
    from core.workshop_import_service import WorkshopImportRequest, import_workshop_drawing

    png_path = ROOT / "fixtures" / "test-star.png"
    if not png_path.is_file():
        pytest.skip("fixtures/test-star.png absent")

    with patch.object(config, "PREVIEW_PIPELINE_MODE", "production_mesh_static"):
        result = import_workshop_drawing(
            WorkshopImportRequest(
                file_name="test-star.png",
                file_bytes=png_path.read_bytes(),
                output_dir=tmp_path,
                session_id="v2-png",
                width_mm=80.0,
            )
        )

    assert result.ok, result.error
    glb_bytes = (tmp_path / "model.glb").read_bytes()
    assert _glb_geometry_names(glb_bytes) == ["product"]


def test_v2_hero_shader_contract_no_discard_in_source() -> None:
    """Aligné test_hero_product_shader_contract — production path sans discard."""
    shader_ts = (
        ROOT
        / "apps"
        / "web"
        / "features"
        / "product-viewer"
        / "materials"
        / "create-hero-product-material.ts"
    )
    src = shader_ts.read_text(encoding="utf-8")
    assert "HERO_PRODUCT_DEFAULT_ENABLE_DISCARD = false" in src
    assert "const discardBlock = enableDiscard" in src

    rig_ts = ROOT / "apps" / "web" / "features" / "workshop" / "hero-moment" / "HeroMomentRig.tsx"
    rig_src = rig_ts.read_text(encoding="utf-8")
    assert 'devRenderMode === "hero_current"' in rig_src


def test_v2_hero_moment_dev_gated_for_production_static_contract() -> None:
    """Hero production_static : référence statique par défaut, reveal via panel dev."""
    preview_viewport = (
        ROOT / "apps" / "web" / "features" / "workshop" / "PreviewViewport.tsx"
    ).read_text(encoding="utf-8")
    assert "resolveHeroEnabledForRevealTest" in preview_viewport
    assert 'useState<DevRevealTestState>("static_reference")' in preview_viewport
    assert "ProductionStaticValidationPanel" in preview_viewport

    rig_ts = (
        ROOT / "apps" / "web" / "features" / "workshop" / "hero-moment" / "HeroMomentRig.tsx"
    ).read_text(encoding="utf-8")
    production_mesh_name = "ProductModelProductionProduct"
    if production_mesh_name not in rig_ts:
        pytest.xfail(
            f"Agent 4 — {production_mesh_name} attendu dans HeroMomentRig CUTTING_MESH_NAMES"
        )
