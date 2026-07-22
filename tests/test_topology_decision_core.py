"""DÃ©cision topologique â€” tests purs (lot topology_decision).

Imports Cutterlab autorisÃ©s : core.topology_decision, core.contour_fabrication.
Pas de couche drawing / import / moteur 3D / raster.
"""

from __future__ import annotations

import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import pytest
from shapely.geometry import Polygon, box

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


@dataclass
class _TopoContour:
    id: str
    role: str
    geometry: Polygon
    active: bool = True
    intent: str = "cut"
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class _TopoDrawing:
    """Contrat structurel pour assess / resolve (sans DrawingContours)."""

    contours: list[_TopoContour]
    outer_id: str
    product_type: str = "cutter"
    diagnostics: list[str] = field(default_factory=list)
    user_decisions: dict[str, Any] | None = None

    def outer(self) -> _TopoContour:
        for record in self.contours:
            if record.id == self.outer_id:
                return record
        raise KeyError(f"outer contour {self.outer_id!r} introuvable")

    def source_geometries(self) -> list[Polygon]:
        return [
            r.geometry
            for r in self.contours
            if (r.metadata or {}).get("kind") != "interior"
        ]


def _cloud_drawing() -> _TopoDrawing:
    return _TopoDrawing(
        contours=[
            _TopoContour(
                id="c-outer",
                role="outer",
                geometry=box(0, 0, 100, 80),
                metadata={"kind": "path"},
            )
        ],
        outer_id="c-outer",
    )


def _person_drawing() -> _TopoDrawing:
    body = box(0, 0, 40, 60)
    head = box(10, 65, 30, 85)
    return _TopoDrawing(
        contours=[
            _TopoContour(
                id="c-outer",
                role="outer",
                geometry=body,
                metadata={"kind": "path"},
            ),
            _TopoContour(
                id="c-peer",
                role="orphan",
                geometry=head,
                active=False,
                metadata={"kind": "path"},
            ),
        ],
        outer_id="c-outer",
    )


def _person_topology():
    from core.topology_decision import (
        assess_topology_decision,
        compute_topology_source_fingerprint,
    )

    drawing = _person_drawing()
    topo = assess_topology_decision(drawing)
    topo.source_fingerprint = compute_topology_source_fingerprint(
        drawing.source_geometries()
    )
    outer = next(p.contour_id for p in topo.proposals if p.geometric_role == "outer")
    separates = [
        p.contour_id
        for p in topo.proposals
        if p.geometric_role == "separate_component"
    ]
    return topo, outer, separates


# ---------------------------------------------------------------------------
# Soft-fail KeyError / programmation
# ---------------------------------------------------------------------------


def test_assess_missing_outer_raises_topology_assessment_error() -> None:
    from core.topology_decision import TopologyAssessmentError, assess_topology_decision

    drawing = _TopoDrawing(contours=[], outer_id="missing")
    with pytest.raises(TopologyAssessmentError) as excinfo:
        assess_topology_decision(drawing)
    assert excinfo.value.code == "topology_outer_missing"
    assert isinstance(excinfo.value.__cause__, KeyError)


def test_assess_missing_outer_never_returns_auto_decision() -> None:
    from core.topology_decision import TopologyAssessmentError, assess_topology_decision

    drawing = _TopoDrawing(contours=[], outer_id="missing")
    try:
        result = assess_topology_decision(drawing)
    except TopologyAssessmentError:
        return
    raise AssertionError(
        f"attendu TopologyAssessmentError, obtenu decision={result.decision!r}"
    )


def test_assess_programming_error_on_outer_propagates() -> None:
    from core.topology_decision import assess_topology_decision

    class _BadDrawing:
        contours: list = []

        def outer(self):
            raise AttributeError("outer-bug")

    with pytest.raises(AttributeError, match="outer-bug"):
        assess_topology_decision(_BadDrawing())


def test_assess_type_error_on_outer_propagates() -> None:
    from core.topology_decision import assess_topology_decision

    class _BadDrawing:
        contours: list = []

        def outer(self):
            raise TypeError("outer-type-bug")

    with pytest.raises(TypeError, match="outer-type-bug"):
        assess_topology_decision(_BadDrawing())


def test_assess_decision_is_deterministic() -> None:
    from core.topology_decision import assess_topology_decision

    drawing = _person_drawing()
    a = assess_topology_decision(drawing)
    b = assess_topology_decision(drawing)
    assert a.to_dict() == b.to_dict()
    assert a.decision == "confirm_components"
    assert a.proposed_component_mode == "single_tool"


def test_assess_does_not_invent_user_choices() -> None:
    from core.topology_decision import assess_topology_decision

    drawing = _person_drawing()
    topo = assess_topology_decision(drawing)
    assert topo.needs_user_confirmation is True
    # Aucune Ã©criture de choix utilisateur sur le drawing
    assert drawing.user_decisions is None
    peer = next(c for c in drawing.contours if c.id == "c-peer")
    assert peer.metadata.get("fab_role") is None


# ---------------------------------------------------------------------------
# Fingerprint / from_dict (dÃ©placÃ©s)
# ---------------------------------------------------------------------------


def test_fingerprint_stable_across_size_independent_of_mm() -> None:
    from core.topology_decision import compute_topology_source_fingerprint

    polys = [box(0, 0, 100, 80)]
    a = compute_topology_source_fingerprint(polys, source_kind="svg")
    b = compute_topology_source_fingerprint(polys, source_kind="svg")
    assert a == b
    assert len(a) == 32


