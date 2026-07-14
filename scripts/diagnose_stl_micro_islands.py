#!/usr/bin/env python3
"""Diagnostic micro-îlots STL — avant export, bytes STL, après reload."""

from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np
import trimesh

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from core.mesh_external_validation import analyze_external_mesh
from core.mesh_parity import load_stl_mesh, mesh_body_count
from core.mesh_surface_quality import analyze_degenerate_faces
from cutter_engine import mesh_to_stl_bytes
from order_system import generate_preview_tool
from presets import build_cutter_preset

from core.artifacts_paths import artifacts_subdir

OUT = artifacts_subdir("stl-micro-islands-diagnostic")


def _edge_stats(mesh: trimesh.Trimesh) -> dict:
    from collections import Counter

    if mesh.is_empty or len(mesh.faces) == 0:
        return {
            "uniqueEdges": 0,
            "boundaryEdges": 0,
            "manifoldEdges": 0,
            "nonManifoldEdges": 0,
        }

    edges: list[tuple[int, int]] = []
    for face in mesh.faces:
        for i in range(3):
            edges.append(tuple(sorted((int(face[i]), int(face[(i + 1) % 3])))))
    counter = Counter(edges)
    counts = np.asarray(list(counter.values()), dtype=int)
    return {
        "uniqueEdges": int(len(counter)),
        "boundaryEdges": int(np.sum(counts == 1)),
        "manifoldEdges": int(np.sum(counts == 2)),
        "nonManifoldEdges": int(np.sum(counts > 2)),
    }


def _mesh_report(mesh: trimesh.Trimesh, *, label: str) -> dict:
    parts = mesh.split(only_watertight=False)
    components = []
    for idx, part in enumerate(parts):
        components.append(
            {
                "index": idx,
                "faceCount": int(len(part.faces)),
                "vertexCount": int(len(part.vertices)),
                "areaMm2": float(part.area),
                "volumeMm3": float(part.volume) if part.is_volume else None,
                "watertight": bool(part.is_watertight),
                "bounds": [[float(v) for v in row] for row in part.bounds],
                "centroid": [float(v) for v in part.centroid],
            }
        )
    degenerate = analyze_degenerate_faces(mesh)
    external = analyze_external_mesh(mesh)
    return {
        "label": label,
        "vertexCount": int(len(mesh.vertices)),
        "faceCount": int(len(mesh.faces)),
        "bodyCountRaw": len(parts),
        "bodyCountSignificant": mesh_body_count(mesh),
        "watertight": bool(mesh.is_watertight),
        "isVolume": bool(mesh.is_volume),
        "volumeMm3": float(mesh.volume) if mesh.is_volume else None,
        "surfaceAreaMm2": float(mesh.area),
        "edgeStats": _edge_stats(mesh),
        "degenerate": degenerate,
        "components": components,
        "externalValidation": external,
    }


def _export_components(mesh: trimesh.Trimesh, out_dir: Path, prefix: str) -> list[dict]:
    out_dir.mkdir(parents=True, exist_ok=True)
    parts = mesh.split(only_watertight=False)
    exported = []
    for idx, part in enumerate(parts):
        path = out_dir / f"{prefix}_component_{idx:02d}.stl"
        part.export(str(path))
        exported.append(
            {
                "path": str(path.relative_to(ROOT)),
                "faceCount": int(len(part.faces)),
                "areaMm2": float(part.area),
                "bounds": [[float(v) for v in row] for row in part.bounds],
            }
        )
    return exported


def _stl_triangle_count(stl_bytes: bytes) -> int:
    if len(stl_bytes) < 84:
        return 0
    if stl_bytes[:5].lower() == b"solid":
        return -1
    return int(np.frombuffer(stl_bytes[80:84], dtype=np.uint32)[0])


