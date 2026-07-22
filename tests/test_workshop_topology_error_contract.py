"""Contrat Atelier — error_code typé, topologyDecision, frontière preview.

Extrait / adapté de ``test_workshop_import_service.py`` (lot error_code).
Fixtures SVG synthétiques locales — pas de raster / stamp_engine / ABC.
"""

from __future__ import annotations

from unittest.mock import MagicMock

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

def test_import_pending_confirmation_keeps_typed_code_and_topology(
    multi_svg, tmp_path: Path
) -> None:
    from core.workshop_import_service import WorkshopImportRequest, import_workshop_drawing

    result = import_workshop_drawing(
        WorkshopImportRequest(
            file_name="two-rects.svg",
            file_bytes=multi_svg,
            mime_type="image/svg+xml",
            output_dir=tmp_path,
            session_id="pending-import",
            width_mm=100.0,
        )
    )

    assert not result.ok
    assert result.error_code == "topology_pending_user_confirmation"
    assert result.error_code != "analyze_failed"
    assert result.manifest is not None
    assert result.manifest["topologyDecision"]["needsUserConfirmation"] is True
    assert not (tmp_path / "motif.svg").exists()
    assert (tmp_path / "session.json").is_file()
    assert (tmp_path / "source").is_dir()

    api_payload = result.to_api_dict()
    assert api_payload["errorCode"] == "topology_pending_user_confirmation"
    assert api_payload["topologyDecision"]["needsUserConfirmation"] is True

def test_reprocess_without_choices_reverts_to_pending_not_analyze_failed(
    multi_svg, tmp_path: Path
) -> None:
    from core.drawing_contours import build_contour_artifacts_from_polygons
    from core.workshop_import_service import (
        WorkshopCleanRequest,
        WorkshopCleaningSettings,
        WorkshopImportRequest,
        import_workshop_drawing,
        reprocess_workshop_session,
    )
    from svg_utils import load_polygons_from_svg_bytes

    raw = load_polygons_from_svg_bytes(multi_svg)
    pending = build_contour_artifacts_from_polygons(raw, product_type="cutter", cleanup=0)
    topo = pending.drawing.topology_decision
    choices = {
        "componentMode": "multiple_shapes",
        "keptComponentIds": [
            p["contourId"]
            for p in topo["proposals"]
            if p["geometricRole"] in ("outer", "separate_component")
        ],
        "interiorIntents": {
            p["contourId"]: "cut"
            for p in topo["proposals"]
            if p["geometricRole"] == "interior"
        },
        "connectionGroup": None,
        "sourceFingerprint": topo["sourceFingerprint"],
    }

    import_result = import_workshop_drawing(
        WorkshopImportRequest(
            file_name="two-rects.svg",
            file_bytes=multi_svg,
            mime_type="image/svg+xml",
            output_dir=tmp_path,
            session_id="pending-reprocess",
            width_mm=100.0,
            user_topology_choices=choices,
        )
    )
    assert import_result.ok, import_result.error
    motif_before = (tmp_path / "motif.svg").read_bytes()

    reprocess_result = reprocess_workshop_session(
        WorkshopCleanRequest(
            session_id="pending-reprocess",
            output_dir=tmp_path,
            width_mm=100.0,
            cleaning=WorkshopCleaningSettings(smooth=2),
        )
    )

    assert not reprocess_result.ok
    assert reprocess_result.error_code == "topology_pending_user_confirmation"
    assert reprocess_result.error_code != "analyze_failed"
    assert reprocess_result.manifest is not None
    assert reprocess_result.manifest["topologyDecision"]["needsUserConfirmation"] is True
    assert (tmp_path / "motif.svg").read_bytes() == motif_before

