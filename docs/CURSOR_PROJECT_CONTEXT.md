# Cutterlab — Cursor Project Context

> **Purpose:** Orient AI agents quickly. Read this before large changes.  
> **Last updated:** July 2026 (housekeeping sprint audit)

---

## 1. What Cutterlab is

Cutterlab turns drawings (SVG or raster photos) into **physical clay tools** — cookie cutters, stamps, and future parametric tools. Users are **ceramicists, not CAD users**. The preview is the hero of the interface; avoid exposing STL/mesh/extrusion jargon in UI.

**Active surfaces:**
- **Web Atelier** — `apps/web` (Next.js, React Three Fiber) — primary development focus
- **Python engines** — root modules (`cutter_engine.py`, `stamp_engine.py`, `preview_asset.py`) + `core/` services
- **Streamlit prototype** — `legacy/` + root `app.py` — internal fallback, not the V2 product shell

---

## 2. Geometry source of truth

```text
SVG / raster contour
  → engineering resolution (structure, ergonomics, manufacturing)
  → assemble_cutter()  →  summary.mesh  (B3 baseline)
  → STL (fabrication) + GLB (preview)
```

| Layer | Truth | Key files |
|-------|-------|-----------|
| **Mesh fabrication** | `summary.mesh` from `assemble_cutter()` B3 ribs | `cutter_engine.py`, `docs/product/MESH-BASELINE-B3.md` |
| **Preview asset** | Single `product` GLB node | `preview_asset.py` → `build_production_mesh_static_preview_asset()` |
| **Web normalization** | Workshop Z-up, scale | `normalize-geometry.ts` → `normalizeProductionMeshForWorkshop()` |
| **Render material** | Functional band shader on monobloc | `create-static-production-material.ts` |

**Rule:** The production mesh is truth. Hero animation **presents** an already-fabricated object — it does not simulate manufacturing steps.

---

## 3. Active Preview pipeline (July 2026)

### Dev default (Atelier `/workshop`)

| Setting | Value |
|---------|-------|
| Python mode | `production_mesh_static` (via `apps/web/lib/workshop-python.ts` in dev) |
| Web branch | `StaticProductionMesh` in `ProductModel.tsx` |
| Material | `createStaticProductionMaterial()` |
| Animation | `animationMode: "production_static"` + optional Hero V2.2 Product Presentation Arc |
| Renderer stack | `HeroRenderer` → env, studio lights, directional soft shadow, AgX composer |

### Production default (public deploy)

| Setting | Value |
|---------|-------|
| Python mode | `legacy` (`config.py` `PREVIEW_PIPELINE_MODE`) |
| Web branch | Multi-region GLB or STL → `CuttingEdgeMesh` / region split |
| Material | `createCuttingZoneMaterial()` |

### Dev-compare only (do not delete)

- `single_source_regions` — Phase 1 multi-region from single mesh source
- `single_product_mesh` — Phase 2 shader functional band on unified GLB
- Route: `/workshop/dev-preview-compare`
- Fixtures: `apps/web/public/preview/dev-compare/`

**Routing hub:** `preview-asset-context.tsx` (`isProductionMeshStaticPipeline`, `isSingleProductShaderPipeline`).

---

## 4. SVG vs raster import paths

| Input | Path | Key modules |
|-------|------|-------------|
| **SVG** | Direct contour → workshop import | `core/workshop_import_service.py`, `apps/web/features/import/` |
| **Raster (PNG/JPG)** | Auto-crop → contour detection → SVG | `workshop_drawing_daemon.py`, `detect-drawing-bbox.ts`, `ManualCropEditor.tsx` |
| **Smart Import UX** | Confidence routing, correction panel | `import-pipeline.ts`, `DrawingCorrectionPanel.tsx`, `CreationAssistant.tsx` |

**Regression gates (keep):**
- `tests/test_workshop_import_regression.py`
- `apps/web/features/import/import-pipeline.test.ts`
- `apps/web/features/workshop/workshop-crop-preview.test.ts`

