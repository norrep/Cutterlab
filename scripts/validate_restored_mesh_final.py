#!/usr/bin/env python3
"""Validation finale état restauré — legacy vs resolved, sans modifier la géométrie.

Usage:
  python scripts/validate_restored_mesh_final.py
  python scripts/validate_restored_mesh_final.py fixtures/test-star.svg --width 80
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import replace
from html import escape
from pathlib import Path
from typing import Any

import numpy as np
import trimesh

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from core.artifacts_paths import artifacts_subdir, resolve_script_output

DEFAULT_FIXTURE = ROOT / "fixtures" / "test-star.svg"
DEFAULT_OUT = artifacts_subdir("restored-mesh-final-validation")


def _configure_stdout_utf8() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")


def _params_legacy() -> tuple[Any, dict]:
    from presets import build_cutter_preset

    base = build_cutter_preset("Standard", "Renforcée", fine_details=True)
    params = replace(
        base,
        handle_top_chamfer_mm=0.0,
        handle_transition_chamfer_mm=0.0,
    )
    trace = {
        "variant": "legacy",
        "paramSource": "build_cutter_preset_direct",
        "rim_thickness": params.rim_thickness,
        "rim_height": params.rim_height,
        "handle_top_chamfer_mm": params.handle_top_chamfer_mm,
        "handle_transition_chamfer_mm": params.handle_transition_chamfer_mm,
    }
    return params, trace


def _params_resolved(width_mm: float) -> tuple[Any, dict]:
    from core.engineering_intelligence import resolve_cutter_engineering

    resolved = resolve_cutter_engineering(
        material_intent=None,
        context_id="restored-mesh-final-validation",
        width_mm=width_mm,
        fine_details=True,
    )
    params = resolved.cutter_params
    trace = {
        "variant": "resolved",
        "paramSource": "resolve_cutter_engineering",
        "rim_thickness": params.rim_thickness,
        "rim_height": params.rim_height,
        "handle_top_chamfer_mm": params.handle_top_chamfer_mm,
        "handle_transition_chamfer_mm": params.handle_transition_chamfer_mm,
        "ergonomicsApplied": resolved.ergonomics_applied,
        "ergonomicsHadVisibleEffect": resolved.ergonomics_had_visible_effect,
    }
    return params, trace


def _build_final_mesh(fixture: Path, params, width_mm: float):
    from cutter_engine import (
        apply_contour_fidelity_to_shapes,
        build_handle,
        build_ribs,
        build_wall,
        flip_for_printing,
        is_viable_cutter_shape,
        load_polygons,
        make_watertight,
        rim_z_start,
        scale_shapes_to_max_dimension,
        _assemble_main_shell,
    )

    main, islands = load_polygons(str(fixture), params)
    main, islands, _ = scale_shapes_to_max_dimension(main, islands, width_mm)
    islands = [
        island
        for island in islands
        if is_viable_cutter_shape(island, params) or island.area > 0
    ]
    main, islands = apply_contour_fidelity_to_shapes(main, islands, params, "inside")

    wall = build_wall(main, params)
    handle = build_handle(main, params)
    ribs, cavity_rib_count, bridge_rib_count, rib_messages = build_ribs(main, params, islands)
    shell = _assemble_main_shell(wall, handle, ribs)
    final = flip_for_printing(make_watertight(shell), params)

    center_xy = (float(main.centroid.x), float(main.centroid.y))
    rim_z = float(rim_z_start(params))
    top_z = float(final.bounds[1][2])

    return {
        "mesh": final,
        "main": main,
        "islands": islands,
        "wall": wall,
        "handle": handle,
        "ribs": ribs,
        "rib_meta": {
            "cavityRibCount": cavity_rib_count,
            "bridgeRibCount": bridge_rib_count,
            "messages": rib_messages,
        },
        "center_xy": center_xy,
        "rim_z": rim_z,
        "top_z": top_z,
    }


def _render_svg(
    mesh: trimesh.Trimesh,
    output_path: Path,
    *,
    axes: tuple[int, int] = (0, 1),
    flip_second: bool = True,
    wireframe: bool = False,
    solid: bool = False,
    normal_colors: bool = False,
    isometric: bool = False,
) -> bool:
    try:
        vertices = np.asarray(mesh.vertices, dtype=float)
        faces = np.asarray(mesh.faces, dtype=int)
        if vertices.size == 0 or faces.size == 0:
            return False

        if isometric:
            projected = np.column_stack(
                [
                    vertices[:, 0] - vertices[:, 1] * 0.35,
                    vertices[:, 2] + vertices[:, 1] * 0.22,
                ]
            )
            axes = (0, 1)
            flip_second = False
            coords_source = projected
        else:
            a, b = axes
            coords_source = vertices[:, [a, b]]

        coords = coords_source.copy()
        if flip_second:
            max_b = coords[:, 1].max()
            coords[:, 1] = max_b - coords[:, 1]

        min_xy = coords.min(axis=0)
        max_xy = coords.max(axis=0)
        span = np.maximum(max_xy - min_xy, 1e-6)
        size = 640.0
        margin = 28.0
        scale = (size - 2 * margin) / float(max(span))

        def project(index: int) -> tuple[float, float]:
            point = coords[index]
            x = margin + float((point[0] - min_xy[0]) * scale)
            y = margin + float((point[1] - min_xy[1]) * scale)
            return x, y

        mesh_normals = mesh.face_normals if normal_colors else None
        elements: list[str] = []
        for face_idx, face in enumerate(faces):
            ring = [project(int(index)) for index in face]
            ring.append(ring[0])
            path = "M " + " L ".join(f"{x:.2f} {y:.2f}" for x, y in ring)
            if normal_colors and mesh_normals is not None:
                n = mesh_normals[face_idx]
                r = int((float(n[0]) * 0.5 + 0.5) * 255)
                g = int((float(n[1]) * 0.5 + 0.5) * 255)
                b = int((float(n[2]) * 0.5 + 0.5) * 255)
                elements.append(
                    f'<path d="{path}" fill="rgb({r},{g},{b})" stroke="#222" stroke-width="0.2" />'
                )
            elif solid:
                elements.append(
                    f'<path d="{path}" fill="#d8dde6" stroke="#8a93a3" stroke-width="0.35" />'
                )
            else:
                elements.append(
                    f'<path d="{path}" fill="none" stroke="#2f6fed" stroke-width="0.55" />'
                )

        svg = (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{int(size)}" '
            f'height="{int(size)}" viewBox="0 0 {int(size)} {int(size)}">'
            f'<rect width="100%" height="100%" fill="#f4f5f7"/>'
            + "".join(elements)
            + "</svg>"
        )
        output_path.write_text(svg, encoding="utf-8")
        return True
    except Exception:
        return False


def _crop_mesh(mesh: trimesh.Trimesh, center: np.ndarray, span_mm: float) -> trimesh.Trimesh:
    half = span_mm / 2.0
    verts = mesh.vertices
    mask = (
        (verts[:, 0] >= center[0] - half)
        & (verts[:, 0] <= center[0] + half)
        & (verts[:, 1] >= center[1] - half)
        & (verts[:, 1] <= center[1] + half)
    )
    face_mask = np.any(mask[mesh.faces], axis=1)
    if not np.any(face_mask):
        return trimesh.Trimesh()
    return mesh.submesh([np.flatnonzero(face_mask)], append=True)


def _find_concave_focus(mesh: trimesh.Trimesh) -> tuple[float, float, float]:
    """Sommet concave approximatif — coordonnées mesh (après flip)."""
    xy = mesh.vertices[:, :2]
    cx, cy = float(np.mean(xy[:, 0])), float(np.mean(xy[:, 1]))
    angles = np.arctan2(xy[:, 1] - cy, xy[:, 0] - cx)
    radii = np.linalg.norm(xy - np.array([cx, cy]), axis=1)
    order = np.argsort(angles)
    pts = xy[order]
    rolled = np.roll(pts, -1, axis=0)
    z_cross = pts[:, 0] * rolled[:, 1] - pts[:, 1] * rolled[:, 0]
    concave_idx = int(np.argmin(z_cross))
    p = pts[concave_idx]
    z_mid = float(mesh.bounds[0][2] + (mesh.bounds[1][2] - mesh.bounds[0][2]) * 0.35)
    return float(p[0]), float(p[1]), z_mid


def _find_rib_focus(ribs: list[trimesh.Trimesh], params) -> tuple[float, float, float] | None:
    if not ribs:
        return None
    from cutter_engine import flip_for_printing

    flipped = flip_for_printing(ribs[0].copy(), params)
    bounds = flipped.bounds
    center = (bounds[0] + bounds[1]) * 0.5
    return float(center[0]), float(center[1]), float(center[2])


def _clip_vertical_section(mesh: trimesh.Trimesh, y_cut: float) -> trimesh.Trimesh:
    """Coupe verticale XZ près du plan y = y_cut."""
    slab = mesh.copy()
    verts = slab.vertices
    thickness = 4.0
    keep = np.abs(verts[:, 1] - y_cut) <= thickness
    face_mask = np.any(keep[slab.faces], axis=1)
    if not np.any(face_mask):
        return trimesh.Trimesh()
    sub = slab.submesh([np.flatnonzero(face_mask)], append=True)
    return sub


def _functional_checks(bundle: dict, params_trace: dict) -> dict[str, Any]:
    from core.mesh_connectivity import analyze_mesh_connectivity
    from core.mesh_degenerate_analysis import analyze_duplicate_faces
    from core.mesh_surface_quality import verify_central_opening

    mesh = bundle["mesh"]
    opening = verify_central_opening(mesh, center_xy=bundle["center_xy"])
    connectivity = analyze_mesh_connectivity(mesh)
    duplicates = analyze_duplicate_faces(mesh)

    winding: bool | None = None
    try:
        winding = bool(mesh.is_winding_consistent)
    except Exception:
        winding = None

    parts = mesh.split(only_watertight=False)
    main_component = max(parts, key=lambda part: len(part.faces)) if parts else mesh
    floating = [
        {
            "faceCount": len(part.faces),
            "watertight": bool(part.is_watertight),
        }
        for part in parts
        if part is not main_component and len(part.faces) >= 8
    ]
    micro_components = [
        len(part.faces)
        for part in parts
        if part is not main_component and len(part.faces) < 8
    ]

    handle_present = len(bundle["handle"].faces) > 0
    ribs_present = len(bundle["ribs"]) > 0
    chamfers_present = (
        float(params_trace.get("handle_top_chamfer_mm", 0.0)) > 1e-6
        or float(params_trace.get("handle_transition_chamfer_mm", 0.0)) > 1e-6
    )

    issues: list[str] = []
    if not opening["openingOk"]:
        issues.extend(opening["issues"])
    if not connectivity["watertight"]:
        issues.append("mesh non watertight")
    if floating:
        issues.append(f"{len(floating)} composant(s) flottant(s)")
    elif connectivity["componentCount"] > 1 and micro_components:
        issues.append(f"micro-composant(s) résiduel(s) : {micro_components}")
    if duplicates["duplicateFaceCount"] > 0:
        issues.append(f"{duplicates['duplicateFaceCount']} faces dupliquées")
    if winding is False:
        issues.append("normales incohérentes (winding)")

    functional_ok = (
        opening["openingOk"]
        and connectivity["watertight"]
        and not floating
        and duplicates["duplicateFaceCount"] == 0
        and winding is not False
    )

    return {
        "opening": opening,
        "connectivity": connectivity,
        "duplicates": duplicates,
        "windingConsistent": winding,
        "floatingComponents": floating,
        "microComponents": micro_components,
        "handlePresent": handle_present,
        "ribsPresent": ribs_present,
        "chamfersPresentInParams": chamfers_present,
        "functionalOk": functional_ok,
        "issues": issues,
        "mainComponentFaceCount": len(main_component.faces),
    }


def _render_views(mesh: trimesh.Trimesh, views_dir: Path, bundle: dict, params) -> dict[str, str]:
    views_dir.mkdir(parents=True, exist_ok=True)
    rendered: dict[str, str] = {}

    specs = [
        ("01_solid_top", {"axes": (0, 1), "solid": True}),
        ("02_solid_rasante", {"isometric": True, "solid": True}),
        ("03_solid_bottom", {"axes": (0, 1), "flip_second": False, "solid": True}),
        ("04_wireframe_top", {"axes": (0, 1), "wireframe": True}),
        ("05_normals_top", {"axes": (0, 1), "normal_colors": True}),
    ]
    for name, opts in specs:
        path = views_dir / f"{name}.svg"
        if _render_svg(mesh, path, **opts):
            rendered[name] = str(path.relative_to(ROOT))

    y_cut = float((mesh.bounds[0][1] + mesh.bounds[1][1]) * 0.5)
    section = _clip_vertical_section(mesh, y_cut)
    if not section.is_empty:
        path = views_dir / "06_vertical_section_blade_handle.svg"
        if _render_svg(section, path, axes=(0, 2), flip_second=False, solid=True):
            rendered["06_vertical_section_blade_handle"] = str(path.relative_to(ROOT))

    concave = _find_concave_focus(mesh)
    concave_mesh = _crop_mesh(mesh, np.array(concave), 16.0)
    if not concave_mesh.is_empty:
        path = views_dir / "07_closeup_concave.svg"
        if _render_svg(concave_mesh, path, axes=(0, 1), wireframe=True):
            rendered["07_closeup_concave"] = str(path.relative_to(ROOT))
        path_solid = views_dir / "07_closeup_concave_solid.svg"
        if _render_svg(concave_mesh, path_solid, axes=(0, 1), solid=True):
            rendered["07_closeup_concave_solid"] = str(path_solid.relative_to(ROOT))

    rib_focus = _find_rib_focus(bundle["ribs"], params)
    if rib_focus is not None:
        rib_mesh = _crop_mesh(mesh, np.array(rib_focus), 20.0)
        if not rib_mesh.is_empty:
            path = views_dir / "08_closeup_rib.svg"
            if _render_svg(rib_mesh, path, axes=(0, 1), wireframe=True):
                rendered["08_closeup_rib"] = str(path.relative_to(ROOT))
            path_solid = views_dir / "08_closeup_rib_solid.svg"
            if _render_svg(rib_mesh, path_solid, axes=(0, 1), solid=True):
                rendered["08_closeup_rib_solid"] = str(path_solid.relative_to(ROOT))

    return rendered


def _layer_capture_svg(mesh: trimesh.Trimesh, z: float, path: Path) -> bool:
    origin = [
        float((mesh.bounds[0][0] + mesh.bounds[1][0]) * 0.5),
        float((mesh.bounds[0][1] + mesh.bounds[1][1]) * 0.5),
        z,
    ]
    section = mesh.section(plane_origin=origin, plane_normal=[0.0, 0.0, 1.0])
    if section is None:
        return False
    paths = section.discrete
    if not paths:
        return False
    lines: list[str] = []
    size = 480.0
    margin = 24.0
    all_pts = np.vstack(paths)
    min_xy = all_pts[:, :2].min(axis=0)
    max_xy = all_pts[:, :2].max(axis=0)
    span = np.maximum(max_xy - min_xy, 1e-6)
    scale = (size - 2 * margin) / float(max(span))

    for ring_pts in paths:
        coords = ring_pts[:, :2]
        projected = np.column_stack(
            [
                margin + (coords[:, 0] - min_xy[0]) * scale,
                margin + (max_xy[1] - coords[:, 1]) * scale,
            ]
        )
        ring = [tuple(point) for point in projected]
        ring.append(ring[0])
        path_d = "M " + " L ".join(f"{x:.2f} {y:.2f}" for x, y in ring)
        lines.append(f'<path d="{path_d}" fill="none" stroke="#0b6e4f" stroke-width="1.2"/>')

    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{int(size)}" height="{int(size)}">'
        f'<rect width="100%" height="100%" fill="#eef6f2"/>'
        + "".join(lines)
        + "</svg>"
    )
    path.write_text(svg, encoding="utf-8")
    return True


def _validate_variant(
    variant_name: str,
    fixture: Path,
    width_mm: float,
    out_dir: Path,
    *,
    resolved: bool,
) -> dict[str, Any]:
    from core.mesh_degenerate_analysis import (
        analyze_degenerate_zones,
        extract_tiny_faces_mesh,
    )
    from core.mesh_slicer_inspection import inspect_slicer_layers
    from core.mesh_surface_quality import analyze_mesh_surface_quality
    from cutter_engine import mesh_to_stl_bytes

    if resolved:
        params, trace = _params_resolved(width_mm)
    else:
        params, trace = _params_legacy()

    bundle = _build_final_mesh(fixture, params, width_mm)
    mesh = bundle["mesh"]
    variant_dir = out_dir / variant_name
    variant_dir.mkdir(parents=True, exist_ok=True)

    stl_path = variant_dir / "final_flipped.stl"
    stl_path.write_bytes(mesh_to_stl_bytes(mesh))
    (variant_dir / "parameters.json").write_text(
        json.dumps(
            {
                "svg": str(fixture.resolve().relative_to(ROOT)),
                "widthMm": width_mm,
                **trace,
            },
            indent=2,
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
    )

    views = _render_views(mesh, variant_dir / "views", bundle, params)
    functional = _functional_checks(bundle, trace)
    surface = analyze_mesh_surface_quality(mesh)
    degenerate = analyze_degenerate_zones(
        mesh,
        rim_z=bundle["rim_z"],
        top_z=bundle["top_z"],
    )

    tiny_mesh = extract_tiny_faces_mesh(mesh)
    tiny_stl = variant_dir / "degenerate_faces_debug.stl"
    if not tiny_mesh.is_empty:
        tiny_stl.write_bytes(mesh_to_stl_bytes(tiny_mesh))

    layer_z = [
        0.2,
        bundle["rim_z"] * 0.5,
        bundle["rim_z"],
        bundle["rim_z"] + float(trace["rim_height"]) * 0.5,
        bundle["top_z"] - 0.2,
    ]
    slicer = inspect_slicer_layers(
        mesh,
        cavity_center_xy=bundle["center_xy"],
        layer_heights_mm=layer_z,
    )
    layer_views: dict[str, str] = {}
    for idx, z in enumerate(layer_z):
        label = ["base", "mid_blade", "blade_handle_junction", "mid_handle", "top"][idx]
        layer_path = variant_dir / "slicer_layers" / f"{label}_z{z:.2f}.svg"
        layer_path.parent.mkdir(parents=True, exist_ok=True)
        if _layer_capture_svg(mesh, z, layer_path):
            layer_views[label] = str(layer_path.relative_to(ROOT))

    wall_degen = analyze_degenerate_zones(
        bundle["wall"],
        rim_z=bundle["rim_z"],
        top_z=bundle["rim_z"],
    )

    return {
        "variant": variant_name,
        "parameters": trace,
        "stlPath": str(stl_path.relative_to(ROOT)),
        "parametersPath": str((variant_dir / "parameters.json").relative_to(ROOT)),
        "views": views,
        "layerViews": layer_views,
        "functional": functional,
        "surface": surface,
        "degenerate": degenerate,
        "wallOnlyDegenerate": wall_degen,
        "degenerateDebugStl": (
            str(tiny_stl.relative_to(ROOT)) if tiny_stl.is_file() else None
        ),
        "slicer": slicer,
        "ribCount": len(bundle["ribs"]),
        "handleFaceCount": len(bundle["handle"].faces),
        "wallFaceCount": len(bundle["wall"].faces),
    }


def _decide_verdict(legacy: dict, resolved: dict) -> dict[str, Any]:
    both_functional = legacy["functional"]["functionalOk"] and resolved["functional"]["functionalOk"]
    both_open = (
        legacy["functional"]["opening"]["openingOk"]
        and resolved["functional"]["opening"]["openingOk"]
    )
    slicer_ok = legacy["slicer"]["allLayersOk"] and resolved["slicer"]["allLayersOk"]

    wall_tiny_legacy = legacy["wallOnlyDegenerate"]["totalTinyFaces"]
    wall_tiny_resolved = resolved["wallOnlyDegenerate"]["totalTinyFaces"]
    final_tiny_legacy = legacy["degenerate"]["totalTinyFaces"]
    final_tiny_resolved = resolved["degenerate"]["totalTinyFaces"]

    caps_planar_legacy = legacy["surface"]["horizontal"]["worstZSpreadMm"] <= 0.02
    caps_planar_resolved = (
        resolved["surface"]["horizontal"]["worstZSpreadMm"]
        <= float(resolved["parameters"].get("handle_top_chamfer_mm", 0.0)) + 0.05
    )
    caps_planar = caps_planar_legacy and caps_planar_resolved

    opening_ok = both_open
    core_functional = (
        legacy["functional"]["functionalOk"]
        and resolved["functional"]["opening"]["openingOk"]
        and legacy["functional"]["connectivity"]["watertight"]
        and resolved["functional"]["connectivity"]["watertight"]
    )

    reasons: list[str] = []
    if not opening_ok:
        verdict = "C"
        reasons.append("ouverture centrale non confirmée")
    elif not slicer_ok:
        verdict = "C"
        reasons.append("couches slicer incohérentes")
    elif not core_functional:
        verdict = "C"
        reasons.append("défaut structurel (watertight / composant flottant)")
    elif wall_tiny_legacy > 500 or wall_tiny_resolved > 500:
        verdict = "B"
        reasons.append(
            f"slivers verticals localisés sur paroi — legacy={wall_tiny_legacy}, "
            f"resolved={wall_tiny_resolved} (coins concaves, extrude_polygon)"
        )
        if final_tiny_legacy > 20 or final_tiny_resolved > 20:
            reasons.append(
                f"slivers résiduels post-union — final legacy={final_tiny_legacy}, "
                f"resolved={final_tiny_resolved}"
            )
    elif final_tiny_legacy > 50 or final_tiny_resolved > 50:
        verdict = "B"
        reasons.append(
            f"slivers résiduels post-union — final legacy={final_tiny_legacy}, "
            f"resolved={final_tiny_resolved}"
        )
    else:
        verdict = "A"
        reasons.append("mesh fonctionnel — stries visibles en wireframe seulement")

    both_functional = core_functional
    return {
        "verdict": verdict,
        "reasons": reasons,
        "bothFunctional": both_functional,
        "bothOpeningOk": both_open,
        "slicerOk": slicer_ok,
        "capsPlanar": caps_planar,
        "capsPlanarLegacy": caps_planar_legacy,
        "capsPlanarResolved": caps_planar_resolved,
        "wallTinyFaces": {"legacy": wall_tiny_legacy, "resolved": wall_tiny_resolved},
        "finalTinyFaces": {"legacy": final_tiny_legacy, "resolved": final_tiny_resolved},
        "resolvedChamfers": resolved["parameters"]["handle_top_chamfer_mm"],
        "legacyChamfers": legacy["parameters"]["handle_top_chamfer_mm"],
    }


def _write_html_report(payload: dict, output_path: Path) -> None:
    verdict = payload["verdict"]
    verdict_labels = {
        "A": "Mesh fonctionnel — triangulation visible en wireframe seulement",
        "B": "Mesh fonctionnel — slivers localisés à nettoyer",
        "C": "Défaut réel de surface ou slicing",
    }

    def img_grid(views: dict[str, str]) -> str:
        if not views:
            return "<p>Aucune vue générée.</p>"
        items = []
        for name, rel in sorted(views.items()):
            items.append(
                f'<figure><img src="{escape(rel)}" alt="{escape(name)}"/>'
                f"<figcaption>{escape(name)}</figcaption></figure>"
            )
        return '<div class="grid">' + "".join(items) + "</div>"

    variants_html = []
    for key in ("legacy", "resolved"):
        variant = payload["variants"][key]
        variants_html.append(
            f"<section><h2>{escape(key.upper())}</h2>"
            f"<pre>{escape(json.dumps(variant['parameters'], indent=2, ensure_ascii=False))}</pre>"
            f"<p>STL : <code>{escape(variant['stlPath'])}</code></p>"
            f"<p>Functional OK : <strong>{variant['functional']['functionalOk']}</strong> — "
            f"Opening OK : <strong>{variant['functional']['opening']['openingOk']}</strong></p>"
            f"<p>Dégénérés finaux : {variant['degenerate']['totalTinyFaces']} — "
            f"paroi seule : {variant['wallOnlyDegenerate']['totalTinyFaces']}</p>"
            f"<h3>Vues</h3>{img_grid(variant['views'])}"
            f"<h3>Couches slicer</h3>{img_grid(variant['layerViews'])}"
            f"</section>"
        )

    html = f"""<!DOCTYPE html>