def test_fingerprint_changes_with_crop() -> None:
    from core.topology_decision import compute_topology_source_fingerprint

    polys = [box(0, 0, 100, 80)]
    a = compute_topology_source_fingerprint(
        polys,
        source_kind="image",
        manual_crop={"x": 0.1, "y": 0.1, "width": 0.8, "height": 0.8},
    )
    b = compute_topology_source_fingerprint(
        polys,
        source_kind="image",
        manual_crop={"x": 0.2, "y": 0.1, "width": 0.7, "height": 0.8},
    )
    assert a != b


def test_parse_payload_rejects_mark_and_bad_mode() -> None:
    from core.topology_decision import TopologyChoicesError, parse_topology_choices_payload

    with pytest.raises(TopologyChoicesError) as excinfo:
        parse_topology_choices_payload({"componentMode": "bridge"})
    assert excinfo.value.code == "topology_choices_invalid"
    with pytest.raises(TopologyChoicesError) as excinfo:
        parse_topology_choices_payload({"interiorIntents": {"c-hole-0": "mark"}})
    assert excinfo.value.code == "topology_choices_invalid"


def test_parse_payload_schema_ok_without_topology() -> None:
    from core.topology_decision import parse_topology_choices_payload

    choices = parse_topology_choices_payload(
        {
            "componentMode": "single_tool",
            "keptComponentIds": ["c-outer", "c-peer"],
            "interiorIntents": {},
            "connectionGroup": ["c-outer", "c-peer"],
            "sourceFingerprint": "abc",
        }
    )
    assert choices is not None
    assert choices.component_mode == "single_tool"
    assert choices.connection_group == ["c-outer", "c-peer"]


def test_from_dict_requires_topology_context() -> None:
    from core.topology_decision import TopologyChoicesError, UserTopologyChoices

    with pytest.raises(TopologyChoicesError) as excinfo:
        UserTopologyChoices.from_dict(
            {"componentMode": "single_tool"},
            topology=None,  # type: ignore[arg-type]
        )
    assert excinfo.value.code == "topology_choices_context_required"


def test_from_dict_rejects_unknown_contour_ids() -> None:
    from core.topology_decision import (
        TopologyChoicesError,
        UserTopologyChoices,
        assess_topology_decision,
        compute_topology_source_fingerprint,
    )

    drawing = _person_drawing()
    topo = assess_topology_decision(drawing)
    topo.source_fingerprint = compute_topology_source_fingerprint(
        drawing.source_geometries()
    )
    with pytest.raises(TopologyChoicesError) as excinfo:
        UserTopologyChoices.from_dict(
            {
                "componentMode": "single_tool",
                "keptComponentIds": ["missing-id"],
                "interiorIntents": {},
                "connectionGroup": None,
                "sourceFingerprint": topo.source_fingerprint,
            },
            topology=topo,
            expected_fingerprint=topo.source_fingerprint,
        )
    assert excinfo.value.code == "topology_choices_invalid"


def test_obsolete_fingerprint_rejected_by_from_dict() -> None:
    from core.topology_decision import (
        TopologyChoicesObsoleteError,
        UserTopologyChoices,
        assess_topology_decision,
        compute_topology_source_fingerprint,
    )

    drawing = _person_drawing()
    topo = assess_topology_decision(drawing)
    fp = compute_topology_source_fingerprint(drawing.source_geometries())
    topo.source_fingerprint = fp
    with pytest.raises(TopologyChoicesObsoleteError) as excinfo:
        UserTopologyChoices.from_dict(
            {
                "componentMode": "single_tool",
                "keptComponentIds": None,
                "interiorIntents": {},
                "connectionGroup": list(topo.bridge_pair_ids or []),
                "sourceFingerprint": "deadbeef" + fp[8:],
            },
            topology=topo,
            expected_fingerprint=fp,
        )
    assert excinfo.value.code == "topology_choices_obsolete"


# ---------------------------------------------------------------------------
# assess â€” dÃ©cisions dÃ©terministes
# ---------------------------------------------------------------------------


def test_simple_cloud_auto_no_confirmation() -> None:
    from core.topology_decision import assess_topology_decision

    topo = assess_topology_decision(_cloud_drawing())
    assert topo.decision == "auto"
    assert not topo.needs_user_confirmation
    assert topo.confidence >= 0.82


def test_person_confirm_components_single_tool_proposal() -> None:
    from core.topology_decision import assess_topology_decision

    topo = assess_topology_decision(_person_drawing())
    assert topo.decision == "confirm_components"
    assert topo.needs_components_step
    assert topo.proposed_component_mode == "single_tool"
    assert topo.proposed_connection == "bridge_suggested"
    assert topo.bridge_pair_ids is not None


# ---------------------------------------------------------------------------
# resolve_fabrication_state (contrat drawing local)
# ---------------------------------------------------------------------------


def test_resolve_outer_simple_active_cut() -> None:
    from core.topology_decision import (
        assess_topology_decision,
        compute_topology_source_fingerprint,
        resolve_fabrication_state,
    )

    drawing = _cloud_drawing()
    topo = assess_topology_decision(drawing)
    topo.source_fingerprint = compute_topology_source_fingerprint(
        drawing.source_geometries()
    )
    resolve_fabrication_state(drawing, topo, None)
    outer = drawing.outer()
    assert outer.active and outer.intent == "cut"
    assert (outer.metadata or {}).get("fab_role") == "outer"


# ---------------------------------------------------------------------------
# Validation relationnelle (dÃ©placÃ©e)
# ---------------------------------------------------------------------------