---

## 5. Hero rendering stack

```text
ProductViewerCanvas
  └── HeroRenderer (always)
        ├── HeroEnvironment (HDRI)
        ├── HeroStudioLighting
        ├── DirectionalSoftShadow  ← active (contact-shadow/ removed)
        ├── HeroMeshNormals
        ├── HeroComposer (AgX)
        └── HeroAo (N8AO)
  └── ProductModel (geometry branch by pipeline mode)
  └── HeroMomentRig (when heroMoment enabled)
  └── AtelierRevealScene (metric grid, dev workshop)
```

Docs: `docs/product/PREVIEW-ARCHITECTURE.md`, `docs/HERO_PRODUCT_RENDERER.md`, `docs/rendering/STEP*.md` (except archived contact-shadow).

---

## 6. Engineering intelligence (workshop companion)

Resolved in pipeline before mesh build:

- **Structure solver** — rib density, stiffness → `docs/product/STRUCTURE_SOLVER.md`
- **Ergonomics solver** — handle comfort → `docs/product/ERGONOMICS_SOLVER.md`
- **Manufacturing profiles** — nozzle, layer height → `docs/engineering/`
- **Companion UI** — `cutterlab-companion/`, `atelier-companion/`

Config flags: `config.py` MVP flags, `PREVIEW_PIPELINE_MODE`.

---

## 7. What to read per topic

| Topic | Start here |
|-------|------------|
| **Handoff / rules** | `docs/HANDOFF.md`, `docs/RULES.md`, `docs/DESIGN.md` |
| **Architecture V2** | `docs/ARCHITECTURE.md`, `docs/adr/` |
| **Preview / Hero** | `docs/product/PREVIEW-README.md` → `PREVIEW-ARCHITECTURE.md` |
| **Mesh B3 baseline** | `docs/product/MESH-BASELINE-B3.md` |
| **Workshop UX model** | `docs/product/WORKSHOP_EDITOR_MODEL.md`, `docs/product/UX_PHILOSOPHY.md` |
| **Smart Import** | `docs/product/DRAWING_INTERPRETATION_ENGINE.md`, `docs/product/ADR-019-PHASE-1-BIS-DRAWING-WORKER.md` |
| **Engineering handbook** | `docs/engineering/CUTTERLAB_ENGINEERING_HANDBOOK.md` |
| **Benchmark / CBG** | `benchmark/README.md` |
| **Next.js quirks** | `apps/web/AGENTS.md` (breaking Next APIs — read `node_modules/next/dist/docs/`) |

---

## 8. Test commands (curated regression)

```bash
# B3 mesh baseline
pytest tests/test_mesh_baseline_b3.py tests/test_mesh_degenerate_faces.py -q

# STL/GLB parity (V2 production mesh)
pytest tests/test_preview_v2_hero_production_mesh.py tests/test_production_preview_baseline.py -q

# Smart Import (Python)
pytest tests/test_workshop_import_regression.py tests/test_workshop_import_service.py -q

# Smart Import + Hero (TypeScript — manual)
cd apps/web && npx tsx features/import/import-pipeline.test.ts
cd apps/web && npx tsx features/workshop/hero-moment/compute-production-static-levitation-state.test.ts
```

---

## 9. Local artifacts & paths

| Path | Role | Git |
|------|------|-----|
| `data/orders/`, `data/previews/` | Runtime order storage | gitignored |
| `tmp/` | Default local exports (fallback si `CUTTERLAB_ARTIFACTS_DIR` absent) | gitignored |
| `CUTTERLAB_ARTIFACTS_DIR` | **Recommandé** — racine externe captures, mesh audits, benchmark results | outside repo |
| `apps/web/public/preview/sessions/` | Dev workshop session JSON/SVG | gitignored (generated) |
| `apps/web/public/preview/dev-compare/` | Fixtures gelées dev-compare (lecture navigateur) | **tracked** STLs/GLBs |
| `apps/web/public/preview/dev-production/` | Fixtures gelées production static (lecture navigateur) | **tracked** |
| `apps/web/public/preview/sample-cutter.*` | Sample atelier (généré par script, servi au navigateur) | **tracked** |
| `fixtures/` | Canonical small SVG test motifs | **tracked**, keep indexable |

