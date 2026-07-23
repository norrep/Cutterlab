"""Intégration wall du heal — heal unique, reunify, réparation.

Lot :
- `_try_reunify_ring_fragments`
- `make_ring`
- `build_wall`
- `_build_wall_and_handle`

Hors lot : multipart, assembly, ribs, gate fabrication, lot Z.
"""

from __future__ import annotations

import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

import numpy as np
import pytest
from shapely.geometry import MultiPolygon, Polygon, box

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def _near_fragmented_ring_multipolygon():
    """Deux fragments d'anneau proches — reunify nominale via buffer."""
    a = box(0, 0, 10, 10).difference(box(2, 2, 8, 8))
    b = box(10.2, 0, 20.2, 10).difference(box(12.2, 2, 18.2, 8))
    mp = MultiPolygon([a, b])
    assert mp.geom_type == "MultiPolygon" and len(mp.geoms) == 2
    return mp


def _distant_fragmented_ring_multipolygon():
    a = box(0, 0, 10, 10).difference(box(2, 2, 8, 8))
    b = box(20, 0, 30, 10).difference(box(22, 2, 28, 8))
    mp = MultiPolygon([a, b])
    assert mp.geom_type == "MultiPolygon" and len(mp.geoms) == 2
    return mp


def _non_volume_wall():
    class _NonVolumeWall:
        is_empty = False
        faces = np.array([[0, 1, 2], [0, 2, 3]])
        is_volume = False

        def merge_vertices(self):
            return None

        def update_faces(self, _faces):
            return None

        def remove_unreferenced_vertices(self):
            return None

        @property
        def nondegenerate_faces(self):
            return lambda: self.faces

    return _NonVolumeWall()


# ---------------------------------------------------------------------------
# Heal unique partagé
# ---------------------------------------------------------------------------


def test_make_ring_applies_exactly_one_heal() -> None:
    from cutter_engine import _heal_silhouette, make_ring

    outer = box(0, 0, 50, 50)
    with patch(
        "cutter_engine._heal_silhouette", wraps=_heal_silhouette
    ) as mock_heal:
        make_ring(outer, 1.2)
    assert mock_heal.call_count == 1


def test_build_wall_applies_exactly_one_heal() -> None:
    from cutter_engine import CutterParams, _heal_silhouette, build_wall

    outer = box(0, 0, 50, 50)
    params = CutterParams()
    with patch(
        "cutter_engine._heal_silhouette", wraps=_heal_silhouette
    ) as mock_heal:
        build_wall(outer, params)
    assert mock_heal.call_count == 1


def test_build_wall_and_handle_applies_exactly_one_heal_total() -> None:
    from cutter_engine import (
        CutterParams,
        _build_wall_and_handle,
        _heal_silhouette,
    )

    outer = box(0, 0, 50, 50)
    params = CutterParams()
    with patch(
        "cutter_engine._heal_silhouette", wraps=_heal_silhouette
    ) as mock_heal:
        _build_wall_and_handle(outer, params)
    assert mock_heal.call_count == 1


def test_wall_and_handle_share_same_healed_geometry() -> None:
    from cutter_engine import CutterParams, _build_wall_and_handle, _heal_silhouette

    outer = box(0, 0, 50, 50)
    params = CutterParams()
    captured: dict = {}

    real_heal = _heal_silhouette

    def _counting_heal(geom, blade):
        result = real_heal(geom, blade)
        captured["healed"] = result[0]
        return result

    real_make_ring = None
    real_build_handle = None

    import cutter_engine as ce

    real_make_ring = ce.make_ring
    real_build_handle = ce.build_handle

    def _capture_make_ring(outer_arg, wall_thickness, *, _healed=None):
        captured["make_ring_outer"] = outer_arg
        captured["make_ring_healed"] = _healed
        return real_make_ring(outer_arg, wall_thickness, _healed=_healed)

    def _capture_build_handle(outer_arg, params_arg, blade_thickness=None):
        captured["handle_outer"] = outer_arg
        return real_build_handle(outer_arg, params_arg, blade_thickness)

    with patch("cutter_engine._heal_silhouette", side_effect=_counting_heal):
        with patch("cutter_engine.make_ring", side_effect=_capture_make_ring):
            with patch("cutter_engine.build_handle", side_effect=_capture_build_handle):
                _build_wall_and_handle(outer, params)

    healed = captured["healed"]
    assert captured["make_ring_healed"] is healed
    assert captured["make_ring_outer"] is healed
    assert captured["handle_outer"] is healed


