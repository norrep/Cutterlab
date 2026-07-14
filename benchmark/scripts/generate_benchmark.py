#!/usr/bin/env python3
"""
Cutterlab Benchmark Generator (CBG) — Sprint M0

Génère prompts et métadonnées pour le benchmark Drawing Interpretation Engine.
Ne produit AUCUNE image et n'appelle AUCUN moteur IA.

Usage:
    python benchmark/scripts/generate_benchmark.py
    python benchmark/scripts/generate_benchmark.py --dry-run
    python benchmark/scripts/generate_benchmark.py --family synthetic
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

try:
    import yaml
except ImportError:
    print(
        "PyYAML requis : pip install pyyaml",
        file=sys.stderr,
    )
    sys.exit(1)


BENCHMARK_ROOT = Path(__file__).resolve().parents[1]
GENERATOR_ROOT = BENCHMARK_ROOT / "generator"


@dataclass
class VariantSelection:
    paper: str
    lighting: str
    capture: str
    drawing: str
    traits: list[str] = field(default_factory=list)


@dataclass
class FixtureSpec:
    fixture_id: str
    family: str
    category: str
    subject: str
    profile_id: str
    difficulty: int
    difficulty_score: float
    template: str
    source_type: str
    variants: VariantSelection
    prompt_subject: str
    prompt_override: str | None = None
    release_gate: bool = False
    notes: str = ""
    reference_category: str | None = None


def load_yaml(path: Path) -> dict[str, Any]:
    with path.open(encoding="utf-8") as f:
        data = yaml.safe_load(f)
    return data or {}


def deep_get(dims: dict, dimension: str, key: str) -> dict[str, Any]:
    return dims.get(dimension, {}).get(key, {})


def compute_difficulty_score(
    profile: dict,
    variants_data: dict,
    difficulties_data: dict,
    category_id: str,
    family: str,
) -> float:
    dims = variants_data["dimensions"]
    score = float(difficulties_data.get("base_difficulty", 1.0))

    for dim in ("paper", "lighting", "capture", "drawing"):
        key = profile.get(dim)
        if key:
            score += float(deep_get(dims, dim, key).get("difficulty_modifier", 0))

    traits_dim = dims.get("traits", {})
    for trait in profile.get("traits", []):
        score += float(traits_dim.get(trait, {}).get("difficulty_modifier", 0))

    ctx = difficulties_data.get("context_modifiers", {}).get("category", {})
    score += float(ctx.get(category_id, 0))
    score += float(ctx.get(family, 0))

    return score


def score_to_bucket(score: float, difficulties_data: dict) -> int:
    buckets = difficulties_data.get("buckets", {})
    for level in sorted(int(k) for k in buckets.keys()):
        b = buckets.get(level) or buckets.get(str(level), {})
        if b.get("min", 0) <= score <= b.get("max", 99):
            return level
    return max(1, min(5, math.ceil(score)))


def select_profiles_for_subject(
    category_id: str,
    category: dict,
    variants_data: dict,
    difficulties_data: dict,
    limit: int,
) -> list[tuple[str, dict]]:
    all_profiles: dict[str, dict] = variants_data.get("profiles", {})
    overrides = variants_data.get("compatibility", {}).get("category_overrides", {})
    cat_override = overrides.get(category_id, {})

    exclude = set(cat_override.get("exclude_profiles", []))
    prefer = cat_override.get("prefer_profiles", [])

    avg_diff = float(category.get("average_difficulty", 2.5))

    candidates: list[tuple[str, dict, float]] = []
    for pid, profile in all_profiles.items():
        if pid in exclude:
            continue
        score = compute_difficulty_score(
            profile, variants_data, difficulties_data, category_id, "synthetic"
        )
        candidates.append((pid, profile, score))

    # Trier : profils préférés d'abord, puis proximité à la difficulté moyenne catégorie
    def sort_key(item: tuple[str, dict, float]) -> tuple:
        pid, _, score = item
        prefer_rank = 0 if pid in prefer else 1
        return (prefer_rank, abs(score - avg_diff), pid)

    candidates.sort(key=sort_key)

    # Assurer baseline_perfect en premier si disponible
    ordered: list[tuple[str, dict]] = []
    seen: set[str] = set()
    for preferred in ["baseline_perfect"] + prefer:
        for pid, profile, _ in candidates:
            if pid == preferred and pid not in seen:
                ordered.append((pid, profile))
                seen.add(pid)
    for pid, profile, _ in candidates:
        if pid not in seen:
            ordered.append((pid, profile))
            seen.add(pid)
        if len(ordered) >= limit:
            break

    return ordered[:limit]


def render_prompt(
    template_name: str,
    subject_text: str,
    variants: VariantSelection,
    variants_data: dict,
    trait_suffixes: list[str],
) -> str:
    dims = variants_data["dimensions"]
    template_path = GENERATOR_ROOT / "prompt_templates" / f"{template_name}.txt"
    if not template_path.exists():
        template_path = GENERATOR_ROOT / "prompt_templates" / "default.txt"
    template = template_path.read_text(encoding="utf-8")

    trait_suffix = "\n".join(s for s in trait_suffixes if s).strip()

    replacements = {
        "subject": subject_text,
        "paper": deep_get(dims, "paper", variants.paper).get("prompt", variants.paper),
        "lighting": deep_get(dims, "lighting", variants.lighting).get(
            "prompt", variants.lighting
        ),
        "capture": deep_get(dims, "capture", variants.capture).get(
            "prompt", variants.capture
        ),
        "drawing": deep_get(dims, "drawing", variants.drawing).get(
            "prompt", variants.drawing
        ),
        "trait_suffix": trait_suffix,
    }
    result = template
    for key, value in replacements.items():
        result = result.replace(f"{{{{{key}}}}}", value)
    return re.sub(r"\n{3,}", "\n\n", result.strip()) + "\n"


def profile_to_variants(profile: dict) -> VariantSelection:
    return VariantSelection(
        paper=profile["paper"],
        lighting=profile["lighting"],
        capture=profile["capture"],
        drawing=profile["drawing"],
        traits=list(profile.get("traits", [])),
    )


def collect_trait_flags(profile: dict, variants_data: dict) -> dict[str, Any]:
    flags: dict[str, Any] = {
        "closedContour": True,
        "multipleCandidates": False,
    }
    traits_dim = variants_data["dimensions"].get("traits", {})
    for trait in profile.get("traits", []):
        expected = traits_dim.get(trait, {}).get("expected_flags", {})
        flags.update(expected)
    return flags


def build_tool_expectations(flags: dict[str, Any], difficulty: int) -> dict[str, Any]:
    closed = flags.get("closedContour", True)
    multi = flags.get("multipleCandidates", False)
    blocking = difficulty >= 4 and (not closed or multi)

    def cutter():
        return {
            "requiresMainContour": True,
            "acceptsOpenPaths": False,
            "internalLinesDefault": "ignore",
            "expectedBlocking": blocking and not closed,
            "notes": "Contour fermé requis pour découpe",
        }

    def outline_stamp():
        return {
            "requiresMainContour": False,
            "acceptsOpenPaths": True,
            "internalLinesDefault": "preserve_as_relief",
            "expectedBlocking": False,
            "notes": "Traits internes = nervures de relief",
        }

    def solid_stamp():
        return {
            "requiresMainContour": True,
            "requiresFilledRegions": difficulty <= 3,
            "internalLinesDefault": "merge_to_surface",
            "expectedBlocking": blocking,
            "notes": "Surfaces pleines + relief",
        }

    def roller():
        return {
            "requiresMainContour": True,
            "acceptsOpenPaths": not closed,
            "profileExtrusion": True,
            "expectedBlocking": difficulty >= 5,
            "notes": "Profil 2D continu pour rouleau",
        }

    def rib():
        return {
            "requiresMainContour": True,
            "islandsDefault": "preserve",
            "expectedBlocking": multi,
            "notes": "Îlots et nervures structurantes",
        }

    def future():
        return {
            "policy": "undefined",
            "expectedBlocking": None,
            "notes": "Réservé — policy à définir par outil futur",
        }

    return {
        "cutter": cutter(),
        "outline_stamp": outline_stamp(),
        "solid_stamp": solid_stamp(),
        "roller": roller(),
        "rib": rib(),
        "future": future(),
    }


def build_expected_json(
    spec: FixtureSpec,
    flags: dict[str, Any],
    confidence_targets: dict[str, float],
) -> dict[str, Any]:
    return {
        "schemaVersion": "1.0.0",
        "annotationStatus": "none",
        "status": "stub",
        "description": "Ground truth progressive — à compléter manuellement ou via annotation",
        "adr021Compatible": True,
        "goldStandard": {
            "sourceFiles": ["source.png", "source.svg"],
            "groundTruthFile": "ground_truth.svg",
            "promotion": "none → partial (ground_truth.svg ou geometry) → gold (validation manuelle)",
        },
        "geometry": {
            "mainContour": {
                "required": True,
                "closed": flags.get("closedContour", True),
                "pathData": None,
            },
            "holes": [],
            "internalLines": [],
            "filledRegions": [],
            "islands": [],
            "openPaths": [] if flags.get("closedContour", True) else [{"note": "gap expected"}],
            "decoration": [],
            "ignoredNoise": [],
        },
        "interpretation": {
            "multipleCandidates": flags.get("multipleCandidates", False),
            "candidateCount": 2 if flags.get("multipleCandidates") else 1,
            "selectedCandidateRole": "main_subject",
            "semanticLabels": {
                "mainContour": "primary_subject",
                "internalLines": "detail_or_texture",
                "decoration": "background_or_grid",
            },
        },
        "confidenceTargets": confidence_targets,
        "toolExpectations": build_tool_expectations(flags, spec.difficulty),
        "expectedInsights": _expected_insights(spec, flags),
    }


def _expected_insights(spec: FixtureSpec, flags: dict[str, Any]) -> list[dict[str, Any]]:
    insights: list[dict[str, Any]] = []
    if flags.get("multipleCandidates"):
        insights.append(
            {
                "level": "warning",
                "code": "multiple_candidates",
                "message": "Deux dessins ou plus semblent possibles.",
            }
        )
    if not flags.get("closedContour", True):
        insights.append(
            {
                "level": "recommendation",
                "code": "open_contour",
                "message": "Le contour principal n'est pas fermé.",
            }
        )
    if "noisy" in spec.variants.traits:
        insights.append(
            {
                "level": "info",
                "code": "noisy_background",
                "message": "Bruit de fond détecté — filtrage attendu.",
            }
        )
    if spec.variants.paper == "graph":
        insights.append(
            {
                "level": "info",
                "code": "grid_detected",
                "message": "Le quadrillage du papier doit être ignoré.",
            }
        )
    if spec.difficulty <= 2 and not insights:
        insights.append(
            {
                "level": "success",
                "code": "clean_interpretation",
                "message": "Interprétation straightforward attendue.",
            }
        )
    return insights


def build_meta_json(spec: FixtureSpec, config: dict) -> dict[str, Any]:
    v = spec.variants
    return {
        "id": spec.fixture_id,
        "family": spec.family,
        "category": spec.category,
        "subject": spec.subject,
        "profile": spec.profile_id,
        "difficulty": spec.difficulty,
        "difficultyScore": round(spec.difficulty_score, 2),
        "sourceType": spec.source_type,
        "paper": v.paper,
        "lighting": v.lighting,
        "capture": v.capture,
        "drawing": v.drawing,
        "traits": v.traits,
        "template": spec.template,
        "generatorVersion": config.get("generator_version", "0.1.0"),
        "schemaVersion": config.get("schema_version", "1.0.0"),
        "createdAt": datetime.now(timezone.utc).isoformat(),
        "releaseGate": spec.release_gate,
        "imageGenerated": False,
        "promptOnly": True,
    }


def build_notes_md(spec: FixtureSpec) -> str:
    lines = [
        f"# {spec.fixture_id}",
        "",
        f"**Famille :** {spec.family}  ",
        f"**Catégorie :** {spec.category}  ",
        f"**Sujet :** {spec.subject}  ",
        f"**Profil :** {spec.profile_id}  ",
        f"**Difficulté :** {spec.difficulty}/5  ",
        "",
    ]
    if spec.notes:
        lines.extend(["## Notes", "", spec.notes, ""])
    if spec.reference_category:
        lines.extend(
            [
                "## Référence",
                "",
                f"Catégorie sémantique : `{spec.reference_category}`",
                "",
            ]
        )
    lines.extend(
        [
            "## Usage",
            "",
            "1. Copier `prompt.md` dans votre générateur d'images (Midjourney, GPT Image, FLUX, etc.)",
            "2. Placer l'image produite à côté de cette fixture (convention à définir)",
            "3. Compléter `expected.json` avec la ground truth géométrique",
            "",
            "**Le CBG ne génère pas l'image.**",
            "",
        ]
    )
    return "\n".join(lines)


def fixture_dir(config: dict, spec: FixtureSpec) -> Path:
    families = config.get("families", {})
    root = families.get(spec.family, {}).get("root", f"fixtures/{spec.family}")
    if spec.family == "synthetic":
        return BENCHMARK_ROOT / root / spec.category / spec.subject / spec.fixture_id
    return BENCHMARK_ROOT / root / spec.fixture_id


def write_fixture(
    spec: FixtureSpec,
    prompt: str,
    expected: dict,
    config: dict,
    dry_run: bool,
) -> Path:
    out_dir = fixture_dir(config, spec)
    if dry_run:
        return out_dir

    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "prompt.md").write_text(prompt, encoding="utf-8")
    (out_dir / "expected.json").write_text(
        json.dumps(expected, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    (out_dir / "notes.md").write_text(build_notes_md(spec), encoding="utf-8")
    (out_dir / "meta.json").write_text(
        json.dumps(build_meta_json(spec, config), indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return out_dir


def make_spec_from_profile(
    *,
    fixture_id: str,
    family: str,
    category: str,
    subject: str,
    profile_id: str,
    profile: dict,
    template: str,
    source_type: str,
    prompt_subject: str,
    variants_data: dict,
    difficulties_data: dict,
    difficulty_override: int | None = None,
    prompt_override: str | None = None,
    release_gate: bool = False,
    notes: str = "",
    reference_category: str | None = None,
    profile_overrides: dict | None = None,
) -> FixtureSpec:
    merged = dict(profile)
    if profile_overrides:
        merged.update({k: v for k, v in profile_overrides.items() if v is not None})

    score = compute_difficulty_score(
        merged, variants_data, difficulties_data, category, family
    )
    difficulty = (
        difficulty_override
        if difficulty_override is not None
        else score_to_bucket(score, difficulties_data)
    )

    return FixtureSpec(
        fixture_id=fixture_id,
        family=family,
        category=category,
        subject=subject,
        profile_id=profile_id,
        difficulty=difficulty,
        difficulty_score=score,
        template=template,
        source_type=source_type,
        variants=profile_to_variants(merged),
        prompt_subject=prompt_subject,
        prompt_override=prompt_override,
        release_gate=release_gate,
        notes=notes,
        reference_category=reference_category,
    )


def generate_synthetic(
    config: dict,
    categories_data: dict,
    variants_data: dict,
    difficulties_data: dict,
    dry_run: bool,
) -> list[dict]:
    limit = int(config.get("targets", {}).get("variants_per_subject", 10))
    entries: list[dict] = []

    for cat_id, category in categories_data.get("categories", {}).items():
        if category.get("generate_in") == "failure_cases":
            continue
        if cat_id == "failure_cases":
            continue

        template = category.get("template", "default")
        source_type = category.get("source_type", "raster")
        profiles = select_profiles_for_subject(
            cat_id, category, variants_data, difficulties_data, limit
        )

        for subject in category.get("subjects", []):
            subject_id = subject["id"]
            for profile_id, profile in profiles:
                fixture_id = f"{cat_id}__{subject_id}__{profile_id}"
                spec = make_spec_from_profile(
                    fixture_id=fixture_id,
                    family="synthetic",
                    category=cat_id,
                    subject=subject_id,
                    profile_id=profile_id,
                    profile=profile,
                    template=template,
                    source_type=source_type,
                    prompt_subject=subject.get("prompt_subject", subject_id),
                    variants_data=variants_data,
                    difficulties_data=difficulties_data,
                )
                entries.append(_emit_fixture(spec, variants_data, difficulties_data, config, dry_run))

    return entries


def generate_boss(
    config: dict,
    categories_data: dict,
    variants_data: dict,
    difficulties_data: dict,
    boss_data: dict,
    dry_run: bool,
) -> list[dict]:
    profiles = variants_data.get("profiles", {})
    cat_map = categories_data.get("categories", {})
    entries: list[dict] = []

    for scenario in boss_data.get("scenarios", []):
        ref_cat = scenario.get("reference_category", "simple_shapes")
        ref_category = cat_map.get(ref_cat, {})
        subject_ref = scenario.get("subject")
        prompt_subject = scenario.get("prompt_override")
        if not prompt_subject:
            for s in ref_category.get("subjects", []):
                if s["id"] == subject_ref:
                    prompt_subject = s.get("prompt_subject", subject_ref)
                    break
        if not prompt_subject:
            prompt_subject = scenario.get("label", subject_ref)

        profile_id = scenario.get("profile", "baseline_perfect")
        profile = dict(profiles.get(profile_id, profiles["baseline_perfect"]))

        overrides = {}
        for key in ("paper", "lighting", "capture", "drawing"):
            override_key = f"{key}_override"
            if scenario.get(override_key):
                overrides[key] = scenario[override_key]

        spec = make_spec_from_profile(
            fixture_id=scenario["id"],
            family="boss",
            category="boss",
            subject=scenario.get("subject", "boss"),
            profile_id=profile_id,
            profile=profile,
            template=ref_category.get("template", "default"),
            source_type=scenario.get("source_type", ref_category.get("source_type", "raster")),
            prompt_subject=prompt_subject,
            variants_data=variants_data,
            difficulties_data=difficulties_data,
            difficulty_override=scenario.get("difficulty_override"),
            prompt_override=scenario.get("prompt_override"),
            release_gate=scenario.get("release_gate", False),
            notes=scenario.get("notes", scenario.get("label", "")),
            reference_category=ref_cat,
            profile_overrides=overrides or None,
        )
        entries.append(_emit_fixture(spec, variants_data, difficulties_data, config, dry_run))

    return entries


def generate_failure_cases(
    config: dict,
    variants_data: dict,
    difficulties_data: dict,
    failure_data: dict,
    dry_run: bool,
) -> list[dict]:
    profiles = variants_data.get("profiles", {})
    entries: list[dict] = []

    for scenario in failure_data.get("scenarios", []):
        profile_id = scenario.get("profile", "baseline_perfect")
        profile = dict(profiles.get(profile_id, profiles["baseline_perfect"]))

        overrides = {}
        for key in ("paper", "lighting", "capture", "drawing"):
            override_key = f"{key}_override"
            if scenario.get(override_key):
                overrides[key] = scenario[override_key]

        spec = make_spec_from_profile(
            fixture_id=scenario["id"],
            family="failure_cases",
            category="failure_cases",
            subject=scenario.get("subject", scenario["id"]),
            profile_id=profile_id,
            profile=profile,
            template="failure",
            source_type=scenario.get("source_type", "raster"),
            prompt_subject=scenario.get("prompt_subject", scenario.get("label", "")),
            variants_data=variants_data,
            difficulties_data=difficulties_data,
            difficulty_override=scenario.get("difficulty_override"),
            notes=scenario.get("label", ""),
        )
        entries.append(_emit_fixture(spec, variants_data, difficulties_data, config, dry_run))

    return entries


def _emit_fixture(
    spec: FixtureSpec,
    variants_data: dict,
    difficulties_data: dict,
    config: dict,
    dry_run: bool,
) -> dict:
    profile = {
        "paper": spec.variants.paper,
        "lighting": spec.variants.lighting,
        "capture": spec.variants.capture,
        "drawing": spec.variants.drawing,
        "traits": spec.variants.traits,
    }
    flags = collect_trait_flags(profile, variants_data)
    traits_dim = variants_data["dimensions"].get("traits", {})
    trait_suffixes = [
        traits_dim.get(t, {}).get("prompt_suffix", "")
        for t in spec.variants.traits
    ]

    if spec.prompt_override:
        prompt = spec.prompt_override.strip() + "\n"
    else:
        prompt = render_prompt(
            spec.template,
            spec.prompt_subject,
            spec.variants,
            variants_data,
            trait_suffixes,
        )

    conf_map = difficulties_data.get("confidence_targets_by_difficulty", {})
    confidence_targets = conf_map.get(spec.difficulty) or conf_map.get(
        str(spec.difficulty), conf_map.get(3, {})
    )

    expected = build_expected_json(spec, flags, confidence_targets)
    path = write_fixture(spec, prompt, expected, config, dry_run)

    rel_path = path.relative_to(BENCHMARK_ROOT).as_posix()
    return {
        "id": spec.fixture_id,
        "path": rel_path,
        "family": spec.family,
        "category": spec.category,
        "subject": spec.subject,
        "profile": spec.profile_id,
        "difficulty": spec.difficulty,
        "sourceType": spec.source_type,
        "releaseGate": spec.release_gate,
    }


def ensure_real_world_placeholder(dry_run: bool) -> None:
    readme = BENCHMARK_ROOT / "fixtures" / "real_world" / "README.md"
    content = """# real_world — fixtures utilisateurs

