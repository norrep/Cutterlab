"""
Vérification end-to-end : toutes les formes du SVG doivent exister dans le STL.
Lancer : python tests/verify_svg_islands.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import trimesh

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from cutter_engine import build_params_from_simple, generate_cutter, load_polygons, scale_shapes_to_width
from order_system import create_tool_order
from stamp_engine import STAMP_MODE_OUTLINE, build_params_from_simple as build_stamp, generate_stamp
from svg_utils import load_all_closed_polygons

SVG = ROOT / "input.svg"
WIDTH_CUTTER = 80.0
WIDTH_STAMP = 45.0


def _island_xy_after_flip(island) -> tuple[float, float]:
    """Coordonnées XY dans le STL après flip_for_printing (rotation X)."""
    return island.centroid.x, -island.centroid.y


def _mesh_has_geometry_near(mesh: trimesh.Trimesh, x: float, y: float, tol: float = 4.0) -> bool:
    v = mesh.vertices
    return bool(((np.abs(v[:, 0] - x) < tol) & (np.abs(v[:, 1] - y) < tol)).sum() > 0)


def _count_islands_in_mesh(mesh: trimesh.Trimesh, islands, tol: float = 4.0) -> tuple[int, list[str]]:
    found = 0
    details = []
    for i, isl in enumerate(islands):
        x, y = _island_xy_after_flip(isl)
        ok = _mesh_has_geometry_near(mesh, x, y, tol)
        details.append(
            f"  ilot {i}: @({x:.1f},{y:.1f}) -> {'OK' if ok else 'MANQUANT'}"
        )
        if ok:
            found += 1
    return found, details


def test_svg_load() -> None:
    polys = load_all_closed_polygons(str(SVG), 150)
    assert len(polys) == 6, f"SVG: attendu 6 formes, trouvé {len(polys)}"
    print(f"[OK] SVG: {len(polys)} formes fermées")


def test_cutter_engine() -> None:
    params = build_params_from_simple("Standard", "Standard", False)
    main, islands = load_polygons(str(SVG), params)
    main, islands, _ = scale_shapes_to_width(main, islands, WIDTH_CUTTER)
    assert len(islands) == 5

    mesh, info = generate_cutter(str(SVG), params, target_cutting_width_mm=WIDTH_CUTTER)
    found, details = _count_islands_in_mesh(mesh, islands)
    n_comp = len(mesh.split(only_watertight=False))
    print(f"[cutter] ilots info={len(info.island_areas)} composants={n_comp} détectés={found}/5")
    for line in details:
        print(line)
    assert found == 5, f"Cutter: {found}/5 ilots dans le STL"
    assert n_comp >= 6, f"Cutter: attendu >=6 composants, trouvé {n_comp}"
    print("[OK] cutter_engine")


def test_order_system_cutter() -> None:
    params = build_params_from_simple("Standard", "Standard", False)
    summary = create_tool_order(
        product_type="cutter",
        svg_bytes=SVG.read_bytes(),
        params=params,
        width_mm=WIDTH_CUTTER,
        fine_details=False,
        source_type="svg",
        file_name="input.svg",
        depth="Standard",
        solidity="Standard",
    )
    assert summary.shape_count == 6
    mesh = trimesh.load(str(summary.order_dir / "model.stl"))
    main, islands = load_polygons(str(SVG), params)
    main, islands, _ = scale_shapes_to_width(main, islands, WIDTH_CUTTER)
    found, _ = _count_islands_in_mesh(mesh, islands)
    assert found == 5, f"order_system: {found}/5 ilots dans STL"
    print(f"[OK] order_system cutter ({summary.order_dir.name})")


def test_stamp_outline() -> None:
    params = build_stamp(STAMP_MODE_OUTLINE, "Standard", "Standard", False)
    mesh, info = generate_stamp(str(SVG), params, target_imprint_width_mm=WIDTH_STAMP)
    polys = load_all_closed_polygons(str(SVG), params.samples)
    from stamp_engine import scale_svg_to_target_width

    polys, _ = scale_svg_to_target_width(polys, WIDTH_STAMP)
    found = 0
    for i, p in enumerate(polys[1:], 1):
        x, y = p.centroid.x, p.centroid.y
        m = (np.abs(mesh.vertices[:, 0] - x) < 3) & (np.abs(mesh.vertices[:, 1] - y) < 3)
        if m.sum() > 0:
            found += 1
    print(f"[stamp outline] features={info.feature_count} ilots dans STL={found}/5")
    assert info.feature_count == 6
    assert found == 5, f"Stamp: {found}/5 reliefs"
    print("[OK] stamp outline")


if __name__ == "__main__":
    print("=== Vérification input.svg ===\n")
    test_svg_load()
    test_cutter_engine()
    test_order_system_cutter()
    test_stamp_outline()
    print("\n=== TOUS LES TESTS PASSENT ===")
