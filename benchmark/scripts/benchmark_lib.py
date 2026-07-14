"""
CBG shared library — Sprint M1

Utilitaires : fixtures, gold standard, scoring stub, comparaison moteur.
Ne modifie pas le moteur de détection.
"""

from __future__ import annotations

import json
import sys
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from core.artifacts_paths import benchmark_reports_dir, benchmark_results_dir  # noqa: E402

try:
    import yaml
except ImportError:
    yaml = None  # type: ignore

BENCHMARK_ROOT = Path(__file__).resolve().parents[1]
BENCHMARK_RESULTS_DIR = benchmark_results_dir()
BENCHMARK_REPORTS_DIR = benchmark_reports_dir()
GENERATOR_ROOT = BENCHMARK_ROOT / "generator"
MANIFEST_PATH = BENCHMARK_ROOT / "benchmark.json"

SOURCE_CANDIDATES = ("source.png", "source.jpg", "source.jpeg", "source.svg")
GROUND_TRUTH_FILE = "ground_truth.svg"
SCORE_DIMENSIONS = (
    "cropScore",
    "contourScore",
    "holesScore",
    "internalDetailsScore",
    "toolReadinessScore",
    "manufacturingScore",
    "humanCorrectionNeeded",
    "finalScore",
)


@dataclass
class FixtureEntry:
    fixture_id: str
    path: str
    family: str
    category: str
    subject: str
    profile: str
    difficulty: int
    source_type: str = "raster"
    release_gate: bool = False


@dataclass
class FixtureBundle:
    fixture_id: str
    directory: Path
    meta: dict[str, Any]
    expected: dict[str, Any]
    prompt: str
    notes: str
    annotation_status: str
    source_file: Path | None = None
    ground_truth: Path | None = None
    engine_result_dir: Path | None = None
    score: dict[str, Any] | None = None
    interpretation: dict[str, Any] | None = None
    detected_contour: Path | None = None


def load_yaml(path: Path) -> dict[str, Any]:
    if yaml is None:
        raise RuntimeError("PyYAML requis : pip install pyyaml")
    with path.open(encoding="utf-8") as f:
        data = yaml.safe_load(f)
    return data or {}


def load_manifest(path: Path | None = None) -> dict[str, Any]:
    p = path or MANIFEST_PATH
    if not p.exists():
        return {"fixtures": []}
    return json.loads(p.read_text(encoding="utf-8"))


def parse_manifest_entries(manifest: dict[str, Any]) -> list[FixtureEntry]:
    entries: list[FixtureEntry] = []
    for raw in manifest.get("fixtures", []):
        entries.append(
            FixtureEntry(
                fixture_id=raw["id"],
                path=raw["path"],
                family=raw.get("family", "synthetic"),
                category=raw.get("category", ""),
                subject=raw.get("subject", ""),
                profile=raw.get("profile", ""),
                difficulty=int(raw.get("difficulty", 3)),
                source_type=raw.get("sourceType", "raster"),
                release_gate=bool(raw.get("releaseGate", False)),
            )
        )
    return entries


def find_fixture_directory(fixture_id: str, manifest: dict[str, Any] | None = None) -> Path | None:
    manifest = manifest or load_manifest()
    for raw in manifest.get("fixtures", []):
        if raw["id"] == fixture_id:
            return BENCHMARK_ROOT / raw["path"]
    # Fallback : recherche par nom de dossier
    for base in (
        BENCHMARK_ROOT / "fixtures",
        BENCHMARK_ROOT / "incoming",
    ):
        if not base.exists():
            continue
        for path in base.rglob(fixture_id):
            if path.is_dir() and (path / "meta.json").exists():
                return path
    return None


def resolve_source_file(directory: Path) -> Path | None:
    for name in SOURCE_CANDIDATES:
        candidate = directory / name
        if candidate.exists():
            return candidate
    return None


def geometry_is_partial(expected: dict[str, Any]) -> bool:
    geometry = expected.get("geometry", {})
    for key in ("holes", "internalLines", "filledRegions", "islands"):
        if geometry.get(key):
            return True
    main = geometry.get("mainContour", {})
    if main.get("pathData"):
        return True
    return False


def detect_annotation_status(directory: Path, expected: dict[str, Any]) -> str:
    explicit = expected.get("annotationStatus")
    if explicit in ("none", "partial", "gold"):
        gt = directory / GROUND_TRUTH_FILE
        if explicit == "gold" and not gt.exists():
            return "partial"
        return explicit

    gt = directory / GROUND_TRUTH_FILE
    if gt.exists() and expected.get("annotationStatus") == "gold":
        return "gold"
    if gt.exists() or geometry_is_partial(expected):
        return "partial"
    return "none"


