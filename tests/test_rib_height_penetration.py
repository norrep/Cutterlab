"""Preuves Z atomiques — pénétration nervure / paroi (lot Z).

Asserts physiques (pas une copie systématique de la formule production) :
- rib_z_bottom < rim_z_start
- rib_z_bottom >= cutting_top + RIB_CUTTING_ZONE_CLEARANCE_MM
- rib_z_top == rim_z_start + rim_height
- overlap volumique wall ∩ rib strictement > seuil physique

Tolérance volumique :
``MIN_PHYSICAL_OVERLAP_MM3 = 0.01`` — 100× le seuil production
``MIN_OVERLAP_VOLUME_MM3`` (1e-4 mm³) pour rejeter le bruit numérique.
"""

from __future__ import annotations

import math
import sys
from dataclasses import replace
from pathlib import Path

import pytest
import trimesh

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from core.mesh_boolean_union import BOOLEAN_ENGINE, MIN_OVERLAP_VOLUME_MM3
from cutter_engine import (
    HANDLE_Z_OVERLAP_MM,
    RIB_CUTTING_ZONE_CLEARANCE_MM,
    build_ribs,
    build_wall,
    cutting_zone_height,
    is_viable_cutter_shape,
    load_polygons,
    rib_height_bounds,
    rim_z_start,
    scale_shapes_to_max_dimension,
)
from presets import DEPTH_OPTIONS, SOLIDITY_OPTIONS, build_cutter_preset

FIXTURE = ROOT / "fixtures" / "test-star.svg"
WIDTH_MM = 80.0

# 100× le seuil booléen production — poussière numérique rejetée.
MIN_PHYSICAL_OVERLAP_MM3 = 100.0 * MIN_OVERLAP_VOLUME_MM3  # 0.01 mm³

DEPTH_SOLIDITY_PRESETS = [
    (depth, solidity) for depth in DEPTH_OPTIONS for solidity in SOLIDITY_OPTIONS
]

SAFE_EXTEND_BELOW_Z_CASES = (0.0, 0.29, HANDLE_Z_OVERLAP_MM, 3.0)

# Overlap : pénétration > HANDLE_Z (HEAD : wall_top coplanaire si penetrate==HANDLE_Z).
SAFE_EXTEND_BELOW_VOLUME_CASES = (1.0, 3.0, 5.0)


def _cutting_top(params) -> float:
    return float(params.base_height) + float(cutting_zone_height(params))


def _max_compatible_penetrate(params) -> float:
    """Plafond géométrique indépendant : rim − (cutting_top + clearance)."""
    return float(rim_z_start(params)) - _cutting_top(params) - RIB_CUTTING_ZONE_CLEARANCE_MM


def _load_bundle(depth: str, solidity: str, *, rib_extend_below: float | None = None):
    params = build_cutter_preset(depth, solidity, fine_details=True)
    params = replace(params, main_ribs_max=1)
    if rib_extend_below is not None:
        params = replace(params, rib_extend_below=float(rib_extend_below))
    main, islands = load_polygons(str(FIXTURE), params)
    main, islands, _ = scale_shapes_to_max_dimension(main, islands, WIDTH_MM)
    islands = [i for i in islands if is_viable_cutter_shape(i, params) or i.area > 0]
    return main, islands, params


def _wall_rib_intersection_volume_mm3(wall: trimesh.Trimesh, rib: trimesh.Trimesh) -> float:
    inter = wall.intersection(rib, engine=BOOLEAN_ENGINE)
    if inter is None or inter.is_empty:
        return 0.0
    if not inter.is_volume:
        return 0.0
    return float(inter.volume)


def _assert_z_physical(params) -> tuple[float, float, float]:
    z0, z1 = rib_height_bounds(params)
    rim0 = rim_z_start(params)
    cut_top = _cutting_top(params)
    assert z0 < rim0, f"rib_z_bottom={z0} doit être < rim_z_start={rim0}"
    assert z0 >= cut_top + RIB_CUTTING_ZONE_CLEARANCE_MM, (
        f"rib_z_bottom={z0} trop bas vs cutting_top={cut_top} "
        f"(clearance={RIB_CUTTING_ZONE_CLEARANCE_MM})"
    )
    assert z1 == pytest.approx(rim0 + params.rim_height)
    return z0, z1, z0 - cut_top


@pytest.mark.parametrize("depth,solidity", DEPTH_SOLIDITY_PRESETS)
def test_z_relations_all_depth_solidity_presets(depth: str, solidity: str):
    _, _, params = _load_bundle(depth, solidity)
    _assert_z_physical(params)


@pytest.mark.parametrize("extend_below", SAFE_EXTEND_BELOW_Z_CASES)
def test_z_relations_rib_extend_below_safe_edges(extend_below: float):
    _, _, params = _load_bundle("Standard", "Standard", rib_extend_below=extend_below)
    z0, _z1, margin = _assert_z_physical(params)
    if extend_below <= HANDLE_Z_OVERLAP_MM:
        assert z0 == pytest.approx(rim_z_start(params) - HANDLE_Z_OVERLAP_MM)
    assert margin >= RIB_CUTTING_ZONE_CLEARANCE_MM


def test_rib_extend_below_into_cutting_zone_raises_explicit():
    """rib_extend_below=10 (Standard×Standard) → ValueError, pas de clamp."""
    _, _, params = _load_bundle("Standard", "Standard", rib_extend_below=10.0)
    cut_top = _cutting_top(params)
    max_pen = _max_compatible_penetrate(params)
    with pytest.raises(ValueError, match="trop grand") as excinfo:
        rib_height_bounds(params)
    msg = str(excinfo.value)
    assert "rib_extend_below=10" in msg or "rib_extend_below=10.0" in msg
    assert f"pénétration maximale compatible={max_pen}" in msg
    assert "rib_z_bottom=" in msg
    assert f"cutting_top={cut_top}" in msg


