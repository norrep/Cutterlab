#!/usr/bin/env python3
"""
CBG Benchmark Visualizer — Sprint M1

Génère une page HTML statique pour inspecter une fixture.

Usage:
    python benchmark/scripts/view_benchmark.py --fixture-id simple_shapes__circle__baseline_perfect
    python benchmark/scripts/view_benchmark.py --path fixtures/synthetic/simple_shapes/circle/...
    python benchmark/scripts/view_benchmark.py --fixture-id ... --engine engine_v0 --open
"""

from __future__ import annotations

import argparse
import html
import sys
import webbrowser
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from benchmark_lib import (  # noqa: E402
    BENCHMARK_REPORTS_DIR,
    BENCHMARK_ROOT,
    find_fixture_directory,
    load_fixture,
    load_manifest,
    relative_path_for_html,
)


def _badge(text: str, css: str) -> str:
    return f'<span class="badge {css}">{html.escape(text)}</span>'


def _file_row(label: str, path: Path | None, html_dir: Path) -> str:
    if path and path.exists():
        rel = relative_path_for_html(path, html_dir)
        return f'<tr><td>{html.escape(label)}</td><td><a href="{rel}">{html.escape(path.name)}</a></td></tr>'
    return f'<tr><td>{html.escape(label)}</td><td class="muted">— absent</td></tr>'


def render_fixture_html(bundle, engine_version: str | None) -> str:
    out_dir = BENCHMARK_REPORTS_DIR / "views"
    out_dir.mkdir(parents=True, exist_ok=True)
    html_dir = out_dir

    status = bundle.annotation_status
    status_css = {"none": "gray", "partial": "amber", "gold": "green"}.get(status, "gray")

    scores_block = "<p class='muted'>Aucun score — lancer le moteur puis generate_report.py</p>"
    if bundle.score:
        rows = ""
        for key, val in (bundle.score.get("scores") or {}).items():
            rows += f"<tr><td>{html.escape(key)}</td><td>{html.escape(str(val))}</td></tr>"
        scores_block = f"<table class='data'>{rows}</table>"

    diff_block = ""
    if bundle.ground_truth and bundle.detected_contour:
        diff_block = """
        <section>
          <h2>Diff</h2>
          <p class="muted">Comparaison visuelle M1 — overlay géométrique en M2+.</p>
          <div class="grid-2">
            <div><h3>Ground truth</h3>{gt}</div>
            <div><h3>Détecté</h3>{det}</div>
          </div>
        </section>
        """.format(
            gt=_img_or_svg(bundle.ground_truth, html_dir),
            det=_img_or_svg(bundle.detected_contour, html_dir),
        )

    meta_rows = ""
    for k, v in sorted(bundle.meta.items()):
        meta_rows += f"<tr><td>{html.escape(str(k))}</td><td>{html.escape(str(v))}</td></tr>"

    page = f"""<!DOCTYPE html>
<html lang="fr">
<head>
  <meta charset="utf-8"/>
  <title>CBG — {html.escape(bundle.fixture_id)}</title>
  <style>
    body {{ font-family: system-ui, sans-serif; margin: 2rem; background: #fafaf8; color: #1a1a1a; }}
    h1 {{ font-size: 1.4rem; }}
    section {{ background: #fff; border: 1px solid #e8e8e4; border-radius: 8px; padding: 1rem 1.25rem; margin-bottom: 1rem; }}
    .badge {{ display: inline-block; padding: 0.15rem 0.5rem; border-radius: 4px; font-size: 0.75rem; font-weight: 600; }}
    .badge.gray {{ background: #eee; }}
    .badge.amber {{ background: #fef3c7; }}
    .badge.green {{ background: #dcfce7; }}
    .muted {{ color: #666; }}
    pre {{ white-space: pre-wrap; background: #f4f4f0; padding: 0.75rem; border-radius: 6px; font-size: 0.85rem; }}
    table.data {{ border-collapse: collapse; width: 100%; }}
    table.data td, table.data th {{ border-bottom: 1px solid #eee; padding: 0.35rem 0.5rem; text-align: left; }}
    .grid-2 {{ display: grid; grid-template-columns: 1fr 1fr; gap: 1rem; }}
    img, object {{ max-width: 100%; border: 1px solid #ddd; border-radius: 4px; }}
  </style>
</head>
<body>
  <h1>{html.escape(bundle.fixture_id)}</h1>
  <p>
    {_badge(status, status_css)}
    {_badge(f"difficulté {bundle.meta.get('difficulty', '?')}", "gray")}
    {_badge(bundle.meta.get("family", ""), "gray")}
    {f"{_badge('engine: ' + engine_version, 'gray')}" if engine_version else ""}
  </p>

  <section>
    <h2>Fichiers</h2>
    <table class="data">
      {_file_row("source", bundle.source_file, html_dir)}
      {_file_row("ground_truth.svg", bundle.ground_truth, html_dir)}
      {_file_row("detected_contour.svg", bundle.detected_contour, html_dir)}
    </table>
  </section>

  <section>
    <h2>Prompt</h2>
    <pre>{html.escape(bundle.prompt.strip())}</pre>
  </section>

  <section>
    <h2>Source</h2>
    {_img_or_svg(bundle.source_file, html_dir) if bundle.source_file else "<p class='muted'>source.png / source.svg absent</p>"}
  </section>

  <section>
    <h2>Ground truth</h2>
    {_img_or_svg(bundle.ground_truth, html_dir) if bundle.ground_truth else "<p class='muted'>ground_truth.svg absent — annotationStatus: none</p>"}
  </section>

  {diff_block}

  <section>
    <h2>Scores</h2>
    {scores_block}
  </section>

  <section>
    <h2>Meta</h2>
    <table class="data">{meta_rows}</table>
  </section>

  <section>
    <h2>Notes</h2>
    <pre>{html.escape(bundle.notes.strip())}</pre>
  </section>

  <section>
    <h2>expected.json</h2>
    <pre>{html.escape(__import__('json').dumps(bundle.expected, indent=2, ensure_ascii=False))}</pre>
  </section>
</body>
</html>
"""
    return page


