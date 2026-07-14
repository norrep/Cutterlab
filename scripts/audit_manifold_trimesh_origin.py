#!/usr/bin/env python3
"""
Audit origine triangles colinéaires — frontière Manifold → Trimesh.

Usage:
  python scripts/audit_manifold_trimesh_origin.py
  python scripts/audit_manifold_trimesh_origin.py --fixture test-star
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import trimesh

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from core.artifacts_paths import artifacts_subdir

OUT = artifacts_subdir("manifold-trimesh-audit")
AREA_TOLS = [1e-12, 1e-10, 1e-8, 1e-6]


def _triangle_areas_f64(verts: np.ndarray, faces: np.ndarray) -> np.ndarray:
    v0 = verts[faces[:, 0]]
    v1 = verts[faces[:, 1]]
    v2 = verts[faces[:, 2]]
    cross = np.cross(v1 - v0, v2 - v0)
    return 0.5 * np.linalg.norm(cross, axis=1)


def _triangle_areas_f32(verts: np.ndarray, faces: np.ndarray) -> np.ndarray:
    v = verts.astype(np.float32)
    return _triangle_areas_f64(v, faces)


def _repeated_index_faces(faces: np.ndarray) -> np.ndarray:
    return np.where(
        (faces[:, 0] == faces[:, 1])
        | (faces[:, 1] == faces[:, 2])
        | (faces[:, 0] == faces[:, 2])
    )[0]


def _collinear_faces(verts: np.ndarray, faces: np.ndarray, *, area_eps: float = 1e-10) -> np.ndarray:
    areas = _triangle_areas_f64(verts, faces)
    return np.where(areas < area_eps)[0]


def _point_line_distance(p: np.ndarray, a: np.ndarray, b: np.ndarray) -> float:
    ab = b - a
    denom = float(np.dot(ab, ab))
    if denom < 1e-30:
        return float(np.linalg.norm(p - a))
    t = float(np.dot(p - a, ab) / denom)
    proj = a + t * ab
    return float(np.linalg.norm(p - proj))


def _edge_face_map(faces: np.ndarray) -> dict[tuple[int, int], list[int]]:
    em: dict[tuple[int, int], list[int]] = defaultdict(list)
    for fi, face in enumerate(faces):
        for a, b in ((face[0], face[1]), (face[1], face[2]), (face[0], face[2])):
            em[tuple(sorted((int(a), int(b))))].append(int(fi))
    return em


def _manifold_from_trimesh(mesh: trimesh.Trimesh, *, dtype=np.float32) -> Any:
    from manifold3d import Manifold, Mesh

    return Manifold(
        Mesh(
            vert_properties=np.array(mesh.vertices, dtype=dtype),
            tri_verts=np.array(mesh.faces, dtype=np.uint32),
        )
    )


def _analyze_mesh_arrays(
    verts: np.ndarray,
    faces: np.ndarray,
    *,
    label: str,
    source: str,
) -> dict[str, Any]:
    areas64 = _triangle_areas_f64(verts, faces)
    areas32 = _triangle_areas_f32(verts, faces)
    rep = _repeated_index_faces(faces)
    col64 = _collinear_faces(verts, faces, area_eps=1e-10)
    counts_by_tol = {str(t): int(np.sum(areas64 < t)) for t in AREA_TOLS}
    only_f32_zero = int(np.sum((areas64 >= 1e-10) & (areas32 < 1e-10)))
    return {
        "label": label,
        "source": source,
        "vertexCount": int(len(verts)),
        "faceCount": int(len(faces)),
        "vertexDtype": str(verts.dtype),
        "repeatedIndexFaces": int(len(rep)),
        "collinearFacesLt1e10": int(len(col64)),
        "countsByAreaTolerance": counts_by_tol,
        "becameZeroOnlyInFloat32": only_f32_zero,
        "sampleCollinearIndices": [int(i) for i in col64[:20]],
    }


def _manifold_native_report(manifold_obj: Any, *, label: str) -> dict[str, Any]:
    from manifold3d import Manifold

    status = str(manifold_obj.status())
    num_tri = int(manifold_obj.num_tri())
    num_vert = int(manifold_obj.num_vert())
    mesh32 = manifold_obj.to_mesh()
    mesh64 = manifold_obj.to_mesh64()
    rep32 = _analyze_mesh_arrays(
        np.asarray(mesh32.vert_properties),
        np.asarray(mesh32.tri_verts, dtype=np.int64),
        label=f"{label}_manifold_to_mesh_f32",
        source="manifold_native_to_mesh",
    )
    rep64 = _analyze_mesh_arrays(
        np.asarray(mesh64.vert_properties),
        np.asarray(mesh64.tri_verts, dtype=np.int64),
        label=f"{label}_manifold_to_mesh64_f64",
        source="manifold_native_to_mesh64",
    )
    return {
        "label": label,
        "manifoldStatus": status,
        "numTri": num_tri,
        "numVert": num_vert,
        "numEdge": int(manifold_obj.num_edge()),
        "genus": int(manifold_obj.genus()),
        "surfaceArea": float(manifold_obj.surface_area()),
        "volume": float(manifold_obj.volume()),
        "toMesh32": rep32,
        "toMesh64": rep64,
        "collinearInNative32": rep32["collinearFacesLt1e10"],
        "collinearInNative64": rep64["collinearFacesLt1e10"],
    }


def _trimesh_boolean_path(left: trimesh.Trimesh, right: trimesh.Trimesh) -> trimesh.Trimesh:
    return trimesh.boolean.union([left, right], engine="manifold", check_volume=False)


def _union_step_audit(
    left: trimesh.Trimesh,
    right: trimesh.Trimesh,
    *,
    operation: str,
) -> dict[str, Any]:
    from manifold3d import Manifold

    left_f32 = _manifold_from_trimesh(left, dtype=np.float32)
    right_f32 = _manifold_from_trimesh(right, dtype=np.float32)
    result_f32 = left_f32 + right_f32

    left_f64 = _manifold_from_trimesh(left, dtype=np.float64)
    right_f64 = _manifold_from_trimesh(right, dtype=np.float64)
    result_f64 = left_f64 + right_f64

    native32 = _manifold_native_report(result_f32, label=f"{operation}_native_f32_input")
    native64 = _manifold_native_report(result_f64, label=f"{operation}_native_f64_input")

    trimesh_path = _trimesh_boolean_path(left, right)
    trimesh_rep = _analyze_mesh_arrays(
        trimesh_path.vertices,
        trimesh_path.faces,
        label=f"{operation}_trimesh_boolean_path",
        source="trimesh.boolean.union(engine=manifold)",
    )

    # float32 quantization effect on operands only
    left_q = left.copy()
    left_q.vertices = left_q.vertices.astype(np.float32).astype(np.float64)
    right_q = right.copy()
    right_q.vertices = right_q.vertices.astype(np.float32).astype(np.float64)
    trimesh_q = _trimesh_boolean_path(left_q, right_q)
    trimesh_q_rep = _analyze_mesh_arrays(
        trimesh_q.vertices,
        trimesh_q.faces,
        label=f"{operation}_trimesh_with_f32_operands",
        source="operands_rounded_f32_then_union",
    )

    delta_collinear = trimesh_rep["collinearFacesLt1e10"] - native32["collinearInNative32"]
    origin = "manifold_native"
    if native32["collinearInNative32"] == 0 and trimesh_rep["collinearFacesLt1e10"] > 0:
        origin = "trimesh_conversion_or_path"
    elif native32["collinearInNative32"] > 0 and trimesh_rep["collinearFacesLt1e10"] >= native32["collinearInNative32"]:
        origin = "manifold_native_confirmed"
    if native32["collinearInNative32"] != native64["collinearInNative64"]:
        origin = "precision_dependent"

    return {
        "operation": operation,
        "collinearOriginVerdict": origin,
        "nativeF32Input": native32,
        "nativeF64Input": native64,
        "trimeshBooleanPath": trimesh_rep,
        "trimeshWithF32Operands": trimesh_q_rep,
        "deltaCollinearTrimeshMinusNative32": int(delta_collinear),
        "answer": (
            "Triangles nuls déjà présents dans Manifold natif"
            if native32["collinearInNative32"] > 0
            else "Triangles nuls absents dans Manifold natif — introduits après conversion"
        ),
    }


def _face_detail(mesh: trimesh.Trimesh, face_idx: int) -> dict[str, Any]:
    face = mesh.faces[face_idx]
    verts = mesh.vertices[face]
    areas64 = _triangle_areas_f64(mesh.vertices, mesh.faces)
    areas32 = _triangle_areas_f32(mesh.vertices, mesh.faces)
    v0, v1, v2 = verts[0], verts[1], verts[2]
    edges = [
        float(np.linalg.norm(v1 - v0)),
        float(np.linalg.norm(v2 - v1)),
        float(np.linalg.norm(v0 - v2)),
    ]
    dists = [
        _point_line_distance(v0, v1, v2),
        _point_line_distance(v1, v0, v2),
        _point_line_distance(v2, v0, v1),
    ]
    em = _edge_face_map(mesh.faces)
    neighbors: list[int] = []
    for a, b in ((face[0], face[1]), (face[1], face[2]), (face[0], face[2])):
        key = tuple(sorted((int(a), int(b))))
        neighbors.extend(fi for fi in em[key] if fi != face_idx)
    rep = _repeated_index_faces(mesh.faces)
    is_repeated = int(face_idx in rep)
    z_mean = float(np.mean(verts[:, 2]))
    seam = "junction_unknown"
    if abs(z_mean) < 0.05:
        seam = "base_z0"
    elif abs(z_mean - 11.7) < 0.2:
        seam = "blade_handle_junction"
    elif abs(z_mean - 17.0) < 0.2:
        seam = "top_cap"
    classification = "strictly_null_f64"
    if areas64[face_idx] >= 1e-10 and areas32[face_idx] < 1e-10:
        classification = "became_null_by_float32"
    elif areas64[face_idx] >= 1e-8:
        classification = "extremely_thin_non_null"
    return {
        "faceIndex": int(face_idx),
        "vertices": [[float(x) for x in row] for row in verts],
        "vertexIndices": [int(v) for v in face],
        "repeatedIndices": bool(is_repeated),
        "edgeLengthsMm": edges,
        "pointToLineDistancesMm": dists,
        "areaFloat64": float(areas64[face_idx]),
        "areaFloat32": float(areas32[face_idx]),
        "crossProductNorm": float(
            np.linalg.norm(np.cross(v1 - v0, v2 - v0))
        ),
        "zMean": z_mean,
        "seam": seam,
        "classification": classification,
        "neighborFaces": sorted(set(neighbors)),
        "neighborAreas": [float(areas64[n]) for n in sorted(set(neighbors))],
    }


def _export_debug_ply(mesh: trimesh.Trimesh, face_indices: list[int], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    highlight = set(face_indices)
    colors = []
    for fi in range(len(mesh.faces)):
        if fi in highlight:
            colors.append([255, 40, 40, 255])
        else:
            colors.append([180, 180, 180, 80])
    colored = mesh.copy()
    colored.visual.face_colors = np.asarray(colors, dtype=np.uint8)
    colored.export(str(path))


def _export_manifold_stl(manifold_obj: Any, path: Path, *, use64: bool = False) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    mesh_out = manifold_obj.to_mesh64() if use64 else manifold_obj.to_mesh()
    tm = trimesh.Trimesh(
        vertices=np.asarray(mesh_out.vert_properties),
        faces=np.asarray(mesh_out.tri_verts, dtype=np.int64),
        process=False,
    )
    path.write_bytes(tm.export(file_type="stl"))


def audit_fixture(fixture_id: str, svg_path: Path, width_mm: float) -> dict[str, Any]:
    from core.mesh_external_validation import analyze_external_mesh
    from core.mesh_union_cleanup import clean_boolean_union_mesh, zero_area_face_count
    from cutter_engine import (
        _build_wall_and_handle,
        apply_contour_fidelity_to_shapes,
        build_ribs,
        flip_for_printing,
        is_viable_cutter_shape,
        load_polygons,
        make_watertight,
        mesh_to_stl_bytes,
        scale_shapes_to_max_dimension,
    )
    from presets import build_cutter_preset

    out_dir = OUT / fixture_id
    params = build_cutter_preset("Standard", "Renforcée", fine_details=True)
    main, islands = load_polygons(str(svg_path), params)
    main, islands, _ = scale_shapes_to_max_dimension(main, islands, width_mm)
    islands = [i for i in islands if is_viable_cutter_shape(i, params) or i.area > 0]
    main, islands = apply_contour_fidelity_to_shapes(main, islands, params, "inside")
    wall, handle = _build_wall_and_handle(main, params)
    ribs, *_ = build_ribs(main, params, islands)

    shell = wall
    union_steps: list[dict[str, Any]] = []
    for index, rib in enumerate(ribs):
        step = _union_step_audit(shell, rib, operation=f"wall_plus_rib_{index}")
        union_steps.append(step)
        shell = _trimesh_boolean_path(shell, rib)
        _export_manifold_stl(
            _manifold_from_trimesh(shell, dtype=np.float32) + _manifold_from_trimesh(rib, dtype=np.float32),
            out_dir / f"native_after_rib_{index}.stl",
        )

    pre_handle = shell.copy()
    handle_step = _union_step_audit(shell, handle, operation="shell_plus_handle")
    union_steps.append(handle_step)
    shell_union = _trimesh_boolean_path(shell, handle)

    post_cleanup = clean_boolean_union_mesh(shell_union.copy())
    final = flip_for_printing(make_watertight(shell_union.copy()), params)

    areas_final = _triangle_areas_f64(final.vertices, final.faces)
    collinear_final = np.where(areas_final < 1e-10)[0].tolist()
    face_details = [_face_detail(final, int(fi)) for fi in collinear_final]

    _export_debug_ply(final, collinear_final, out_dir / "collinear_faces_debug.ply")
    neighbor_set = set()
    for fd in face_details:
        neighbor_set.update(fd["neighborFaces"])
    _export_debug_ply(final, collinear_final + sorted(neighbor_set), out_dir / "collinear_with_neighbors.ply")

    _export_manifold_stl(
        _manifold_from_trimesh(shell, dtype=np.float32) + _manifold_from_trimesh(handle, dtype=np.float32),
        out_dir / "native_shell_plus_handle_f32.stl",
    )
    _export_manifold_stl(
        _manifold_from_trimesh(shell, dtype=np.float32) + _manifold_from_trimesh(handle, dtype=np.float32),
        out_dir / "native_shell_plus_handle_f64.stl",
        use64=True,
    )
    (out_dir / "trimesh_union_path.stl").write_bytes(mesh_to_stl_bytes(shell_union))
    (out_dir / "final_production.stl").write_bytes(mesh_to_stl_bytes(final))

    ext = analyze_external_mesh(final)
    post_cleanup_rep = _analyze_mesh_arrays(
        post_cleanup.vertices,
        post_cleanup.faces,
        label="post_union_cleanup_only",
        source="clean_boolean_union_mesh_without_make_watertight",
    )
    union_only_rep = _analyze_mesh_arrays(
        shell_union.vertices,
        shell_union.faces,
        label="union_trimesh_path_only",
        source="before_make_watertight",
    )

    # Attribution cumulative
    cumulative = []
    for step in union_steps:
        cumulative.append(
            {
                "operation": step["operation"],
                "nativeCollinear32": step["nativeF32Input"]["collinearInNative32"],
                "trimeshCollinear": step["trimeshBooleanPath"]["collinearFacesLt1e10"],
                "verdict": step["collinearOriginVerdict"],
            }
        )

    first_native = next(
        (c for c in cumulative if c["nativeCollinear32"] > 0),
        None,
    )

    manufacturing = {
        "watertight": bool(final.is_watertight),
        "nonManifoldEdges": ext["external"]["nonManifoldEdges"],
        "boundaryEdges": ext["external"]["boundaryEdges"],
        "componentCount": ext["external"]["componentCount"],
        "bambuSlicingOk": None,
        "secondSlicerOk": None,
        "secondSlicerName": None,
        "note": "Validation slicer non exécutée localement — binaires introuvables",
    }

    numerical = {
        "zeroAreaFaces": zero_area_face_count(final),
        "status": "warning" if zero_area_face_count(final) > 0 else "ok",
        "collinearFacesFinal": len(collinear_final),
    }

    recommendation = _recommendation(cumulative, face_details, union_only_rep, post_cleanup_rep)

    return {
        "fixtureId": fixture_id,
        "svg": str(svg_path.relative_to(ROOT)) if svg_path.is_relative_to(ROOT) else str(svg_path),
        "widthMm": width_mm,
        "unionSteps": union_steps,
        "cumulativeCollinear": cumulative,
        "firstNativeCollinearStep": first_native,
        "unionPathOnly": union_only_rep,
        "postUnionCleanupOnly": post_cleanup_rep,
        "finalFaceDetails": face_details,
        "manufacturingValidation": manufacturing,
        "numericalQuality": numerical,
        "externalValidation": ext,
        "recommendation": recommendation,
        "exports": {
            "nativeShellPlusHandleF32": str((out_dir / "native_shell_plus_handle_f32.stl").relative_to(ROOT)),
            "nativeShellPlusHandleF64": str((out_dir / "native_shell_plus_handle_f64.stl").relative_to(ROOT)),
            "trimeshUnionPath": str((out_dir / "trimesh_union_path.stl").relative_to(ROOT)),
            "finalProduction": str((out_dir / "final_production.stl").relative_to(ROOT)),
            "collinearDebugPly": str((out_dir / "collinear_faces_debug.ply").relative_to(ROOT)),
            "collinearNeighborsPly": str((out_dir / "collinear_with_neighbors.ply").relative_to(ROOT)),
        },
    }


def _recommendation(
    cumulative: list[dict],
    face_details: list[dict],
    union_only: dict,
    post_cleanup: dict,
) -> dict[str, Any]:
    native_total = sum(c["nativeCollinear32"] for c in cumulative)
    cleanup_delta = post_cleanup["collinearFacesLt1e10"] - union_only["collinearFacesLt1e10"]
    f32_only = sum(1 for f in face_details if f["classification"] == "became_null_by_float32")
    repeated = sum(1 for f in face_details if f["repeatedIndices"])

    if native_total > 0 and cleanup_delta <= 0:
        option = "A"
        rationale = (
            "Les triangles colinéaires sont déjà présents dans Manifold natif (f32). "
            "Le mesh est manifold, watertight, sans boundary, et le cleanup post-union "
            "ne les introduit pas. Recommandation : accepter comme warning numérique "
            "tant que les slicers découpent correctement."
        )
        risk = (
            "Option B (adaptateur) risque de masquer un artefact réel du booléen. "
            "Option C (réparation seams) risque d'ouvrir un mesh actuellement fonctionnel."
        )
    elif f32_only > 0 or repeated > 0:
        option = "B"
        rationale = (
            "Une partie des triangles devient nulle par quantification float32 ou indices "
            "répétés lors de la conversion Trimesh. Corriger l'adaptateur (to_mesh64, "
            "float64 operands) avant toute retriangulation."
        )
        risk = "Risque faible si limité à l'adaptateur ; ne touche pas la géométrie booléenne."
    elif cleanup_delta < 0:
        option = "B"
        rationale = "Le cleanup post-union réduit les slivers — vérifier si l'adaptateur peut intégrer cette étape."
        risk = "Modifier make_watertight exclu par contrainte ; adapter uniquement le chemin d'export si nécessaire."
    else:
        option = "C"
        rationale = (
            "Triangles présents dans Manifold et impact topologique démontré. "
            "Réparation seams seulement si slicers échouent."
        )
        risk = "Risque élevé de casser watertight/boundary — mesh actuellement fonctionnel."

    return {
        "option": option,
        "rationale": rationale,
        "risk": risk,
        "nativeCollinearAcrossUnions": native_total,
        "cleanupCollinearDelta": cleanup_delta,
        "becameNullOnlyInFloat32": f32_only,
        "repeatedIndexFaces": repeated,
    }


def _detect_slicers() -> list[dict[str, str]]:
    candidates = [
        ("BambuStudio", Path(r"C:\Program Files\Bambu Studio\bambu-studio.exe")),
        ("BambuStudio", Path(rf"{Path.home()}/AppData/Local/Programs/BambuStudio/bambu-studio.exe")),
        ("OrcaSlicer", Path(rf"{Path.home()}/AppData/Local/Programs/OrcaSlicer/orca-slicer.exe")),
        ("PrusaSlicer", Path(r"C:\Program Files\Prusa3D\PrusaSlicer\prusa-slicer.exe")),
        ("Cura", Path(r"C:\Program Files\UltiMaker Cura 5.8\Cura.exe")),
    ]
    found = []
    for name, path in candidates:
        if path.is_file():
            found.append({"name": name, "path": str(path)})
    return found


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit origine triangles colinéaires Manifold/Trimesh")
    parser.add_argument("--fixture", default="test-star")
    args = parser.parse_args()

    fixtures = {
        "test-star": (ROOT / "fixtures" / "test-star.svg", 80.0),
        "test-heart": (ROOT / "fixtures" / "baseline-b3" / "test-heart.svg", 70.0),
    }
    if args.fixture not in fixtures:
        print(f"Fixture inconnue: {args.fixture}")
        return 1

    svg, width = fixtures[args.fixture]
    report = audit_fixture(args.fixture, svg, width)
    slicers = _detect_slicers()
    report["slicerAvailability"] = slicers
    if slicers:
        report["manufacturingValidation"]["note"] = (
            f"Slicers détectés: {', '.join(s['name'] for s in slicers)} — validation manuelle requise"
        )

    OUT.mkdir(parents=True, exist_ok=True)
    report_path = OUT / f"{args.fixture}-audit-report.json"
    report_path.write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    print("=== RÉSUMÉ AUDIT MANIFOLD → TRIMESH ===")
    print(f"Fixture: {args.fixture}")
    print(f"Rapport: {report_path}")
    print("\nProgression colinéaire par union:")
    for row in report["cumulativeCollinear"]:
        print(
            f"  {row['operation']}: native32={row['nativeCollinear32']} "
            f"trimesh={row['trimeshCollinear']} ({row['verdict']})"
        )
    print(f"\nPremière apparition native: {report['firstNativeCollinearStep']}")
    print(f"Triangles finaux: {report['numericalQuality']['zeroAreaFaces']}")
    print(f"Recommandation: Option {report['recommendation']['option']}")
    print(f"Slicers détectés: {slicers or 'aucun'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
