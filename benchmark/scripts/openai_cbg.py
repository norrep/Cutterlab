"""
CBG OpenAI automation — Sprint M4

Configuration, sélection fixtures, garde-fous coûts.
Ne modifie pas le moteur Cutterlab.
"""

from __future__ import annotations

import base64
import hashlib
import json
import os
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from benchmark_lib import (
    BENCHMARK_ROOT,
    load_manifest,
    parse_manifest_entries,
    write_json,
)

ENV_PATH = BENCHMARK_ROOT / ".env"
SYSTEM_PROMPT_PATH = BENCHMARK_ROOT / "generator" / "openai_preannotate_system.txt"
DEFAULT_LIMIT = 10
MAX_LIMIT_WITHOUT_YES = 20


@dataclass
class OpenAIConfig:
    api_key: str
    image_model: str
    vision_model: str
    image_size: str = "1024x1024"

    @property
    def configured(self) -> bool:
        return bool(self.api_key and self.image_model and self.vision_model)


def _parse_env_file(path: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    if not path.is_file():
        return out
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        out[key.strip()] = value.strip()
    return out


def load_openai_config() -> OpenAIConfig:
    file_env = _parse_env_file(ENV_PATH)
    return OpenAIConfig(
        api_key=os.environ.get("OPENAI_API_KEY") or file_env.get("OPENAI_API_KEY", ""),
        image_model=os.environ.get("OPENAI_IMAGE_MODEL") or file_env.get("OPENAI_IMAGE_MODEL", ""),
        vision_model=os.environ.get("OPENAI_VISION_MODEL") or file_env.get("OPENAI_VISION_MODEL", ""),
        image_size=os.environ.get("OPENAI_IMAGE_SIZE") or file_env.get("OPENAI_IMAGE_SIZE", "1024x1024"),
    )


def prompt_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def read_prompt_text(fixture_dir: Path) -> str:
    path = fixture_dir / "prompt.md"
    if not path.is_file():
        return ""
    text = path.read_text(encoding="utf-8").strip()
    lines = [ln for ln in text.splitlines() if not ln.startswith("#")]
    return "\n".join(lines).strip() or text


def load_system_prompt() -> str:
    return SYSTEM_PROMPT_PATH.read_text(encoding="utf-8").strip()


def select_fixtures(
    *,
    family: str | None = None,
    category: str | None = None,
    fixture_ids: list[str] | None = None,
    limit: int | None = None,
) -> list[tuple[Any, Path]]:
    manifest = load_manifest()
    entries = parse_manifest_entries(manifest)
    id_set = set(fixture_ids or [])

    selected: list[tuple[Any, Path]] = []
    for entry in entries:
        if fixture_ids and entry.fixture_id not in id_set:
            continue
        if family and entry.family != family:
            continue
        if category and entry.category != category:
            continue
        directory = BENCHMARK_ROOT / entry.path
        if not directory.is_dir():
            continue
        if not (directory / "prompt.md").is_file():
            continue
        selected.append((entry, directory))
        if limit and len(selected) >= limit:
            break
    return selected


def check_limit_guard(limit: int, *, dry_run: bool, yes: bool) -> str | None:
    if limit > MAX_LIMIT_WITHOUT_YES and not dry_run and not yes:
        return (
            f"Limite {limit} > {MAX_LIMIT_WITHOUT_YES} — ajoutez --yes pour confirmer les appels API"
        )
    return None


def estimate_calls_image(fixtures: list[tuple[Any, Path]], *, overwrite: bool) -> int:
    n = 0
    for _, directory in fixtures:
        src = directory / "source.png"
        if src.exists() and not overwrite:
            continue
        if (directory / "source.svg").exists() and not (directory / "source.png").exists():
            meta_path = directory / "meta.json"
            if meta_path.is_file():
                meta = json.loads(meta_path.read_text(encoding="utf-8"))
                if meta.get("sourceType") == "svg":
                    continue
        n += 1
    return n


def estimate_calls_vision(fixtures: list[tuple[Any, Path]], *, overwrite: bool) -> int:
    n = 0
    for _, directory in fixtures:
        raster = directory / "source.png"
        if not raster.is_file():
            continue
        expected_path = directory / "expected.json"
        if expected_path.is_file() and not overwrite:
            data = json.loads(expected_path.read_text(encoding="utf-8"))
            if data.get("openaiPreannotation") and data.get("annotationStatus") == "partial":
                continue
        n += 1
    return n


def with_retries(fn: Callable[[], Any], *, max_attempts: int = 3, delay: float = 1.5) -> Any:
    last_exc: Exception | None = None
    for attempt in range(1, max_attempts + 1):
        try:
            return fn()
        except Exception as exc:
            last_exc = exc
            if attempt < max_attempts:
                time.sleep(delay * attempt)
    raise last_exc  # type: ignore[misc]


def get_openai_client(api_key: str):
    try:
        from openai import OpenAI
    except ImportError as exc:
        raise RuntimeError("Package openai requis : pip install openai") from exc
    return OpenAI(api_key=api_key)


def encode_image_base64(path: Path) -> tuple[str, str]:
    data = path.read_bytes()
    ext = path.suffix.lower()
    mime = {
        ".png": "image/png",
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".webp": "image/webp",
    }.get(ext, "image/png")
    return mime, base64.standard_b64encode(data).decode("ascii")


def merge_preannotation(
    expected: dict[str, Any],
    payload: dict[str, Any],
    *,
    model: str,
) -> dict[str, Any]:
    """Fusionne la réponse OpenAI — annotationStatus JAMAIS gold."""
    status = payload.get("annotationStatus", "partial")
    if status == "gold":
        status = "partial"

    merged = dict(expected)
    merged["annotationStatus"] = "partial"
    merged["openaiPreannotation"] = {
        "model": model,
        "annotatedAt": datetime.now(timezone.utc).isoformat(),
        "uncertainties": payload.get("uncertainties", []),
        "rawEstimatedCategory": payload.get("estimatedCategory"),
        "rawEstimatedDifficulty": payload.get("estimatedDifficulty"),
    }

    if payload.get("estimatedCategory"):
        merged["estimatedCategory"] = payload["estimatedCategory"]
    if payload.get("estimatedDifficulty") is not None:
        merged["estimatedDifficulty"] = payload["estimatedDifficulty"]

    exp_block = merged.get("expected") or {}
    if isinstance(exp_block, dict):
        for key, val in (payload.get("expected") or {}).items():
            if key in exp_block or key in (
                "multipleCandidates",
                "closedContour",
                "mainContour",
                "holes",
                "internalLines",
            ):
                exp_block[key] = val
        merged["expected"] = exp_block

    tools = payload.get("toolExpectations")
    if isinstance(tools, dict):
        merged["toolExpectations"] = tools

    insights = merged.get("expectedInsights") or []
    if payload.get("uncertainties"):
        for u in payload["uncertainties"]:
            insights.append({"level": "info", "code": "openai_uncertain", "message": str(u)})
    merged["expectedInsights"] = insights

    return merged


def append_notes(notes_path: Path, summary: str, uncertainties: list[str]) -> None:
    existing = notes_path.read_text(encoding="utf-8") if notes_path.is_file() else "# Notes\n"
    block = "\n\n## OpenAI pre-annotation\n\n" + summary.strip() + "\n"
    if uncertainties:
        block += "\n### Incertitudes\n\n"
        for u in uncertainties:
            block += f"- {u}\n"
    if "## OpenAI pre-annotation" not in existing:
        notes_path.write_text(existing.rstrip() + block, encoding="utf-8")
    else:
        head = existing.split("## OpenAI pre-annotation")[0].rstrip()
        notes_path.write_text(head + block, encoding="utf-8")


def update_meta_tags(meta_path: Path, tags: list[str], *, preannotate: bool) -> None:
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    existing = list(meta.get("tags") or [])
    for tag in tags:
        if tag and tag not in existing:
            existing.append(tag)
    if preannotate:
        existing.append("openai-preannotated")
    meta["tags"] = existing
    if preannotate:
        meta["annotationStatus"] = "partial"
    write_json(meta_path, meta)
