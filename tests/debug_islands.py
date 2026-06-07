"""Debug rapide : ilots visibles après concaténation."""
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from cutter_engine import generate_cutter, build_params_from_simple, load_polygons, scale_shapes_to_width

svg = ROOT / "input.svg"
cp = build_params_from_simple("Standard", "Standard", False)
main, islands = load_polygons(str(svg), cp)
main, islands, _ = scale_shapes_to_width(main, islands, 80.0)

mesh, info = generate_cutter(str(svg), cp, target_cutting_width_mm=80.0)
print("islands:", len(info.island_areas), info.messages[-1])
print("components:", len(mesh.split(only_watertight=False)))

for i, isl in enumerate(islands):
    pt = list(isl.exterior.coords)[0]
    mask = (np.abs(mesh.vertices[:, 0] - pt[0]) < 2) & (
        np.abs(mesh.vertices[:, 1] - pt[1]) < 2
    )
    print(f"  island {i}: verts near boundary = {mask.sum()}")
