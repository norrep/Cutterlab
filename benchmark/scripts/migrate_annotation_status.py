#!/usr/bin/env python3
"""
Ajoute annotationStatus aux expected.json existants sans régénérer tout le benchmark.

Usage:
    python benchmark/scripts/migrate_annotation_status.py
    python benchmark/scripts/migrate_annotation_status.py --dry-run
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

from benchmark_lib import BENCHMARK_ROOT, detect_annotation_status  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    updated = 0
    for expected_path in BENCHMARK_ROOT.rglob("expected.json"):
        if "incoming/_template" in expected_path.as_posix():
            continue
        directory = expected_path.parent
        data = json.loads(expected_path.read_text(encoding="utf-8"))
        detected = detect_annotation_status(directory, data)
        if data.get("annotationStatus") == detected and "goldStandard" in data:
            continue

        data["annotationStatus"] = detected
        if "goldStandard" not in data:
            data["goldStandard"] = {
                "sourceFiles": ["source.png", "source.svg"],
                "groundTruthFile": "ground_truth.svg",
            }
        if not args.dry_run:
            expected_path.write_text(
                json.dumps(data, indent=2, ensure_ascii=False) + "\n",
                encoding="utf-8",
            )
        updated += 1

    print(f"{'[dry-run] ' if args.dry_run else ''}Migré {updated} expected.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
