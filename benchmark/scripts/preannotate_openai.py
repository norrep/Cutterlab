#!/usr/bin/env python3
"""
CBG — pré-annotation Vision OpenAI (Sprint M4).

annotationStatus reste toujours "partial" — jamais "gold".

Usage:
    python benchmark/scripts/preannotate_openai.py --family synthetic --limit 10 --dry-run
    python benchmark/scripts/preannotate_openai.py --fixture-id real_world__feuille_test --yes
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

from benchmark_lib import write_json  # noqa: E402
from openai_cbg import (  # noqa: E402
    DEFAULT_LIMIT,
    append_notes,
    check_limit_guard,
    encode_image_base64,
    estimate_calls_vision,
    get_openai_client,
    load_openai_config,
    load_system_prompt,
    merge_preannotation,
    select_fixtures,
    update_meta_tags,
    with_retries,
)


def should_skip_preannotate(directory: Path, *, overwrite: bool) -> str | None:
    raster = directory / "source.png"
    if not raster.is_file():
        if (directory / "source.svg").is_file():
            return "source.svg — vision raster uniquement en M4"
        return "source.png absent"
    expected_path = directory / "expected.json"
    if expected_path.is_file() and not overwrite:
        data = json.loads(expected_path.read_text(encoding="utf-8"))
        if data.get("annotationStatus") == "gold":
            return "fixture gold — skip"
        if data.get("openaiPreannotation"):
            return "déjà pré-annoté (utiliser --overwrite)"
    return None


def call_vision_preannotate(client, config, image_path: Path) -> dict:
    system = load_system_prompt()
    mime, b64 = encode_image_base64(image_path)

    def _call():
        response = client.chat.completions.create(
            model=config.vision_model,
            messages=[
                {"role": "system", "content": system},
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "text",
                            "text": (
                                "Analyse cette image pour le benchmark Cutterlab. "
                                "JSON uniquement."
                            ),
                        },
                        {
                            "type": "image_url",
                            "image_url": {"url": f"data:{mime};base64,{b64}"},
                        },
                    ],
                },
            ],
            response_format={"type": "json_object"},
        )
        raw = response.choices[0].message.content or "{}"
        return json.loads(raw)

    return with_retries(_call)


def run_preannotate(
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
    est = estimate_calls_vision(fixtures, overwrite=overwrite)

    print(f"Fixtures candidates : {len(fixtures)}")
    print(f"Appels Vision API estimes : {est}")
    if dry_run:
        print("Mode dry-run — aucun appel API\n")

    config = load_openai_config()
    if not dry_run and not config.configured:
        print(
            "ERREUR: renseignez OPENAI_API_KEY, OPENAI_IMAGE_MODEL, OPENAI_VISION_MODEL "
            "dans benchmark/.env",
            file=sys.stderr,
        )
        return 1

    client = get_openai_client(config.api_key) if not dry_run else None
    stats = {"ok": 0, "skipped": 0, "failed": 0}

    for entry, directory in fixtures:
        skip = should_skip_preannotate(directory, overwrite=overwrite)
        if skip:
            stats["skipped"] += 1
            print(f"  [.] {entry.fixture_id}: {skip}")
            continue

        if dry_run:
            stats["ok"] += 1
            print(f"  [dry-run] {entry.fixture_id}: preannotate")
            continue

        try:
            assert client is not None
            payload = call_vision_preannotate(client, config, directory / "source.png")
            if payload.get("annotationStatus") == "gold":
                payload["annotationStatus"] = "partial"

            expected_path = directory / "expected.json"
            expected = (
                json.loads(expected_path.read_text(encoding="utf-8"))
                if expected_path.is_file()
                else {"annotationStatus": "none", "expected": {}, "toolExpectations": {}}
            )
            merged = merge_preannotation(expected, payload, model=config.vision_model)
            write_json(expected_path, merged)

            summary = payload.get("summaryNotes") or "Pré-annotation OpenAI (partial)."
            append_notes(
                directory / "notes.md",
                summary,
                list(payload.get("uncertainties") or []),
            )
            tags = list(payload.get("tags") or [])
            if payload.get("estimatedCategory"):
                tags.append(str(payload["estimatedCategory"]))
            update_meta_tags(directory / "meta.json", tags, preannotate=True)

            stats["ok"] += 1
            print(f"  [+] {entry.fixture_id}: expected.json -> partial")
        except Exception as exc:
            stats["failed"] += 1
            print(f"  [x] {entry.fixture_id}: {exc}")

    print(
        f"\nRésumé: ok={stats['ok']} skipped={stats['skipped']} failed={stats['failed']}"
    )
    if stats["ok"] and not dry_run:
        print("Suivant: python benchmark/scripts/run_engine.py --engine engine_v0 --family ...")
    return 0 if stats["failed"] == 0 else 1


def main() -> int:
    parser = argparse.ArgumentParser(description="CBG OpenAI vision pre-annotation")
    parser.add_argument("--family")
    parser.add_argument("--category")
    parser.add_argument("--fixture-id", action="append")
    parser.add_argument("--limit", type=int, default=DEFAULT_LIMIT)
    parser.add_argument("--overwrite", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--yes", action="store_true")
    args = parser.parse_args()

    return run_preannotate(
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
