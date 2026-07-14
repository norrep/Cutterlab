"""
Centralized paths for local diagnostics, captures, and mesh exports.

Override the root with CUTTERLAB_ARTIFACTS_DIR (outside the repo recommended), e.g.:
  CUTTERLAB_ARTIFACTS_DIR=C:\\Users\\clema\\Documents\\Cutterlab-dev-artifacts

Default remains <repo>/tmp for backward compatibility. Scripts should prefer
artifacts_subdir() over hard-coded tmp/ paths (migration in progress).
"""

from __future__ import annotations

import os
from pathlib import Path

from config import PROJECT_ROOT

_DEFAULT = PROJECT_ROOT / "tmp"
_env = os.environ.get("CUTTERLAB_ARTIFACTS_DIR", "").strip()
ARTIFACTS_DIR = Path(_env).expanduser().resolve() if _env else _DEFAULT


def artifacts_subdir(name: str) -> Path:
    """Return ARTIFACTS_DIR / name, creating parents on first use."""
    path = ARTIFACTS_DIR / name
    path.mkdir(parents=True, exist_ok=True)
    return path


def benchmark_results_dir() -> Path:
    """Engine run outputs (scores, contours) — outside repo when CUTTERLAB_ARTIFACTS_DIR is set."""
    return artifacts_subdir("benchmark/results")


def benchmark_reports_dir() -> Path:
    """HTML/JSON benchmark reports — outside repo when CUTTERLAB_ARTIFACTS_DIR is set."""
    return artifacts_subdir("benchmark/reports")


def public_preview_dir(*parts: str) -> Path:
    """Static dev fixtures served by Next.js public/. Generation scripts should not write here by default."""
    return PROJECT_ROOT / "apps" / "web" / "public" / "preview" / Path(*parts)


def dev_artifacts_url(*parts: str) -> str:
    """URL path for the dev-only artifacts API (apps/web, development only)."""
    return "/api/dev/artifacts/" + "/".join(parts)


def resolve_script_output(path: Path | str, *, root: Path = PROJECT_ROOT) -> Path:
    """Resolve CLI --out: absolute paths as-is, relative paths under repo root."""
    p = Path(path)
    return p if p.is_absolute() else root / p
