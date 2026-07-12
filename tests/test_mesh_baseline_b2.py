"""Tests Baseline 2 — union volumique stricte (pas de fallback concat).

Ces tests valident l'assemblage wall → ribs → handle, pas la géométrie legacy
des nervures (voir test_mesh_baseline_b3.py).
"""

from __future__ import annotations

import inspect
import sys
from pathlib import Path

import pytest
import trimesh

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from core.mesh_boolean_union import MeshBooleanUnionError, union_meshes_strict
from cutter_engine import (
    _assemble_baseline2_shell,
    _build_wall_and_handle,
    assemble_cutter,
    build_ribs,
    concatenate_meshes,
    is_viable_cutter_shape,
    load_polygons,
    scale_shapes_to_max_dimension,
    union_meshes,
)
import cutter_engine as ce
from presets import build_cutter_preset

FIXTURE = ROOT / "fixtures" / "test-star.svg"
WIDTH_MM = 80.0


def _load_fixture_bundle():
    params = build_cutter_preset("Standard", "Renforcée", fine_details=True)
    main, islands = load_polygons(str(FIXTURE), params)
    main, islands, _ = scale_shapes_to_max_dimension(main, islands, WIDTH_MM)
    islands = [i for i in islands if is_viable_cutter_shape(i, params) or i.area > 0]
    return main, islands, params


def test_no_comfort_geometry_functions():
    forbidden = (
        "_assemble_main_shell",
        "_loft_polygon_pair",
        "handle_top_chamfer",
        "handle_transition_chamfer",
    )
    source = inspect.getsource(ce)
    for name in forbidden:
        assert name not in source, f"fonction confort interdite présente : {name}"


def test_union_meshes_has_no_concat_fallback():
    source = inspect.getsource(union_meshes)
    assert "concatenate" not in source


def test_assemble_cutter_has_no_rib_concat_fallback():
    source = inspect.getsource(assemble_cutter)
    assert "parts.extend(ribs)" not in source


def test_baseline2_assembly_order_in_source():
    source = inspect.getsource(ce._assemble_baseline2_shell)
    assert "wall_plus_rib" in source
    assert "shell_plus_handle" in source
    assert "concatenate" not in source


def test_strict_assembly_merges_ribs_vs_concat_reference():
    """Union booléenne fusionne les nervures — moins de faces qu'une concat."""
    main, islands, params = _load_fixture_bundle()
    ribs, main_count, bridge_count, _ = build_ribs(main, params, islands)
    assert main_count >= 1
    assert len(ribs) == main_count + bridge_count

    wall, handle = _build_wall_and_handle(main, params)
    concat_ref = concatenate_meshes([wall, handle, *ribs])
    union_shell = _assemble_baseline2_shell(wall, ribs, handle)

    assert len(union_shell.faces) < len(concat_ref.faces)
    assert float(union_shell.volume) <= float(concat_ref.volume) + 1.0


def test_boolean_failure_raises_explicit_error(monkeypatch):
    main, islands, params = _load_fixture_bundle()
    wall, handle = _build_wall_and_handle(main, params)
    ribs, _, _, _ = build_ribs(main, params, islands)

    def _boom(*_args, **_kwargs):
        raise RuntimeError("boolean engine down")

    monkeypatch.setattr(trimesh.boolean, "union", _boom)
    with pytest.raises(MeshBooleanUnionError):
        _assemble_baseline2_shell(wall, ribs, handle)


def test_union_meshes_strict_rejects_disjoint():
    a = trimesh.creation.box(extents=[1, 1, 1])
    b = trimesh.creation.box(extents=[1, 1, 1])
    b.apply_translation([10, 0, 0])
    with pytest.raises(MeshBooleanUnionError):
        union_meshes_strict([a, b], operation="disjoint_test")