def test_single_tool_rejects_empty_connection_group() -> None:
    from core.topology_decision import TopologyChoicesError, UserTopologyChoices

    topo, outer, separates = _person_topology()
    assert separates
    with pytest.raises(TopologyChoicesError, match="connectionGroup"):
        UserTopologyChoices.from_dict(
            {
                "componentMode": "single_tool",
                "keptComponentIds": [outer, separates[0]],
                "interiorIntents": {},
                "connectionGroup": [],
                "sourceFingerprint": topo.source_fingerprint,
            },
            topology=topo,
            expected_fingerprint=topo.source_fingerprint,
        )


def test_single_tool_rejects_group_without_outer() -> None:
    from core.topology_decision import TopologyChoicesError, UserTopologyChoices

    topo, outer, separates = _person_topology()
    with pytest.raises(TopologyChoicesError, match="outer"):
        UserTopologyChoices.from_dict(
            {
                "componentMode": "single_tool",
                "keptComponentIds": [outer, separates[0]],
                "interiorIntents": {},
                "connectionGroup": [separates[0]],
                "sourceFingerprint": topo.source_fingerprint,
            },
            topology=topo,
            expected_fingerprint=topo.source_fingerprint,
        )


def test_single_tool_rejects_group_without_separate() -> None:
    from core.topology_decision import TopologyChoicesError, UserTopologyChoices

    topo, outer, separates = _person_topology()
    with pytest.raises(TopologyChoicesError, match="separate_component"):
        UserTopologyChoices.from_dict(
            {
                "componentMode": "single_tool",
                "keptComponentIds": [outer, separates[0]],
                "interiorIntents": {},
                "connectionGroup": [outer],
                "sourceFingerprint": topo.source_fingerprint,
            },
            topology=topo,
            expected_fingerprint=topo.source_fingerprint,
        )


def test_single_tool_rejects_duplicates() -> None:
    from core.topology_decision import TopologyChoicesError, UserTopologyChoices

    topo, outer, separates = _person_topology()
    with pytest.raises(TopologyChoicesError, match="doublons"):
        UserTopologyChoices.from_dict(
            {
                "componentMode": "single_tool",
                "keptComponentIds": [outer, outer, separates[0]],
                "interiorIntents": {},
                "connectionGroup": [outer, separates[0]],
                "sourceFingerprint": topo.source_fingerprint,
            },
            topology=topo,
            expected_fingerprint=topo.source_fingerprint,
        )


def test_single_tool_rejects_kept_separate_absent_from_group() -> None:
    from core.topology_decision import (
        TopologyChoicesError,
        UserTopologyChoices,
        assess_topology_decision,
        compute_topology_source_fingerprint,
    )

    drawing = _TopoDrawing(
        contours=[
            _TopoContour(
                id="c-outer",
                role="outer",
                geometry=box(0, 0, 40, 40),
                metadata={"kind": "path"},
            ),
            _TopoContour(
                id="c-a",
                role="orphan",
                geometry=box(50, 0, 70, 20),
                active=False,
                metadata={"kind": "path"},
            ),
            _TopoContour(
                id="c-b",
                role="orphan",
                geometry=box(0, 50, 20, 70),
                active=False,
                metadata={"kind": "path"},
            ),
        ],
        outer_id="c-outer",
    )
    topo = assess_topology_decision(drawing)
    topo.source_fingerprint = compute_topology_source_fingerprint(
        drawing.source_geometries()
    )
    outer = next(p.contour_id for p in topo.proposals if p.geometric_role == "outer")
    separates = [
        p.contour_id
        for p in topo.proposals
        if p.geometric_role == "separate_component"
    ]
    if len(separates) < 2:
        pytest.skip("besoin de deux separate_component")
    with pytest.raises(TopologyChoicesError, match="absents du connectionGroup"):
        UserTopologyChoices.from_dict(
            {
                "componentMode": "single_tool",
                "keptComponentIds": [outer, *separates],
                "interiorIntents": {},
                "connectionGroup": [outer, separates[0]],
                "sourceFingerprint": topo.source_fingerprint,
            },
            topology=topo,
            expected_fingerprint=topo.source_fingerprint,
        )


def test_multiple_shapes_rejects_connection_group() -> None:
    from core.topology_decision import TopologyChoicesError, UserTopologyChoices

    topo, outer, separates = _person_topology()
    with pytest.raises(TopologyChoicesError, match="multiple_shapes"):
        UserTopologyChoices.from_dict(
            {
                "componentMode": "multiple_shapes",
                "keptComponentIds": [outer, *separates],
                "interiorIntents": {},
                "connectionGroup": [outer, separates[0]],
                "sourceFingerprint": topo.source_fingerprint,
            },
            topology=topo,
            expected_fingerprint=topo.source_fingerprint,
        )


def test_valid_single_tool_and_multiple_shapes_payloads() -> None:
    from core.topology_decision import UserTopologyChoices

    topo, outer, separates = _person_topology()
    single = UserTopologyChoices.from_dict(
        {
            "componentMode": "single_tool",
            "keptComponentIds": [outer, separates[0]],
            "interiorIntents": {},
            "connectionGroup": [outer, separates[0]],
            "sourceFingerprint": topo.source_fingerprint,
        },
        topology=topo,
        expected_fingerprint=topo.source_fingerprint,
    )
    assert single is not None
    assert single.component_mode == "single_tool"

    multi = UserTopologyChoices.from_dict(
        {
            "componentMode": "multiple_shapes",
            "keptComponentIds": [outer, *separates],
            "interiorIntents": {},
            "connectionGroup": None,
            "sourceFingerprint": topo.source_fingerprint,
        },
        topology=topo,
        expected_fingerprint=topo.source_fingerprint,
    )
    assert multi is not None
    assert multi.component_mode == "multiple_shapes"
    assert multi.connection_group is None