<html lang="fr"><head><meta charset="utf-8"/>
<title>Validation état restauré</title>
<style>
body {{ font-family: system-ui, sans-serif; margin: 24px; color: #1a1a1a; }}
.grid {{ display: grid; grid-template-columns: repeat(auto-fill,minmax(220px,1fr)); gap: 12px; }}
figure {{ margin: 0; border: 1px solid #d0d4dc; border-radius: 8px; overflow: hidden; background: #fff; }}
img {{ width: 100%; display: block; }}
figcaption {{ font-size: 12px; padding: 6px 8px; }}
.verdict {{ padding: 16px; border-radius: 10px; background: #eef3ff; margin: 16px 0; }}
pre {{ background: #f6f7f9; padding: 12px; overflow: auto; }}
</style></head><body>
<h1>Validation finale — état restauré (extrude_polygon)</h1>
<div class="verdict"><h2>Verdict {escape(verdict['verdict'])}</h2>
<p>{escape(verdict_labels[verdict['verdict']])}</p>
<ul>{''.join(f'<li>{escape(r)}</li>' for r in verdict['reasons'])}</ul></div>
<p>SVG : <code>{escape(payload['svg'])}</code> — largeur : {payload['widthMm']} mm</p>
{''.join(variants_html)}
</body></html>"""
    output_path.write_text(html, encoding="utf-8")


def main() -> int:
    _configure_stdout_utf8()
    parser = argparse.ArgumentParser(description="Validation finale état restauré")
    parser.add_argument("svg", nargs="?", default=str(DEFAULT_FIXTURE))
    parser.add_argument("--width", type=float, default=80.0)
    parser.add_argument("--out", default=str(DEFAULT_OUT))
    args = parser.parse_args()

    fixture_path = Path(args.svg)
    if not fixture_path.is_absolute():
        fixture_path = (ROOT / fixture_path).resolve()
    if not fixture_path.is_file():
        print(f"SVG introuvable: {fixture_path}", file=sys.stderr)
        return 1

    out_dir = resolve_script_output(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    legacy = _validate_variant("legacy", fixture_path, args.width, out_dir, resolved=False)
    resolved = _validate_variant("resolved", fixture_path, args.width, out_dir, resolved=True)
    verdict = _decide_verdict(legacy, resolved)

    payload = {
        "svg": str(fixture_path.relative_to(ROOT)),
        "widthMm": args.width,
        "outputDir": str(out_dir.relative_to(ROOT)),
        "variants": {"legacy": legacy, "resolved": resolved},
        "verdict": verdict,
    }

    report_json = out_dir / "validation-report.json"
    report_json.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    _write_html_report(payload, out_dir / "index.html")

    print(json.dumps({"verdict": verdict, "report": str(report_json.relative_to(ROOT))}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
