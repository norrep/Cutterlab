"""Choix topologiques — validation, fingerprint, orchestration unique, contrat motif."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest
from shapely.geometry import Polygon, box

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
FIXTURES = ROOT / "fixtures"


def _choices_with_fp(pending, **overrides):
    fp = pending.drawing.topology_decision["sourceFingerprint"]
    base = {
        "componentMode": None,
        "keptComponentIds": None,
        "interiorIntents": {},
        "connectionGroup": None,
        "sourceFingerprint": fp,
    }
    base.update(overrides)
    return base


def test_obsolete_fingerprint_rejected() -> None:
    from core.drawing_contours import build_contour_artifacts_from_polygons
    from svg_utils import load_polygons_from_svg_bytes

    raw = load_polygons_from_svg_bytes(
        (FIXTURES / "test-person-silhouette.svg").read_bytes()
    )
    pending = build_contour_artifacts_from_polygons(raw, product_type="cutter", cleanup=0)
    fp = pending.drawing.topology_decision["sourceFingerprint"]
    choices = {
        "componentMode": "single_tool",
        "keptComponentIds": None,
        "interiorIntents": {},
        "connectionGroup": pending.drawing.topology_decision.get("bridgePairIds"),
        "sourceFingerprint": "deadbeef" + fp[8:],
    }
    result = build_contour_artifacts_from_polygons(
        raw, product_type="cutter", cleanup=0, user_topology_choices=choices
    )
    assert not result.ok
    assert result.error_code == "topology_choices_obsolete"


def test_resolve_once_no_double_select() -> None:
    """Après resolve, un outer cut reste actif (pas réécrit outer-only)."""
    from core.drawing_contours import build_contour_artifacts_from_polygons
    from svg_utils import load_polygons_from_svg_bytes

    raw = load_polygons_from_svg_bytes((FIXTURES / "test-star.svg").read_bytes())
    result = build_contour_artifacts_from_polygons(raw, product_type="cutter", cleanup=0)
    assert result.ok, result.error
    outer = result.drawing.outer()
    assert outer.active is True
    assert outer.intent == "cut"
    assert result.drawing.topology_decision["sourceFingerprint"]


def test_partial_choices_do_not_apply_other_proposals() -> None:
    from core.drawing_contours import build_contour_artifacts_from_polygons
    from svg_utils import load_polygons_from_svg_bytes

    raw = load_polygons_from_svg_bytes((FIXTURES / "test-abc-letters.svg").read_bytes())
    pending = build_contour_artifacts_from_polygons(raw, product_type="cutter", cleanup=0)
    topo = pending.drawing.topology_decision
    if topo["decision"] not in ("confirm_both", "confirm_components", "confirm_interiors"):
        pytest.skip("fixture ABC non ambiguë dans cet environnement")
    # Seulement mode composants — pas d'interiorIntents
    choices = _choices_with_fp(
        pending,
        componentMode="multiple_shapes",
        keptComponentIds=[
            p["contourId"]
            for p in topo["proposals"]
            if p["geometricRole"] in ("outer", "separate_component")
        ],
        interiorIntents={},
    )
    confirmed = build_contour_artifacts_from_polygons(
        raw, product_type="cutter", cleanup=0, user_topology_choices=choices
    )
    assert confirmed.ok, confirmed.error
    for rec in confirmed.drawing.contours:
        if (rec.metadata or {}).get("geometricRole") == "interior":
            # Partiel : non mentionné → ignore
            assert rec.intent == "ignore"
            assert rec.active is False


def test_person_bridge_with_fingerprint() -> None:
    from core.drawing_contours import build_contour_artifacts_from_polygons
    from svg_utils import load_polygons_from_svg_bytes

    raw = load_polygons_from_svg_bytes(
        (FIXTURES / "test-person-silhouette.svg").read_bytes()
    )
    pending = build_contour_artifacts_from_polygons(raw, product_type="cutter", cleanup=0)
    assert pending.drawing.topology_decision["needsUserConfirmation"]
    pair = pending.drawing.topology_decision.get("bridgePairIds") or []
    choices = _choices_with_fp(
        pending,
        componentMode="single_tool",
        connectionGroup=pair,
    )
    confirmed = build_contour_artifacts_from_polygons(
        raw, product_type="cutter", cleanup=0, user_topology_choices=choices
    )
    assert confirmed.ok, confirmed.error
    # Pont accepté ou refusé par GEOS (hors périmètre Lot A) → repli multipart
    # explicite acceptable, jamais un motif partiel silencieux.
    assert any(
        "silhouette_bridge" in d or "bridge_confirmed_aborted" in d
        for d in confirmed.drawing.diagnostics
    )


def test_load_polygons_defaults_to_legacy_semantics() -> None:
    """Appels historiques generate_cutter / load_polygons → islands, pas multipart."""
    import tempfile

    from cutter_engine import load_polygons
    from presets import build_cutter_preset

    svg = """<?xml version="1.0"?>
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 200">
  <path fill="#111" d="M10,10 H190 V190 H10 Z"/>
  <path fill="#111" d="M80,80 H120 V120 H80 Z"/>
