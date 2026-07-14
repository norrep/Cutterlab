# Statut du projet Cutterlab

Tableau de bord — mettre à jour à la clôture de chaque sprint.

---

## Phase de conception

| Élément | Statut |
|---------|--------|
| Vision | ✅ Figée — [VISION.md](./VISION.md) |
| UX Home | ✅ Validée |
| UX Atelier | ✅ Validée |
| Architecture | ✅ Figée — [docs/ARCHITECTURE.md](./docs/ARCHITECTURE.md) |
| ADR | ✅ Rédigés — [docs/adr/](./docs/adr/) |
| Documentation fondatrice | ✅ Rédigée |

**Phase de conception : terminée.**  
Le développement se poursuit exclusivement par sprints → [ROADMAP.md](./ROADMAP.md)

---

## Stack validée

| Couche | Technologie |
|--------|-------------|
| Frontend | Next.js, TypeScript, Tailwind, React Three Fiber |
| Backend | FastAPI, Pydantic, OpenAPI `/api/v1` |
| Worker | Python, Redis queue |
| Base de données | PostgreSQL |
| Fichiers | BlobStore (local → S3) |
| Moteurs | Python existant (ToolEngine Registry) |
| Preview V1 | STL simplifié + R3F |
| Prototype interne | Streamlit (legacy) |

---

## Branche de travail V2

`next-frontend-migration` — ✅ créée

---

## Priorité produit actuelle

**Sprint 5 — Living Workshop** — le cœur de Cutterlab.

Connecter en un seul système : dessin → moteur Python → Preview Asset → Hero → configurateur → prix → fabrication.

→ Documentation : [SPRINT_5_LIVING_WORKSHOP.md](./docs/product/SPRINT_5_LIVING_WORKSHOP.md)

**Parallèle — architecture moteur :** [ADR-021 — Drawing Interpretation Engine](./docs/adr/021-drawing-interpretation-engine.md) — direction acceptée, implémentation planifiée par phases (voir [ROADMAP.md](./ROADMAP.md) track moteur).

**Pivot produit — Material Intelligence™ :** [ADR-023](./docs/adr/023-material-intelligence-engine.md) — Sprint **6.2 Material Policies livré** · **Handbook** [R-001→R-020](./docs/engineering/CUTTERLAB_ENGINEERING_HANDBOOK.md).

**Corpus :** [benchmark/](../../benchmark/) — CBG M0 (555 fixtures) + **M1** (gold, scoring, visualizer, rapports).

**Règle de complétion :** aucune évolution DIE significative terminée sans évaluation benchmark — [ADR-021](./docs/adr/021-drawing-interpretation-engine.md).

---

## Développement

### Phase 1 — Frontend mocké

- [x] **Sprint 1** — Initialisation du monorepo
- [x] **Sprint 2** — Home
- [x] **Sprint 3** — Atelier (layout & panneaux)
- [x] **Sprint 4** — Preview 3D product rendering (R3F studio, STL Python, interactions, cadrage silhouette)
- [ ] **Sprint 5** — Gallery & finition Phase 1 — **reporté** (priorité Living Workshop)

### Phase 2 — API & persistance

- [ ] **Sprint 6** — API foundation (FastAPI, PostgreSQL, CRUD)
- [ ] **Sprint 7** — Upload & Assets
- [ ] **Sprint 8** — Jobs & Worker scaffold

### Phase 3 — Moteur & fabrication

- [ ] **Sprint 9** — ToolDefinition & Registry
- [ ] **Sprint 10** — Vectorisation & analyse
- [ ] **Sprint 11** — Génération & Preview 3D réelle
- [ ] **Sprint 12** — Commande

### Phase 4 — Consolidation

- [ ] **Sprint 13** — Modifier le dessin (crop)
- [ ] **Sprint 14** — Autosave serveur & reprise session
- [ ] **Sprint 15** — Tests, observabilité, durcissement beta

---

## Track produit — Living Workshop (Sprint 5)

Documentation : [SPRINT_5_LIVING_WORKSHOP.md](./docs/product/SPRINT_5_LIVING_WORKSHOP.md)

| Sous-sprint | Objectif | Statut |
|-------------|----------|--------|
| **5.1** | Import intelligent — contour détecté = source de vérité Hero | **Terminé** |
| **5.2** | Nettoyage intelligent | **En cours** |
| **5.3** | Dimensionnement vivant | Planifié |
| **5.4** | Usage intelligent + Journal d’optimisation | **Gelé** — requalifié par [ADR-023](./docs/adr/023-material-intelligence-engine.md) → Sprint 6 |
| **5.5** | Prix vivant | Planifié |
| **5.6** | Architecture Tampons | Planifié |

