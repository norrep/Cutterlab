"""Pont secondaire invalide — skip + génération continue (phase A)."""

from __future__ import annotations

import sys
from dataclasses import replace
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from core.mesh_rib_anchor_validation import RibAnchorValidationError
from cutter_engine import (
    assemble_cutter,
    build_bridge_rib,
    build_ribs,
    is_viable_cutter_shape,
    load_polygons,
    mesh_to_stl_bytes,
    rib_height_bounds,
    scale_shapes_to_max_dimension,
)
from presets import build_cutter_preset

FIXTURE = ROOT / "fixtures" / "test-bridge-skip.svg"
WIDTH_MM = 80.0


def _load_bundle():
    params = build_cutter_preset("Standard", "Renforcée", fine_details=True)
    main, islands = load_polygons(str(FIXTURE), params)
    main, islands, _ = scale_shapes_to_max_dimension(main, islands, WIDTH_MM)
    used = [
        island
        for island in islands
        if is_viable_cutter_shape(island, params) or island.area > 0
    ]
    return main, used, params


def test_bridge_rib_anchor_failure_raises_without_skip_wrapper():
    """build_bridge_rib seul conserve la validation stricte."""
    main, islands, params = _load_bundle()
    assert len(islands) >= 1
    z0, z1 = rib_height_bounds(params)
    with pytest.raises(RibAnchorValidationError):
        build_bridge_rib(main, islands[0], z0, z1, params, rib_index=2)


def test_build_ribs_skips_invalid_bridge_and_keeps_main_ribs():
    main, islands, params = _load_bundle()
    ribs, main_count, bridge_count, messages = build_ribs(main, params, islands)

    assert main_count >= 1, "nervures principales conservées"
    assert bridge_count == 0, "pont invalide non retenu"
    assert len(ribs) == main_count
    joined = "\n".join(messages)
    assert "Pont secondaire ignoré" in joined
    assert "Ponts secondaires ignorés : 1" in joined
    assert "ancrage insuffisant" in joined


def test_assemble_cutter_succeeds_when_bridge_skipped():
    main, islands, params = _load_bundle()
    mesh, main_count, bridge_count, rib_messages = assemble_cutter(main, islands, params)

    assert mesh is not None
    assert len(mesh.faces) > 100
    assert main_count >= 1
    assert bridge_count == 0
    assert any("Ponts secondaires ignorés" in msg for msg in rib_messages)

    stl_bytes = mesh_to_stl_bytes(mesh)
    assert len(stl_bytes) > 1000


def test_main_rib_validation_still_strict():
    """Les nervures principales ne sont pas assouplies par la phase A."""
    main, islands, params = _load_bundle()
    params = replace(params, main_ribs_max=1)
    z0, z1 = rib_height_bounds(params)

    import cutter_engine as ce

    original = ce.build_connected_rib

    def _patched(*args, **kwargs):
        if kwargs.get("rib_index") == 0:
            raise RibAnchorValidationError("anchor mock failure")
        return original(*args, **kwargs)

    ce.build_connected_rib = _patched
    try:
        with pytest.raises(RibAnchorValidationError):
            build_ribs(main, params, islands)
    finally:
        ce.build_connected_rib = original
