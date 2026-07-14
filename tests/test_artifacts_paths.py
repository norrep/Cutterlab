"""CUTTERLAB_ARTIFACTS_DIR — optional external root, tmp/ fallback."""

from __future__ import annotations

import importlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def test_default_artifacts_dir_points_to_repo_tmp() -> None:
    import core.artifacts_paths as ap

    from config import PROJECT_ROOT

    assert ap.ARTIFACTS_DIR == PROJECT_ROOT / "tmp"


def test_artifacts_subdir_creates_directory(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("CUTTERLAB_ARTIFACTS_DIR", str(tmp_path / "My Artifacts Dir"))
    import core.artifacts_paths as ap

    importlib.reload(ap)

    sub = ap.artifacts_subdir("captures")
    assert sub == (tmp_path / "My Artifacts Dir" / "captures").resolve()
    assert sub.is_dir()


def test_benchmark_dirs_use_artifacts_root(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("CUTTERLAB_ARTIFACTS_DIR", str(tmp_path / "external artifacts"))
    import core.artifacts_paths as ap

    importlib.reload(ap)

    results = ap.benchmark_results_dir()
    reports = ap.benchmark_reports_dir()
    assert results == (tmp_path / "external artifacts" / "benchmark" / "results").resolve()
    assert reports == (tmp_path / "external artifacts" / "benchmark" / "reports").resolve()
    assert results.is_dir()
    assert reports.is_dir()


def test_dev_artifacts_url() -> None:
    from core.artifacts_paths import dev_artifacts_url

    assert dev_artifacts_url("production-validation-fixtures", "test-star", "production.glb") == (
        "/api/dev/artifacts/production-validation-fixtures/test-star/production.glb"
    )
