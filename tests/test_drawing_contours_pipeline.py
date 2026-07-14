"""Couches 1–3 — source structurée, sélection produit cutter, motif fab filtré."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
FIXTURES = ROOT / "fixtures"


def _count_svg_paths(svg_bytes: bytes) -> int:
    from svg_utils import count_shapes_in_svg_bytes

    return count_shapes_in_svg_bytes(svg_bytes)


def _analyze_svg(fixture_name: str, product_type: str = "cutter"):
    from core.drawing_contours import build_contour_artifacts_from_polygons
    from svg_utils import load_polygons_from_svg_bytes

    raw = load_polygons_from_svg_bytes((FIXTURES / fixture_name).read_bytes())
    return build_contour_artifacts_from_polygons(
        raw, product_type=product_type, cleanup=0
    )


def test_multi_contour_character_classification_and_fabrication() -> None:
    """Personnage / multi-path : source riche, motif outer seul, islands vides."""
    from core.workshop_import_service import (
        WorkshopImportRequest,
        import_workshop_drawing,
    )
    from cutter_engine import load_polygons
    from presets import build_cutter_preset
    import tempfile

    fixture = (FIXTURES / "test-bridge-skip.svg").read_bytes()
    result = _analyze_svg("test-bridge-skip.svg")
    assert result.ok, result.error

    drawing = result.drawing
    assert len(drawing.source_geometries()) > 1
    assert len(drawing.by_role("outer")) == 1
    assert len(drawing.by_role("secondary")) >= 1
    assert sum(1 for c in drawing.contours if c.active) == 1
    assert drawing.outer().active is True

    assert _count_svg_paths(result.source_svg_bytes) > 1
    assert _count_svg_paths(result.motif_svg_bytes) == 1

    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        motif_path = tmp_path / "motif.svg"
        motif_path.write_bytes(result.motif_svg_bytes)
        params = build_cutter_preset("Standard", "Standard", fine_details=False)
        main, islands = load_polygons(str(motif_path), params)
        assert main is not None
        assert islands == []

        import_result = import_workshop_drawing(
            WorkshopImportRequest(
                file_name="test-bridge-skip.svg",
                file_bytes=fixture,
                mime_type="image/svg+xml",
                output_dir=tmp_path / "session",
                session_id="multi-contour",
                width_mm=80.0,
            )
        )
        assert import_result.ok, import_result.error
        session_dir = tmp_path / "session"
        assert (session_dir / "drawing-source.svg").is_file()
        assert (session_dir / "contours.json").is_file()
        assert (session_dir / "motif.svg").is_file()
        assert (session_dir / "model.glb").is_file()

        source_paths = _count_svg_paths((session_dir / "drawing-source.svg").read_bytes())
        motif_paths = _count_svg_paths((session_dir / "motif.svg").read_bytes())
        assert source_paths > 1
        assert motif_paths == 1

        payload = json.loads((session_dir / "contours.json").read_text(encoding="utf-8"))
        assert payload["outerId"] == "c-outer"
        assert len(payload["contours"]) >= 2
        assert sum(1 for c in payload["contours"] if c["role"] == "secondary") >= 1


def test_mono_contour_cloud_unchanged() -> None:
    """Nuage mono-contour — fabrication inchangée (1 outer, 0 secondary)."""
    result = _analyze_svg("test-star.svg")
    assert result.ok, result.error

    drawing = result.drawing
    assert len(drawing.by_role("outer")) == 1
    assert len(drawing.by_role("secondary")) == 0
    assert len(drawing.by_role("orphan")) == 0
    assert _count_svg_paths(result.source_svg_bytes) == 1
    assert _count_svg_paths(result.motif_svg_bytes) == 1


def test_interior_hole_preserved_in_source_not_in_motif() -> None:
    """Trou topologique : présent dans source + contours.json, absent du motif cutter."""
    result = _analyze_svg("test-interior-hole.svg")
    assert result.ok, result.error

    drawing = result.drawing
    secondaries = drawing.by_role("secondary")
    assert len(secondaries) >= 1
    assert any(c.metadata.get("kind") == "interior" for c in secondaries)

    assert _count_svg_paths(result.source_svg_bytes) == 1
    assert _count_svg_paths(result.motif_svg_bytes) == 1

    payload = json.loads(
        json.dumps(result.drawing.to_dict())
    )
    interior_records = [
        c for c in payload["contours"] if c.get("metadata", {}).get("kind") == "interior"
    ]
    assert len(interior_records) >= 1
    assert all(not c["active"] for c in interior_records)


def test_orphan_conserved_inactive_not_fabricated() -> None:
    """Orphan : conservé, inactif, diagnostic explicite, absent du motif."""
    result = _analyze_svg("test-orphan-contours.svg")
    assert result.ok, result.error

    drawing = result.drawing
    orphans = drawing.by_role("orphan")
    assert len(orphans) == 1
    assert orphans[0].active is False
    assert any("orphan" in msg.lower() for msg in drawing.diagnostics)

    assert _count_svg_paths(result.source_svg_bytes) == 2
    assert _count_svg_paths(result.motif_svg_bytes) == 1

    active_ids = [c.id for c in drawing.contours if c.active]
    assert active_ids == ["c-outer"]


def test_contours_json_schema_fields() -> None:
    result = _analyze_svg("test-bridge-skip.svg")
    payload = result.drawing.to_dict()

    assert payload["version"] == 1
    assert payload["outerId"]
    assert payload["productType"] == "cutter"

    record = payload["contours"][0]
    for key in ("id", "role", "active", "intent", "parentId", "geometryWkt", "metadata"):
        assert key in record
    assert record["intent"] == "ignore"
    assert "area" in record["metadata"]
    assert "bounds" in record["metadata"]


def test_stamp_uses_stamp_prepare_not_cutter_centerline() -> None:
    """Stamp : préparation stamp sur tous les paths actifs (outer + secondary)."""
    result = _analyze_svg("test-bridge-skip.svg", product_type="stamp")
    assert result.ok, result.error

    active = [c for c in result.drawing.contours if c.active]
    assert len(active) >= 2
    assert _count_svg_paths(result.motif_svg_bytes) >= 2