Centralized config: `core/artifacts_paths.py`, `apps/web/lib/cutterlab-artifacts.ts`.

**Commande locale recommandée (PowerShell) :**

```powershell
$env:CUTTERLAB_ARTIFACTS_DIR = "C:\Users\clema\Documents\Cutterlab-dev-artifacts"
```

Scripts Python : `artifacts_subdir("…")` · TypeScript : `artifactsSubdir("…")` / `ensureArtifactsSubdir("…")`.

**Génération vs exposition web :** les scripts d'export écrivent par défaut dans `CUTTERLAB_ARTIFACTS_DIR`. Pour les pages dev qui lisent `/preview/dev-*`, passer `--sync-public` (export Python) ou servir via `/api/dev/artifacts/…` (dev only, `npm run dev`).

Benchmark `results/` et `reports/` : générés sous `{ARTIFACTS_DIR}/benchmark/` (plus sous `benchmark/` du repo).

---

## 10. Historical files — ignore for active work

Do **not** refactor or extend these unless explicitly asked:

| Location | Why |
|----------|-----|
| `tests/v01-plateform/` … `v07-plateform/` | Frozen Streamlit-era snapshots |
| `docs/archive/` | Closed sprint reports & superseded rendering docs |
| `docs/product/single-mesh-source-validation/` | Phase 1–2 diagnosis journal (reference only) |
| `legacy/streamlit/` | Old UI shell |
| `docs/rendering/da-exploration/` | DA moodboard HTML (not product code) |
| Deleted `contact-shadow/` | Migrated to `hero-renderer/shadow/DirectionalSoftShadow.tsx` |

**Pipeline modes to preserve (not delete):** `legacy`, `single_source_regions`, `single_product_mesh`, `production_mesh_static` — each has active tests or dev-compare fixtures.

---

## 11. Agent guardrails (summary)

From `docs/RULES.md`:

- Never mix cutter and stamp logic
- Never rewrite unrelated code
- Never change working geometry without B3/parity test validation
- UI must not contain geometry code
- Read existing files before editing; one concern per change
- No massive files (>500 lines guideline)
- Do not delete tests, pipelines, or product code in housekeeping without explicit approval

---

## 12. Monorepo map (abbreviated)

```text
apps/web/           Next.js Atelier, Hero renderer, workshop features
apps/api/           FastAPI (scaffold)
apps/worker/        Job worker (scaffold)
packages/           domain, engines, storage, sdk (scaffold)
core/               Python services (import, companion, engineering)
cutter_engine.py    Cutter mesh assembly (B3)
stamp_engine.py     Stamp mesh
preview_asset.py    GLB/STL preview builders
scripts/            Export, validation, benchmark CLIs
benchmark/          CBG fixture corpus (metadata-heavy)
docs/product/       Living product docs
docs/engineering/   Manufacturing rules R-001…
docs/adr/           Architecture decision records
```

---

## 13. Current sprint context

Checkpoint: **hero + smart import progress** (workshop companion, manual crop, production mesh static in dev, cleanup pipeline). Large uncommitted work may exist on branch — always `git status` before assuming clean tree.

**Phase 2 housekeeping (Phase 2A done):** scripts migrés vers `CUTTERLAB_ARTIFACTS_DIR` ; benchmark results/reports externalisés ; `--sync-public` pour fixtures dev. Reste : prune `tests/v0*-plateform/`, add CI for TS tests, add `fixtures/test-star.png`.

---

*For disposable sprint reports see `docs/archive/sprint-reports/`. For field notes from fabrication see `docs/field_notes/`.*
