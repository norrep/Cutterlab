"""Tests relationnels — intégration drawing_contours / import (lot drawing).

Les validations pures single_tool / multiple_shapes sont dans
``test_topology_decision_core.py``.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
FIXTURES = ROOT / "fixtures"


def test_incoherent_single_tool_does_not_fabricate_peer_geometry() -> None:
    from core.drawing_contours import build_contour_artifacts_from_polygons
    from svg_utils import load_polygons_from_svg_bytes

    raw = load_polygons_from_svg_bytes(
        (FIXTURES / "test-person-silhouette.svg").read_bytes()
    )
    pending = build_contour_artifacts_from_polygons(raw, product_type="cutter", cleanup=0)
    fp = pending.drawing.topology_decision["sourceFingerprint"]
    bad = {
        "componentMode": "single_tool",
        "keptComponentIds": [
            p["contourId"]
            for p in pending.drawing.topology_decision["proposals"]
            if p["geometricRole"] in ("outer", "separate_component")
        ],
        "interiorIntents": {},
        "connectionGroup": [],
        "sourceFingerprint": fp,
    }
    result = build_contour_artifacts_from_polygons(
        raw, product_type="cutter", cleanup=0, user_topology_choices=bad
    )
    assert not result.ok
