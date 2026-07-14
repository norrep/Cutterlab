#!/usr/bin/env python3
"""Audit historique STL — identifier le premier commit fautif.

Usage:
  python scripts/mesh_history_baseline_audit.py
  python scripts/mesh_history_baseline_audit.py --commits 3cc70d4,6297e8b,HEAD
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

DEFAULT_COMMITS = [
    ("eafdae0", "sprint2-validate"),
    ("3cc70d4", "after-structure"),
    ("8d6d79e", "structure-tiers-sync"),
    ("fcafdad", "ergonomics-handle-params"),
    ("ada97d0", "unified-resolution"),
    ("6297e8b", "comfort-geometry-introduced"),
    ("b9e04a8", "preview-security-fix"),
    ("HEAD", "working-tree"),
]

from core.artifacts_paths import artifacts_subdir

FIXTURE = "fixtures/test-star.svg"
WIDTH_MM = 80.0
OUT_DIR = artifacts_subdir("mesh-history-audit")


def _run_git(args: list[str], *, cwd: Path | None = None) -> str:
    result = subprocess.run(
        ["git", *args],
        cwd=cwd or ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} failed: {result.stderr}")
    return result.stdout.strip()


def _prepare_worktree(commit: str, worktree_dir: Path) -> Path:
    if worktree_dir.exists():
        _run_git(["worktree", "remove", "--force", str(worktree_dir)])
    worktree_dir.parent.mkdir(parents=True, exist_ok=True)
    _run_git(["worktree", "add", "--detach", str(worktree_dir), commit])
    return worktree_dir


def _generate_stl(worktree: Path, out_stl: Path) -> dict:
    """Génère STL via assemble_cutter — preset legacy sans chanfreins."""
    code = f"""
import json, sys
from pathlib import Path
sys.path.insert(0, r"{worktree}")
from dataclasses import replace
from cutter_engine import (
    is_viable_cutter_shape,
    load_polygons,
    mesh_to_stl_bytes,
    scale_shapes_to_max_dimension,
    assemble_cutter,
)
import cutter_engine as ce
if hasattr(ce, "apply_contour_fidelity_to_shapes"):
    from cutter_engine import apply_contour_fidelity_to_shapes
from presets import build_cutter_preset

fixture = Path(r"{worktree}") / "{FIXTURE}"
out_stl = Path(r"{out_stl}")
params = build_cutter_preset("Standard", "Renforcée", fine_details=True)
if hasattr(params, "handle_top_chamfer_mm"):
    params = replace(params, handle_top_chamfer_mm=0.0, handle_transition_chamfer_mm=0.0)
main, islands = load_polygons(str(fixture), params)
main, islands, _ = scale_shapes_to_max_dimension(main, islands, {WIDTH_MM})
islands = [i for i in islands if is_viable_cutter_shape(i, params) or i.area > 0]
if hasattr(__import__("cutter_engine"), "apply_contour_fidelity_to_shapes"):
    main, islands = apply_contour_fidelity_to_shapes(main, islands, params, "inside")
assembled = assemble_cutter(main, islands, params)
if len(assembled) == 4:
    mesh, main_ribs, bridge_ribs, messages = assembled
else:
    mesh, main_ribs, bridge_ribs, messages, _ = assembled
out_stl.parent.mkdir(parents=True, exist_ok=True)
out_stl.write_bytes(mesh_to_stl_bytes(mesh))

# Détecter si union a échoué silencieusement
from cutter_engine import build_wall, build_handle, build_ribs, union_meshes, concatenate_meshes
import cutter_engine as ce
import trimesh
wall = build_wall(main, params)
handle = build_handle(main, params)
ribs, _, _, _ = build_ribs(main, params, islands)
union_actually_merged = False
union_error = None
try:
    if hasattr(ce, "_assemble_main_shell"):
        shell = ce._assemble_main_shell(wall, handle, ribs)
    else:
        shell = union_meshes([wall, handle] + list(ribs))
    concat = concatenate_meshes([wall, handle] + list(ribs))
    union_actually_merged = (
        len(shell.faces) != len(concat.faces)
        or abs(float(shell.volume) - float(concat.volume)) > 1.0
    )
except Exception as exc:
    union_error = str(exc)