# ---------------------------------------------------------------------------
# resolve â€” validation dÃ©fensive (pas de contournement from_dict)
# ---------------------------------------------------------------------------


def test_resolve_rejects_direct_instance_unknown_id() -> None:
    from core.topology_decision import (
        TopologyChoicesError,
        UserTopologyChoices,
        assess_topology_decision,
        compute_topology_source_fingerprint,
        resolve_fabrication_state,
    )

    drawing = _person_drawing()
    topo = assess_topology_decision(drawing)
    topo.source_fingerprint = compute_topology_source_fingerprint(
        drawing.source_geometries()
    )
    bad = UserTopologyChoices(
        component_mode="single_tool",
        kept_component_ids=["ghost"],
        interior_intents={},
        connection_group=["ghost"],
        source_fingerprint=topo.source_fingerprint,
    )
    with pytest.raises(TopologyChoicesError) as excinfo:
        resolve_fabrication_state(drawing, topo, bad)
    assert excinfo.value.code == "topology_choices_invalid"
    assert drawing.user_decisions is None


def test_resolve_rejects_direct_instance_obsolete_fingerprint() -> None:
    from core.topology_decision import (
        TopologyChoicesObsoleteError,
        UserTopologyChoices,
        assess_topology_decision,
        compute_topology_source_fingerprint,
        resolve_fabrication_state,
    )

    topo, outer, separates = _person_topology()
    drawing = _person_drawing()
    bad = UserTopologyChoices(
        component_mode="single_tool",
        kept_component_ids=[outer, separates[0]],
        interior_intents={},
        connection_group=[outer, separates[0]],
        source_fingerprint="deadbeef" * 4,
    )
    with pytest.raises(TopologyChoicesObsoleteError) as excinfo:
        resolve_fabrication_state(drawing, topo, bad)
    assert excinfo.value.code == "topology_choices_obsolete"


def test_resolve_rejects_direct_instance_missing_fingerprint() -> None:
    from core.topology_decision import (
        TopologyChoicesObsoleteError,
        UserTopologyChoices,
        resolve_fabrication_state,
    )

    topo, outer, separates = _person_topology()
    drawing = _person_drawing()
    bad = UserTopologyChoices(
        component_mode="single_tool",
        kept_component_ids=[outer, separates[0]],
        interior_intents={},
        connection_group=[outer, separates[0]],
        source_fingerprint=None,
    )
    with pytest.raises(TopologyChoicesObsoleteError):
        resolve_fabrication_state(drawing, topo, bad)


def test_resolve_rejects_direct_single_tool_without_group() -> None:
    from core.topology_decision import (
        TopologyChoicesError,
        UserTopologyChoices,
        resolve_fabrication_state,
    )

    topo, outer, separates = _person_topology()
    drawing = _person_drawing()
    bad = UserTopologyChoices(
        component_mode="single_tool",
        kept_component_ids=[outer, separates[0]],
        interior_intents={},
        connection_group=None,
        source_fingerprint=topo.source_fingerprint,
    )
    with pytest.raises(TopologyChoicesError, match="connectionGroup"):
        resolve_fabrication_state(drawing, topo, bad)


def test_resolve_applies_valid_direct_instance() -> None:
    from core.topology_decision import (
        UserTopologyChoices,
        resolve_fabrication_state,
    )

    topo, outer, separates = _person_topology()
    drawing = _person_drawing()
    good = UserTopologyChoices(
        component_mode="single_tool",
        kept_component_ids=[outer, separates[0]],
        interior_intents={},
        connection_group=[outer, separates[0]],
        source_fingerprint=topo.source_fingerprint,
    )
    resolve_fabrication_state(drawing, topo, good)
    peer = next(c for c in drawing.contours if c.id == separates[0])
    assert peer.metadata.get("fab_role") == "bridge_candidate"
    assert drawing.user_decisions is not None
    assert drawing.user_decisions["componentMode"] == "single_tool"


# ---------------------------------------------------------------------------
# Soft-fill connection group â€” suppression
# ---------------------------------------------------------------------------


def test_single_tool_without_connection_group_rejected_even_if_bridge_proposed() -> None:
    from core.topology_decision import TopologyChoicesError, UserTopologyChoices

    topo, outer, separates = _person_topology()
    assert topo.bridge_pair_ids is not None
    with pytest.raises(TopologyChoicesError, match="connectionGroup"):
        UserTopologyChoices.from_dict(
            {
                "componentMode": "single_tool",
                "keptComponentIds": [outer, separates[0]],
                "interiorIntents": {},
                "connectionGroup": None,
                "sourceFingerprint": topo.source_fingerprint,
            },
            topology=topo,
            expected_fingerprint=topo.source_fingerprint,
        )


def test_resolve_does_not_soft_fill_bridge_pair_as_connection_group() -> None:
    from core.topology_decision import (
        TopologyChoicesError,
        UserTopologyChoices,
        resolve_fabrication_state,
    )

    topo, outer, separates = _person_topology()
    drawing = _person_drawing()
    assert topo.bridge_pair_ids is not None
    # Instance construite en Python sans groupe â€” rejet, pas soft-fill
    bad = UserTopologyChoices(
        component_mode="single_tool",
        kept_component_ids=[outer, separates[0]],
        interior_intents={},
        connection_group=None,
        source_fingerprint=topo.source_fingerprint,
    )
    with pytest.raises(TopologyChoicesError, match="connectionGroup"):
        resolve_fabrication_state(drawing, topo, bad)
    peer = next(c for c in drawing.contours if c.id == separates[0])
    assert peer.metadata.get("fab_role") != "bridge_candidate"


