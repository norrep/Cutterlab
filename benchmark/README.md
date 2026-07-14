# Cutterlab Benchmark Generator (CBG)

**Sprint M0** — Benchmark officiel du [Drawing Interpretation Engine](../docs/adr/021-drawing-interpretation-engine.md)  
**Sprint M1** — Gold Standard + Visualizer + Scoring

---

## Vision

Le benchmark devient la **mesure de vérité** du moteur.

Les algorithmes pourront changer. Les modèles IA pourront évoluer. **Le benchmark reste.**

Le CBG est **indépendant** du moteur d'image utilisé (Midjourney, GPT Image, FLUX, SDXL, Ideogram, etc.).

Il produit :

- des **prompts**
- des **métadonnées**
- une **ground truth progressive** (`expected.json`)

Il ne produit **pas** les images.

---

## Règle de complétion — invariant produit

> **Aucune évolution du Drawing Interpretation Engine ne peut être considérée comme terminée tant qu’elle n’a pas été évaluée sur le CBG.**

| Moment | Exigence |
|--------|----------|
| Clôture d’une phase moteur (0–5) | Run CBG documenté |
| Merge / PR moteur significatif | Pas de merge sans rapport CBG |
| Release moteur | Les **Boss fixtures** (`fixtures/boss/`) doivent passer |

Le code peut exister. L’algorithme peut être écrit. **Sans évaluation CBG, l’évolution reste ouverte.**

---

## Philosophie

Le benchmark ne contient pas 500 dessins arbitraires.

Il contient :

```
≈ 50 sujets maîtres
×
≈ 10 variantes intelligentes (profils)
=
≈ 500 fixtures synthetic
```

Plus :

