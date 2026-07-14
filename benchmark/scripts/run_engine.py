#!/usr/bin/env python3
"""
CBG Engine Runner — Sprint M2

Exécute le moteur actuel sur les fixtures possédant une source.

Usage:
    python benchmark/scripts/run_engine.py --engine engine_v0
    python benchmark/scripts/run_engine.py --fixture-id simple_shapes__star__baseline_perfect
    python benchmark/scripts/run_engine.py --family boss --limit 5
    python benchmark/scripts/bootstrap_demo.py   # sources demo test-star
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

from benchmark_lib import BENCHMARK_RESULTS_DIR, BENCHMARK_ROOT, load_manifest, parse_manifest_entries, write_json  # noqa: E402
from engine_runner import DEFAULT_ENGINE_ID, run_fixture  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="CBG — run Drawing Engine on fixtures")
    parser.add_argument("--engine", default=DEFAULT_ENGINE_ID, help="ID version moteur (dossier results/)")
    parser.add_argument("--fixture-id", action="append", help="Limiter à une ou plusieurs fixtures")
    parser.add_argument("--family", help="Filtrer par famille (synthetic, boss, …)")
    parser.add_argument("--category", help="Filtrer par catégorie")
    parser.add_argument("--limit", type=int, help="Nombre max de fixtures")
    parser.add_argument("--skip-existing", action="store_true", help="Ignorer si run.json récent existe")
    args = parser.parse_args()

    manifest = load_manifest()
    entries = parse_manifest_entries(manifest)

    if args.fixture_id:
        id_set = set(args.fixture_id)
        entries = [e for e in entries if e.fixture_id in id_set]
    if args.family:
        entries = [e for e in entries if e.family == args.family]
    if args.category:
        entries = [e for e in entries if e.category == args.category]
    if args.limit:
        entries = entries[: args.limit]

    outcomes = {"ok": 0, "skipped": 0, "failed": 0}
    details: list[dict] = []

    for entry in entries:
        fixture_dir = BENCHMARK_ROOT / entry.path
        if not fixture_dir.exists():
            outcomes["failed"] += 1
            details.append({"fixtureId": entry.fixture_id, "status": "failed", "message": "path missing"})
            continue

        run_json = BENCHMARK_RESULTS_DIR / args.engine / entry.fixture_id / "run.json"
        if args.skip_existing and run_json.exists():
            outcomes["skipped"] += 1
            details.append({"fixtureId": entry.fixture_id, "status": "skipped", "message": "already run"})
            continue

        outcome = run_fixture(fixture_dir, engine_version=args.engine)
        outcomes[outcome.status] = outcomes.get(outcome.status, 0) + 1
        details.append(
            {
                "fixtureId": outcome.fixture_id,
                "status": outcome.status,
                "message": outcome.message,
            }
        )
        sym = {"ok": "+", "skipped": "·", "failed": "×"}.get(outcome.status, "?")
        print(f"  [{sym}] {outcome.fixture_id}: {outcome.status}" + (f" — {outcome.message}" if outcome.message else ""))

    summary = {
        "schemaVersion": "1.0.0",
        "engineVersion": args.engine,
        "ranAt": datetime.now(timezone.utc).isoformat(),
        "counts": outcomes,
        "fixtures": details,
    }
    write_json(BENCHMARK_RESULTS_DIR / args.engine / "run_summary.json", summary)

    print(
        f"\nEngine {args.engine}: ok={outcomes['ok']} skipped={outcomes['skipped']} failed={outcomes['failed']}"
    )
    print(f"Summary: {BENCHMARK_RESULTS_DIR / args.engine / 'run_summary.json'}")
    return 0 if outcomes["failed"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