def _locate_source_faces(production: trimesh.Trimesh, island: trimesh.Trimesh) -> dict:
    """Cherche si les triangles de l'îlot existent déjà dans summary.mesh."""
    prod_faces = np.sort(production.faces, axis=1)
    island_faces = np.sort(island.faces, axis=1)
    prod_set = {tuple(row) for row in prod_faces}
    island_set = {tuple(row) for row in island_faces}
    exact_vertex_match = len(island_set & prod_set)

    prod_centroids = production.triangles_center
    island_centroids = island.triangles_center
    matches = 0
    for centroid in island_centroids:
        dists = np.linalg.norm(prod_centroids - centroid, axis=1)
        if np.min(dists) < 1e-3:
            matches += 1

    return {
        "exactFaceIndexMatches": exact_vertex_match,
        "centroidMatchesWithin1um": int(matches),
        "islandFaceCount": int(len(island.faces)),
    }


def main() -> int:
    svg = ROOT / "fixtures" / "test-star.svg"
    params = build_cutter_preset("Standard", "Renforcée", fine_details=True)
    summary = generate_preview_tool(
        product_type="cutter",
        svg_bytes=svg.read_bytes(),
        params=params,
        width_mm=80.0,
        fine_details=True,
        source_type="svg",
        file_name=svg.name,
        depth="Standard",
        solidity="Renforcée",
        contour_fidelity="inside",
        workshop_fast=True,
    )
    production = summary.mesh
    stl_bytes = mesh_to_stl_bytes(production)
    reloaded = load_stl_mesh(stl_bytes)

    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "production.stl").write_bytes(stl_bytes)

    before = _mesh_report(production, label="summary.mesh")
    after = _mesh_report(reloaded, label="stl_reloaded")
    stl_triangles = _stl_triangle_count(stl_bytes)

    parts = reloaded.split(only_watertight=False)
    micro_islands = [p for p in parts if p.area <= 1e-6]
    main_part = max(parts, key=lambda p: len(p.faces))

    island_exports = []
    island_analysis = []
    for idx, island in enumerate(micro_islands):
        path = OUT / f"micro_island_{idx}.stl"
        island.export(str(path))
        island_exports.append(str(path.relative_to(ROOT)))
        island_analysis.append(
            {
                "index": idx,
                "exportPath": str(path.relative_to(ROOT)),
                "faceCount": int(len(island.faces)),
                "areaMm2": float(island.area),
                "volumeMm3": float(island.volume) if island.is_volume else None,
                "bounds": [[float(v) for v in row] for row in island.bounds],
                "centroid": [float(v) for v in island.centroid],
                "vertices": [[float(v) for v in row] for row in island.vertices],
                "faces": island.faces.tolist(),
                "sourceFaceLookup": _locate_source_faces(production, island),
            }
        )

    z_levels = Counter()
    for island in micro_islands:
        z = round(float(np.mean(island.vertices[:, 2])), 4)
        z_levels[z] += 1

    report = {
        "stlBytesTriangleCount": stl_triangles,
        "beforeExport": before,
        "afterReload": after,
        "delta": {
            "vertexCount": after["vertexCount"] - before["vertexCount"],
            "faceCount": after["faceCount"] - before["faceCount"],
            "bodyCountRaw": after["bodyCountRaw"] - before["bodyCountRaw"],
            "surfaceAreaMm2": after["surfaceAreaMm2"] - before["surfaceAreaMm2"],
        },
        "microIslandCount": len(micro_islands),
        "mainPartFaceCount": int(len(main_part.faces)),
        "microIslands": island_analysis,
        "microIslandZLevels": dict(z_levels),
        "componentExports": _export_components(reloaded, OUT / "reloaded_components", "reloaded"),
        "diagnosis": {},
    }

    if before["bodyCountRaw"] == 1 and after["bodyCountRaw"] > 1:
        report["diagnosis"]["splitOnReload"] = True
    if before["degenerate"]["degenerateFaceCount"] == 0 and after["degenerate"]["degenerateFaceCount"] > 0:
        report["diagnosis"]["degenerateIntroducedOnReload"] = True
    if stl_triangles == before["faceCount"]:
        report["diagnosis"]["stlTriangleCountMatchesSource"] = True

    report_path = OUT / "diagnostic-report.json"
    report_path.write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    print(json.dumps(report, indent=2, ensure_ascii=False))
    print(f"\nRapport: {report_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