def test_import_obsolete_fingerprint_typed_error_no_motif(
    multi_svg, tmp_path: Path
) -> None:
    from core.drawing_contours import build_contour_artifacts_from_polygons
    from core.workshop_import_service import WorkshopImportRequest, import_workshop_drawing
    from svg_utils import load_polygons_from_svg_bytes

    raw = load_polygons_from_svg_bytes(multi_svg)
    pending = build_contour_artifacts_from_polygons(raw, product_type="cutter", cleanup=0)
    topo = pending.drawing.topology_decision
    stale_fingerprint = "deadbeef" + topo["sourceFingerprint"][8:]
    choices = {
        "componentMode": "multiple_shapes",
        "keptComponentIds": [
            p["contourId"]
            for p in topo["proposals"]
            if p["geometricRole"] in ("outer", "separate_component")
        ],
        "interiorIntents": {
            p["contourId"]: "cut"
            for p in topo["proposals"]
            if p["geometricRole"] == "interior"
        },
        "connectionGroup": None,
        "sourceFingerprint": stale_fingerprint,
    }

    result = import_workshop_drawing(
        WorkshopImportRequest(
            file_name="two-rects.svg",
            file_bytes=multi_svg,
            mime_type="image/svg+xml",
            output_dir=tmp_path,
            session_id="obsolete-fp",
            width_mm=100.0,
            user_topology_choices=choices,
        )
    )

    assert not result.ok
    assert result.error_code == "topology_choices_obsolete"
    assert result.error_code != "analyze_failed"
    assert not (tmp_path / "motif.svg").exists()

def test_import_typed_fabrication_error_no_motif(tmp_path: Path, monkeypatch) -> None:
    import core.workshop_import_service as workshop_import_service
    from core.drawing_contours import build_contour_artifacts_from_polygons
    from core.workshop_import_service import WorkshopImportRequest, import_workshop_drawing

    outer = Polygon(
        list(box(0, 0, 100, 60).exterior.coords),
        [list(box(10, 10, 30, 30).exterior.coords)],
    )
    peer = Polygon(
        list(box(150, 0, 220, 60).exterior.coords),
        [list(box(160, 10, 180, 30).exterior.coords)],
    )
    pending = build_contour_artifacts_from_polygons(
        [outer, peer], product_type="cutter", cleanup=0
    )
    topo = pending.drawing.topology_decision
    outer_id = [
        p["contourId"] for p in topo["proposals"] if p["geometricRole"] == "outer"
    ][0]
    peer_id = [
        p["contourId"]
        for p in topo["proposals"]
        if p["geometricRole"] == "separate_component"
    ][0]
    owners = {
        p["contourId"]: p["ownerComponentId"]
        for p in topo["proposals"]
        if p["geometricRole"] == "interior"
    }
    peer_hole_id = [cid for cid, owner in owners.items() if owner == peer_id][0]

    choices = {
        "componentMode": "multiple_shapes",
        "keptComponentIds": [outer_id],
        "interiorIntents": {peer_hole_id: "cut"},
        "connectionGroup": None,
        "sourceFingerprint": topo["sourceFingerprint"],
    }

    monkeypatch.setattr(
        workshop_import_service,
        "_load_raw_polygons_from_svg_bytes",
        lambda file_bytes, samples=150: [outer, peer],
    )

    result = import_workshop_drawing(
        WorkshopImportRequest(
            file_name="fab-error.svg",
            file_bytes=b"<svg xmlns='http://www.w3.org/2000/svg'></svg>",
            mime_type="image/svg+xml",
            output_dir=tmp_path,
            session_id="fab-error",
            width_mm=100.0,
            user_topology_choices=choices,
        )
    )

    assert not result.ok
    assert result.error_code == "topology_interior_owner_not_kept"
    assert result.error_code != "analyze_failed"
    assert not (tmp_path / "motif.svg").exists()

def test_import_empty_svg_shape_falls_back_to_analyze_failed(tmp_path: Path) -> None:
    from core.workshop_import_service import WorkshopImportRequest, import_workshop_drawing

    result = import_workshop_drawing(
        WorkshopImportRequest(
            file_name="empty-shapes.svg",
            file_bytes=_empty_shapes_svg(),
            mime_type="image/svg+xml",
            output_dir=tmp_path,
            session_id="no-shapes",
            width_mm=80.0,
        )
    )

    assert not result.ok
    assert result.error_code == "analyze_failed"
    assert not (tmp_path / "motif.svg").exists()


# --- Frontière preview : exceptions métier vs programmation -----------------


def _patch_preview_boom(monkeypatch, boom):
    import core.workshop_import_service as wis

    monkeypatch.setattr(wis, "build_preview_for_motif", boom)

