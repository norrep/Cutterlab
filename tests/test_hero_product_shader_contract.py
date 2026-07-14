"""Contrat shader Hero product — pas de discard en production."""

from __future__ import annotations

from pathlib import Path

import config
from preview_asset import preview_pipeline_mode

ROOT = Path(__file__).resolve().parent.parent
SHADER_TS = (
    ROOT
    / "apps"
    / "web"
    / "features"
    / "product-viewer"
    / "materials"
    / "create-hero-product-material.ts"
)
NORMALIZE_TS = (
    ROOT / "apps" / "web" / "features" / "product-viewer" / "model" / "normalize-geometry.ts"
)
RIG_TS = ROOT / "apps" / "web" / "features" / "workshop" / "hero-moment" / "HeroMomentRig.tsx"


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def test_pipeline_default_remains_legacy() -> None:
    assert preview_pipeline_mode() == "legacy"
    assert config.PREVIEW_PIPELINE_MODE == "legacy"


def test_production_shader_default_disables_discard() -> None:
    src = _read(SHADER_TS)
    assert "HERO_PRODUCT_DEFAULT_ENABLE_DISCARD = false" in src
    assert "enableDiscard = options.enableDiscard ?? HERO_PRODUCT_DEFAULT_ENABLE_DISCARD" in src


def test_production_shader_uses_front_side() -> None:
    src = _read(SHADER_TS)
    assert "HERO_PRODUCT_DEFAULT_SIDE = THREE.FrontSide" in src
    assert "side = options.side ?? HERO_PRODUCT_DEFAULT_SIDE" in src


def test_discard_only_in_conditional_block() -> None:
    src = _read(SHADER_TS)
    assert "const discardBlock = enableDiscard" in src
    assert "if (vGeometryPos.y > revealPlane" in src
    assert "vGeometryPos = position" in src


def test_band_uses_geometry_local_position() -> None:
    src = _read(SHADER_TS)
    assert "smoothstep(uBandBottomY" in src
    assert "vGeometryPos.y" in src
    assert "vLocalPos" not in src


def test_single_product_scale_animation_constants() -> None:
    src = _read(RIG_TS)
    assert "SINGLE_PRODUCT_MIN_SCALE = 0.06" in src
    assert "useLegacyDiscardReveal = devRenderMode === \"hero_current\"" in src
    assert "THREE.MathUtils.lerp(SINGLE_PRODUCT_MIN_SCALE, 1, appearT)" in src


def test_rest_pose_resets_scale_and_opacity() -> None:
    src = _read(ROOT / "apps" / "web" / "features" / "workshop" / "hero-moment" / "hero-moment-rest-snap.ts")
    assert "extrudeGroup.scale.set(1, 1, 1)" in src
    assert "cutting.material.opacity = 1" in src
    assert "cutting.material.transparent = false" in src


def test_production_static_viewer_uses_static_material_until_v2() -> None:
    """Preview V2 Agent 2 — bascule attendue vers createHeroProductMaterial."""
    src = _read(
        ROOT / "apps" / "web" / "features" / "product-viewer" / "model" / "ProductModel.tsx"
    )
    assert "createStaticProductionMaterial" in src
    assert "StaticProductionMesh" in src
    assert "enableDiscard={singleProductRender.enableDiscard}" in src


def test_normals_recomputed_after_glb_prepare() -> None:
    src = _read(NORMALIZE_TS)
    assert "source.deleteAttribute(\"normal\")" in src
    assert "geometry.computeVertexNormals()" in src
