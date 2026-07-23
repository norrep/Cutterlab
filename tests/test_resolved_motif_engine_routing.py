"""Routage explicite motif résolu → moteur 3D — cardinalité, dispatch, fabrication.

Couvre le contrat ``resolved_motif`` bout en bout, en isolation (sans Atelier /
raster / topology_decision, déjà couverts ailleurs) :

    resolved motif list[Polygon]
      -> resolve_cutter_geometry_from_motif
      -> mode single | multipart (explicite)
      -> single: assemblage historique (Polygon)
      -> multipart: assemble_multipart_peer_cutter (toutes les lames)
      -> validation fabrication (_validate_fabrication_mesh via make_watertight)
      -> STL / GLB (même mesh source)

Hors lot (déjà testé ailleurs) : `_clean_polygon_parts`, canonicalisation,
comptage ribs multipart (voir `test_multipart_mesh_core.py`) ; Atelier /
raster / topology_decision (voir `test_multipart_structure.py`).
"""

from __future__ import annotations

import sys
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pytest
from shapely.geometry import Polygon, box

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def _params():
    from cutter_engine import CutterParams

    return CutterParams()


def _two_rects() -> list[Polygon]:
    return [box(0, 0, 40, 50), box(55, 0, 95, 50)]


def _three_rects() -> list[Polygon]:
    return [box(0, 0, 30, 45), box(40, 0, 70, 45), box(80, 0, 110, 45)]


def _rect_with_hole(ox: float = 0.0) -> Polygon:
    outer = box(ox, 0, ox + 50, 50)
    hole = box(ox + 15, 15, ox + 35, 35)
    return outer.difference(hole)


def _write_svg(tmp_path: Path, path_ds: list[str]) -> Path:
    body = "".join(f'<path d="{d}" />' for d in path_ds)
    svg = f'<svg xmlns="http://www.w3.org/2000/svg">{body}</svg>'
    svg_path = tmp_path / "motif.svg"
    svg_path.write_text(svg, encoding="utf-8")
    return svg_path


def _rect_d(x0: float, y0: float, x1: float, y1: float) -> str:
    return f"M {x0},{y0} L {x1},{y0} L {x1},{y1} L {x0},{y1} Z"


# ---------------------------------------------------------------------------
# 1) 1 Polygon -> mode single
# ---------------------------------------------------------------------------


def test_single_polygon_resolves_to_single_mode() -> None:
    from core.contour_fabrication import resolve_cutter_geometry_from_motif

    poly = box(0, 0, 40, 50)
    resolved = resolve_cutter_geometry_from_motif([poly])

    assert resolved.mode == "single"
    assert resolved.semantics == "resolved_motif"
    assert resolved.main.geom_type == "Polygon"
    assert resolved.main.equals(poly)
    assert resolved.functional_islands == []


def test_single_polygon_routes_to_historical_assembly_not_multipart() -> None:
    """single -> assemble_cutter suit la branche historique, jamais le cœur multipart."""
    import cutter_engine as ce
    from core.contour_fabrication import resolve_cutter_geometry_from_motif

    resolved = resolve_cutter_geometry_from_motif([box(0, 0, 40, 50)])
    assert resolved.main.geom_type == "Polygon"

    with patch.object(ce, "assemble_multipart_peer_cutter") as mocked, patch.object(
        ce, "build_ribs", return_value=([], 0, 0, [])
    ):
        mesh, main_count, bridge_count, messages = ce.assemble_cutter(
            resolved.main, resolved.functional_islands, _params()
        )
    mocked.assert_not_called()
    assert mesh.is_watertight and mesh.is_volume


# ---------------------------------------------------------------------------
# 2) 2 Polygons -> mode multipart
# ---------------------------------------------------------------------------


def test_two_polygons_resolve_to_multipart_mode() -> None:
    from core.contour_fabrication import resolve_cutter_geometry_from_motif

    parts = _two_rects()
    resolved = resolve_cutter_geometry_from_motif(parts)

    assert resolved.mode == "multipart"
    assert resolved.main.geom_type == "MultiPolygon"
    assert len(resolved.main.geoms) == 2
    assert resolved.functional_islands == []


