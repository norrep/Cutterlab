#!/usr/bin/env python3
"""
Attache sources demo (test-star) pour valider le runner M2 sans génération IA.

Usage:
    python benchmark/scripts/bootstrap_demo.py
"""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
BENCHMARK_ROOT = REPO_ROOT / "benchmark"
SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

from benchmark_lib import load_manifest  # noqa: E402

DEMO_PNG = REPO_ROOT / "fixtures" / "test-star.png"
DEMO_SVG = REPO_ROOT / "fixtures" / "test-star.svg"

DEMO_FIXTURE_IDS = [
    "simple_shapes__star__baseline_perfect",
    "boss_25_release_smoke",
    "simple_shapes__circle__baseline_perfect",
]


def promote_expected_to_gold(expected_path: Path) -> None:
    data = json.loads(expected_path.read_text(encoding="utf-8"))
    data["annotationStatus"] = "gold"
    if "goldStandard" not in data:
        data["goldStandard"] = {
            "sourceFiles": ["source.png", "source.svg"],
            "groundTruthFile": "ground_truth.svg",
        }
    expected_path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def main() -> int:
    if not DEMO_PNG.is_file() or not DEMO_SVG.is_file():
        print("fixtures/test-star.png et test-star.svg requis", file=sys.stderr)
        return 1

    manifest = load_manifest()
    id_to_path = {f["id"]: f["path"] for f in manifest.get("fixtures", [])}

    for fixture_id in DEMO_FIXTURE_IDS:
        rel = id_to_path.get(fixture_id)
        if not rel:
            print(f"  skip {fixture_id} — absent du manifest")
            continue
        dest = BENCHMARK_ROOT / rel
        shutil.copy2(DEMO_SVG, dest / "source.svg")
        shutil.copy2(DEMO_SVG, dest / "ground_truth.svg")
        png_sidecar = dest / "source.png"
        if png_sidecar.exists():
            png_sidecar.unlink()
        promote_expected_to_gold(dest / "expected.json")
        print(f"  demo -> {fixture_id}")

    print("\nLancer : python benchmark/scripts/run_engine.py --fixture-id simple_shapes__star__baseline_perfect")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
