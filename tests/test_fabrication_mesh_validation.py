"""Validation mesh fabrication — `_validate_fabrication_mesh` / `make_watertight`."""

from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np
import pytest
import trimesh

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def test_validate_fabrication_mesh_box_ok() -> None:
    from cutter_engine import _validate_fabrication_mesh, make_watertight

    mesh = trimesh.creation.box(extents=[10, 10, 10])
    _validate_fabrication_mesh(mesh, "test")
    out = make_watertight(mesh, require_watertight=True, context="test")
    assert out.is_volume and out.is_watertight


def test_validate_fabrication_mesh_empty_raises() -> None:
    from cutter_engine import _validate_fabrication_mesh

    empty = trimesh.Trimesh(
        vertices=np.zeros((0, 3)), faces=np.zeros((0, 3), dtype=int)
    )
    with pytest.raises(ValueError, match="vertices|faces|vide"):
        _validate_fabrication_mesh(empty, "test")


def test_validate_fabrication_mesh_watertight_non_volume_raises() -> None:
    from cutter_engine import _validate_fabrication_mesh

    fake = SimpleNamespace(
        vertices=np.array([[0.0, 0.0, 0.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]]),
        faces=np.array([[0, 1, 2]]),
        is_watertight=True,
        is_volume=False,
        is_empty=False,
        bounds=np.array([[0.0, 0.0, 0.0], [1.0, 1.0, 1.0]]),
    )
    with patch("core.mesh_union_cleanup.zero_area_face_count", return_value=0):
        with pytest.raises(ValueError, match="volumique"):
            _validate_fabrication_mesh(fake, "test")


def test_validate_fabrication_mesh_degenerate_faces_raises() -> None:
    from cutter_engine import _validate_fabrication_mesh

    mesh = trimesh.creation.box(extents=[5, 5, 5])
    with patch("core.mesh_union_cleanup.zero_area_face_count", return_value=3):
        with pytest.raises(ValueError, match="dégénérées"):
            _validate_fabrication_mesh(mesh, "test")


def test_make_watertight_already_ok_still_validated() -> None:
    """Le early-return watertight ne contourne plus le validateur."""
    from cutter_engine import make_watertight
    import cutter_engine as ce

    mesh = trimesh.creation.box(extents=[8, 8, 8])
    assert mesh.is_watertight
    calls: list[str] = []
    original = ce._validate_fabrication_mesh

    def _wrapped(m, context="fabrication"):
        calls.append(context)
        return original(m, context)

    ce._validate_fabrication_mesh = _wrapped  # type: ignore[assignment]
    try:
        make_watertight(mesh, require_watertight=True, context="fab-early")
        assert "fab-early" in calls
    finally:
        ce._validate_fabrication_mesh = original


def test_make_watertight_repair_exception_fabrication_raises() -> None:
    from cutter_engine import make_watertight

    class _Broken:
        is_watertight = False
        is_volume = False
        is_empty = False
        vertices = np.array(
            [[0.0, 0.0, 0.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]]
        )
        faces = np.array([[0, 1, 2], [0, 2, 3]])
        bounds = np.array([[0.0, 0.0, 0.0], [1.0, 1.0, 1.0]])

        def fix_normals(self):
            return None

        def merge_vertices(self):
            return None

        def update_faces(self, _faces):
            return None

        def remove_unreferenced_vertices(self):
            return None

        @property
        def nondegenerate_faces(self):
            return lambda: self.faces

    broken = _Broken()
    with patch("core.mesh_union_cleanup.zero_area_face_count", return_value=0):
        with patch("trimesh.repair.fill_holes", side_effect=RuntimeError("boom")):
            with pytest.raises(ValueError, match="Réparation mesh échouée"):
                make_watertight(broken, require_watertight=True, context="fab")


