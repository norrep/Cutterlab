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