def load_fixture(
    directory: Path,
    *,
    engine_version: str | None = None,
) -> FixtureBundle:
    meta = json.loads((directory / "meta.json").read_text(encoding="utf-8"))
    expected = json.loads((directory / "expected.json").read_text(encoding="utf-8"))
    prompt = (directory / "prompt.md").read_text(encoding="utf-8") if (directory / "prompt.md").exists() else ""
    notes = (directory / "notes.md").read_text(encoding="utf-8") if (directory / "notes.md").exists() else ""
    fixture_id = meta.get("id", directory.name)
    annotation_status = detect_annotation_status(directory, expected)

    source_file = resolve_source_file(directory)
    ground_truth = directory / GROUND_TRUTH_FILE
    ground_truth = ground_truth if ground_truth.exists() else None

    engine_result_dir = None
    score = None
    interpretation = None
    detected_contour = None

    if engine_version:
        engine_result_dir = BENCHMARK_RESULTS_DIR / engine_version / fixture_id
        if engine_result_dir.exists():
            score_path = engine_result_dir / "score.json"
            if score_path.exists():
                score = json.loads(score_path.read_text(encoding="utf-8"))
            interp_path = engine_result_dir / "interpretation.json"
            if interp_path.exists():
                interpretation = json.loads(interp_path.read_text(encoding="utf-8"))
            contour_path = engine_result_dir / "detected_contour.svg"
            if contour_path.exists():
                detected_contour = contour_path

    return FixtureBundle(
        fixture_id=fixture_id,
        directory=directory,
        meta=meta,
        expected=expected,
        prompt=prompt,
        notes=notes,
        annotation_status=annotation_status,
        source_file=source_file,
        ground_truth=ground_truth,
        engine_result_dir=engine_result_dir,
        score=score,
        interpretation=interpretation,
        detected_contour=detected_contour,
    )


def empty_scores() -> dict[str, Any]:
    return {k: None for k in SCORE_DIMENSIONS}


def compute_stub_score(
    bundle: FixtureBundle,
    engine_version: str,
    *,
    score_method: str = "stub_v1",
) -> dict[str, Any]:
    """
    Score M1 partiel — sans géométrie complexe.
    - Présence résultats moteur → scores heuristiques basiques
    - Gold → placeholder 50–80 selon présence fichiers
    - humanCorrectionNeeded dérivé de expected + insights
    """
    scores = empty_scores()
    has_engine = bundle.engine_result_dir and bundle.engine_result_dir.exists()
    has_gt = bundle.ground_truth is not None
    status = bundle.annotation_status

    if not has_engine:
        return {
            "schemaVersion": "1.0.0",
            "engineVersion": engine_version,
            "fixtureId": bundle.fixture_id,
            "scoredAt": datetime.now(timezone.utc).isoformat(),
            "scoreMethod": score_method,
            "annotationStatusAtScore": status,
            "scores": scores,
            "notes": "Aucun résultat moteur — run engine puis rescorer",
        }

    # Heuristique légère M1
    base = 40.0 if status == "none" else 55.0 if status == "partial" else 70.0
    if bundle.detected_contour:
        base += 10.0
    if bundle.interpretation:
        base += 10.0
        conf = bundle.interpretation.get("confidence") or bundle.interpretation.get("drawingInterpretation", {}).get("confidence")
        if isinstance(conf, (int, float)):
            base += float(conf) * 10.0

    for key in (
        "cropScore",
        "contourScore",
        "holesScore",
        "internalDetailsScore",
        "toolReadinessScore",
        "manufacturingScore",
    ):
        scores[key] = round(min(100.0, base + (5 if has_gt else 0)), 1)

    scores["humanCorrectionNeeded"] = estimate_human_correction(bundle)
    dim_values = [scores[k] for k in SCORE_DIMENSIONS if k not in ("humanCorrectionNeeded", "finalScore") and scores[k] is not None]
    scores["finalScore"] = round(sum(dim_values) / len(dim_values), 1) if dim_values else None

    return {
        "schemaVersion": "1.0.0",
        "engineVersion": engine_version,
        "fixtureId": bundle.fixture_id,
        "scoredAt": datetime.now(timezone.utc).isoformat(),
        "scoreMethod": score_method,
        "annotationStatusAtScore": status,
        "scores": scores,
        "notes": "Score stub M1 — remplacer par métriques géométriques M2+",
    }


def estimate_human_correction(bundle: FixtureBundle) -> int:
    expected = bundle.expected
    difficulty = int(bundle.meta.get("difficulty", 3))
    flags = expected.get("interpretation", {})
    insights = expected.get("expectedInsights", [])

    level = 0
    if flags.get("multipleCandidates"):
        level = max(level, 2)
    geometry = expected.get("geometry", {})
    main = geometry.get("mainContour", {})
    if main.get("closed") is False:
        level = max(level, 2)
    for ins in insights:
        if ins.get("level") == "blocking":
            level = max(level, 3)
        elif ins.get("level") == "warning":
            level = max(level, 2)

    if difficulty >= 5 and not bundle.ground_truth:
        level = max(level, 2)
    if bundle.interpretation:
        warnings = bundle.interpretation.get("warnings") or bundle.interpretation.get("drawingInterpretation", {}).get("warnings", [])
        for w in warnings:
            if w.get("severity") == "blocking":
                level = max(level, 3)
            elif w.get("severity") == "warning":
                level = max(level, 2)

    return min(4, level)


def compare_engine_scores(
    scores_a: dict[str, Any],
    scores_b: dict[str, Any],
) -> dict[str, Any]:
    sa = scores_a.get("scores") or {}
    sb = scores_b.get("scores") or {}
    deltas: dict[str, float | None] = {}
    for key in SCORE_DIMENSIONS:
        va, vb = sa.get(key), sb.get(key)
        if va is None or vb is None:
            deltas[key] = None
        else:
            deltas[key] = round(float(vb) - float(va), 1)

    return {
        "engineA": scores_a.get("engineVersion"),
        "engineB": scores_b.get("engineVersion"),
        "fixtureId": scores_a.get("fixtureId"),
        "deltas": deltas,
    }


def relative_path_for_html(path: Path | None, html_dir: Path) -> str | None:
    if path is None or not path.exists():
        return None
    try:
        return Path(os_path_relpath(path, html_dir)).as_posix()
    except ValueError:
        return path.as_uri()


def os_path_relpath(path: Path, start: Path) -> str:
    import os

    return os.path.relpath(path, start)


def write_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
