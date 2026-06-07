"""Diagnostic détaillé positions ilots vs composants mesh."""
import sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from cutter_engine import (
    assemble_cutter, build_cutter_parts, build_island_parts, build_ribs,
    build_params_from_simple, load_polygons, scale_shapes_to_width,
    flip_for_printing, concatenate_meshes,
)
import trimesh

svg = str(ROOT / "input.svg")
cp = build_params_from_simple("Standard", "Standard", False)
main, islands = load_polygons(svg, cp)
main, islands, _ = scale_shapes_to_width(main, islands, 80.0)

print("=== Centroides ilots SVG (mm) ===")
for i, isl in enumerate(islands):
    c = isl.centroid
    print(f"  {i}: ({c.x:.2f}, {c.y:.2f}) area={isl.area:.2f}")

parts = []
parts.extend(build_cutter_parts(main, cp))
for isl in islands:
    ip = build_island_parts(isl, cp)
    print(f"island parts: {len(ip)}, vol={[round(p.volume,1) for p in ip]}")
    parts.extend(ip)
ribs, *_ = build_ribs(main, cp, islands)
parts.extend(ribs)

# Avant flip
model = concatenate_meshes(parts)
print("\n=== Avant flip : composants ===")
for i, p in enumerate(model.split(only_watertight=False)):
    c = p.centroid
    print(f"  comp {i}: vol={p.volume:.0f} centroid=({c[0]:.1f},{c[1]:.1f},{c[2]:.1f})")

# Centroides ilots vs nearest component avant flip
print("\n=== Distance ilot -> composant le plus proche (avant flip) ===")
comps = model.split(only_watertight=False)
for i, isl in enumerate(islands):
    ic = np.array([isl.centroid.x, isl.centroid.y, 0])
    best_d, best_j = 1e9, -1
    for j, p in enumerate(comps):
        pc = p.centroid
        d = np.linalg.norm(ic[:2] - pc[:2])
        if d < best_d:
            best_d, best_j = d, j
    print(f"  ilot {i} -> comp {best_j} dist={best_d:.2f} mm vol={comps[best_j].volume:.0f}")

model2 = flip_for_printing(model.copy(), cp)
print("\n=== Après flip ===")
comps2 = model2.split(only_watertight=False)
for i, isl in enumerate(islands):
    ic = np.array([isl.centroid.x, isl.centroid.y])
    best_d, best_j = 1e9, -1
    for j, p in enumerate(comps2):
        pc = p.centroid
        d = np.linalg.norm(ic - pc[:2])
        if d < best_d:
            best_d, best_j = d, j
    print(f"  ilot {i} -> comp {best_j} dist={best_d:.2f} mm")