def test_explicit_connection_group_yields_bridge_candidate() -> None:
    from core.topology_decision import UserTopologyChoices, resolve_fabrication_state

    topo, outer, separates = _person_topology()
    drawing = _person_drawing()
    choices = UserTopologyChoices.from_dict(
        {
            "componentMode": "single_tool",
            "keptComponentIds": [outer, separates[0]],
            "interiorIntents": {},
            "connectionGroup": [outer, separates[0]],
            "sourceFingerprint": topo.source_fingerprint,
        },
        topology=topo,
        expected_fingerprint=topo.source_fingerprint,
    )
    resolve_fabrication_state(drawing, topo, choices)
    peer = next(c for c in drawing.contours if c.id == separates[0])
    assert peer.metadata.get("fab_role") == "bridge_candidate"
    assert set(peer.metadata.get("connectionGroup") or []) == {outer, separates[0]}


def test_multiple_shapes_never_accepts_connection_group() -> None:
    from core.topology_decision import TopologyChoicesError, UserTopologyChoices

    topo, outer, separates = _person_topology()
    with pytest.raises(TopologyChoicesError, match="multiple_shapes"):
        UserTopologyChoices.from_dict(
            {
                "componentMode": "multiple_shapes",
                "keptComponentIds": [outer, separates[0]],
                "interiorIntents": {},
                "connectionGroup": [outer, separates[0]],
                "sourceFingerprint": topo.source_fingerprint,
            },
            topology=topo,
            expected_fingerprint=topo.source_fingerprint,
        )


# ---------------------------------------------------------------------------
# Ownership des trous
# ---------------------------------------------------------------------------


def _drawing_outer_with_hole() -> _TopoDrawing:
    outer = Polygon(
        [(0, 0), (100, 0), (100, 100), (0, 100), (0, 0)],
        [[(20, 20), (40, 20), (40, 40), (20, 40), (20, 20)]],
    )
    hole = box(20, 20, 40, 40)
    return _TopoDrawing(
        contours=[
            _TopoContour(
                id="c-outer",
                role="outer",
                geometry=outer,
                metadata={"kind": "path"},
            ),
            _TopoContour(
                id="c-hole",
                role="secondary",
                geometry=hole,
                metadata={"kind": "interior"},
            ),
        ],
        outer_id="c-outer",
    )


def _drawing_peer_with_hole() -> _TopoDrawing:
    body = box(0, 0, 40, 60)
    head = Polygon(
        [(50, 0), (90, 0), (90, 40), (50, 40), (50, 0)],
        [[(60, 10), (80, 10), (80, 30), (60, 30), (60, 10)]],
    )
    hole = box(60, 10, 80, 30)
    return _TopoDrawing(
        contours=[
            _TopoContour(
                id="c-outer",
                role="outer",
                geometry=body,
                metadata={"kind": "path"},
            ),
            _TopoContour(
                id="c-peer",
                role="orphan",
                geometry=head,
                active=False,
                metadata={"kind": "path"},
            ),
            _TopoContour(
                id="c-hole",
                role="secondary",
                geometry=hole,
                metadata={"kind": "interior"},
            ),
        ],
        outer_id="c-outer",
    )


def _drawing_two_peers_with_holes() -> _TopoDrawing:
    a = Polygon(
        [(0, 0), (40, 0), (40, 40), (0, 40), (0, 0)],
        [[(10, 10), (20, 10), (20, 20), (10, 20), (10, 10)]],
    )
    b = Polygon(
        [(60, 0), (100, 0), (100, 40), (60, 40), (60, 0)],
        [[(70, 10), (80, 10), (80, 20), (70, 20), (70, 10)]],
    )
    hole_a = box(10, 10, 20, 20)
    hole_b = box(70, 10, 80, 20)
    return _TopoDrawing(
        contours=[
            _TopoContour(
                id="c-outer",
                role="outer",
                geometry=a,
                metadata={"kind": "path"},
            ),
            _TopoContour(
                id="c-peer",
                role="orphan",
                geometry=b,
                active=False,
                metadata={"kind": "path"},
            ),
            _TopoContour(
                id="c-hole-a",
                role="secondary",
                geometry=hole_a,
                metadata={"kind": "interior"},
            ),
            _TopoContour(
                id="c-hole-b",
                role="secondary",
                geometry=hole_b,
                metadata={"kind": "interior"},
            ),
        ],
        outer_id="c-outer",
    )


def test_interior_owner_is_outer() -> None:
    from core.topology_decision import assess_topology_decision

    topo = assess_topology_decision(_drawing_outer_with_hole())
    hole = next(p for p in topo.proposals if p.contour_id == "c-hole")
    assert hole.geometric_role == "interior"
    assert hole.owner_component_id == "c-outer"
    assert hole.to_dict()["ownerComponentId"] == "c-outer"


def test_interior_owner_is_separate_peer() -> None:
    from core.topology_decision import assess_topology_decision

    topo = assess_topology_decision(_drawing_peer_with_hole())
    hole = next(p for p in topo.proposals if p.contour_id == "c-hole")
    assert hole.owner_component_id == "c-peer"
    assert hole.owner_component_id != "c-outer"


def test_two_peers_have_distinct_hole_owners() -> None:
    from core.topology_decision import assess_topology_decision

    topo = assess_topology_decision(_drawing_two_peers_with_holes())
    hole_a = next(p for p in topo.proposals if p.contour_id == "c-hole-a")
    hole_b = next(p for p in topo.proposals if p.contour_id == "c-hole-b")
    assert hole_a.owner_component_id == "c-outer"
    assert hole_b.owner_component_id == "c-peer"
    assert hole_a.owner_component_id != hole_b.owner_component_id


