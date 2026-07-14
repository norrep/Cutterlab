#!/usr/bin/env python3
"""
Recalcule score.json depuis résultats existants (sans relancer le moteur).

Usage:
    python benchmark/scripts/rescore.py --engine engine_v0
    python benchmark/scripts/rescore.py --fixture-id simple_shapes__star__baseline_perfect
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

from benchmark_lib import BENCHMARK_RESULTS_DIR, BENCHMARK_ROOT, load_manifest, parse_manifest_entries, write_json  # noqa: E402
from geometric_score import compute_geometric_score  # noqa: E402
from svg_utils import load_scaled_polygons_from_bytes  # noqa: E402


def rescore_fixture(fixture_dir: Path, engine: str) -> bool:
    meta = json.loads((fixture_dir / "meta.json").read_text(encoding="utf-8"))
    fixture_id = meta["id"]
    result_dir = BENCHMARK_RESULTS_DIR / engine / fixture_id
    if not result_dir.exists():
        return False

    expected = json.loads((fixture_dir / "expected.json").read_text(encoding="utf-8"))
    ann = expected.get("annotationStatus", "none")
    gt = fixture_dir / "ground_truth.svg"

    run_json = result_dir / "run.json"
    error = None
    if run_json.exists():
        error = json.loads(run_json.read_text(encoding="utf-8")).get("error")

    polygons = []
    motif = result_dir / "motif.svg"
    if motif.exists() and not error:
        try:
            polygons = load_scaled_polygons_from_bytes(motif.read_bytes(), 80.0, "cutter")
        except Exception:
            polygons = []

    interp = None
    ip = result_dir / "interpretation.json"
    if ip.exists():
        interp = json.loads(ip.read_text(encoding="utf-8"))

    score = compute_geometric_score(
        fixture_id=fixture_id,
        engine_version=engine,
        annotation_status=ann,
        detected_polygons=polygons,
        ground_truth_path=gt if gt.exists() else None,
        engine_error=error,
        interpretation=interp,
    )
    write_json(result_dir / "score.json", score)
    return True


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--engine", default="engine_v0")
    parser.add_argument("--fixture-id", action="append")
    args = parser.parse_args()

    entries = parse_manifest_entries(load_manifest())
    if args.fixture_id:
        ids = set(args.fixture_id)
        entries = [e for e in entries if e.fixture_id in ids]

    n = 0
    for entry in entries:
        d = BENCHMARK_ROOT / entry.path
        if rescore_fixture(d, args.engine):
            n += 1
            print(f"  rescored {entry.fixture_id}")

    print(f"Rescored {n} fixtures")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