**Prérequis clôturés :**
- [x] **Sprint 4C** — Hero Moment + Atelier Reveal + orbit — [SPRINT_4C](./docs/archive/sprint-reports/SPRINT_4C_HERO_MOMENT_ATELIER.md)
- [x] Hero Product Renderer — mature, gelé
- [x] **Hero Runtime Phase 2** — mesh fabrication unique (`single_product_mesh`) — **dev-only**, validation visuelle pending — [PHASE-2-HERO-RUNTIME](./docs/product/single-mesh-source-validation/PHASE-2-HERO-RUNTIME.md) · [REGRESSION-DIAGNOSIS](./docs/product/single-mesh-source-validation/REGRESSION-DIAGNOSIS.md)

**Preview pipeline actif :**

| Environnement | Mode |
|---------------|------|
| Production / CI | `legacy` — chemin visuellement stable (Hero multi-régions) |
| Dev local (`npm run dev`) | `production_mesh_static` — mesh B3 fidèle dans `/workshop` |

`single_product_mesh` et comparaison multi-pipelines : `/workshop/dev-preview-compare`.

**Sprint Preview V1 — Production Mesh Workshop Integration :** livré · validation manuelle Atelier approuvée — [PRODUCTION-MESH-WORKSHOP-INTEGRATION.md](./docs/product/PRODUCTION-MESH-WORKSHOP-INTEGRATION.md)

---

## Track produit — Material Intelligence™ (Sprint 6)

**Statut :** direction **acceptée** — documentation 6.1 + **6.1 bis clôturées** (juillet 2026)

Documentation : [MATERIAL_INTELLIGENCE_ENGINE.md](./docs/product/MATERIAL_INTELLIGENCE_ENGINE.md) · [ADR-023](./docs/adr/023-material-intelligence-engine.md)

| Sous-sprint | Objectif | Statut |
|-------------|----------|--------|
| **6.1** | Architecture — ADR + spec | **Terminé** |
| **6.1 bis** | Raffinement produit — terminologie, cartes, Companion, Demain | **Terminé** |
| **6.2** | Material Policies (interne) | **Livré** |
| **6.2 bis** | Engineering Handbook — 20 règles (v1.1) | **Terminé** |
| **6.3** | Engineering Intelligence — Responsibility Map | **Terminé** |
| **6.3 bis** | Manufacturing & Production Intelligence | **Terminé** |
| **6.4** | Engineering Decision Pipeline | **Terminé** |
| **6.4 bis** | Engineering Resolution Loop | **Terminé** |
| **6.4 ter** | Atelier Field Notes | **Terminé** |
| **6.5 P0** | Manufacturing Profiles | **Livré** |
| **6.5.1** | Blade Solver | **Livré** |
| **6.5.1 bis** | Blade Solver — intégration Atelier | **Livré** |
| **6.5.1 ter** | Cutterlab Companion | **Livré** |
| **6.5.2 P0** | Structure Solver — architecture symbolique | **Livré** — [STRUCTURE_SOLVER.md](./docs/product/STRUCTURE_SOLVER.md) |
| **6.5.2 bis** | Structure Solver — intégration Atelier | **Livré** |
| **6.5.2 ter** | Structure Validation & Companion Sync | **Livré** — [structure-validation/](./docs/product/structure-validation/index.html) |
| **6.5.2 mesh** | Nervures ancrées Baseline 3 | **Clôturé** — [MESH-BASELINE-B3.md](./docs/product/MESH-BASELINE-B3.md) · Bambu + OrcaSlicer · 19 slivers acceptés |
| **6.5.2 preview** | Production Preview Baseline (dev) | **Livré** — [PRODUCTION-PREVIEW-BASELINE.md](./docs/product/PRODUCTION-PREVIEW-BASELINE.md) · parité mesh/STL/GLB |
| **6.5.3 P0** | Ergonomics Solver — architecture symbolique | **Livré** — [ERGONOMICS_SOLVER.md](./docs/product/ERGONOMICS_SOLVER.md) |
| **6.5.3 bis** | Ergonomics Physical Mapping | **Livré** — [ERGONOMICS_PHYSICAL_MAPPING.md](./docs/product/ERGONOMICS_PHYSICAL_MAPPING.md) |
| **6.5.3 ter** | Engineering Resolution Pipeline | **Livré** — `resolve_cutter_engineering()` · `EngineeringResolvedCutter` |
| **6.5.4** | Ergonomics Integration — Phase 1 (poignée) | **Livré** — `apply_ergonomics_physical()` |
| **6.5.5** | Handle Comfort Geometry — chanfreins poignée | **Livré** — [HANDLE_COMFORT_GEOMETRY.md](./docs/product/HANDLE_COMFORT_GEOMETRY.md) |
| **6.5.3** | Ergonomics Solver — intégration mesh avancée (congés, relief) | Planifié |
| **6.5.2** | Manufacturing solvers (suite) | Planifié |
| **6.6** | UI Material Selector — 4 cartes | Planifié |
| **6.7** | Companion connecté — voix artisan | Planifié |
| **6.8** | Paramètres automatiques | Planifié |
| **6.9** | Tests | Planifié |