- **30** failure cases adverses
- **25** boss fixtures (gate release)
- **real_world/** — vos vrais dessins (non générés)

Toutes les variantes synthetic sont **générées automatiquement** à partir des YAML.

---

## Deux familles complémentaires

| Famille | Rôle |
|---------|------|
| **`fixtures/synthetic/`** | Cas générés, parfaitement annotés — régressions, CI moteur |
| **`fixtures/real_world/`** | Vrais usages, surprises, erreurs humaines — progression là où aucun prompt ne suffit |

Les Boss et Failure Cases vivent dans leurs propres racines mais suivent la même structure de métadonnées.

---

## Structure

```
benchmark/
├── README.md
├── benchmark.json
├── requirements.txt
├── incoming/                 ← cas utilisateurs (M1)
├── results/                  ← (legacy) petits fichiers locaux ; **nouveaux runs → CUTTERLAB_ARTIFACTS_DIR/benchmark/results/**
├── reports/                  ← (legacy) ; **nouveaux rapports → CUTTERLAB_ARTIFACTS_DIR/benchmark/reports/**
├── generator/
│   ├── config.yaml
│   ├── categories.yaml
│   ├── variants.yaml
│   ├── difficulties.yaml
│   ├── scoring.yaml          ← M1
│   ├── gold_standard.yaml    ← M1
│   ├── score_template.json
│   ├── boss.yaml
│   ├── failure_scenarios.yaml
│   └── prompt_templates/
├── fixtures/
│   ├── synthetic/
│   ├── real_world/
│   ├── boss/
│   └── failure_cases/
└── scripts/
    ├── generate_benchmark.py
    ├── migrate_annotation_status.py
    ├── view_benchmark.py
    ├── generate_report.py
    ├── run_engine.py          # M2 — runner moteur
    ├── rescore.py             # M2 — recalcul scores
    ├── bootstrap_demo.py      # M2 — sources test-star demo
    ├── ingest_images.py       # M3 — import batch incoming/raw
    ├── generate_images_openai.py   # M4
    ├── preannotate_openai.py       # M4
    ├── ai_bootstrap_corpus.py      # M4
    ├── openai_cbg.py               # M4 shared
    ├── engine_runner.py
    ├── geometric_score.py
    └── benchmark_lib.py
```

### Sorties moteur (externalisées — Phase 2A)

Les scripts `run_engine.py`, `generate_report.py`, `rescore.py`, etc. écrivent désormais sous :

```text
{CUTTERLAB_ARTIFACTS_DIR ou <repo>/tmp}/benchmark/results/<engine>/
{CUTTERLAB_ARTIFACTS_DIR ou <repo>/tmp}/benchmark/reports/
```

Recommandé en local :

```powershell
$env:CUTTERLAB_ARTIFACTS_DIR = "C:\Users\clema\Documents\Cutterlab-dev-artifacts"
python benchmark/scripts/run_engine.py --engine engine_v0 --limit 1
```

Le dépôt conserve `benchmark/fixtures/`, `generator/`, `scripts/` et `benchmark.json`. Les milliers de fixtures synthetic restent versionnées (métadonnées) ; les **résultats de run** ne doivent plus grossir le workspace.

---

## Artefacts par fixture

### CBG (toujours générés)

| Fichier | Rôle |
|---------|------|
| `prompt.md` | Prompt prêt à copier dans un générateur d'images |
| `expected.json` | Ground truth ADR-021 + `annotationStatus` |
| `notes.md` | Contexte, usage, notes produit |
| `meta.json` | Id, catégorie, variantes, difficulté, versions |

### Gold Standard (M1 — ajout manuel, jamais obligatoire)

| Fichier | Rôle |
|---------|------|
| `source.png` / `source.svg` | Image ou vecteur source |
| `ground_truth.svg` | Vérité géométrique attendue |

### Statuts d'annotation (`expected.json`)

```json
{
  "annotationStatus": "none | partial | gold"
}
```

| Statut | Condition |
|--------|-----------|
| `none` | Pas de gold — stub CBG |
| `partial` | `ground_truth.svg` ou géométrie partielle |
| `gold` | Gold complète validée manuellement |

Le benchmark accepte les trois niveaux sans bloquer le pipeline.

### Résultats moteur (`results/{engine}/{fixture_id}/`)

| Fichier | Rôle |
|---------|------|
| `detected_contour.svg` | Contour produit par le moteur |
| `interpretation.json` | DrawingInterpretation |
| `score.json` | Scores CBG |
| `preview.png` | Aperçu optionnel |

### `meta.json`

```json
{
  "id": "botanical__oak_leaf__baseline_perfect",
  "category": "botanical",
  "subject": "oak_leaf",
  "difficulty": 1,
  "paper": "white",
  "lighting": "studio",
  "capture": "flat",
  "drawing": "black_marker",
  "generatorVersion": "0.1.0",
  "imageGenerated": false
}
```

### `expected.json` (ADR-021)

Structure compatible :

- `geometry` — mainContour, holes, internalLines, filledRegions…
- `interpretation` — multipleCandidates, semanticLabels
- `confidenceTargets` — crop, candidate, contour, closure, stroke, interpretation, tool
- `toolExpectations` — cutter, outline_stamp, solid_stamp, roller, rib, future
- `expectedInsights` — success, info, recommendation, warning, blocking

Le contenu géométrique précis (`pathData`) sera complété progressivement.

---

## Scoring (Sprint M1)

Modèle complet : `generator/scoring.yaml`

| Score | Description |
|-------|-------------|
| `cropScore` | Recadrage vs zone attendue |
| `contourScore` | Contour principal vs `ground_truth.svg` |
| `holesScore` | Trous et îlots |
| `internalDetailsScore` | Traits internes / sémantique |
| `toolReadinessScore` | Adéquation `toolExpectations` |
| `manufacturingScore` | Fabricabilité sans blocking |
| **`humanCorrectionNeeded`** | **0–4 — métrique produit clé** |
| `finalScore` | Agrégat pondéré 0–100 |

### Human Correction Needed

| Niveau | Signification |
|--------|---------------|
| 0 | Aucune correction |
| 1 | Légère (slider, petit crop) |
| 2 | Choix utilisateur (candidat, fermeture) |
| 3 | Correction lourde |
| 4 | Impossible sans redessin |

**M1 :** scoring stub. **M2 :** `geometric_v1` — IoU normalisé vs `ground_truth.svg`.

---

## Runner moteur (Sprint M2)

Pipeline actuel : `analyze_raster_to_svg` / `analyze_svg_bytes` (aucune modification moteur).

```bash
python benchmark/scripts/bootstrap_demo.py
python benchmark/scripts/run_engine.py --engine engine_v0
python benchmark/scripts/run_engine.py --fixture-id simple_shapes__star__baseline_perfect
python benchmark/scripts/rescore.py --engine engine_v0
```

Fixtures sans `source.*` → `skipped`. Voir `results/README.md`.

---

## Ingestor (Sprint M3)

Ajouter des images réelles en masse — **~1 minute pour 50 fichiers**.

```bash
# 1. Déposer des fichiers dans incoming/raw/
# 2. Ingérer
python benchmark/scripts/ingest_images.py --source benchmark/incoming/raw --family real_world

# Avec moteur + rapport
python benchmark/scripts/ingest_images.py --source benchmark/incoming/raw --family real_world --run-engine engine_v0 --report
```

| Option | Rôle |
|--------|------|
| `--family real_world` | Cible `fixtures/real_world/` |
| `--run-engine engine_v0` | Lance le moteur sur les nouvelles fixtures |
| `--report` | Régénère `benchmark_report.html` |
| `--overwrite` | Écrase une fixture de même id de base |
| `--tags a,b,c` | Tags dans `meta.json` |

Formats : `.png` `.jpg` `.jpeg` `.webp` `.svg` — raster converti en `source.png` + `original.ext`.

---

## Visualizer & rapports (Sprint M1)

```bash
# Vue HTML d'une fixture
python benchmark/scripts/view_benchmark.py --fixture-id simple_shapes__circle__baseline_perfect
python benchmark/scripts/view_benchmark.py --fixture-id ... --engine engine_v0 --open

# Rapport global
python benchmark/scripts/generate_report.py --engine engine_v0
python benchmark/scripts/generate_report.py --engine engine_v0 --compare engine_v1

# Migrer annotationStatus sur fixtures existantes
python benchmark/scripts/migrate_annotation_status.py
```

Sorties : `reports/benchmark_report.html`, `reports/benchmark_summary.json`, `reports/views/*.html`

---

## incoming/ — cas utilisateurs

Voir [incoming/README.md](./incoming/README.md).

Pipeline : cas problématique → `incoming/` → annotation → `fixtures/real_world/` → benchmark.

---

## Catégories

Définies dans `generator/categories.yaml` :

`simple_shapes`, `botanical`, `animals`, `children`, `logos`, `icons`, `illustrations`, `mandalas`, `patterns`, `calligraphy`, `symbols`, `objects`, `architecture`, `food`, `people`, `nature`, `textures`, `svg`, `photos`, `failure_cases`

Chaque catégorie précise : nom, description, nombre cible, difficulté moyenne, sujets maîtres.

---

## Variantes

Dimensions dans `generator/variants.yaml` :

- **Paper** — white, graph, lined, kraft, wrinkled
- **Lighting** — studio, daylight, shadow_left, shadow_right, warm
- **Capture** — flat, phone, perspective_15, perspective_30
- **Drawing** — black_marker, blue_pen, pencil, thin_line, thick_line
- **Traits** — perfect, open_contour, multiple_drawings, low_contrast, noisy

Les **profils nommés** (`baseline_perfect`, `graph_noisy_phone`, `extreme_stress`…) évitent les combinaisons absurdes.

---

## Boss Fixtures

`fixtures/boss/` — **25 cas** les plus difficiles.

Si les Boss passent avant une release, le moteur est considéré **stable**.

Définis dans `generator/boss.yaml`.

---

## Failure Fixtures

`fixtures/failure_cases/` — cas conçus pour **casser** le moteur :

- plusieurs dessins, papier plié, photo floue, doigts visibles, mandala dense…

Définis dans `generator/failure_scenarios.yaml`.

---

## Lancer la génération

```bash
# Depuis la racine du repo
pip install -r benchmark/requirements.txt
python benchmark/scripts/generate_benchmark.py
```

Options :

```bash
python benchmark/scripts/generate_benchmark.py --dry-run
python benchmark/scripts/generate_benchmark.py --family synthetic
python benchmark/scripts/generate_benchmark.py --family boss
python benchmark/scripts/generate_benchmark.py --family failure_cases
```

Régénère `benchmark.json` et toute l'arborescence `fixtures/synthetic/`, `fixtures/boss/`, `fixtures/failure_cases/`.

**Ne lance aucun moteur IA. Ne produit aucune image.**

---

## Ajouter un sujet

1. Ouvrir `generator/categories.yaml`
2. Ajouter une entrée sous `subjects` :

```yaml
- id: maple_leaf
  label: Maple leaf
  prompt_subject: a maple leaf with five pointed lobes
```

3. Relancer `generate_benchmark.py`

Le sujet reçoit automatiquement ~10 profils (configurable via `config.yaml` → `targets.variants_per_subject`).

---

## Ajouter une variante

1. **Dimension** — ajouter une clé sous `dimensions.paper` (ou lighting, capture, drawing, traits) dans `variants.yaml`
2. **Profil** — créer un profil nommé combinant des clés existantes :

```yaml
profiles:
  my_new_profile:
    paper: lined
    lighting: daylight
    capture: phone
    drawing: pencil
    traits: [perfect]
```

3. Optionnel — règles dans `compatibility.category_overrides` ou `forbidden_pairs`
4. Relancer la génération

---

## Ajouter une fixture manuelle

Pour `real_world/` :

```
fixtures/real_world/{contributor}/{slug}/
  image.png       # ajouté manuellement
  meta.json
  expected.json
  notes.md
```

Puis mettre à jour `benchmark.json` (ou script d'indexation futur).

---

## Évolutivité

Aucune valeur n'est codée en dur dans le script.

| Paramètre | Fichier |
|-----------|---------|
| Fixtures par sujet | `config.yaml` → `targets.variants_per_subject` |
| Nombre de boss | `config.yaml` → `targets.boss_fixture_count` |
| Failure cases | `failure_scenarios.yaml` |
| Seuils difficulté | `difficulties.yaml` |

Passer de **500** à **1000** ou **5000** fixtures :

- ajouter des sujets dans `categories.yaml`
- ajouter des profils dans `variants.yaml`
- augmenter `variants_per_subject`

---

## Relation ADR-021

| Document | Rôle |
|----------|------|
| [ADR-021](../docs/adr/021-drawing-interpretation-engine.md) | Décision architecture — corpus obligatoire |
| [DRAWING_INTERPRETATION_ENGINE.md](../docs/product/DRAWING_INTERPRETATION_ENGINE.md) | Spec technique moteur |
| **CBG (ce dossier)** | Génération et maintenance du corpus |

---

## Workflow image (hors CBG)

1. CBG génère `prompt.md`
2. Un humain ou un pipeline externe produit l'image via le moteur IA de son choix
3. L'image est placée selon la convention du projet (à formaliser)
4. `expected.json` est annoté (manuellement ou via outil futur)

Le CBG s'arrête à l'étape 1.

---

## Sprint M0 — périmètre

- [x] Arborescence benchmark/
- [x] YAML catégories, variantes, difficultés
- [x] Templates de prompts
- [x] Script `generate_benchmark.py`
- [x] Manifest `benchmark.json`
- [x] Familles synthetic / boss / failure_cases / real_world
- [ ] Images — **hors scope CBG**

## Sprint M1 — Gold Standard + Visualizer

- [x] Gold Standard (`ground_truth.svg`, `source.*`, `annotationStatus`)
- [x] Modèle `score.json` + `generator/scoring.yaml`
- [x] `humanCorrectionNeeded` (0–4)
- [x] `incoming/` + README promotion cas réels
- [x] `results/` + `reports/` structure
- [x] `view_benchmark.py` — HTML statique par fixture
- [x] `generate_report.py` — rapport + comparaison versions
- [x] Scoring stub M1

## Sprint M2 — Runner moteur + scoring géométrique

- [x] `run_engine.py` — pipeline workshop sur fixtures avec source
- [x] `geometric_score.py` — IoU vs gold, `scoreMethod: geometric_v1`
- [x] `interpretation.json` stub depuis run actuel
- [x] `bootstrap_demo.py` — test-star sur fixtures demo
- [x] `rescore.py` — recalcul sans re-run moteur
- [x] Tests `tests/test_benchmark_m2.py`
- [ ] Scoring détails internes / multi-candidats — M3+

## Sprint M3 — Benchmark Ingestor

- [x] `incoming/raw/` + README
- [x] `ingest_images.py` — png/jpg/jpeg/webp/svg
- [x] Génération auto fixture + `benchmark.json`
- [x] Options `--run-engine`, `--report`, `--overwrite`
- [x] Tests `tests/test_benchmark_ingest.py`

## Sprint M4 — AI Corpus Automation (OpenAI)

Automatise génération d'images et pré-annotation Vision. **La vérité gold reste humaine.**

### Configuration

```bash
cp benchmark/.env.example benchmark/.env
# Renseigner OPENAI_API_KEY, OPENAI_IMAGE_MODEL, OPENAI_VISION_MODEL
pip install -r benchmark/requirements.txt
```

Ne jamais committer `benchmark/.env` (dans `.gitignore`).

| Variable | Rôle |
|----------|------|
| `OPENAI_API_KEY` | Clé API |
| `OPENAI_IMAGE_MODEL` | Génération images (ex. `gpt-image-1`) |
| `OPENAI_VISION_MODEL` | Pré-annotation (ex. `gpt-4o`) |

### Génération images

```bash
python benchmark/scripts/generate_images_openai.py --family synthetic --limit 10 --dry-run
python benchmark/scripts/generate_images_openai.py --family synthetic --limit 20 --yes
```

- Lit `prompt.md` → `source.png`
- Met à jour `meta.json` (`openaiGeneration`, `promptHash`)
- Skip si `source.png` existe (sauf `--overwrite`)
- `--yes` requis si `--limit` > 20

### Pré-annotation Vision

```bash
python benchmark/scripts/preannotate_openai.py --family synthetic --limit 10 --dry-run
```

- Enrichit `expected.json`, `notes.md`, tags `meta.json`
- **`annotationStatus` = `partial` uniquement** — jamais `gold`
- Ne génère **pas** `ground_truth.svg`

### Pipeline complet

```bash
python benchmark/scripts/ai_bootstrap_corpus.py --family synthetic --limit 10 --dry-run
python benchmark/scripts/ai_bootstrap_corpus.py --family synthetic --limit 20 --yes --run-engine engine_v0
```

Enchaîne : images → preannotate → run engine → report.

### Garde-fous

- `--dry-run` sans appel API
- `--limit` défaut **10** ; `> 20` exige `--yes`
- Retry API limité (3 tentatives)
- Tests sans API : `tests/test_benchmark_openai_m4.py`