def test_two_polygons_route_to_multipart_core() -> None:
    """multipart -> assemble_cutter délègue explicitement à assemble_multipart_peer_cutter."""
    import cutter_engine as ce
    from core.contour_fabrication import resolve_cutter_geometry_from_motif

    resolved = resolve_cutter_geometry_from_motif(_two_rects())
    assert resolved.main.geom_type == "MultiPolygon"

    with patch.object(
        ce, "assemble_multipart_peer_cutter", wraps=ce.assemble_multipart_peer_cutter
    ) as mocked, patch.object(ce, "build_ribs", return_value=([], 0, 0, [])):
        mesh, ribs_n, bridges, messages = ce.assemble_cutter(
            resolved.main, resolved.functional_islands, _params()
        )
    mocked.assert_called_once()
    called_parts = mocked.call_args[0][0]
    assert len(called_parts) == 2  # toutes les lames, aucune omise
    assert mesh.is_watertight and mesh.is_volume


# ---------------------------------------------------------------------------
# 3) 3 Polygons -> pas de perte de cardinalité
# ---------------------------------------------------------------------------


def test_three_polygons_preserve_cardinality_and_order() -> None:
    from core.contour_fabrication import resolve_cutter_geometry_from_motif

    parts = _three_rects()
    resolved = resolve_cutter_geometry_from_motif(parts)

    assert resolved.mode == "multipart"
    geoms = list(resolved.main.geoms)
    assert len(geoms) == 3
    for original, resolved_part in zip(parts, geoms):
        assert resolved_part.equals(original)


# ---------------------------------------------------------------------------
# 4) 2 composants, chacun avec un trou
# ---------------------------------------------------------------------------


def test_two_holed_components_preserve_holes_through_routing() -> None:
    from core.contour_fabrication import resolve_cutter_geometry_from_motif

    parts = [_rect_with_hole(0.0), _rect_with_hole(70.0)]
    resolved = resolve_cutter_geometry_from_motif(parts)

    assert resolved.mode == "multipart"
    geoms = list(resolved.main.geoms)
    assert len(geoms) == 2
    for geom in geoms:
        assert len(geom.interiors) == 1


def test_two_holed_components_reach_multipart_core_mesh() -> None:
    from cutter_engine import assemble_cutter, assemble_multipart_peer_cutter
    from core.contour_fabrication import resolve_cutter_geometry_from_motif

    parts = [_rect_with_hole(0.0), _rect_with_hole(70.0)]
    resolved = resolve_cutter_geometry_from_motif(parts)

    with patch("cutter_engine.build_ribs", return_value=([], 0, 0, [])):
        mesh, ribs_n, bridges, messages = assemble_cutter(
            resolved.main, resolved.functional_islands, _params()
        )
    assert mesh.is_watertight and mesh.is_volume
    assert len(mesh.split(only_watertight=False)) == 1
    assert any("multipart_peers: 2" in m for m in messages)


# ---------------------------------------------------------------------------
# 5) Ordre inversé -> mesh canonique identique (canonicalisation multipart)
# ---------------------------------------------------------------------------


def test_reversed_order_gives_canonically_identical_mesh() -> None:
    from cutter_engine import assemble_cutter, make_watertight
    from core.contour_fabrication import resolve_cutter_geometry_from_motif

    parts = _three_rects()
    resolved_fwd = resolve_cutter_geometry_from_motif(parts)
    resolved_rev = resolve_cutter_geometry_from_motif(list(reversed(parts)))

    with patch("cutter_engine.build_ribs", return_value=([], 0, 0, [])):
        mesh_fwd, *_ = assemble_cutter(
            resolved_fwd.main, resolved_fwd.functional_islands, _params()
        )
        mesh_rev, *_ = assemble_cutter(
            resolved_rev.main, resolved_rev.functional_islands, _params()
        )
    mesh_fwd = make_watertight(mesh_fwd)
    mesh_rev = make_watertight(mesh_rev)

    assert mesh_fwd.faces.shape == mesh_rev.faces.shape
    assert abs(float(mesh_fwd.volume) - float(mesh_rev.volume)) <= 1e-6
    np.testing.assert_allclose(mesh_fwd.vertices, mesh_rev.vertices, atol=1e-6)
    np.testing.assert_array_equal(mesh_fwd.faces, mesh_rev.faces)


# ---------------------------------------------------------------------------
# 6) Composant invalide -> erreur indexée
# ---------------------------------------------------------------------------


def test_invalid_component_none_raises_indexed_error() -> None:
    from core.contour_fabrication import resolve_cutter_geometry_from_motif

    with pytest.raises(ValueError, match=r"Motif polygon\[1\].*None"):
        resolve_cutter_geometry_from_motif([box(0, 0, 10, 10), None])