def test_interior_outside_all_components_owner_missing() -> None:
    from core.topology_decision import assess_topology_decision

    drawing = _TopoDrawing(
        contours=[
            _TopoContour(
                id="c-outer",
                role="outer",
                geometry=box(0, 0, 40, 40),
                metadata={"kind": "path"},
            ),
            _TopoContour(
                id="c-orphan-hole",
                role="secondary",
                geometry=box(100, 100, 120, 120),
                metadata={"kind": "interior"},
            ),
        ],
        outer_id="c-outer",
    )
    topo = assess_topology_decision(drawing)
    hole = next(p for p in topo.proposals if p.contour_id == "c-orphan-hole")
    assert hole.owner_component_id is None
    assert "topology_interior_owner_missing" in hole.reasons
    assert hole.proposed_intent == "ignore"
    assert hole.proposed_active is False


def test_interior_ownership_stable_under_contour_permutation() -> None:
    from core.topology_decision import assess_topology_decision

    drawing = _drawing_two_peers_with_holes()
    a = assess_topology_decision(drawing)
    drawing.contours = list(reversed(drawing.contours))
    b = assess_topology_decision(drawing)
    owners_a = {
        p.contour_id: p.owner_component_id
        for p in a.proposals
        if p.geometric_role == "interior"
    }
    owners_b = {
        p.contour_id: p.owner_component_id
        for p in b.proposals
        if p.geometric_role == "interior"
    }
    assert owners_a == owners_b


def test_interior_owner_not_invented_on_geos_error(monkeypatch: pytest.MonkeyPatch) -> None:
    from shapely.geometry import Point
    import core.topology_decision as td
    from core.topology_decision import assess_topology_decision

    drawing = _drawing_outer_with_hole()
    real_contains = Polygon.contains

    def _boom_contains(self, other):
        if isinstance(other, Point):
            raise td.GEOM_ERRORS[0]("boom")
        return real_contains(self, other)

    monkeypatch.setattr(Polygon, "contains", _boom_contains)
    topo = assess_topology_decision(drawing)
    hole = next(p for p in topo.proposals if p.contour_id == "c-hole")
    assert hole.owner_component_id is None
    assert "topology_interior_owner_ambiguous" in hole.reasons
    assert hole.proposed_intent == "ignore"


# ---------------------------------------------------------------------------
# Confirmation utilisateur
# ---------------------------------------------------------------------------


def test_confirm_without_choices_keeps_components_pending() -> None:
    from core.topology_decision import (
        assess_topology_decision,
        compute_topology_source_fingerprint,
        resolve_fabrication_state,
    )

    drawing = _person_drawing()
    topo = assess_topology_decision(drawing)
    topo.source_fingerprint = compute_topology_source_fingerprint(
        drawing.source_geometries()
    )
    assert topo.needs_user_confirmation
    resolve_fabrication_state(drawing, topo, None)
    peer = next(c for c in drawing.contours if c.id == "c-peer")
    assert peer.metadata.get("fab_role") == "pending_user_choice"
    assert peer.active is False
    assert drawing.user_decisions is None
    assert "topology_pending_user_confirmation" in drawing.diagnostics


def test_confirm_without_choices_does_not_apply_proposals_as_user_choices() -> None:
    from core.topology_decision import (
        assess_topology_decision,
        compute_topology_source_fingerprint,
        resolve_fabrication_state,
    )

    drawing = _person_drawing()
    topo = assess_topology_decision(drawing)
    topo.source_fingerprint = compute_topology_source_fingerprint(
        drawing.source_geometries()
    )
    resolve_fabrication_state(drawing, topo, None)
    assert drawing.user_decisions is None
    # Proposition single_tool / bridge non appliquÃ©e
    peer = next(c for c in drawing.contours if c.id == "c-peer")
    assert peer.metadata.get("fab_role") != "bridge_candidate"
    assert peer.metadata.get("fab_role") != "peer_silhouette"


def test_partial_interior_choices_leave_others_ignored() -> None:
    from core.topology_decision import (
        UserTopologyChoices,
        assess_topology_decision,
        compute_topology_source_fingerprint,
        resolve_fabrication_state,
    )

    drawing = _drawing_two_peers_with_holes()
    topo = assess_topology_decision(drawing)
    topo.source_fingerprint = compute_topology_source_fingerprint(
        drawing.source_geometries()
    )
    # Forcer confirm_interiors pour le contrat partial
    if not topo.needs_interiors_step:
        # Les trous letter-like avec multipart dÃ©clenchent souvent confirm_both
        assert topo.needs_user_confirmation
    choices = UserTopologyChoices(
        component_mode="multiple_shapes",
        kept_component_ids=["c-outer", "c-peer"],
        interior_intents={"c-hole-a": "cut"},
        connection_group=None,
        source_fingerprint=topo.source_fingerprint,
    )
    resolve_fabrication_state(drawing, topo, choices)
    hole_a = next(c for c in drawing.contours if c.id == "c-hole-a")
    hole_b = next(c for c in drawing.contours if c.id == "c-hole-b")
    assert hole_a.active is True and hole_a.intent == "cut"
    assert hole_b.active is False and hole_b.intent == "ignore"