**Terminologie :** Material Intelligence™ = fonctionnalité produit · MaterialPolicy = implémentation interne.

**Question UX :** « Que souhaitez-vous découper ? »

**Handbook :** [CUTTERLAB_ENGINEERING_HANDBOOK.md](./docs/engineering/CUTTERLAB_ENGINEERING_HANDBOOK.md) · **Pipeline :** [ENGINEERING_DECISION_PIPELINE.md](./docs/product/ENGINEERING_DECISION_PIPELINE.md) · **Fabrication :** [MANUFACTURING_INTELLIGENCE.md](./docs/product/MANUFACTURING_INTELLIGENCE.md)

**Principe :** Cutterlab = **service de fabrication** — ProductionRecipe = référence atelier (pas export STL utilisateur).

**Gate implémentation :** 6.5 P0 profiles ✅ — Rule Engine (6.5) peut démarrer.

**Profils :** [MANUFACTURING_PROFILES.md](./docs/product/MANUFACTURING_PROFILES.md) · `core/manufacturing_profiles/`

**Mémoire terrain :** [field_notes/](./docs/field_notes/README.md)

**Discipline architecture :** [FUTURE_IDEAS.md](./FUTURE_IDEAS.md) — « Est-ce que ça permet de mieux fabriquer un outil aujourd'hui ? »

---

## Track moteur — Drawing Interpretation Engine (ADR-021)

**Statut :** direction **acceptée** — juillet 2026

| Phase | Objectif | Statut |
|-------|----------|--------|
| **0** | Instrumentation shadow mode | Planifié |
| **1** | Candidats & crop multi-dessins | Planifié |
| **2** | Classification sémantique | Planifié |
| **3** | Pipeline SVG | Planifié |
| **4** | Tool Interpretation Policies | Planifié |
| **5** | Corpus + pilotage benchmark | **M1 livré** — [benchmark/](../../benchmark/) visualizer & scoring |
| **M2** | Runner moteur + score géométrique | **Livré** — `run_engine.py`, `geometric_v1` |
| **M3+** | CI Boss gate | Planifié |

→ [ADR-021](./docs/adr/021-drawing-interpretation-engine.md) · [Spec technique](./docs/product/DRAWING_INTERPRETATION_ENGINE.md) · **Gate :** évaluation CBG obligatoire pour clôturer toute phase

---

## Backlog post-MVP (non démarré)

**Reporté après Living Workshop :**
- [ ] Gallery publique & publication Creation
- [ ] Page Shop / boutique
- [ ] Bloc infos produit (4C.4 — annulé)

**Autres :**
- [ ] Sprint 4.6 — Focal `cutting_edge` (renderer gelé)
- [ ] Comptes utilisateur & bibliothèque
- [ ] Outils additionnels (rouleau, rib, profil, poignée)
- [ ] IA génération / édition dessin
- [ ] Marketplace & abonnement premium
- [ ] Mode pro (Organizations)
- [ ] apps/admin (remplacement Streamlit)
- [ ] Application mobile
- [ ] Partenaires fabrication

---

## Dernière mise à jour

**Juillet 2026** — … **Baseline 3 mesh clôturée** : nervures ancrées validées Bambu Studio + OrcaSlicer ; 19 faces colinéaires Manifold acceptées comme warning numérique (fabrication approuvée) — [MESH-BASELINE-B3.md](./docs/product/MESH-BASELINE-B3.md) · [clôture](./docs/field_notes/2026-07-12_mesh-baseline-b3-closure.md). **Production Preview Baseline** dev-only — parité mesh/STL/GLB — [PRODUCTION-PREVIEW-BASELINE.md](./docs/product/PRODUCTION-PREVIEW-BASELINE.md). **ADR-023** (Material Intelligence™) … Sprint 6.2 Material Policies **livré**. **Engineering Handbook** (6.2 bis) — 20 règles R-001→R-020.

---

*Voir [ROADMAP.md](./ROADMAP.md) pour le détail de chaque sprint.*