# ---------------------------------------------------------------------------
# Géométrie invalide → heal reçoit make_valid(geom)
# ---------------------------------------------------------------------------


def test_make_ring_heals_make_valid_geometry_not_invalid_outer() -> None:
    from cutter_engine import make_ring
    from shapely.geometry import Polygon
    from shapely.validation import make_valid

    # Bowtie auto-intersectant → is_valid False
    invalid = Polygon([(0, 0), (10, 10), (10, 0), (0, 10), (0, 0)])
    assert invalid.is_valid is False
    corrected = make_valid(invalid)
    assert not corrected.is_empty

    received: list = []

    def _fake_heal(geom, blade_thickness):
        received.append(geom)
        return geom, ["ok"]

    with patch("cutter_engine._heal_silhouette", side_effect=_fake_heal):
        make_ring(invalid, 1.2)

    assert len(received) == 1
    assert received[0].equals(corrected)
    assert received[0] is not invalid


# ---------------------------------------------------------------------------
# Reunify — GEOS / programmation / topologie
# ---------------------------------------------------------------------------


def test_reunify_ring_geos_raises_heal_error() -> None:
    from cutter_engine import SilhouetteHealError, _try_reunify_ring_fragments
    from shapely.errors import GEOSException

    ring = _distant_fragmented_ring_multipolygon()
    with patch.object(type(ring), "buffer", side_effect=GEOSException("reunify boom")):
        with pytest.raises(SilhouetteHealError) as excinfo:
            _try_reunify_ring_fragments(ring, heal_mm=1.0)
    assert excinfo.value.code == "ring_reunify_failed"
    assert isinstance(excinfo.value.__cause__, GEOSException)


def test_reunify_ring_value_error_propagates() -> None:
    from cutter_engine import _try_reunify_ring_fragments

    ring = _distant_fragmented_ring_multipolygon()
    with patch.object(
        type(ring), "buffer", side_effect=ValueError("ring-contract-bug")
    ):
        with pytest.raises(ValueError, match="ring-contract-bug"):
            _try_reunify_ring_fragments(ring, heal_mm=1.0)


def test_reunify_ring_type_error_propagates() -> None:
    from cutter_engine import _try_reunify_ring_fragments

    ring = _distant_fragmented_ring_multipolygon()
    with patch.object(
        type(ring), "buffer", side_effect=TypeError("ring-type-bug")
    ):
        with pytest.raises(TypeError, match="ring-type-bug"):
            _try_reunify_ring_fragments(ring, heal_mm=1.0)


def test_reunify_ring_nominal_joins_near_fragments() -> None:
    from cutter_engine import _try_reunify_ring_fragments

    ring = _near_fragmented_ring_multipolygon()
    joined = _try_reunify_ring_fragments(ring, heal_mm=1.0)
    assert not joined.is_empty
    assert joined.is_valid
    # Réduction de composants attendue (objectif reunify)
    if joined.geom_type == "Polygon":
        assert len(joined.interiors) >= 1
    else:
        assert joined.geom_type == "MultiPolygon"
        assert len(joined.geoms) <= len(ring.geoms)


def test_reunify_ring_hole_loss_rejected() -> None:
    from cutter_engine import SilhouetteHealError, _try_reunify_ring_fragments

    ring = _near_fragmented_ring_multipolygon()
    solid = box(0, 0, 20, 10)
    first = MagicMock()
    first.buffer.return_value = solid

    with patch.object(type(ring), "buffer", return_value=first):
        with pytest.raises(SilhouetteHealError) as excinfo:
            _try_reunify_ring_fragments(ring, heal_mm=1.0)
    assert excinfo.value.code == "ring_reunify_topology_rejected"


