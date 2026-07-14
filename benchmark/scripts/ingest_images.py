#!/usr/bin/env python3
"""
CBG Benchmark Ingestor — Sprint M3

Importe des images depuis incoming/raw/ vers fixtures/{family}/.

Usage:
    python benchmark/scripts/ingest_images.py --source benchmark/incoming/raw --family real_world
    python benchmark/scripts/ingest_images.py --source benchmark/incoming/raw --family real_world --run-engine engine_v0
    python benchmark/scripts/ingest_images.py --source benchmark/incoming/raw --family real_world --run-engine engine_v0 --report
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

from benchmark_lib import BENCHMARK_REPORTS_DIR, BENCHMARK_ROOT, load_manifest, load_yaml, write_json  # noqa: E402

ACCEPTED_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp", ".svg"}
RASTER_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp"}


@dataclass
class IngestResult:
    filename: str
    status: str  # created | skipped | failed
    fixture_id: str = ""
    message: str = ""
    entry: dict[str, Any] | None = None


def slugify_filename(filename: str) -> str:
    stem = Path(filename).stem.lower()
    slug = re.sub(r"[^a-z0-9]+", "_", stem)
    slug = re.sub(r"_+", "_", slug).strip("_")
    return slug or "image"


def existing_fixture_ids(manifest: dict[str, Any]) -> set[str]:
    return {f["id"] for f in manifest.get("fixtures", [])}


def allocate_fixture_id(
    family: str,
    slug: str,
    taken: set[str],
    *,
    overwrite: bool,
) -> str:
    base = f"{family}__{slug}"
    if overwrite or base not in taken:
        return base
    for n in range(2, 1000):
        candidate = f"{family}__{slug}_{n:03d}"
        if candidate not in taken:
            return candidate
    raise RuntimeError(f"Impossible d'allouer un id pour {slug}")


def family_root(family: str, config: dict[str, Any]) -> Path:
    families = config.get("families", {})
    if family not in families:
        raise ValueError(f"Famille inconnue : {family}. Valides : {', '.join(families)}")
    rel = families[family].get("root", f"fixtures/{family}")
    return BENCHMARK_ROOT / rel


def build_meta(
    *,
    fixture_id: str,
    family: str,
    source_type: str,
    original_filename: str,
    tags: list[str],
) -> dict[str, Any]:
    return {
        "id": fixture_id,
        "family": family,
        "sourceType": source_type,
        "originalFilename": original_filename,
        "category": family,
        "subject": slugify_filename(original_filename),
        "profile": "ingested",
        "difficulty": None,
        "annotationStatus": "none",
        "ingestVersion": "0.1.0",
        "createdAt": datetime.now(timezone.utc).isoformat(),
        "tags": tags,
        "imageGenerated": False,
        "promptOnly": False,
    }


def build_expected() -> dict[str, Any]:
    return {
        "schemaVersion": "1.0.0",
        "annotationStatus": "none",
        "adr021Compatible": True,
        "expected": {
            "mainContour": None,
            "holes": None,
            "internalLines": None,
            "multipleCandidates": None,
            "closedContour": None,
        },
        "toolExpectations": {
            "cutter": None,
            "outline_stamp": None,
            "solid_stamp": None,
            "roller": None,
            "rib": None,
            "future": None,
        },
    }


def build_prompt(original_filename: str) -> str:
    return f"# Real world fixture\n\nImported from: {original_filename}\n"


def build_notes(original_filename: str) -> str:
    return (
        "# Notes\n\n"
        "- Source: real world upload\n"
        f"- File: {original_filename}\n"
        "- Annotation: none\n"
    )


def copy_source_image(src: Path, dest_dir: Path) -> tuple[str, Path]:
    ext = src.suffix.lower()
    if ext == ".svg":
        dest = dest_dir / "source.svg"
        shutil.copy2(src, dest)
        return "svg", dest

    dest = dest_dir / "source.png"
    original = dest_dir / f"original{ext}"
    shutil.copy2(src, original)

    if ext == ".png":
        shutil.copy2(src, dest)
        return "raster", dest

    from PIL import Image

    with Image.open(src) as img:
        if img.mode not in ("RGB", "RGBA"):
            img = img.convert("RGBA")
        if img.mode == "RGBA":
            background = Image.new("RGB", img.size, (255, 255, 255))
            background.paste(img, mask=img.split()[3])
            img = background
        img.save(dest, format="PNG")
    return "raster", dest


def manifest_entry(
    *,
    fixture_id: str,
    rel_path: str,
    family: str,
    source_type: str,
) -> dict[str, Any]:
    slug = fixture_id.split("__", 1)[-1] if "__" in fixture_id else fixture_id
    return {
        "id": fixture_id,
        "path": rel_path.replace("\\", "/"),
        "family": family,
        "category": family,
        "subject": slug,
        "profile": "ingested",
        "difficulty": 3,
        "sourceType": source_type,
        "releaseGate": False,
    }


def update_manifest(manifest: dict[str, Any], new_entries: list[dict[str, Any]], config: dict) -> None:
    fixtures = list(manifest.get("fixtures", []))
    new_ids = {e["id"] for e in new_entries}
    fixtures = [f for f in fixtures if f["id"] not in new_ids]
    fixtures.extend(new_entries)

    families_count: dict[str, int] = {}
    for f in fixtures:
        fam = f.get("family", "unknown")
        families_count[fam] = families_count.get(fam, 0) + 1

    manifest["fixtures"] = fixtures
    manifest["generatedAt"] = datetime.now(timezone.utc).isoformat()
    manifest["statistics"] = {
        "totalFixtures": len(fixtures),
        "byFamily": families_count,
        "realWorldCount": families_count.get("real_world", 0),
    }
    if "families" not in manifest:
        manifest["families"] = config.get("families", {})


def ingest_file(
    image_path: Path,
    *,
    family: str,
    config: dict[str, Any],
    manifest: dict[str, Any],
    overwrite: bool,
    tags: list[str],
) -> IngestResult:
    if image_path.suffix.lower() not in ACCEPTED_EXTENSIONS:
        return IngestResult(image_path.name, "skipped", message="extension non supportée")

    taken = existing_fixture_ids(manifest)
    slug = slugify_filename(image_path.name)
    base_id = f"{family}__{slug}"

    if overwrite:
        fixture_id = base_id
        fixture_dir = family_root(family, config) / fixture_id
        if fixture_dir.exists():
            shutil.rmtree(fixture_dir)
    else:
        fixture_id = allocate_fixture_id(family, slug, taken, overwrite=False)
        fixture_dir = family_root(family, config) / fixture_id

    rel_path = fixture_dir.relative_to(BENCHMARK_ROOT)

    if fixture_dir.exists():
        return IngestResult(
            image_path.name,
            "skipped",
            fixture_id,
            "fixture existe déjà",
        )

    try:
        fixture_dir.mkdir(parents=True, exist_ok=True)
        source_type, _ = copy_source_image(image_path, fixture_dir)

        meta = build_meta(
            fixture_id=fixture_id,
            family=family,
            source_type=source_type,
            original_filename=image_path.name,
            tags=tags,
        )
        write_json(fixture_dir / "meta.json", meta)
        write_json(fixture_dir / "expected.json", build_expected())
        (fixture_dir / "prompt.md").write_text(build_prompt(image_path.name), encoding="utf-8")
        (fixture_dir / "notes.md").write_text(build_notes(image_path.name), encoding="utf-8")

        entry = manifest_entry(
            fixture_id=fixture_id,
            rel_path=str(rel_path),
            family=family,
            source_type=source_type,
        )
        return IngestResult(image_path.name, "created", fixture_id, entry=entry)
    except Exception as exc:
        if fixture_dir.exists():
            shutil.rmtree(fixture_dir, ignore_errors=True)
        return IngestResult(image_path.name, "failed", message=str(exc))


def parse_tags(raw: str | None) -> list[str]:
    if not raw:
        return []
    return [t.strip() for t in raw.split(",") if t.strip()]


def run_engine_on_fixtures(fixture_ids: list[str], engine: str) -> None:
    from engine_runner import run_fixture

    manifest = load_manifest()
    id_to_path = {f["id"]: f["path"] for f in manifest.get("fixtures", [])}

    for fid in fixture_ids:
        rel = id_to_path.get(fid)
        if not rel:
            print(f"  [×] {fid}: absent du manifest")
            continue
        outcome = run_fixture(BENCHMARK_ROOT / rel, engine_version=engine)
        sym = {"ok": "+", "skipped": "·", "failed": "×"}.get(outcome.status, "?")
        suffix = f" — {outcome.message}" if outcome.message else ""
        print(f"  [{sym}] {fid}: {outcome.status}{suffix}")


def generate_report(engine: str) -> Path:
    import generate_report as report_mod

    argv_bak = sys.argv
    try:
        sys.argv = ["generate_report.py", "--engine", engine]
        report_mod.main()
    finally:
        sys.argv = argv_bak
    return BENCHMARK_REPORTS_DIR / "benchmark_report.html"


def collect_images(source: Path) -> list[Path]:
    if not source.is_dir():
        raise FileNotFoundError(f"Dossier source introuvable : {source}")
    files = [
        p
        for p in sorted(source.iterdir())
        if p.is_file() and p.suffix.lower() in ACCEPTED_EXTENSIONS
    ]
    return files


def main() -> int:
    parser = argparse.ArgumentParser(description="CBG — ingest images into benchmark fixtures")
    parser.add_argument(
        "--source",
        type=Path,
        default=BENCHMARK_ROOT / "incoming" / "raw",
        help="Dossier contenant les images à importer",
    )
    parser.add_argument(
        "--family",
        default="real_world",
        help="Famille benchmark (real_world, failure_cases, …)",
    )
    parser.add_argument("--tags", help="Tags comma-separated pour meta.json")
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Écraser une fixture existante de même id de base",
    )
    parser.add_argument("--run-engine", metavar="ENGINE", help="Ex. engine_v0")
    parser.add_argument("--report", action="store_true", help="Générer benchmark_report.html")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    source = args.source.resolve()
    if not source.is_absolute():
        source = (Path.cwd() / source).resolve()

    config = load_yaml(BENCHMARK_ROOT / "generator" / "config.yaml")
    manifest = load_manifest()
    tags = parse_tags(args.tags)

    images = collect_images(source)
    results: list[IngestResult] = []
    new_entries: list[dict[str, Any]] = []
    created_ids: list[str] = []

    print(f"Ingestion depuis {source} -> family={args.family}")
    print(f"Images trouvées : {len(images)}\n")

    for image_path in images:
        if args.dry_run:
            slug = slugify_filename(image_path.name)
            fid = allocate_fixture_id(
                args.family, slug, existing_fixture_ids(manifest), overwrite=args.overwrite
            )
            print(f"  [dry-run] {image_path.name} -> {fid}")
            results.append(IngestResult(image_path.name, "created", fid))
            continue

        result = ingest_file(
            image_path,
            family=args.family,
            config=config,
            manifest=manifest,
            overwrite=args.overwrite,
            tags=tags,
        )
        results.append(result)
        if result.status == "created" and result.entry:
            new_entries.append(result.entry)
            created_ids.append(result.entry["id"])
            print(f"  [+] {image_path.name} -> {result.entry['id']}")
        elif result.status == "skipped":
            print(f"  [·] {image_path.name}: {result.message or 'ignoré'}")
        else:
            print(f"  [×] {image_path.name}: {result.message}")

    if not args.dry_run and new_entries:
        update_manifest(manifest, new_entries, config)
        write_json(BENCHMARK_ROOT / "benchmark.json", manifest)

    created = sum(1 for r in results if r.status == "created")
    skipped = sum(1 for r in results if r.status == "skipped")
    failed = sum(1 for r in results if r.status == "failed")

    print("\n--- Résumé ---")
    print(f"  Images trouvées   : {len(images)}")
    print(f"  Fixtures créées   : {created}")
    print(f"  Ignorées          : {skipped}")
    print(f"  Échecs            : {failed}")

    report_path: Path | None = None

    if args.run_engine and created_ids and not args.dry_run:
        print(f"\nRun moteur ({args.run_engine})…")
        run_engine_on_fixtures(created_ids, args.run_engine)

    if args.report and not args.dry_run:
        engine = args.run_engine or "engine_v0"
        print(f"\nGénération rapport ({engine})…")
        report_path = generate_report(engine)
        print(f"  Rapport : {report_path}")

    if created:
        print("\nCommande suivante recommandée :")
        if not args.run_engine:
            print(
                f"  python benchmark/scripts/run_engine.py --engine engine_v0 "
                f"--family {args.family}"
            )
        elif not args.report:
            print(f"  python benchmark/scripts/generate_report.py --engine {args.run_engine or 'engine_v0'}")
        else:
            print(f"  python benchmark/scripts/view_benchmark.py --fixture-id {created_ids[0]} --engine {args.run_engine or 'engine_v0'} --open")
    elif len(images) == 0:
        print("\nDéposez des fichiers .png .jpg .jpeg .webp .svg dans :")
        print(f"  {BENCHMARK_ROOT / 'incoming' / 'raw'}")

    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