def test_invalid_component_empty_raises_indexed_error() -> None:
    from core.contour_fabrication import resolve_cutter_geometry_from_motif

    with pytest.raises(ValueError, match=r"Motif polygon\[0\].*vide"):
        resolve_cutter_geometry_from_motif([Polygon(), box(0, 0, 10, 10)])


def test_invalid_component_repaired_multipolygon_raises_indexed_error() -> None:
    """Une entrée motif qui se répare en MultiPolygon est refusée (pas d'éclatement)."""
    from shapely.geometry import MultiPolygon
    from core.contour_fabrication import resolve_cutter_geometry_from_motif

    bowtie = Polygon([(0, 0), (10, 10), (10, 0), (0, 10), (0, 0)])
    forced = MultiPolygon([box(0, 0, 5, 5), box(10, 10, 15, 15)])
    with patch("shapely.validation.make_valid", return_value=forced):
        with pytest.raises(ValueError, match=r"Motif polygon\[1\].*MultiPolygon"):
            resolve_cutter_geometry_from_motif([box(0, 0, 20, 20), bowtie])


# ---------------------------------------------------------------------------
# 7) Pas de max(area) / sélection du 1er composant pour resolved_motif
# ---------------------------------------------------------------------------


def test_no_max_area_selection_both_components_kept() -> None:
    """Un petit composant en 1ère position ne doit pas être supplanté par le plus grand."""
    from core.contour_fabrication import resolve_cutter_geometry_from_motif

    small_first = box(0, 0, 10, 10)
    large_second = box(20, 0, 120, 100)
    resolved = resolve_cutter_geometry_from_motif([small_first, large_second])

    assert resolved.mode == "multipart"
    geoms = list(resolved.main.geoms)
    assert len(geoms) == 2
    # Les deux composants sont préservés — pas de collapse vers le plus grand seul.
    assert geoms[0].equals(small_first)
    assert geoms[1].equals(large_second)
    assert not resolved.main.equals(large_second)


def test_no_first_component_selection_order_independent_of_area() -> None:
    """L'ordre d'entrée pilote la cardinalité, jamais l'aire ni la position."""
    from core.contour_fabrication import resolve_cutter_geometry_from_motif

    large_first = box(0, 0, 100, 100)
    small_second = box(150, 0, 160, 10)
    resolved = resolve_cutter_geometry_from_motif([large_first, small_second])

    geoms = list(resolved.main.geoms)
    assert len(geoms) == 2
    assert geoms[0].equals(large_first)
    assert geoms[1].equals(small_second)
    # Le petit composant n'est jamais éliminé silencieusement.
    assert any(g.equals(small_second) for g in geoms)


# ---------------------------------------------------------------------------
# 8) Erreur du cœur multipart -> propagation
# ---------------------------------------------------------------------------


def test_multipart_core_error_propagates_through_assemble_cutter() -> None:
    import cutter_engine as ce

    class _MarkerError(RuntimeError):
        pass

    def _boom(*_a, **_k):
        raise _MarkerError("multipart core boom")

    from shapely.geometry import MultiPolygon

    multi = MultiPolygon(_two_rects())

    with patch.object(ce, "assemble_multipart_peer_cutter", side_effect=_boom):
        with pytest.raises(_MarkerError, match="multipart core boom"):
            ce.assemble_cutter(multi, [], _params())


def test_multipart_core_boolean_union_error_propagates() -> None:
    from core.mesh_boolean_union import MeshBooleanDiagnostic, MeshBooleanUnionError
    from cutter_engine import _assemble_multipart_base_and_blades

    params = _params()
    diag = MeshBooleanDiagnostic(
        operation="multipart_base_plus_blade",
        left_label="shared_base_or_shell",
        right_label="blade",
        engine="manifold",
        left_faces=1,
        right_faces=1,
        result_faces=None,
        left_volume=1.0,
        right_volume=1.0,
        result_volume=None,
        left_components=1,
        right_components=1,
        result_components=None,
        bbox_overlap=False,
        overlap_volume_mm3=0.0,
    )

    def _boom(*_a, **_k):
        raise MeshBooleanUnionError("overlap mock", diag)

    with patch("cutter_engine.union_two_meshes_strict", side_effect=_boom):
        with pytest.raises(MeshBooleanUnionError):
            _assemble_multipart_base_and_blades(_two_rects(), params)