def test_fast_path_preserves_topology_decision(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from core import workshop_import_service as wis
    from core.workshop_import_service import (
        WorkshopCleaningSettings,
        _reapply_contour_from_motif,
    )

    topo = {"needsUserConfirmation": True, "sourceFingerprint": "fp-topo"}
    _seed_fast_path_session(tmp_path, manifest_extra={"topologyDecision": topo})

    analyze_calls: list = []

    def boom_analyze(*_a, **_k):
        analyze_calls.append(1)
        raise AssertionError("analyze must not run on fast path")

    monkeypatch.setattr(wis, "analyze_svg_bytes", boom_analyze)
    monkeypatch.setattr(wis, "analyze_raster_to_svg", boom_analyze)
    monkeypatch.setattr(
        wis,
        "_polygons_for_contour_display",
        lambda *_a, **_k: ([box(0, 0, 10, 10)], box(0, 0, 10, 10)),
    )

    result = _reapply_contour_from_motif(
        session_id="fast-topo",
        output_dir=tmp_path,
        width_mm=80.0,
        product_type="cutter",
        file_name="x.svg",
        source_type="svg",
        cleaning=WorkshopCleaningSettings(),
    )
    assert result.ok
    assert analyze_calls == []
    assert result.manifest["topologyDecision"] == topo

def test_fast_path_preserves_user_decisions(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from core import workshop_import_service as wis
    from core.workshop_import_service import (
        WorkshopCleaningSettings,
        _reapply_contour_from_motif,
    )

    decisions = {"componentMode": "multiple_shapes", "sourceFingerprint": "fp-u"}
    _seed_fast_path_session(tmp_path, manifest_extra={"userDecisions": decisions})

    monkeypatch.setattr(
        wis,
        "analyze_svg_bytes",
        lambda *_a, **_k: (_ for _ in ()).throw(AssertionError("no analyze")),
    )
    monkeypatch.setattr(
        wis,
        "_polygons_for_contour_display",
        lambda *_a, **_k: ([box(0, 0, 10, 10)], box(0, 0, 10, 10)),
    )

    result = _reapply_contour_from_motif(
        session_id="fast-user",
        output_dir=tmp_path,
        width_mm=80.0,
        product_type="cutter",
        file_name="x.svg",
        source_type="svg",
        cleaning=WorkshopCleaningSettings(),
    )
    assert result.ok
    assert result.manifest["userDecisions"] == decisions

def test_fast_path_no_decisions_invents_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from core import workshop_import_service as wis
    from core.workshop_import_service import (
        WorkshopCleaningSettings,
        _reapply_contour_from_motif,
    )

    _seed_fast_path_session(tmp_path)
    monkeypatch.setattr(
        wis,
        "_polygons_for_contour_display",
        lambda *_a, **_k: ([box(0, 0, 10, 10)], box(0, 0, 10, 10)),
    )
    monkeypatch.setattr(
        wis,
        "analyze_svg_bytes",
        lambda *_a, **_k: (_ for _ in ()).throw(AssertionError("no analyze")),
    )

    result = _reapply_contour_from_motif(
        session_id="fast-empty",
        output_dir=tmp_path,
        width_mm=80.0,
        product_type="cutter",
        file_name="x.svg",
        source_type="svg",
        cleaning=WorkshopCleaningSettings(),
    )
    assert result.ok
    assert "topologyDecision" not in result.manifest
    assert "userDecisions" not in result.manifest

def test_fast_path_no_nameerror_and_no_analyze_symbol(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import inspect

    from core import workshop_import_service as wis
    from core.workshop_import_service import (
        WorkshopCleaningSettings,
        _reapply_contour_from_motif,
    )

    src = inspect.getsource(wis._reapply_contour_from_motif)
    assert "analyze_result" not in src

    _seed_fast_path_session(
        tmp_path, manifest_extra={"topologyDecision": {"k": 1}}
    )
    monkeypatch.setattr(
        wis,
        "_polygons_for_contour_display",
        lambda *_a, **_k: ([box(0, 0, 5, 5)], box(0, 0, 5, 5)),
    )
    result = _reapply_contour_from_motif(
        session_id="fast-ne",
        output_dir=tmp_path,
        width_mm=50.0,
        product_type="cutter",
        file_name="x.svg",
        source_type="svg",
        cleaning=WorkshopCleaningSettings(),
    )
    assert result.ok

def test_atelier_passes_contour_fidelity_and_resolved_motif_together(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Lot 13 : contour_fidelity et geometry_semantics coexistent, sans s'ecraser."""
    from shapely.geometry import box

    from core.workshop_import_service import build_preview_for_motif
    import core.workshop_import_service as wis

    captured: dict = {}

    def fake_generate_preview_tool(**kwargs):
        captured.clear()
        captured.update(kwargs)
        mesh = MagicMock()
        mesh.faces = [[0, 1, 2]]
        info = MagicMock()
        info.total_height = 12.0
        info.watertight = True
        info.cutting_frame_origin = (0.0, 0.0, 0.0)
        info.semantic_regions = None
        summary = MagicMock()
        summary.mesh = mesh
        summary.info = info
        summary.stl_bytes = b"stl"
        summary.preview_fig = None
        return summary

    monkeypatch.setattr(wis, "generate_preview_tool", fake_generate_preview_tool)
    monkeypatch.setattr(
        wis,
        "_polygons_for_contour_display",
        lambda *a, **k: ([box(0, 0, 10, 10)], box(0, 0, 10, 10)),
    )
    monkeypatch.setattr(wis, "_write_contour_artifacts", lambda **k: {"ok": True})
    monkeypatch.setattr(
        wis,
        "_workshop_size_from_svg_bytes",
        lambda *a, **k: MagicMock(width_mm=80.0, height_mm=80.0, scale=1.0),
    )
    monkeypatch.setattr(
        wis,
        "_resolve_cutter_with_blade_solver",
        lambda **k: MagicMock(
            material=MagicMock(depth_label="Standard"),
            cutter_params=MagicMock(),
            engineering_intelligence=None,
            solidity_label="Standard",
            companion_messages=[],
            low_confidence_note=None,
        ),
    )
    monkeypatch.setattr(wis, "_ensure_workshop_mesh_params", lambda params, **k: params)
    # Force static pipeline so we never enter cutter_engine presentation with MagicMocks.
    monkeypatch.setattr(wis, "preview_pipeline_mode", lambda: "production_mesh_static")
    monkeypatch.setattr(
        wis,
        "build_production_mesh_static_preview_asset",
        lambda *a, **k: MagicMock(glb_bytes=b"glb", manifest={}, preview_mesh=MagicMock()),
    )
    monkeypatch.setattr(
        wis,
        "build_functional_band_descriptor",
        lambda *a, **k: {"enabled": False},
    )
    monkeypatch.setattr(wis, "write_preview_asset_files", lambda *a, **k: None)
    monkeypatch.setattr(wis, "polygons_to_contour_outline_svg", lambda *a, **k: "<svg/>")
    monkeypatch.setattr(wis, "hero_contour_descriptor_from_polygon", lambda poly: {"ok": True})
    monkeypatch.setattr(wis, "workshop_size_manifest_fragment", lambda size: {})
    monkeypatch.setattr(wis, "companion_intro", lambda: "intro")
    monkeypatch.setattr(
        wis.MaterialIntelligence,
        "manifest_fragment",
        staticmethod(lambda material: {}),
    )

    poly = box(0, 0, 40, 40)
    svg = (
        b'<svg xmlns="http://www.w3.org/2000/svg">'
        b'<path d="M0,0 L40,0 L40,40 L0,40 Z" />'
        b"</svg>"
    )
    out = tmp_path / "session"
    out.mkdir()

    build_preview_for_motif(
        session_id="test-session",
        output_dir=out,
        product_type="cutter",
        svg_bytes=svg,
        width_mm=80.0,
        file_name="motif.svg",
        source_type="svg",
        prepared_polygons=[poly],
        main_polygon=poly,
        contour_fidelity="inside",
    )

    assert captured.get("contour_fidelity") == "inside"
    assert captured.get("geometry_semantics") == "resolved_motif"
    assert "contour_fidelity" in captured and "geometry_semantics" in captured
    assert captured["contour_fidelity"] != captured["geometry_semantics"]