meta = {{
    "faceCount": len(mesh.faces),
    "vertexCount": len(mesh.vertices),
    "volumeMm3": float(mesh.volume),
    "ribMessages": list(messages),
    "mainRibs": main_ribs,
    "bridgeRibs": bridge_ribs,
    "params": {{
        "rim_thickness": params.rim_thickness,
        "rim_height": params.rim_height,
        "handle_top_chamfer_mm": getattr(params, "handle_top_chamfer_mm", 0.0),
        "handle_transition_chamfer_mm": getattr(params, "handle_transition_chamfer_mm", 0.0),
    }},
    "unionActuallyMerged": union_actually_merged,
    "unionSuspectConcatFallback": not union_actually_merged,
    "unionError": union_error,
}}
print(json.dumps(meta))
"""
    result = subprocess.run(
        [sys.executable, "-c", code],
        cwd=worktree,
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr or result.stdout)
    lines = [line for line in result.stdout.splitlines() if line.strip().startswith("{")]
    if not lines:
        raise RuntimeError(f"No JSON output: {result.stdout}\n{result.stderr}")
    return json.loads(lines[-1])


def _validate_stl(stl_path: Path) -> dict:
    import trimesh
    from core.mesh_external_validation import compare_trimesh_vs_external

    mesh = trimesh.load_mesh(str(stl_path))
    return compare_trimesh_vs_external(mesh)


def _audit_commit(commit: str, label: str, out_dir: Path) -> dict:
    commit_dir = out_dir / label
    commit_dir.mkdir(parents=True, exist_ok=True)
    stl_path = commit_dir / "cutter.stl"

    if commit == "HEAD":
        worktree = ROOT
        commit_sha = _run_git(["rev-parse", "HEAD"])
    else:
        worktree = _prepare_worktree(commit, out_dir / "_worktrees" / label)
        commit_sha = commit

    try:
        generation = _generate_stl(worktree, stl_path)
        validation = _validate_stl(stl_path)
        payload = {
            "label": label,
            "commit": commit_sha,
            "stlPath": str(stl_path.relative_to(ROOT)),
            "generation": generation,
            "validation": validation,
        }
        (commit_dir / "report.json").write_text(
            json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        return payload
    finally:
        if commit != "HEAD":
            wt = out_dir / "_worktrees" / label
            if wt.exists():
                _run_git(["worktree", "remove", "--force", str(wt)])


def _find_first_fault(reports: list[dict]) -> dict | None:
    for report in reports:
        ext = report["validation"]["external"]
        if not report["validation"]["slicerReady"]:
            return report
    return None


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit historique baseline mesh")
    parser.add_argument(
        "--commits",
        default="",
        help="Liste commit:label séparée par virgules (sinon défaut)",
    )
    parser.add_argument("--out", default=str(OUT_DIR))
    args = parser.parse_args()

    out_dir = Path(args.out) if Path(args.out).is_absolute() else ROOT / args.out
    out_dir.mkdir(parents=True, exist_ok=True)

    commits = DEFAULT_COMMITS
    if args.commits:
        commits = []
        for item in args.commits.split(","):
            item = item.strip()
            if ":" in item:
                sha, label = item.split(":", 1)
            else:
                sha, label = item, item[:12]
            commits.append((sha, label))

    reports: list[dict] = []
    for sha, label in commits:
        print(f"Auditing {sha} ({label})...", file=sys.stderr)
        try:
            reports.append(_audit_commit(sha, label, out_dir))
        except Exception as exc:
            reports.append({"label": label, "commit": sha, "error": str(exc)})

    first_fault = _find_first_fault([r for r in reports if "validation" in r])
    summary = {
        "fixture": FIXTURE,
        "widthMm": WIDTH_MM,
        "reports": [
            {
                "label": r.get("label"),
                "commit": r.get("commit"),
                "error": r.get("error"),
                "stlPath": r.get("stlPath"),
                "faceCount": r.get("generation", {}).get("faceCount"),
                "trimeshWatertight": r.get("validation", {}).get("trimesh", {}).get("watertight"),
                "slicerReady": r.get("validation", {}).get("slicerReady"),
                "nonManifoldEdges": r.get("validation", {}).get("external", {}).get("nonManifoldEdges"),
                "boundaryEdges": r.get("validation", {}).get("external", {}).get("boundaryEdges"),
                "components": r.get("validation", {}).get("external", {}).get("componentCount"),
                "issues": r.get("validation", {}).get("issues"),
            }
            for r in reports
        ],
        "firstFaultyCommit": first_fault.get("commit") if first_fault else None,
        "firstFaultyLabel": first_fault.get("label") if first_fault else None,
        "recommendedBaseline": None,
    }

    # Dernier sain = dernier avant first_fault
    healthy = [r for r in summary["reports"] if r.get("slicerReady")]
    if healthy:
        summary["recommendedBaseline"] = healthy[-1]

    summary_path = out_dir / "history-summary.json"
    summary_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
