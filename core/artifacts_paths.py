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