# ---------------------------------------------------------------------------
# 9) Validation fabrication appelée sur le mesh final
# ---------------------------------------------------------------------------


def test_fabrication_validation_called_on_final_multipart_mesh() -> None:
    import cutter_engine as ce

    with patch.object(
        ce, "_validate_fabrication_mesh", wraps=ce._validate_fabrication_mesh
    ) as mocked:
        with patch("cutter_engine.build_ribs", return_value=([], 0, 0, [])):
            mesh, *_ = ce.assemble_multipart_peer_cutter(_two_rects(), _params())

    mocked.assert_called()
    assert mesh.is_watertight and mesh.is_volume


def test_fabrication_validation_rejects_degenerate_final_mesh() -> None:
    """La validation fabrication reste fatale — pas de best-effort silencieux."""
    import cutter_engine as ce

    with patch("core.mesh_union_cleanup.zero_area_face_count", return_value=3):
        with pytest.raises(ValueError, match="dégénérées"):
            ce._validate_fabrication_mesh(
                __import__("trimesh").creation.box(extents=[5, 5, 5]),
                "multipart-fabrication-test",
            )


# ---------------------------------------------------------------------------
# 10) STL et GLB dérivés du même mesh multipart
# ---------------------------------------------------------------------------


def test_stl_and_glb_share_same_multipart_mesh() -> None:
    from cutter_engine import assemble_multipart_peer_cutter, mesh_to_stl_bytes
    from preview_asset import build_production_mesh_static_preview_asset

    with patch("cutter_engine.build_ribs", return_value=([], 0, 0, [])):
        mesh, *_ = assemble_multipart_peer_cutter(_two_rects(), _params())

    stl_bytes = mesh_to_stl_bytes(mesh)
    assert len(stl_bytes) > 0

    preview_result = build_production_mesh_static_preview_asset(
        mesh,
        (0.0, 0.0, 0.0),
        fixture_id="test-multipart-stl-glb",
        model_url="/preview/sessions/test/model.glb",
        tool_type="cutter",
    )

    # GLB preview = même topologie que le mesh source STL (translation uniquement).
    assert preview_result.preview_mesh.faces.shape == mesh.faces.shape
    assert abs(float(preview_result.preview_mesh.volume) - float(mesh.volume)) <= 1e-6
    assert len(preview_result.glb_bytes) > 100

    import trimesh

    reloaded_stl = trimesh.load(
        trimesh.util.wrap_as_stream(stl_bytes), file_type="stl"
    )
    assert len(reloaded_stl.faces) == len(mesh.faces)


# ---------------------------------------------------------------------------
# 11) Motif en attente / vide -> aucun appel moteur
# ---------------------------------------------------------------------------


def test_empty_motif_list_raises_before_any_engine_call() -> None:
    import cutter_engine as ce
    from core.contour_fabrication import resolve_cutter_geometry_from_motif

    with patch.object(ce, "assemble_cutter") as mocked_assemble, patch.object(
        ce, "assemble_multipart_peer_cutter"
    ) as mocked_multipart:
        with pytest.raises(ValueError, match="Aucun contour fermé"):
            resolve_cutter_geometry_from_motif([])

    mocked_assemble.assert_not_called()
    mocked_multipart.assert_not_called()


def test_svg_with_no_closed_contours_never_reaches_assemble(tmp_path: Path) -> None:
    """SVG sans contour fermé (motif en attente / vide) -> generate_cutter refuse avant assemblage."""
    import cutter_engine as ce

    empty_svg = tmp_path / "empty_motif.svg"
    empty_svg.write_text(
        '<svg xmlns="http://www.w3.org/2000/svg"></svg>', encoding="utf-8"
    )

    with patch.object(ce, "assemble_cutter") as mocked:
        with pytest.raises(ValueError, match="Aucun contour fermé"):
            ce.generate_cutter(
                str(empty_svg),
                _params(),
                target_max_dimension_mm=80.0,
                geometry_semantics="resolved_motif",
            )
    mocked.assert_not_called()


# ---------------------------------------------------------------------------
# 12) Branche legacy toujours séparée de resolved_motif
# ---------------------------------------------------------------------------


