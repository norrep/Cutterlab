#!/usr/bin/env python3
"""
CBG — pipeline AI complet (Sprint M4).

Enchaîne : generate images -> preannotate -> run engine -> report

Usage:
    python benchmark/scripts/ai_bootstrap_corpus.py --family synthetic --limit 10 --dry-run
    python benchmark/scripts/ai_bootstrap_corpus.py --family synthetic --limit 20 --yes --run-engine engine_v0
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

import generate_images_openai as gen_img  # noqa: E402
import generate_report  # noqa: E402
import preannotate_openai as preann  # noqa: E402
from engine_runner import DEFAULT_ENGINE_ID, run_fixture  # noqa: E402
from openai_cbg import DEFAULT_LIMIT, select_fixtures  # noqa: E402
from benchmark_lib import BENCHMARK_REPORTS_DIR, BENCHMARK_ROOT, load_manifest  # noqa: E402


def run_engine_batch(family: str | None, fixture_ids: list[str] | None, limit: int, engine: str) -> None:
    fixtures = select_fixtures(family=family, fixture_ids=fixture_ids, limit=limit)
    for entry, directory in fixtures:
        if not (directory / "source.png").is_file():
            continue
        outcome = run_fixture(directory, engine_version=engine)
        sym = {"ok": "+", "skipped": ".", "failed": "x"}.get(outcome.status, "?")
        print(f"  [{sym}] engine {entry.fixture_id}: {outcome.status}")


def main() -> int:
    parser = argparse.ArgumentParser(description="CBG AI bootstrap pipeline")
    parser.add_argument("--family")
    parser.add_argument("--category")
    parser.add_argument("--fixture-id", action="append")
    parser.add_argument("--limit", type=int, default=DEFAULT_LIMIT)
    parser.add_argument("--overwrite", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--yes", action="store_true")
    parser.add_argument("--run-engine", metavar="ENGINE", default=DEFAULT_ENGINE_ID)
    parser.add_argument("--skip-images", action="store_true")
    parser.add_argument("--skip-preannotate", action="store_true")
    parser.add_argument("--skip-engine", action="store_true")
    parser.add_argument("--report", action="store_true", default=True)
    parser.add_argument("--no-report", action="store_true")
    args = parser.parse_args()

    print("=== CBG AI Bootstrap ===\n")

    if not args.skip_images:
        print("--- 1/4 Generate images (OpenAI) ---")
        rc = gen_img.run_generation(
            family=args.family,
            category=args.category,
            fixture_ids=args.fixture_id,
            limit=args.limit,
            overwrite=args.overwrite,
            dry_run=args.dry_run,
            yes=args.yes,
        )
        if rc != 0:
            return rc

    if not args.skip_preannotate:
        print("\n--- 2/4 Pre-annotate (OpenAI Vision) ---")
        rc = preann.run_preannotate(
            family=args.family,
            category=args.category,
            fixture_ids=args.fixture_id,
            limit=args.limit,
            overwrite=args.overwrite,
            dry_run=args.dry_run,
            yes=args.yes,
        )
        if rc != 0:
            return rc

    if not args.skip_engine and not args.dry_run:
        print(f"\n--- 3/4 Run engine ({args.run_engine}) ---")
        run_engine_batch(args.family, args.fixture_id, args.limit, args.run_engine)

    if args.report and not args.no_report and not args.dry_run:
        print(f"\n--- 4/4 Report ({args.run_engine}) ---")
        argv_bak = sys.argv
        try:
            sys.argv = ["generate_report.py", "--engine", args.run_engine]
            generate_report.main()
        finally:
            sys.argv = argv_bak
        print(f"  Rapport: {BENCHMARK_REPORTS_DIR / 'benchmark_report.html'}")

    print("\nPipeline terminé.")
    if args.dry_run:
        print("Relancer sans --dry-run apres configuration de benchmark/.env")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
