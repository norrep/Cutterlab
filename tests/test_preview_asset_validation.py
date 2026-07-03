"""
Validation minimale du Preview Asset local (GLB + manifest).

Lancer :
  pytest tests/test_preview_asset_validation.py
  python tests/test_preview_asset_validation.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pytest
import trimesh

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

PREVIEW_DIR = ROOT / "apps" / "web" / "public" / "preview"
FIXTURE_ID = "sample-cutter"
GLB_PATH = PREVIEW_DIR / f"{FIXTURE_ID}.glb"
MANIFEST_PATH = PREVIEW_DIR / f"{FIXTURE_ID}.preview.json"

MAX_FILE_BYTES = 1_000_000
MAX_FACES = 25000
MIN_FILE_BYTES = 100


def _load_manifest() -> dict:
    assert MANIFEST_PATH.is_file(), f"manifest manquant : {MANIFEST_PATH}"
    return json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))


def _load_glb_mesh() -> trimesh.Trimesh:
    assert GLB_PATH.is_file(), f"GLB manquant : {GLB_PATH}"
    loaded = trimesh.load(GLB_PATH, force="scene")
    if isinstance(loaded, trimesh.Scene):
        product = loaded.geometry.get("product")
        if isinstance(product, trimesh.Trimesh):
            return product
        meshes = [g for g in loaded.geometry.values() if isinstance(g, trimesh.Trimesh)]
        assert meshes, "GLB sans mesh"
        return trimesh.util.concatenate(meshes)
    return loaded


def test_glb_file_exists_and_size() -> None:
    size = GLB_PATH.stat().st_size
    assert size >= MIN_FILE_BYTES
    assert size <= MAX_FILE_BYTES


def test_glb_loads_with_reasonable_face_count() -> None:
    mesh = _load_glb_mesh()
    face_count = len(mesh.faces)
    assert face_count > 0
    assert face_count <= MAX_FACES


def test_glb_bounds_finite() -> None:
    mesh = _load_glb_mesh()
    min_b, max_b = mesh.bounds
    assert np.all(np.isfinite(min_b))
    assert np.all(np.isfinite(max_b))
    assert np.all(max_b > min_b)


def test_manifest_required_fields() -> None:
    manifest = _load_manifest()
    for key in (
        "fixtureId",
        "schemaVersion",
        "toolType",
        "modelUrl",
        "bounds",
        "orientation",
        "metrics",
        "cameraHints",
    ):
        assert key in manifest, f"cle manifest manquante : {key}"

    hints = manifest["cameraHints"]
    for key in (
        "azimuthDeg",
        "elevationDeg",
        "opticalCenterNdcY",
        "widthFill",
        "heightFill",
        "targetAnchor",
        "priority",
    ):
        assert key in hints, f"cameraHint manquant : {key}"


def test_manifest_metrics_match_glb() -> None:
    manifest = _load_manifest()
    mesh = _load_glb_mesh()
    metrics = manifest["metrics"]

    assert metrics["faceCount"] == len(mesh.faces)
    assert metrics["fileSizeBytes"] == GLB_PATH.stat().st_size
    assert metrics.get("engineVersion")


def test_manifest_bounds_coherent_with_glb() -> None:
    manifest = _load_manifest()
    mesh = _load_glb_mesh()
    min_b, max_b = mesh.bounds

    manifest_min = manifest["bounds"]["min"]
    manifest_max = manifest["bounds"]["max"]

    for i in range(3):
        assert abs(manifest_min[i] - float(min_b[i])) < 1e-3
        assert abs(manifest_max[i] - float(max_b[i])) < 1e-3


def test_manifest_model_url_points_to_glb() -> None:
    manifest = _load_manifest()
    assert manifest["modelUrl"].endswith(".glb")


def test_manifest_has_hero_geometry_regions() -> None:
    manifest = _load_manifest()
    regions = manifest.get("geometryRegions")
    assert regions, "geometryRegions manquant dans le manifest"
    for name in ("cutting_edge", "cutting_zone", "handle", "product"):
        assert name in regions, f"région GLB manquante : {name}"
        assert regions[name]["faceCount"] > 0


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-q"]))