def test_partial_component_choices_no_implicit_peer_or_bridge() -> None:
    from core.topology_decision import (
        UserTopologyChoices,
        resolve_fabrication_state,
    )

    topo, outer, separates = _person_topology()
    drawing = _person_drawing()
    # Mode non fourni â†’ pending, pas de fallback bridge/peer
    choices = UserTopologyChoices(
        component_mode=None,
        kept_component_ids=[outer],
        interior_intents={},
        connection_group=None,
        source_fingerprint=topo.source_fingerprint,
    )
    resolve_fabrication_state(drawing, topo, choices)
    peer = next(c for c in drawing.contours if c.id == separates[0])
    assert peer.metadata.get("fab_role") in (
        "pending_user_choice",
        "component_ignored_by_user",
    )
    assert peer.metadata.get("fab_role") != "bridge_candidate"


def test_user_decisions_only_after_full_validation() -> None:
    from core.topology_decision import (
        TopologyChoicesError,
        UserTopologyChoices,
        resolve_fabrication_state,
    )

    topo, outer, separates = _person_topology()
    drawing = _person_drawing()
    bad = UserTopologyChoices(
        component_mode="single_tool",
        kept_component_ids=[outer, separates[0]],
        interior_intents={},
        connection_group=[],
        source_fingerprint=topo.source_fingerprint,
    )
    with pytest.raises(TopologyChoicesError):
        resolve_fabrication_state(drawing, topo, bad)
    assert drawing.user_decisions is None


# ---------------------------------------------------------------------------
# Validation relationnelle â€” interiorIntents cut â†” ownerComponentId
# ---------------------------------------------------------------------------


def test_cut_interior_on_kept_outer_accepted() -> None:
    from core.topology_decision import (
        UserTopologyChoices,
        assess_topology_decision,
        compute_topology_source_fingerprint,
        resolve_fabrication_state,
    )

    drawing = _drawing_outer_with_hole()
    topo = assess_topology_decision(drawing)
    topo.source_fingerprint = compute_topology_source_fingerprint(
        drawing.source_geometries()
    )
    choices = UserTopologyChoices.from_dict(
        {
            "componentMode": None,
            "keptComponentIds": ["c-outer"],
            "interiorIntents": {"c-hole": "cut"},
            "connectionGroup": None,
            "sourceFingerprint": topo.source_fingerprint,
        },
        topology=topo,
        expected_fingerprint=topo.source_fingerprint,
    )
    resolve_fabrication_state(drawing, topo, choices)
    hole = next(c for c in drawing.contours if c.id == "c-hole")
    assert hole.active is True and hole.intent == "cut"
    assert hole.metadata.get("ownerComponentId") == "c-outer"


def test_cut_interior_on_kept_peer_accepted() -> None:
    from core.topology_decision import (
        UserTopologyChoices,
        assess_topology_decision,
        compute_topology_source_fingerprint,
        resolve_fabrication_state,
    )

    drawing = _drawing_peer_with_hole()
    topo = assess_topology_decision(drawing)
    topo.source_fingerprint = compute_topology_source_fingerprint(
        drawing.source_geometries()
    )
    choices = UserTopologyChoices.from_dict(
        {
            "componentMode": "multiple_shapes",
            "keptComponentIds": ["c-outer", "c-peer"],
            "interiorIntents": {"c-hole": "cut"},
            "connectionGroup": None,
            "sourceFingerprint": topo.source_fingerprint,
        },
        topology=topo,
        expected_fingerprint=topo.source_fingerprint,
    )
    resolve_fabrication_state(drawing, topo, choices)
    hole = next(c for c in drawing.contours if c.id == "c-hole")
    assert hole.active is True
    assert hole.metadata.get("ownerComponentId") == "c-peer"


def test_cut_interior_rejects_when_owner_peer_not_kept() -> None:
    from core.topology_decision import TopologyChoicesError, UserTopologyChoices

    drawing = _drawing_peer_with_hole()
    from core.topology_decision import (
        assess_topology_decision,
        compute_topology_source_fingerprint,
    )

    topo = assess_topology_decision(drawing)
    topo.source_fingerprint = compute_topology_source_fingerprint(
        drawing.source_geometries()
    )
    with pytest.raises(TopologyChoicesError) as excinfo:
        UserTopologyChoices.from_dict(
            {
                "componentMode": "multiple_shapes",
                "keptComponentIds": ["c-outer"],
                "interiorIntents": {"c-hole": "cut"},
                "connectionGroup": None,
                "sourceFingerprint": topo.source_fingerprint,
            },
            topology=topo,
            expected_fingerprint=topo.source_fingerprint,
        )
    assert excinfo.value.code == "topology_interior_owner_not_kept"


def test_cut_interior_rejects_owner_missing() -> None:
    from core.topology_decision import (
        TopologyChoicesError,
        UserTopologyChoices,
        assess_topology_decision,
        compute_topology_source_fingerprint,
    )

    drawing = _TopoDrawing(
        contours=[
            _TopoContour(
                id="c-outer",
                role="outer",
                geometry=box(0, 0, 40, 40),
                metadata={"kind": "path"},
            ),
            _TopoContour(
                id="c-orphan-hole",
                role="secondary",
                geometry=box(100, 100, 120, 120),
                metadata={"kind": "interior"},
            ),
        ],
        outer_id="c-outer",
    )
    topo = assess_topology_decision(drawing)
    topo.source_fingerprint = compute_topology_source_fingerprint(
        drawing.source_geometries()
    )
    with pytest.raises(TopologyChoicesError) as excinfo:
        UserTopologyChoices.from_dict(
            {
                "keptComponentIds": ["c-outer"],
                "interiorIntents": {"c-orphan-hole": "cut"},
                "sourceFingerprint": topo.source_fingerprint,
            },
            topology=topo,
            expected_fingerprint=topo.source_fingerprint,
        )
    assert excinfo.value.code == "topology_interior_owner_missing"