def test_legacy_svg_semantics_kept_separate_from_resolved_motif() -> None:
    from core.contour_fabrication import (
        load_legacy_cutter_geometry,
        resolve_cutter_geometry_from_motif,
        resolve_cutter_geometry_from_polygons,
    )

    parts = _two_rects()

    legacy = load_legacy_cutter_geometry(parts)
    assert legacy.semantics == "legacy_svg"
    assert legacy.mode == "single"
    assert legacy.main.geom_type == "Polygon"
    assert legacy.main.equals(parts[0])
    assert len(legacy.functional_islands) == 1
    assert legacy.functional_islands[0].equals(parts[1])

    motif = resolve_cutter_geometry_from_motif(parts)
    assert motif.semantics == "resolved_motif"
    assert motif.mode == "multipart"
    assert motif.main.geom_type == "MultiPolygon"

    # Même entrée, dispatch explicite -> résultats radicalement différents.
    assert (
        resolve_cutter_geometry_from_polygons(parts, geometry_semantics="legacy_svg").main.geom_type
        == "Polygon"
    )
    assert (
        resolve_cutter_geometry_from_polygons(
            parts, geometry_semantics="resolved_motif"
        ).main.geom_type
        == "MultiPolygon"
    )

    with pytest.raises(ValueError, match="geometry_semantics inconnu"):
        resolve_cutter_geometry_from_polygons(parts, geometry_semantics="bogus")  # type: ignore[arg-type]


def test_load_polygons_default_stays_legacy_and_protects_direct_callers(
    tmp_path: Path,
) -> None:
    """Défaut ``load_polygons`` = legacy_svg — ne casse pas les appels directs existants."""
    from cutter_engine import load_polygons

    svg_path = _write_svg(
        tmp_path, [_rect_d(0, 0, 40, 50), _rect_d(60, 0, 70, 10)]
    )
    main, islands = load_polygons(str(svg_path), _params())
    assert main.geom_type == "Polygon"
    assert len(islands) == 1


# ---------------------------------------------------------------------------
# Bonus — fuite de sémantique sur load_scaled_polygons_from_bytes (svg_utils)
# ---------------------------------------------------------------------------


def test_load_scaled_polygons_from_bytes_resolved_motif_uses_full_multipart_extent() -> (
    None
):
    """
    Sans ``geometry_semantics`` explicite, l'échelle d'affichage était calculée
    sur le seul 1er path (legacy) — silencieux et faux pour un motif multipart.
    """
    from svg_utils import load_scaled_polygons_from_bytes

    svg_bytes = (
        '<svg xmlns="http://www.w3.org/2000/svg">'
        f'<path d="{_rect_d(0, 0, 10, 10)}" />'
        f'<path d="{_rect_d(200, 0, 210, 10)}" />'
        "</svg>"
    ).encode("utf-8")

    legacy_scaled = load_scaled_polygons_from_bytes(svg_bytes, 100.0, "cutter")
    motif_scaled = load_scaled_polygons_from_bytes(
        svg_bytes, 100.0, "cutter", geometry_semantics="resolved_motif"
    )

    def _combined_width(polys) -> float:
        xs = [x for p in polys for x in p.exterior.xy[0]]
        return max(xs) - min(xs)

    legacy_width = _combined_width(legacy_scaled)
    motif_width = _combined_width(motif_scaled)

    # resolved_motif : l'étendue globale (2 lames) tient dans ~max_dimension_mm.
    assert motif_width <= 100.0 * 1.05
    # legacy (1er path seul comme référence d'échelle) : sur-échelonne largement.
    assert legacy_width > 100.0 * 1.5


def test_load_scaled_polygons_from_bytes_legacy_default_unchanged_for_single_shape(
) -> None:
    """Pas de régression : SVG à 1 seule forme -> même résultat legacy vs resolved_motif."""
    from svg_utils import load_scaled_polygons_from_bytes

    svg_bytes = (
        '<svg xmlns="http://www.w3.org/2000/svg">'
        f'<path d="{_rect_d(0, 0, 40, 60)}" />'
        "</svg>"
    ).encode("utf-8")

    legacy_scaled = load_scaled_polygons_from_bytes(svg_bytes, 90.0, "cutter")
    motif_scaled = load_scaled_polygons_from_bytes(
        svg_bytes, 90.0, "cutter", geometry_semantics="resolved_motif"
    )
    assert len(legacy_scaled) == 1
    assert len(motif_scaled) == 1
    assert legacy_scaled[0].equals(motif_scaled[0])