Ce dossier **n'est pas généré** par le CBG.

Il contient vos vrais dessins et ceux des futurs bêta-testeurs.

## Convention

Pour chaque dessin réel, créer un sous-dossier :

```
real_world/{contributor}/{slug}/
  image.png          # ou .jpg — ajouté manuellement
  meta.json          # métadonnées minimales
  expected.json      # ground truth (annotation progressive)
  notes.md           # contexte : outil, intention, échecs observés
```

## Complémentarité

| Famille | Rôle |
|---------|------|
| `synthetic/` | Cas générés, parfaitement annotés — régressions |
| `real_world/` | Vrais usages, surprises, erreurs humaines |
| `boss/` | Gate release — 25 cas extrêmes |
| `failure_cases/` | Cas adverses synthétiques |

Les deux familles `synthetic/` et `real_world/` alimentent le même benchmark `benchmark.json`.
"""
    if not dry_run:
        readme.parent.mkdir(parents=True, exist_ok=True)
        readme.write_text(content, encoding="utf-8")


def write_benchmark_manifest(entries: list[dict], config: dict, dry_run: bool) -> None:
    families_count: dict[str, int] = {}
    for e in entries:
        families_count[e["family"]] = families_count.get(e["family"], 0) + 1

    manifest = {
        "schemaVersion": config.get("schema_version", "1.0.0"),
        "generatorVersion": config.get("generator_version", "0.1.0"),
        "generatedAt": datetime.now(timezone.utc).isoformat(),
        "description": "Cutterlab Benchmark — Drawing Interpretation Engine",
        "philosophy": "~50 sujets × ~10 variantes = ~500 fixtures synthetic + boss + failure_cases",
        "statistics": {
            "totalFixtures": len(entries),
            "byFamily": families_count,
            "realWorldCount": 0,
        },
        "families": config.get("families", {}),
        "fixtures": entries,
    }

    if dry_run:
        print(json.dumps(manifest["statistics"], indent=2))
        return

    out = BENCHMARK_ROOT / "benchmark.json"
    out.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def write_family_readmes(config: dict, dry_run: bool) -> None:
    if dry_run:
        return
    for family_id, family in config.get("families", {}).items():
        if family_id == "real_world":
            continue
        root = BENCHMARK_ROOT / family.get("root", f"fixtures/{family_id}")
        root.mkdir(parents=True, exist_ok=True)
        readme = root / "README.md"
        readme.write_text(
            f"# {family_id}\n\n{family.get('description', '')}\n\n"
            f"Généré par `python benchmark/scripts/generate_benchmark.py`.\n",
            encoding="utf-8",
        )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Cutterlab Benchmark Generator")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Affiche les statistiques sans écrire les fichiers",
    )
    parser.add_argument(
        "--family",
        choices=["all", "synthetic", "boss", "failure_cases"],
        default="all",
        help="Générer une seule famille",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()

    config = load_yaml(GENERATOR_ROOT / "config.yaml")
    categories_data = load_yaml(GENERATOR_ROOT / "categories.yaml")
    variants_data = load_yaml(GENERATOR_ROOT / "variants.yaml")
    difficulties_data = load_yaml(GENERATOR_ROOT / "difficulties.yaml")
    boss_data = load_yaml(GENERATOR_ROOT / "boss.yaml")
    failure_data = load_yaml(GENERATOR_ROOT / "failure_scenarios.yaml")

    entries: list[dict] = []

    if args.family in ("all", "synthetic"):
        entries.extend(
            generate_synthetic(
                config, categories_data, variants_data, difficulties_data, args.dry_run
            )
        )
    if args.family in ("all", "boss"):
        entries.extend(
            generate_boss(
                config, categories_data, variants_data, difficulties_data, boss_data, args.dry_run
            )
        )
    if args.family in ("all", "failure_cases"):
        entries.extend(
            generate_failure_cases(
                config, variants_data, difficulties_data, failure_data, args.dry_run
            )
        )

    ensure_real_world_placeholder(args.dry_run)
    write_family_readmes(config, args.dry_run)
    write_benchmark_manifest(entries, config, args.dry_run)

    if not args.dry_run:
        print(f"CBG terminé — {len(entries)} fixtures générées.")
        print(f"Manifest : {BENCHMARK_ROOT / 'benchmark.json'}")
    else:
        print(f"CBG dry-run — {len(entries)} fixtures simulées.")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