def test_reunify_ring_extra_hole_rejected() -> None:
    from cutter_engine import SilhouetteHealError, _try_reunify_ring_fragments

    ring = _near_fragmented_ring_multipolygon()
    parasite = Polygon(
        [(0, 0), (30, 0), (30, 20), (0, 20), (0, 0)],
        [
            [(2, 2), (8, 2), (8, 8), (2, 8), (2, 2)],
            [(12, 2), (18, 2), (18, 8), (12, 8), (12, 2)],
            [(22, 2), (28, 2), (28, 8), (22, 8), (22, 2)],
        ],
    )
    assert parasite.is_valid
    assert len(parasite.interiors) == 3
    first = MagicMock()
    first.buffer.return_value = parasite

    with patch.object(type(ring), "buffer", return_value=first):
        with pytest.raises(SilhouetteHealError) as excinfo:
            _try_reunify_ring_fragments(ring, heal_mm=1.0)
    assert excinfo.value.code == "ring_reunify_topology_rejected"


def test_reunify_ring_empty_rejected() -> None:
    from cutter_engine import SilhouetteHealError, _try_reunify_ring_fragments

    ring = _near_fragmented_ring_multipolygon()
    first = MagicMock()
    first.buffer.return_value = Polygon()

    with patch.object(type(ring), "buffer", return_value=first):
        with pytest.raises(SilhouetteHealError) as excinfo:
            _try_reunify_ring_fragments(ring, heal_mm=1.0)
    assert excinfo.value.code == "ring_reunify_topology_rejected"


def test_reunify_ring_excessive_area_growth_rejected() -> None:
    from cutter_engine import SilhouetteHealError, _try_reunify_ring_fragments

    ring = _near_fragmented_ring_multipolygon()
    huge = box(-100, -100, 200, 200)
    assert huge.area > ring.area * 1.5
    first = MagicMock()
    first.buffer.return_value = huge

    with patch.object(type(ring), "buffer", return_value=first):
        with pytest.raises(SilhouetteHealError) as excinfo:
            _try_reunify_ring_fragments(ring, heal_mm=1.0)
    assert excinfo.value.code == "ring_reunify_topology_rejected"
    assert "ratio=" in str(excinfo.value)


def test_reunify_ring_area_collapse_rejected() -> None:
    from cutter_engine import SilhouetteHealError, _try_reunify_ring_fragments

    ring = _near_fragmented_ring_multipolygon()
    tiny = box(0, 0, 1, 1)
    assert tiny.is_valid
    assert len(tiny.interiors) == 0
    assert tiny.area < ring.area * 0.5
    first = MagicMock()
    first.buffer.return_value = tiny

    with patch.object(type(ring), "buffer", return_value=first):
        with pytest.raises(SilhouetteHealError) as excinfo:
            _try_reunify_ring_fragments(ring, heal_mm=1.0)
    assert excinfo.value.code == "ring_reunify_topology_rejected"
    assert "effondrement d'aire" in str(excinfo.value)
    assert "ratio=" in str(excinfo.value)


def test_reunify_invalid_candidate_repaired_and_accepted() -> None:
    """Candidat invalide → make_valid → accepté si invariants OK."""
    from cutter_engine import _try_reunify_ring_fragments

    ring = _near_fragmented_ring_multipolygon()
    invalid_raw = Polygon([(0, 0), (10, 10), (10, 0), (0, 10), (0, 0)])
    assert not invalid_raw.is_valid
    # Géométrie réparée conforme (même topologie que reunify nominale)
    conforming = _try_reunify_ring_fragments(ring, heal_mm=1.0)
    assert conforming.is_valid

    first = MagicMock()
    first.buffer.return_value = invalid_raw

    with patch.object(type(ring), "buffer", return_value=first):
        with patch("shapely.validation.make_valid", return_value=conforming):
            out = _try_reunify_ring_fragments(ring, heal_mm=1.0)
    assert out.equals(conforming)