def _img_or_svg(path: Path | None, html_dir: Path) -> str:
    if not path or not path.exists():
        return ""
    rel = relative_path_for_html(path, html_dir)
    if path.suffix.lower() in (".png", ".jpg", ".jpeg"):
        return f'<img src="{rel}" alt="{html.escape(path.name)}"/>'
    return f'<object data="{rel}" type="image/svg+xml" width="100%"></object>'


def main() -> int:
    parser = argparse.ArgumentParser(description="CBG Benchmark Visualizer")
    parser.add_argument("--fixture-id", help="ID fixture (manifest)")
    parser.add_argument("--path", type=Path, help="Chemin dossier fixture")
    parser.add_argument("--engine", help="Version moteur (ex. engine_v0)")
    parser.add_argument("--output", type=Path, help="Fichier HTML de sortie")
    parser.add_argument("--open", action="store_true", help="Ouvrir dans le navigateur")
    args = parser.parse_args()

    directory: Path | None = args.path
    if args.fixture_id and not directory:
        manifest = load_manifest()
        directory = find_fixture_directory(args.fixture_id, manifest)
        if not directory:
            print(f"Fixture introuvable : {args.fixture_id}", file=sys.stderr)
            return 1

    if not directory or not directory.exists():
        print("Spécifier --fixture-id ou --path", file=sys.stderr)
        return 1

    bundle = load_fixture(directory.resolve(), engine_version=args.engine)
    page = render_fixture_html(bundle, args.engine)

    out = args.output
    if not out:
        out = BENCHMARK_REPORTS_DIR / "views" / f"{bundle.fixture_id}.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page, encoding="utf-8")
    print(f"Vue générée : {out}")

    if args.open:
        webbrowser.open(out.as_uri())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
