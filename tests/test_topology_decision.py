"""Décision topologique — confiance, auto vs confirmation, exécution des choix."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest
from shapely.geometry import Polygon, box

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
FIXTURES = ROOT / "fixtures"


def _three_letters():
    a = Polygon([(0, 0), (20, 0), (20, 40), (0, 40), (0, 0)],
                [[(6, 22), (14, 22), (14, 32), (6, 32), (6, 22)]])
    b = box(30, 0, 50, 40)
    c = box(60, 0, 80, 40)
    return [a, b, c]


def test_person_bridge_only_after_user_choices() -> None:
    from core.drawing_contours import build_contour_artifacts_from_polygons
    from svg_utils import load_polygons_from_svg_bytes

    raw = load_polygons_from_svg_bytes(
        (FIXTURES / "test-person-silhouette.svg").read_bytes()
    )
    pending = build_contour_artifacts_from_polygons(
        raw, product_type="cutter", cleanup=0
    )
    # S1 : composant en attente → pas de motif partiel outer-only.
    assert not pending.ok
    assert pending.error_code == "topology_pending_user_confirmation"
    assert pending.drawing.topology_decision
    assert pending.drawing.topology_decision["needsUserConfirmation"] is True
    assert "silhouette_bridge" not in " ".join(pending.drawing.diagnostics)

    topo = pending.drawing.topology_decision
    pair = topo.get("bridgePairIds") or []
    choices = {
        "componentMode": "single_tool",
        "keptComponentIds": None,
        "interiorIntents": {},
        "connectionGroup": pair,
        "sourceFingerprint": topo["sourceFingerprint"],
    }
    confirmed = build_contour_artifacts_from_polygons(
        raw, product_type="cutter", cleanup=0, user_topology_choices=choices
    )
    assert confirmed.ok, confirmed.error
    # Le pont peut être accepté (silhouette_bridge → 1 géométrie) ou refusé par
    # la géométrie réelle (GEOS) — repli multipart explicite alors requis
    # (bridge_confirmed_aborted + multi_part_drawing), jamais un motif partiel
    # silencieux. bridge_polygons est hors périmètre Lot A.
    diagnostics = confirmed.drawing.diagnostics
    bridged = any("silhouette_bridge" in d for d in diagnostics)
    fallback = any("bridge_confirmed_aborted" in d for d in diagnostics)
    assert bridged or fallback
    motif = load_polygons_from_svg_bytes(confirmed.motif_svg_bytes)
    assert len(motif) == (1 if bridged else 2)


def test_abc_multiple_shapes_no_bridge_interiors_cut() -> None:
    from core.drawing_contours import build_contour_artifacts_from_polygons
    from svg_utils import load_polygons_from_svg_bytes

    raw = load_polygons_from_svg_bytes((FIXTURES / "test-abc-letters.svg").read_bytes())
    pending = build_contour_artifacts_from_polygons(raw, product_type="cutter", cleanup=0)
    # S1 : composants ABC en attente → pas de motif partiel.
    assert not pending.ok
    assert pending.error_code == "topology_pending_user_confirmation"
    topo = pending.drawing.topology_decision
    assert topo["decision"] in ("confirm_components", "confirm_both")

    interior_ids = [
        p["contourId"]
        for p in topo["proposals"]
        if p["geometricRole"] == "interior"
    ]
    kept = [
        p["contourId"]
        for p in topo["proposals"]
        if p["geometricRole"] in ("outer", "separate_component")
    ]
    choices = {
        "componentMode": "multiple_shapes",
        "keptComponentIds": kept,
        "interiorIntents": {i: "cut" for i in interior_ids},
        "connectionGroup": None,
        "sourceFingerprint": topo["sourceFingerprint"],
    }
    confirmed = build_contour_artifacts_from_polygons(
        raw, product_type="cutter", cleanup=0, user_topology_choices=choices
    )
    assert confirmed.ok, confirmed.error
    assert "silhouette_bridge" not in " ".join(confirmed.drawing.diagnostics)
    assert any("multi_part_drawing" in d for d in confirmed.drawing.diagnostics)
    motif = load_polygons_from_svg_bytes(confirmed.motif_svg_bytes)
    assert len(motif) >= 2
    total_holes = sum(len(p.interiors) for p in motif)
    assert total_holes >= 1


def test_two_independent_objects_no_auto_bridge() -> None:
    from core.drawing_contours import classify_drawing_contours, build_contour_artifacts_from_polygons
    from core.topology_decision import assess_topology_decision

    left = box(0, 0, 30, 30)
    right = box(80, 0, 110, 30)
    drawing = classify_drawing_contours([left, right])
    topo = assess_topology_decision(drawing)
    assert topo.needs_components_step
    assert topo.proposed_connection != "bridge_suggested" or topo.decision != "auto"

    result = build_contour_artifacts_from_polygons(
        [left, right], product_type="cutter", cleanup=0
    )
    assert "silhouette_bridge" not in " ".join(result.drawing.diagnostics)


def test_decorative_interior_can_be_ignored() -> None:
    from core.drawing_contours import build_contour_artifacts_from_polygons
    from svg_utils import load_polygons_from_svg_bytes

    raw = load_polygons_from_svg_bytes((FIXTURES / "test-interior-hole.svg").read_bytes())
    # Auto may cut usable hole — force ignore via choices
    first = build_contour_artifacts_from_polygons(raw, product_type="cutter", cleanup=0)
    assert first.ok, first.error
    topo = first.drawing.topology_decision
    interior_ids = [
        p["contourId"]
        for p in (topo or {}).get("proposals", [])
        if p["geometricRole"] == "interior"
    ]
    if not interior_ids:
        pytest.skip("pas de record interior sur cette fixture")
    choices = {
        "componentMode": None,
        "keptComponentIds": None,
        "interiorIntents": {i: "ignore" for i in interior_ids},
        "connectionGroup": None,
        "sourceFingerprint": first.drawing.topology_decision["sourceFingerprint"],
    }
    ignored = build_contour_artifacts_from_polygons(
        raw, product_type="cutter", cleanup=0, user_topology_choices=choices
    )
    motif = load_polygons_from_svg_bytes(ignored.motif_svg_bytes)
    assert len(motif) == 1
    assert len(motif[0].interiors) == 0


def test_clean_svg_simple_auto() -> None:
    from core.drawing_contours import build_contour_artifacts_from_polygons
    from svg_utils import load_polygons_from_svg_bytes

    raw = load_polygons_from_svg_bytes((FIXTURES / "test-star.svg").read_bytes())
    result = build_contour_artifacts_from_polygons(raw, product_type="cutter", cleanup=0)
    assert result.ok, result.error
    assert result.drawing.topology_decision["decision"] == "auto"
    assert result.drawing.topology_decision["needsUserConfirmation"] is False


def test_contours_json_persists_topology_and_choices() -> None:
    import json
    import tempfile

    from core.drawing_contours import (
        build_contour_artifacts_from_polygons,
        persist_drawing_contours,
    )
    from svg_utils import load_polygons_from_svg_bytes

    raw = load_polygons_from_svg_bytes(
        (FIXTURES / "test-person-silhouette.svg").read_bytes()
    )
    pending = build_contour_artifacts_from_polygons(raw, product_type="cutter", cleanup=0)
    pair = pending.drawing.topology_decision["bridgePairIds"]
    choices = {
        "componentMode": "single_tool",
        "keptComponentIds": None,
        "interiorIntents": {},
        "connectionGroup": pair,
        "sourceFingerprint": pending.drawing.topology_decision["sourceFingerprint"],
    }
    confirmed = build_contour_artifacts_from_polygons(
        raw, product_type="cutter", cleanup=0, user_topology_choices=choices
    )
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp)
        persist_drawing_contours(out, confirmed.drawing, confirmed.source_svg_bytes)
        payload = json.loads((out / "contours.json").read_text(encoding="utf-8"))
        assert payload["version"] == 2
        assert "topologyDecision" in payload
        assert payload["userDecisions"]["componentMode"] == "single_tool"
        assert any(
            c.get("metadata", {}).get("fab_role") == "bridged_into_silhouette"
            or c.get("active")
            for c in payload["contours"]
        )
