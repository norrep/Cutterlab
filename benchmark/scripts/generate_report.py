#!/usr/bin/env python3
"""
CBG Benchmark Report — Sprint M1

Produit benchmark_report.html et benchmark_summary.json.

Usage:
    python benchmark/scripts/generate_report.py --engine engine_v0
    python benchmark/scripts/generate_report.py --engine engine_v0 --compare engine_v1
    python benchmark/scripts/generate_report.py --engine engine_v0 --write-stub-scores
"""

from __future__ import annotations

import argparse
import html
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from benchmark_lib import (  # noqa: E402
    BENCHMARK_REPORTS_DIR,
    BENCHMARK_RESULTS_DIR,
    BENCHMARK_ROOT,
    SCORE_DIMENSIONS,
    compare_engine_scores,
    compute_stub_score,
    load_fixture,
    load_manifest,
    parse_manifest_entries,
    write_json,
)


def aggregate_scores(entries: list[dict[str, Any]]) -> dict[str, Any]:
    sums: dict[str, float] = defaultdict(float)
    counts: dict[str, int] = defaultdict(int)
    for e in entries:
        scores = e.get("scores") or {}
        for key in SCORE_DIMENSIONS:
            val = scores.get(key)
            if val is not None:
                sums[key] += float(val)
                counts[key] += 1
    averages = {k: round(sums[k] / counts[k], 2) if counts[k] else None for k in SCORE_DIMENSIONS}
    return {"averages": averages, "evaluatedCount": max(counts.values()) if counts else 0}


