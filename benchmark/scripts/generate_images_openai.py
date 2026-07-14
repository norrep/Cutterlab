#!/usr/bin/env python3
"""
CBG — génération d'images via OpenAI Image API (Sprint M4).

Usage:
    python benchmark/scripts/generate_images_openai.py --family synthetic --limit 10 --dry-run
    python benchmark/scripts/generate_images_openai.py --family synthetic --limit 20 --yes
    python benchmark/scripts/generate_images_openai.py --fixture-id simple_shapes__star__baseline_perfect
"""

from __future__ import annotations

import argparse
import base64
import json
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

from benchmark_lib import write_json  # noqa: E402
from openai_cbg import (  # noqa: E402
    DEFAULT_LIMIT,
    check_limit_guard,
    estimate_calls_image,
    get_openai_client,
    load_openai_config,
    prompt_hash,
    read_prompt_text,
    select_fixtures,
    with_retries,
)


def should_skip_generation(directory: Path, *, overwrite: bool) -> str | None:
    png = directory / "source.png"
    if png.exists() and not overwrite:
        return "source.png existe (utiliser --overwrite)"
    meta_path = directory / "meta.json"
    if meta_path.is_file():
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        if meta.get("sourceType") == "svg" and (directory / "source.svg").exists():
            return "fixture SVG — pas de génération raster"
    prompt = read_prompt_text(directory)
    if not prompt or prompt.startswith("# SVG fixture"):
        return "prompt vide ou SVG-only"
    return None


def generate_image_bytes(client, config, prompt: str) -> bytes:
    def _call():
        response = client.images.generate(
            model=config.image_model,
            prompt=prompt,
            size=config.image_size,
            n=1,
        )
        item = response.data[0]
        if getattr(item, "b64_json", None):
            return base64.standard_b64decode(item.b64_json)
        if getattr(item, "url", None):
            with urllib.request.urlopen(item.url, timeout=120) as resp:
                return resp.read()
        raise RuntimeError("Réponse OpenAI sans b64_json ni url")

    return with_retries(_call)


def update_meta_generation(meta_path: Path, *, model: str, phash: str) -> None:
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    meta["imageGenerated"] = True
    meta["promptOnly"] = False
    meta["sourceType"] = "raster"
    meta["openaiGeneration"] = {
        "generator": "openai",
        "model": model,
        "generatedAt": datetime.now(timezone.utc).isoformat(),
        "promptHash": phash,
    }
    write_json(meta_path, meta)


def run_generation(
    *,
    family: str | None,
    category: str | None,
    fixture_ids: list[str] | None,
    limit: int,
    overwrite: bool,
    dry_run: bool,
    yes: bool,
) -> int:
    guard = check_limit_guard(limit, dry_run=dry_run, yes=yes)
    if guard:
        print(f"ERREUR: {guard}", file=sys.stderr)
        return 1

    fixtures = select_fixtures(
        family=family, category=category, fixture_ids=fixture_ids, limit=limit
    )
    est = estimate_calls_image(fixtures, overwrite=overwrite)

    print(f"Fixtures candidates : {len(fixtures)}")
    print(f"Appels Image API estimes : {est}")
    if dry_run:
        print("Mode dry-run — aucun appel API\n")

    config = load_openai_config()
    if not dry_run and not config.configured:
        print(
            "ERREUR: renseignez OPENAI_API_KEY, OPENAI_IMAGE_MODEL, OPENAI_VISION_MODEL "
            "dans benchmark/.env (voir .env.example)",
            file=sys.stderr,
        )
        return 1

    client = get_openai_client(config.api_key) if not dry_run else None

    stats = {"ok": 0, "skipped": 0, "failed": 0}

    for entry, directory in fixtures:
        skip = should_skip_generation(directory, overwrite=overwrite)
        if skip:
            stats["skipped"] += 1
            print(f"  [.] {entry.fixture_id}: {skip}")
            continue

        prompt = read_prompt_text(directory)
        phash = prompt_hash(prompt)

        if dry_run:
            stats["ok"] += 1
            print(f"  [dry-run] {entry.fixture_id}: {len(prompt)} chars, hash={phash}")
            continue

        try:
            assert client is not None
            image_bytes = generate_image_bytes(client, config, prompt)
            out = directory / "source.png"
            out.write_bytes(image_bytes)
            meta_path = directory / "meta.json"
            if meta_path.is_file():
                update_meta_generation(meta_path, model=config.image_model, phash=phash)
            stats["ok"] += 1
            print(f"  [+] {entry.fixture_id}: source.png ({len(image_bytes)} bytes)")
        except Exception as exc:
            stats["failed"] += 1
            print(f"  [x] {entry.fixture_id}: {exc}")

    print(
        f"\nRésumé: ok={stats['ok']} skipped={stats['skipped']} failed={stats['failed']}"
    )
    if stats["ok"] and not dry_run:
        print("Suivant: python benchmark/scripts/preannotate_openai.py --family ... --limit ...")
    return 0 if stats["failed"] == 0 else 1


def main() -> int:
    parser = argparse.ArgumentParser(description="CBG OpenAI image generation")
    parser.add_argument("--family")
    parser.add_argument("--category")
    parser.add_argument("--fixture-id", action="append")
    parser.add_argument("--limit", type=int, default=DEFAULT_LIMIT)
    parser.add_argument("--overwrite", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--yes", action="store_true", help="Confirmer limit > 20")
    args = parser.parse_args()

    return run_generation(
        family=args.family,
        category=args.category,
        fixture_ids=args.fixture_id,
        limit=args.limit,
        overwrite=args.overwrite,
        dry_run=args.dry_run,
        yes=args.yes,
    )


if __name__ == "__main__":
    raise SystemExit(main())