</svg>"""
    params = build_cutter_preset("Standard", "Standard")
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "legacy-island.svg"
        path.write_text(svg, encoding="utf-8")
        main, islands = load_polygons(str(path), params)
        assert main.geom_type == "Polygon"
        assert len(islands) == 1


def test_resolve_ambiguous_interior_pending_without_choices() -> None:
    from core.drawing_contours import classify_drawing_contours
    from core.topology_decision import (
        assess_topology_decision,
        resolve_fabrication_state,
    )

    # Outer + intérieur ambigu (pas contre-forme typo claire)
    drawing = classify_drawing_contours([box(0, 0, 100, 100), box(30, 30, 50, 50)])
    topo = assess_topology_decision(drawing)
    if not topo.needs_interiors_step and not any(
        p.geometric_role == "interior" for p in topo.proposals
    ):
        pytest.skip("pas d'intérieur ambigu sur cette géométrie synthétique")
    resolve_fabrication_state(drawing, topo, None)
    for rec in drawing.contours:
        if (rec.metadata or {}).get("geometricRole") == "interior":
            assert rec.intent == "ignore"
            assert rec.active is False


def test_resolve_interior_explicit_cut_and_ignore() -> None:
    from core.drawing_contours import build_contour_artifacts_from_polygons
    from svg_utils import load_polygons_from_svg_bytes

    raw = load_polygons_from_svg_bytes((FIXTURES / "test-interior-hole.svg").read_bytes())
    pending = build_contour_artifacts_from_polygons(raw, product_type="cutter", cleanup=0)
    topo = pending.drawing.topology_decision
    interior_ids = [
        p["contourId"] for p in topo["proposals"] if p["geometricRole"] == "interior"
    ]
    if not interior_ids:
        pytest.skip("pas d'intérieur")
    cut = build_contour_artifacts_from_polygons(
        raw,
        product_type="cutter",
        cleanup=0,
        user_topology_choices=_choices_with_fp(
            pending, interiorIntents={interior_ids[0]: "cut"}
        ),
    )
    assert cut.ok, cut.error
    assert any(
        r.id == interior_ids[0] and r.active and r.intent == "cut"
        for r in cut.drawing.contours
    )
    ignored = build_contour_artifacts_from_polygons(
        raw,
        product_type="cutter",
        cleanup=0,
        user_topology_choices=_choices_with_fp(
            pending, interiorIntents={interior_ids[0]: "ignore"}
        ),
    )
    assert ignored.ok, ignored.error
    assert any(
        r.id == interior_ids[0] and not r.active and r.intent == "ignore"
        for r in ignored.drawing.contours
    )


def test_resolve_multiple_components_pending_then_modes() -> None:
    from core.drawing_contours import build_contour_artifacts_from_polygons
    from svg_utils import load_polygons_from_svg_bytes

    raw = load_polygons_from_svg_bytes(
        (FIXTURES / "test-person-silhouette.svg").read_bytes()
    )
    pending = build_contour_artifacts_from_polygons(raw, product_type="cutter", cleanup=0)
    assert pending.drawing.topology_decision["needsComponentsStep"]
    pending_roles = {
        (r.metadata or {}).get("fab_role") for r in pending.drawing.contours
    }
    assert "pending_user_choice" in pending_roles or not any(
        r.active and (r.metadata or {}).get("geometricRole") == "separate_component"
        for r in pending.drawing.contours
    )

    kept = [
        p["contourId"]
        for p in pending.drawing.topology_decision["proposals"]
        if p["geometricRole"] in ("outer", "separate_component")
    ]
    multi = build_contour_artifacts_from_polygons(
        raw,
        product_type="cutter",
        cleanup=0,
        user_topology_choices=_choices_with_fp(
            pending,
            componentMode="multiple_shapes",
            keptComponentIds=kept,
        ),
    )
    assert multi.ok, multi.error
    assert sum(1 for r in multi.drawing.contours if r.active) >= 2

    pair = pending.drawing.topology_decision.get("bridgePairIds") or kept[:2]
    single = build_contour_artifacts_from_polygons(
        raw,
        product_type="cutter",
        cleanup=0,
        user_topology_choices=_choices_with_fp(
            pending,
            componentMode="single_tool",
            connectionGroup=pair,
        ),
    )
    assert single.ok, single.error
    # Pont accepté ou refusé par GEOS (hors périmètre Lot A) → repli multipart
    # explicite acceptable, jamais un motif partiel silencieux.
    assert any(
        "silhouette_bridge" in d or "bridge_confirmed_aborted" in d
        for d in single.drawing.diagnostics
    )


def test_select_active_does_not_clobber_resolved_cutter_state() -> None:
    from core.drawing_contours import (
        build_contour_artifacts_from_polygons,
        select_active_contours_for_product,
    )
    from svg_utils import load_polygons_from_svg_bytes

    raw = load_polygons_from_svg_bytes((FIXTURES / "test-interior-hole.svg").read_bytes())
    pending = build_contour_artifacts_from_polygons(raw, product_type="cutter", cleanup=0)
    interior_ids = [
        p["contourId"]
        for p in pending.drawing.topology_decision["proposals"]
        if p["geometricRole"] == "interior"
    ]
    if not interior_ids:
        pytest.skip("pas d'intérieur")
    confirmed = build_contour_artifacts_from_polygons(
        raw,
        product_type="cutter",
        cleanup=0,
        user_topology_choices=_choices_with_fp(
            pending, interiorIntents={interior_ids[0]: "cut"}
        ),
    )
    before = {r.id: (r.active, r.intent) for r in confirmed.drawing.contours}
    select_active_contours_for_product(confirmed.drawing, "cutter")
    after = {r.id: (r.active, r.intent) for r in confirmed.drawing.contours}
    assert before == after