def collect_fixture_reports(
    manifest: dict[str, Any],
    engine: str,
    *,
    write_stub: bool = False,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    fixture_rows: list[dict[str, Any]] = []
    annotation_counts = {"none": 0, "partial": 0, "gold": 0}
    by_category: dict[str, list] = defaultdict(list)
    by_difficulty: dict[int, list] = defaultdict(list)
    not_evaluated: list[str] = []
    regressions: list[str] = []
    improved: list[str] = []

    for entry in parse_manifest_entries(manifest):
        directory = BENCHMARK_ROOT / entry.path
        if not directory.exists():
            continue
        bundle = load_fixture(directory, engine_version=engine)
        annotation_counts[bundle.annotation_status] = annotation_counts.get(bundle.annotation_status, 0) + 1

        score_data = bundle.score
        if score_data is None and write_stub and bundle.engine_result_dir and bundle.engine_result_dir.exists():
            score_data = compute_stub_score(bundle, engine)
            write_json(bundle.engine_result_dir / "score.json", score_data)
            bundle.score = score_data

        row = {
            "fixtureId": entry.fixture_id,
            "category": entry.category,
            "difficulty": entry.difficulty,
            "family": entry.family,
            "annotationStatus": bundle.annotation_status,
            "scores": (score_data or {}).get("scores"),
            "hasEngineResult": bool(bundle.engine_result_dir and bundle.engine_result_dir.exists()),
            "viewUrl": f"views/{entry.fixture_id}.html",
        }
        fixture_rows.append(row)
        by_category[entry.category].append(row)
        by_difficulty[entry.difficulty].append(row)

        if not row["hasEngineResult"]:
            not_evaluated.append(entry.fixture_id)

    stats = {
        "annotationCounts": annotation_counts,
        "notEvaluated": not_evaluated,
        "notEvaluatedCount": len(not_evaluated),
        "regressions": regressions,
        "improved": improved,
        "byCategory": {k: aggregate_scores(v) for k, v in by_category.items()},
        "byDifficulty": {str(k): aggregate_scores(v) for k, v in by_difficulty.items()},
    }
    return fixture_rows, stats


def compare_engines_report(
    manifest: dict[str, Any],
    engine_a: str,
    engine_b: str,
) -> dict[str, Any]:
    comparisons: list[dict[str, Any]] = []
    delta_sums: dict[str, float] = defaultdict(float)
    delta_counts: dict[str, int] = defaultdict(int)

    for entry in parse_manifest_entries(manifest):
        dir_a = BENCHMARK_RESULTS_DIR / engine_a / entry.fixture_id / "score.json"
        dir_b = BENCHMARK_RESULTS_DIR / engine_b / entry.fixture_id / "score.json"
        if not dir_a.exists() or not dir_b.exists():
            continue
        import json

        sa = json.loads(dir_a.read_text(encoding="utf-8"))
        sb = json.loads(dir_b.read_text(encoding="utf-8"))
        cmp = compare_engine_scores(sa, sb)
        comparisons.append(cmp)
        for key, delta in (cmp.get("deltas") or {}).items():
            if delta is not None:
                delta_sums[key] += delta
                delta_counts[key] += 1

    avg_deltas = {
        k: round(delta_sums[k] / delta_counts[k], 1) if delta_counts[k] else None
        for k in SCORE_DIMENSIONS
    }
    return {
        "engineA": engine_a,
        "engineB": engine_b,
        "fixtureComparisons": len(comparisons),
        "averageDeltas": avg_deltas,
        "examples": comparisons[:10],
    }


def render_report_html(summary: dict[str, Any]) -> str:
    eng = summary.get("engine", "?")
    stats = summary.get("statistics", {})
    ann = stats.get("annotationCounts", {})
    avg = summary.get("globalAverages", {}).get("averages", {})

    avg_rows = "".join(
        f"<tr><td>{html.escape(k)}</td><td>{html.escape(str(v))}</td></tr>"
        for k, v in avg.items()
        if v is not None
    )

    compare_block = ""
    if summary.get("comparison"):
        cmp = summary["comparison"]
        deltas = cmp.get("averageDeltas", {})
        delta_rows = "".join(
            f"<tr><td>{html.escape(k)}</td><td>{v:+.1f}</td></tr>"
            for k, v in deltas.items()
            if v is not None
        )
        compare_block = f"""
        <section>
          <h2>Comparaison {html.escape(cmp.get('engineA',''))} → {html.escape(cmp.get('engineB',''))}</h2>
          <table class="data">{delta_rows or '<tr><td colspan="2">Pas de scores comparables</td></tr>'}</table>
        </section>
        """

    return f"""<!DOCTYPE html>
<html lang="fr">
<head>
  <meta charset="utf-8"/>
  <title>CBG Report — {html.escape(eng)}</title>
  <style>
    body {{ font-family: system-ui, sans-serif; margin: 2rem; background: #fafaf8; }}
    section {{ background: #fff; border: 1px solid #e8e8e4; border-radius: 8px; padding: 1rem; margin-bottom: 1rem; }}
    table.data {{ border-collapse: collapse; width: 100%; }}
    table.data td, table.data th {{ border-bottom: 1px solid #eee; padding: 0.4rem; text-align: left; }}
    .muted {{ color: #666; }}
  </style>
</head>
<body>
  <h1>Cutterlab Benchmark Report</h1>
  <p class="muted">Généré {html.escape(summary.get('generatedAt',''))} — engine {html.escape(eng)}</p>

  <section>
    <h2>Résumé</h2>
    <ul>
      <li>Fixtures total : {summary.get('totalFixtures', 0)}</li>
      <li>Évaluées : {stats.get('evaluatedCount', 0)}</li>
      <li>Non évaluées : {stats.get('notEvaluatedCount', 0)}</li>
      <li>Annotation none / partial / gold : {ann.get('none',0)} / {ann.get('partial',0)} / {ann.get('gold',0)}</li>
    </ul>
  </section>

  <section>
    <h2>Scores moyens</h2>
    <table class="data">{avg_rows or '<tr><td colspan="2">Aucun score</td></tr>'}</table>
  </section>

  {compare_block}

  <section>
    <h2>Règle CBG</h2>
    <p><strong>Aucune évolution significative du DIE ne peut être considérée comme terminée sans évaluation sur ce benchmark.</strong></p>
  </section>
</body>
</html>
"""


def main() -> int:
    parser = argparse.ArgumentParser(description="CBG Benchmark Report")
    parser.add_argument("--engine", default="engine_v0", help="Dossier results/{engine}")
    parser.add_argument("--compare", help="Comparer avec une seconde version moteur")
    parser.add_argument("--write-stub-scores", action="store_true", help="Écrire score.json stub si résultats présents")
    args = parser.parse_args()

    manifest = load_manifest()
    fixture_rows, stats = collect_fixture_reports(
        manifest, args.engine, write_stub=args.write_stub_scores
    )

    global_averages = aggregate_scores([r for r in fixture_rows if r.get("scores")])

    summary: dict[str, Any] = {
        "schemaVersion": "1.0.0",
        "generatedAt": datetime.now(timezone.utc).isoformat(),
        "engine": args.engine,
        "totalFixtures": len(fixture_rows),
        "globalAverages": global_averages,
        "statistics": {
            **stats,
            "evaluatedCount": global_averages.get("evaluatedCount", 0),
        },
        "fixtures": fixture_rows,
    }

    if args.compare:
        summary["comparison"] = compare_engines_report(manifest, args.engine, args.compare)

    reports_dir = BENCHMARK_REPORTS_DIR
    reports_dir.mkdir(parents=True, exist_ok=True)

    write_json(reports_dir / "benchmark_summary.json", summary)
    html_path = reports_dir / "benchmark_report.html"
    html_path.write_text(render_report_html(summary), encoding="utf-8")

    print(f"Rapport : {html_path}")
    print(f"Résumé  : {reports_dir / 'benchmark_summary.json'}")
    print(f"Fixtures évaluées : {global_averages.get('evaluatedCount', 0)} / {len(fixture_rows)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
