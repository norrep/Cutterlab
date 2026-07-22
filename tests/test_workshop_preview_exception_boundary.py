"""Contrat Atelier — error_code typé, topologyDecision, frontière preview.

Extrait / adapté de ``test_workshop_import_service.py`` (lot error_code).
Fixtures SVG synthétiques locales — pas de raster / stamp_engine / ABC.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from shapely.geometry import Polygon, box


def _two_rects_svg() -> bytes:
    """Deux rectangles disjoints → confirmation multi-composants."""
    return b"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="300" height="100" viewBox="0 0 300 100">
  <rect x="10" y="10" width="80" height="60" fill="black"/>
  <rect x="160" y="10" width="80" height="60" fill="black"/>
</svg>
"""


def _empty_shapes_svg() -> bytes:
    return b'<svg xmlns="http://www.w3.org/2000/svg" width="100" height="100"></svg>'


def _simple_starish_svg() -> bytes:
    """Un seul polygone simple — import analyse OK pour tests preview monkeypatch."""
    return b"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="100" height="100" viewBox="0 0 100 100">
  <polygon points="50,5 61,35 95,35 68,57 79,91 50,70 21,91 32,57 5,35 39,35" fill="black"/>
</svg>
"""


@pytest.fixture
def multi_svg() -> bytes:
    return _two_rects_svg()


@pytest.fixture
def star_svg() -> bytes:
    return _simple_starish_svg()


# --- Propagation typée AnalyzeContourResult.error_code -----------------------


def _patch_preview_boom(monkeypatch, boom):
    import core.workshop_import_service as wis

    monkeypatch.setattr(wis, "build_preview_for_motif", boom)

def _seed_fast_path_session(tmp_path: Path, *, manifest_extra: dict | None = None) -> None:
    import json

    motif = (
        b'<?xml version="1.0"?>'
        b'<svg xmlns="http://www.w3.org/2000/svg" width="100" height="100" '
        b'viewBox="0 0 100 100">'
        b'<rect x="10" y="10" width="80" height="80" fill="black"/>'
        b"</svg>"
    )
    (tmp_path / "motif.svg").write_bytes(motif)
    (tmp_path / "session.json").write_text(
        json.dumps(
            {
                "fileName": "x.svg",
                "sourceType": "svg",
                "cleaning": {
                    "smooth": 0,
                    "denoise": 0,
                    "invert": False,
                    "contourFidelity": "outside",
                },
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    base: dict = {
        "detectedContour": {"svgUrl": "/x.svg", "contourFidelity": "outside"},
        "modelUrl": "/preview/sessions/s/model.glb",
        "fixtureId": "workshop-s",
    }
    if manifest_extra:
        base.update(manifest_extra)
    (tmp_path / "manifest.preview.json").write_text(
        json.dumps(base, indent=2) + "\n", encoding="utf-8"
    )

def test_preview_business_exceptions_tuple_is_stable() -> None:
    from core.mesh_boolean_union import MeshBooleanUnionError
    from core.mesh_rib_anchor_validation import RibAnchorValidationError
    from core.workshop_import_service import PREVIEW_BUSINESS_EXCEPTIONS

    assert PREVIEW_BUSINESS_EXCEPTIONS == (
        ValueError,
        OSError,
        ModuleNotFoundError,
        RibAnchorValidationError,
        MeshBooleanUnionError,
    )
    assert RuntimeError not in PREVIEW_BUSINESS_EXCEPTIONS
    assert Exception not in PREVIEW_BUSINESS_EXCEPTIONS

def test_no_bare_except_exception_around_build_preview_for_motif() -> None:
    import ast
    from pathlib import Path

    src = Path(__file__).resolve().parent.parent / "core" / "workshop_import_service.py"
    tree = ast.parse(src.read_text(encoding="utf-8"))
    bare = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Try):
            continue
        calls_preview = any(
            isinstance(call, ast.Call)
            and isinstance(call.func, ast.Name)
            and call.func.id == "build_preview_for_motif"
            for call in ast.walk(node)
        )
        if not calls_preview:
            continue
        for handler in node.handlers:
            if handler.type is None:
                bare.append("bare-except")
                continue
            if isinstance(handler.type, ast.Name) and handler.type.id == "Exception":
                bare.append(f"line {handler.lineno}")
            if isinstance(handler.type, ast.Tuple):
                for elt in handler.type.elts:
                    if isinstance(elt, ast.Name) and elt.id == "Exception":
                        bare.append(f"line {handler.lineno}")
    assert bare == [], f"except Exception interdit autour de build_preview: {bare}"

def test_import_preview_valueerror_with_code_keeps_heal_failed_without_engine_import(
    star_svg, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import builtins

    from core.workshop_import_service import WorkshopImportRequest, import_workshop_drawing

    real_import = builtins.__import__
    tracking = {"active": False, "cutter": []}

    def tracking_import(name, globals=None, locals=None, fromlist=(), level=0):
        if tracking["active"] and (
            name == "cutter_engine" or name.startswith("cutter_engine.")
        ):
            tracking["cutter"].append(name)
            raise AssertionError(
                f"import de {name!r} interdit pendant le traitement d'exception"
            )
        return real_import(name, globals, locals, fromlist, level)

    class _HealLike(ValueError):
        def __init__(self, message: str, *, code: str) -> None:
            super().__init__(message)
            self.code = code

    def boom(**_kwargs):
        tracking["active"] = True
        raise _HealLike("heal failed", code="heal_failed")

    monkeypatch.setattr(builtins, "__import__", tracking_import)
    _patch_preview_boom(monkeypatch, boom)
    result = import_workshop_drawing(
        WorkshopImportRequest(
            file_name="star.svg",
            file_bytes=star_svg,
            output_dir=tmp_path,
            session_id="preview-heal-code",
            width_mm=80.0,
        )
    )
    assert not result.ok
    assert result.error_code == "heal_failed"
    assert result.stage == "preview_asset"
    assert tracking["cutter"] == []

def test_import_preview_trimesh_missing_dependency_no_cutter_engine_import(
    star_svg, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from core.workshop_import_service import WorkshopImportRequest, import_workshop_drawing

    def boom(**_kwargs):
        raise ModuleNotFoundError("No module named 'trimesh'")

    _patch_preview_boom(monkeypatch, boom)
    result = import_workshop_drawing(
        WorkshopImportRequest(
            file_name="star.svg",
            file_bytes=star_svg,
            output_dir=tmp_path,
            session_id="preview-dep",
            width_mm=80.0,
        )
    )
    assert not result.ok
    assert result.error_code == "dependency_missing"
    assert result.stage == "preview_asset"

def test_import_preview_rib_anchor_error_mesh_failed(
    star_svg, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from core.mesh_rib_anchor_validation import RibAnchorValidationError
    from core.workshop_import_service import WorkshopImportRequest, import_workshop_drawing

    def boom(**_kwargs):
        raise RibAnchorValidationError("rib anchor failed")

    _patch_preview_boom(monkeypatch, boom)
    result = import_workshop_drawing(
        WorkshopImportRequest(
            file_name="star.svg",
            file_bytes=star_svg,
            output_dir=tmp_path,
            session_id="preview-rib",
            width_mm=80.0,
        )
    )
    assert not result.ok
    assert result.error_code == "mesh_failed"
    assert result.stage == "preview_asset"

def test_import_preview_boolean_union_error_mesh_failed(
    star_svg, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from core.mesh_boolean_union import MeshBooleanDiagnostic, MeshBooleanUnionError
    from core.workshop_import_service import WorkshopImportRequest, import_workshop_drawing

    diag = MeshBooleanDiagnostic(
        operation="union",
        left_label="a",
        right_label="b",
        engine="manifold",
        left_faces=1,
        right_faces=1,
        result_faces=None,
        left_volume=1.0,
        right_volume=1.0,
        result_volume=None,
        left_components=1,
        right_components=1,
        result_components=None,
        bbox_overlap=True,
        overlap_volume_mm3=None,
    )

    def boom(**_kwargs):
        raise MeshBooleanUnionError("boolean failed", diag)

    _patch_preview_boom(monkeypatch, boom)
    result = import_workshop_drawing(
        WorkshopImportRequest(
            file_name="star.svg",
            file_bytes=star_svg,
            output_dir=tmp_path,
            session_id="preview-bool",
            width_mm=80.0,
        )
    )
    assert not result.ok
    assert result.error_code == "mesh_failed"
    assert result.stage == "preview_asset"

def test_import_preview_mesh_valueerror_keeps_mesh_failed(
    star_svg, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from core.workshop_import_service import WorkshopImportRequest, import_workshop_drawing

    def boom(**_kwargs):
        raise ValueError("mesh non étanche / watertight")

    _patch_preview_boom(monkeypatch, boom)
    result = import_workshop_drawing(
        WorkshopImportRequest(
            file_name="star.svg",
            file_bytes=star_svg,
            output_dir=tmp_path,
            session_id="preview-mesh",
            width_mm=80.0,
        )
    )
    assert not result.ok
    assert result.error_code == "mesh_failed"
    assert result.stage == "preview_asset"

def test_import_preview_attributeerror_propagates(
    star_svg, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from core.workshop_import_service import WorkshopImportRequest, import_workshop_drawing

    def boom(**_kwargs):
        raise AttributeError("programming bug")

    _patch_preview_boom(monkeypatch, boom)
    with pytest.raises(AttributeError):
        import_workshop_drawing(
            WorkshopImportRequest(
                file_name="star.svg",
                file_bytes=star_svg,
                output_dir=tmp_path,
                session_id="preview-attr",
                width_mm=80.0,
            )
        )

def test_import_preview_typeerror_propagates(
    star_svg, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from core.workshop_import_service import WorkshopImportRequest, import_workshop_drawing

    def boom(**_kwargs):
        raise TypeError("programming bug")

    _patch_preview_boom(monkeypatch, boom)
    with pytest.raises(TypeError):
        import_workshop_drawing(
            WorkshopImportRequest(
                file_name="star.svg",
                file_bytes=star_svg,
                output_dir=tmp_path,
                session_id="preview-type",
                width_mm=80.0,
            )
        )

def test_import_preview_assertionerror_propagates(
    star_svg, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from core.workshop_import_service import WorkshopImportRequest, import_workshop_drawing

    def boom(**_kwargs):
        raise AssertionError("programming bug")

    _patch_preview_boom(monkeypatch, boom)
    with pytest.raises(AssertionError):
        import_workshop_drawing(
            WorkshopImportRequest(
                file_name="star.svg",
                file_bytes=star_svg,
                output_dir=tmp_path,
                session_id="preview-assert",
                width_mm=80.0,
            )
        )


# --- Fast path _reapply_contour_from_motif : decisions persistÃ©es -------------


def _seed_fast_path_session(tmp_path: Path, *, manifest_extra: dict | None = None) -> None:
    import json

    motif = (
        b'<?xml version="1.0"?>'
        b'<svg xmlns="http://www.w3.org/2000/svg" width="100" height="100" '
        b'viewBox="0 0 100 100">'
        b'<rect x="10" y="10" width="80" height="80" fill="black"/>'
        b"</svg>"
    )
    (tmp_path / "motif.svg").write_bytes(motif)
    (tmp_path / "session.json").write_text(
        json.dumps(
            {
                "fileName": "x.svg",
                "sourceType": "svg",
                "cleaning": {
                    "smooth": 0,
                    "denoise": 0,
                    "invert": False,
                    "contourFidelity": "outside",
                },
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    base: dict = {
        "detectedContour": {"svgUrl": "/x.svg", "contourFidelity": "outside"},
        "modelUrl": "/preview/sessions/s/model.glb",
        "fixtureId": "workshop-s",
    }
    if manifest_extra:
        base.update(manifest_extra)
    (tmp_path / "manifest.preview.json").write_text(
        json.dumps(base, indent=2) + "\n", encoding="utf-8"
    )