def test_cut_interior_rejects_unknown_owner() -> None:
    from core.topology_decision import (
        TopologyChoicesError,
        UserTopologyChoices,
        assess_topology_decision,
        compute_topology_source_fingerprint,
    )

    drawing = _drawing_outer_with_hole()
    topo = assess_topology_decision(drawing)
    topo.source_fingerprint = compute_topology_source_fingerprint(
        drawing.source_geometries()
    )
    hole_prop = next(p for p in topo.proposals if p.contour_id == "c-hole")
    hole_prop.owner_component_id = "ghost-owner"
    hole_prop.reasons = [r for r in hole_prop.reasons if "owner" not in r]
    with pytest.raises(TopologyChoicesError) as excinfo:
        UserTopologyChoices.from_dict(
            {
                "keptComponentIds": ["c-outer"],
                "interiorIntents": {"c-hole": "cut"},
                "sourceFingerprint": topo.source_fingerprint,
            },
            topology=topo,
            expected_fingerprint=topo.source_fingerprint,
        )
    assert excinfo.value.code == "topology_interior_owner_unknown"


def test_uncited_interior_remains_ignored_under_partial_choices() -> None:
    from core.topology_decision import (
        UserTopologyChoices,
        assess_topology_decision,
        compute_topology_source_fingerprint,
        resolve_fabrication_state,
    )

    drawing = _drawing_two_peers_with_holes()
    topo = assess_topology_decision(drawing)
    topo.source_fingerprint = compute_topology_source_fingerprint(
        drawing.source_geometries()
    )
    choices = UserTopologyChoices.from_dict(
        {
            "componentMode": "multiple_shapes",
            "keptComponentIds": ["c-outer", "c-peer"],
            "interiorIntents": {"c-hole-a": "cut"},
            "connectionGroup": None,
            "sourceFingerprint": topo.source_fingerprint,
        },
        topology=topo,
        expected_fingerprint=topo.source_fingerprint,
    )
    resolve_fabrication_state(drawing, topo, choices)
    hole_a = next(c for c in drawing.contours if c.id == "c-hole-a")
    hole_b = next(c for c in drawing.contours if c.id == "c-hole-b")
    assert hole_a.active is True and hole_a.intent == "cut"
    assert hole_b.active is False and hole_b.intent == "ignore"


def test_resolve_rejects_direct_cut_with_owner_not_kept() -> None:
    from core.topology_decision import (
        TopologyChoicesError,
        UserTopologyChoices,
        assess_topology_decision,
        compute_topology_source_fingerprint,
        resolve_fabrication_state,
    )

    drawing = _drawing_peer_with_hole()
    topo = assess_topology_decision(drawing)
    topo.source_fingerprint = compute_topology_source_fingerprint(
        drawing.source_geometries()
    )
    bad = UserTopologyChoices(
        component_mode="multiple_shapes",
        kept_component_ids=["c-outer"],
        interior_intents={"c-hole": "cut"},
        connection_group=None,
        source_fingerprint=topo.source_fingerprint,
    )
    with pytest.raises(TopologyChoicesError) as excinfo:
        resolve_fabrication_state(drawing, topo, bad)
    assert excinfo.value.code == "topology_interior_owner_not_kept"
    assert drawing.user_decisions is None


def test_no_private_contour_fabrication_imports() -> None:
    import ast
    from pathlib import Path

    src = Path(__file__).resolve().parent.parent / "core" / "topology_decision.py"
    tree = ast.parse(src.read_text(encoding="utf-8"))
    private = []
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module == "core.contour_fabrication":
            for alias in node.names:
                if alias.name.startswith("_"):
                    private.append(alias.name)
    assert private == [], f"imports privÃ©s interdits: {private}"


# ---------------------------------------------------------------------------
# B â€” gÃ©omÃ©trie rÃ©solue (contour_fabrication seulement)
# ---------------------------------------------------------------------------


def test_resolved_cutter_geometry_multipart_no_peer_heuristic() -> None:
    from core.contour_fabrication import resolve_cutter_geometry_from_motif

    a = box(0, 0, 10, 10)
    b = box(100, 100, 110, 110)
    resolved = resolve_cutter_geometry_from_motif([a, b])
    assert resolved.mode == "multipart"
    assert resolved.semantics == "resolved_motif"
    assert resolved.functional_islands == []
    assert resolved.main.geom_type == "MultiPolygon"


def test_resolved_motif_simple_with_holes() -> None:
    from core.contour_fabrication import resolve_cutter_geometry_from_motif

    outer = Polygon(
        [(0, 0), (100, 0), (100, 100), (0, 100), (0, 0)],
        [[(30, 30), (70, 30), (70, 70), (30, 70), (30, 30)]],
    )
    resolved = resolve_cutter_geometry_from_motif([outer])
    assert resolved.mode == "single"
    assert resolved.semantics == "resolved_motif"
    assert resolved.functional_islands == []
    assert len(resolved.main.interiors) == 1


def test_legacy_svg_main_plus_island() -> None:
    from core.contour_fabrication import load_legacy_cutter_geometry

    main = box(0, 0, 100, 100)
    island = box(40, 40, 60, 60)
    resolved = load_legacy_cutter_geometry([main, island])
    assert resolved.semantics == "legacy_svg"
    assert resolved.mode == "single"
    assert resolved.main.equals(main)
    assert len(resolved.functional_islands) == 1
    assert resolved.functional_islands[0].equals(island)