def test_make_watertight_repair_exception_preview_returns() -> None:
    from cutter_engine import make_watertight

    class _Broken:
        is_watertight = False
        is_volume = False
        is_empty = False
        vertices = np.array([[0.0, 0.0, 0.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]])
        faces = np.array([[0, 1, 2]])
        bounds = np.array([[0.0, 0.0, 0.0], [1.0, 1.0, 0.0]])

        def fix_normals(self):
            return None

        def merge_vertices(self):
            return None

        def update_faces(self, _faces):
            return None

        def remove_unreferenced_vertices(self):
            return None

        @property
        def nondegenerate_faces(self):
            return lambda: self.faces

    broken = _Broken()
    with patch("core.mesh_union_cleanup.zero_area_face_count", return_value=0):
        with patch("trimesh.repair.fill_holes", side_effect=RuntimeError("boom")):
            out = make_watertight(broken, require_watertight=False, context="preview")
            assert out is broken


def test_make_watertight_programming_error_propagates() -> None:
    from cutter_engine import make_watertight

    class _Broken:
        is_watertight = False
        is_volume = False
        is_empty = False
        vertices = np.array(
            [[0.0, 0.0, 0.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]]
        )
        faces = np.array([[0, 1, 2], [0, 2, 3]])
        bounds = np.array([[0.0, 0.0, 0.0], [1.0, 1.0, 1.0]])

        def fix_normals(self):
            return None

        def merge_vertices(self):
            return None

        def update_faces(self, _faces):
            return None

        def remove_unreferenced_vertices(self):
            return None

        @property
        def nondegenerate_faces(self):
            return lambda: self.faces

    broken = _Broken()
    with patch("core.mesh_union_cleanup.zero_area_face_count", return_value=0):
        with patch(
            "trimesh.repair.fill_holes", side_effect=AttributeError("repair-bug")
        ):
            with pytest.raises(AttributeError, match="repair-bug"):
                make_watertight(broken, require_watertight=True, context="fab")


def _mesh_second_fix_normals_raises() -> object:
    """1er + pre-fill_holes fix_normals OK ; post-fill_holes → ValueError."""

    class _Mesh:
        is_watertight = False
        is_volume = False
        is_empty = False
        vertices = np.array(
            [[0.0, 0.0, 0.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]]
        )
        faces = np.array([[0, 1, 2], [0, 2, 3]])
        bounds = np.array([[0.0, 0.0, 0.0], [1.0, 1.0, 1.0]])
        _fix_calls = 0

        def fix_normals(self):
            # Appels : (1) entrée make_watertight, (2) avant fill_holes, (3) après.
            self._fix_calls += 1
            if self._fix_calls >= 3:
                raise ValueError("normal-bug")

        def merge_vertices(self):
            return None

        def update_faces(self, _faces):
            return None

        def remove_unreferenced_vertices(self):
            return None

        @property
        def nondegenerate_faces(self):
            return lambda: self.faces

    return _Mesh()


def test_make_watertight_second_fix_normals_valueerror_propagates_fabrication() -> None:
    from cutter_engine import make_watertight

    mesh = _mesh_second_fix_normals_raises()
    with patch("core.mesh_union_cleanup.zero_area_face_count", return_value=0):
        with patch("trimesh.repair.fill_holes", return_value=None):
            with pytest.raises(ValueError, match="^normal-bug$") as excinfo:
                make_watertight(mesh, require_watertight=True, context="fab")
    assert "Réparation mesh échouée" not in str(excinfo.value)


def test_make_watertight_second_fix_normals_valueerror_propagates_preview() -> None:
    from cutter_engine import make_watertight

    mesh = _mesh_second_fix_normals_raises()
    with patch("core.mesh_union_cleanup.zero_area_face_count", return_value=0):
        with patch("trimesh.repair.fill_holes", return_value=None):
            with pytest.raises(ValueError, match="^normal-bug$") as excinfo:
                make_watertight(mesh, require_watertight=False, context="preview")
    assert "Réparation mesh échouée" not in str(excinfo.value)