def test_rib_extend_just_under_limit_accepted():
    _, _, params = _load_bundle("Standard", "Standard")
    max_pen = _max_compatible_penetrate(params)
    just_under = max_pen - 0.01
    assert just_under > HANDLE_Z_OVERLAP_MM
    params = replace(params, rib_extend_below=just_under)
    z0, _z1, margin = _assert_z_physical(params)
    assert margin >= RIB_CUTTING_ZONE_CLEARANCE_MM


def test_rib_extend_exact_max_compatible_accepted():
    """Limite max compatible : rim − cutting_top − clearance → acceptée, marge ≈ clearance."""
    _, _, params = _load_bundle("Standard", "Standard")
    max_pen = _max_compatible_penetrate(params)
    assert max_pen == pytest.approx(
        float(rim_z_start(params))
        - _cutting_top(params)
        - RIB_CUTTING_ZONE_CLEARANCE_MM
    )
    params = replace(params, rib_extend_below=max_pen)
    _z0, _z1, margin = _assert_z_physical(params)
    assert margin == pytest.approx(RIB_CUTTING_ZONE_CLEARANCE_MM)


def test_rib_extend_at_zero_margin_physical_limit_rejected():
    """z_bottom == cutting_top (marge nulle) → refusé (clearance positive)."""
    _, _, params = _load_bundle("Standard", "Standard")
    zero_margin_pen = float(rim_z_start(params)) - _cutting_top(params)
    params = replace(params, rib_extend_below=zero_margin_pen)
    with pytest.raises(ValueError, match="trop grand"):
        rib_height_bounds(params)


def test_rib_extend_just_over_limit_rejected():
    _, _, params = _load_bundle("Standard", "Standard")
    just_over = _max_compatible_penetrate(params) + 0.01
    params = replace(params, rib_extend_below=just_over)
    with pytest.raises(ValueError, match="trop grand"):
        rib_height_bounds(params)


@pytest.mark.parametrize(
    "bad",
    [float("nan"), float("inf"), float("-inf")],
    ids=["nan", "pos_inf", "neg_inf"],
)
def test_rib_extend_non_finite_rejected(bad: float):
    _, _, params = _load_bundle("Standard", "Standard", rib_extend_below=3.0)
    params = replace(params, rib_extend_below=bad)
    with pytest.raises(ValueError, match="non fini"):
        rib_height_bounds(params)


def test_rib_extend_negative_rejected():
    """Négatif : refusé explicitement (pas de remap silencieux vers HANDLE_Z)."""
    _, _, params = _load_bundle("Standard", "Standard", rib_extend_below=-1.0)
    with pytest.raises(ValueError, match="négatif"):
        rib_height_bounds(params)


@pytest.mark.parametrize("depth,solidity", DEPTH_SOLIDITY_PRESETS)
def test_wall_rib_volumetric_overlap_all_presets(depth: str, solidity: str):
    main, islands, params = _load_bundle(depth, solidity)
    wall = build_wall(main, params)
    ribs, main_count, _bridge, _msgs = build_ribs(main, params, islands)
    assert main_count >= 1 and ribs, "au moins une nervure principale requise"
    overlap = _wall_rib_intersection_volume_mm3(wall, ribs[0])
    assert overlap > MIN_PHYSICAL_OVERLAP_MM3, (
        f"overlap volumique wall∩rib={overlap:.6g} mm³ "
        f"(seuil physique {MIN_PHYSICAL_OVERLAP_MM3} mm³ ; "
        f"seuil production {MIN_OVERLAP_VOLUME_MM3} mm³) "
        f"depth={depth} solidity={solidity}"
    )


@pytest.mark.parametrize("extend_below", SAFE_EXTEND_BELOW_VOLUME_CASES)
def test_wall_rib_volumetric_overlap_extend_edges(extend_below: float):
    main, islands, params = _load_bundle(
        "Standard", "Standard", rib_extend_below=extend_below
    )
    wall = build_wall(main, params)
    ribs, main_count, _bridge, _msgs = build_ribs(main, params, islands)
    assert main_count >= 1 and ribs
    overlap = _wall_rib_intersection_volume_mm3(wall, ribs[0])
    assert overlap > MIN_PHYSICAL_OVERLAP_MM3, (
        f"overlap={overlap:.6g} mm³ pour rib_extend_below={extend_below}"
    )


def test_min_margin_and_min_overlap_report_helpers():
    """Agrège marges / overlaps — rapport lot Z (valeurs observées)."""
    margins: list[float] = []
    overlaps: list[float] = []
    for depth, solidity in DEPTH_SOLIDITY_PRESETS:
        main, islands, params = _load_bundle(depth, solidity)
        _z0, _z1, margin = _assert_z_physical(params)
        margins.append(margin)
        wall = build_wall(main, params)
        ribs, main_count, _, _ = build_ribs(main, params, islands)
        assert main_count >= 1 and ribs
        overlaps.append(_wall_rib_intersection_volume_mm3(wall, ribs[0]))
    assert min(margins) >= RIB_CUTTING_ZONE_CLEARANCE_MM
    assert min(overlaps) > MIN_PHYSICAL_OVERLAP_MM3
    # Faible × * avec extend=3 → marge 2.0 mm (blade 6, base 3, cut 1).
    assert min(margins) == pytest.approx(2.0)
    assert math.isfinite(min(overlaps))