def test_reunify_invalid_candidate_repaired_but_divergent_rejected() -> None:
    """Candidat invalide → make_valid → rejeté si invariants topologiques échouent."""
    from cutter_engine import SilhouetteHealError, _try_reunify_ring_fragments

    ring = _near_fragmented_ring_multipolygon()
    invalid_raw = Polygon([(0, 0), (10, 10), (10, 0), (0, 10), (0, 0)])
    assert not invalid_raw.is_valid
    divergent = box(0, 0, 20, 10)  # solide : trous perdus
    first = MagicMock()
    first.buffer.return_value = invalid_raw

    with patch.object(type(ring), "buffer", return_value=first):
        with patch("shapely.validation.make_valid", return_value=divergent):
            with pytest.raises(SilhouetteHealError) as excinfo:
                _try_reunify_ring_fragments(ring, heal_mm=1.0)
    assert excinfo.value.code == "ring_reunify_topology_rejected"


# ---------------------------------------------------------------------------
# Catch wall limité à fill_holes
# ---------------------------------------------------------------------------


def test_build_wall_fill_holes_runtime_error_contextualized() -> None:
    from cutter_engine import CutterParams, build_wall

    outer = box(0, 0, 50, 50)
    params = CutterParams()
    with patch("cutter_engine.extrude_shape", return_value=_non_volume_wall()):
        with patch("trimesh.repair.fix_normals", return_value=None):
            with patch(
                "trimesh.repair.fill_holes",
                side_effect=RuntimeError("fill boom"),
            ):
                with pytest.raises(ValueError, match="Réparation de paroi échouée"):
                    build_wall(outer, params)


def test_build_wall_fill_holes_value_error_contextualized() -> None:
    from cutter_engine import CutterParams, build_wall

    outer = box(0, 0, 50, 50)
    params = CutterParams()
    with patch("cutter_engine.extrude_shape", return_value=_non_volume_wall()):
        with patch("trimesh.repair.fix_normals", return_value=None):
            with patch(
                "trimesh.repair.fill_holes",
                side_effect=ValueError("fill-value"),
            ):
                with pytest.raises(ValueError, match="Réparation de paroi échouée"):
                    build_wall(outer, params)


def test_build_wall_fix_normals_value_error_propagates() -> None:
    from cutter_engine import CutterParams, build_wall

    outer = box(0, 0, 50, 50)
    params = CutterParams()
    with patch("cutter_engine.extrude_shape", return_value=_non_volume_wall()):
        with patch(
            "trimesh.repair.fix_normals",
            side_effect=ValueError("normal-bug"),
        ):
            with pytest.raises(ValueError, match="normal-bug") as excinfo:
                build_wall(outer, params)
    assert "Réparation de paroi échouée" not in str(excinfo.value)


def test_build_wall_fix_normals_attribute_error_propagates() -> None:
    from cutter_engine import CutterParams, build_wall

    outer = box(0, 0, 50, 50)
    params = CutterParams()
    with patch("cutter_engine.extrude_shape", return_value=_non_volume_wall()):
        with patch(
            "trimesh.repair.fix_normals",
            side_effect=AttributeError("normal-attr"),
        ):
            with pytest.raises(AttributeError, match="normal-attr"):
                build_wall(outer, params)


def test_build_wall_fix_normals_type_error_propagates() -> None:
    from cutter_engine import CutterParams, build_wall

    outer = box(0, 0, 50, 50)
    params = CutterParams()
    with patch("cutter_engine.extrude_shape", return_value=_non_volume_wall()):
        with patch(
            "trimesh.repair.fix_normals",
            side_effect=TypeError("normal-type"),
        ):
            with pytest.raises(TypeError, match="normal-type"):
                build_wall(outer, params)


def test_build_wall_fill_holes_attribute_error_propagates() -> None:
    from cutter_engine import CutterParams, build_wall

    outer = box(0, 0, 50, 50)
    params = CutterParams()
    with patch("cutter_engine.extrude_shape", return_value=_non_volume_wall()):
        with patch("trimesh.repair.fix_normals", return_value=None):
            with patch(
                "trimesh.repair.fill_holes",
                side_effect=AttributeError("wall-bug"),
            ):
                with pytest.raises(AttributeError, match="wall-bug"):
                    build_wall(outer, params)
