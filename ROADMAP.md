# Roadmap de développement Cutterlab V2

Roadmap **technique**, organisée en sprints. Chaque sprint a un objectif clair, des livrables testables et des critères de validation.

**Branche de développement V2** : `next-frontend-migration`  
**Prototype interne** : Streamlit reste sur `main` / racine, non régressif.

**Référence** : [VISION.md](./VISION.md) · [docs/ARCHITECTURE.md](./docs/ARCHITECTURE.md) · [PROJECT_STATUS.md](./PROJECT_STATUS.md)

---

## Phase 0 — Conception ✅

| Élément | Statut |
|---------|--------|
| Vision produit | ✅ Figée |
| UX Home & Atelier | ✅ Validée |
| Architecture V2 | ✅ Figée |
| ADR | ✅ Rédigés |
| Documentation fondatrice | ✅ Rédigée |

---

## Phase 1 — Frontend mocké (UX validée sans moteur)

### Sprint 1 — Initialisation du monorepo

**Objectif** : Structure repo V2, tooling de base, branche de travail.

**Fonctionnalités**
- Créer branche `next-frontend-migration`
- Scaffold `apps/web` (Next.js, TypeScript, Tailwind, App Router)
- Dossiers `packages/` (types, config — stubs)
- `legacy/streamlit/` ou documentation du shim imports
- Design tokens (blanc cassé, lime, espacements)
- ESLint, Prettier, structure `features/`
- Lien documentation (README, VISION, ARCHITECTURE)

**Dépendances** : aucune

**Critères de validation**
- `npm run dev` démarre Home placeholder
- Structure dossiers conforme à [ARCHITECTURE.md](./docs/ARCHITECTURE.md)
- Streamlit existant lance toujours sans modification

**Livrables** : monorepo initialisé, CI lint front (optionnel)

---

### Sprint 2 — Home

**Objectif** : Reproduire le parcours et le wording Home validés (données mockées).

**Fonctionnalités**
- `SiteHeader` (Logo, Créer, Gallery, Boutique, Compte, Panier placeholder)
- `HeroImport` — dropzone mock, formats SVG/PNG/JPG
- Choix outil : Emporte-pièce / Tampon + « Bientôt »
- `TrustLine`, `DemoPipeline` (dessin → contour → outil)
- `GalleryTeaser`, `ToolCardsSection`, `ShopPreview` (4 produits mock)
- Navigation vers `/workshop` avec état mock

**Dépendances** : Sprint 1

**Critères de validation**
- Responsive mobile / desktop
- Wording conforme VISION (pas « configurateur »)
- Parcours cliquable Home → Atelier (mock)

**Livrables** : page `/` complète en mock

---

### Sprint 3 — Atelier (layout & panneaux)

**Objectif** : Structure Atelier 3 colonnes, états UX, autosave local.

**Fonctionnalités**
- Route `/workshop`
- `WorkshopLayout` responsive
- Colonne gauche : `DrawingPanel` (Mon dessin, Modifier, Importer, `AnalysisStatus`)
- Colonne droite : `CreationPanel` (3 choix : outil, taille slider 6–15 cm, usage)
- Messages intelligents par usage (`CreationAssistant`)
- `OrderSummary` — récap, prix mock unique, CTA « Commander cet outil → » sans prix
- `features/project/` — store Zustand, types `WorkshopSession`, `Creation`, `ToolDesign`
- Autosave `localStorage` (`workshopSessionId`)

**Dépendances** : Sprint 2

**Critères de validation**
- Aucune barre de progression, colonne d'étapes, vue 2D principale, double prix
- Aucun paramètre technique visible
- Autosave : rechargement page restaure l'état
- Revue UX interne validée

**Livrables** : Atelier mock fonctionnel bout-en-bout (sans vraie génération)

---

### Sprint 4 — Preview 3D (placeholder)

**Objectif** : Composant preview centrale, interactions rotation / zoom / reset.

**Fonctionnalités**
- `Preview3D` — React Three Fiber
- STL demo statique embarqué (ou placeholder géométrie simple)
- `PreviewControls` — rotation, zoom, reset
- Intégration centre Atelier
- États : idle, loading, ready, error (mock)

**Dépendances** : Sprint 3

**Critères de validation**
- Preview occupe le centre visuel
- Manipulation fluide desktop ; acceptable mobile
- Pas de vue 2D concurrente

**Livrables** : preview 3D mock dans l'Atelier

---

### Sprint 5 — Gallery & finition Phase 1

> **Statut : reporté** (juillet 2026) — priorité produit transférée au [**Living Workshop**](./docs/product/SPRINT_5_LIVING_WORKSHOP.md). Gallery et Shop seront plus utiles une fois l’Atelier connecté au moteur.

**Objectif** *(inchangé, exécution différée)* : Page Gallery placeholder, polish responsive, revue Phase 1.

**Fonctionnalités**
- Route `/gallery` — grille mock (métiers, exemples)
- Route `/shop` — aperçu boutique
- États vides, loading, erreurs (patterns réutilisables)
- Revue accessibilité basique (focus, contrastes)
- Gel des types TypeScript (`packages/types`) alignés domaine

**Dépendances** : Sprint 4

**Critères de validation**
- Parcours complet Home → Atelier → OrderSummary (mock) validé par l'équipe
- Design respirant, premium (VISION)
- Types prêts pour branchement API Phase 2

**Livrables** : **Phase 1 clôturée** — frontend mock prêt pour démo / beta visuelle

---

## Phase 2 — API & persistance

### Sprint 6 — API foundation

**Objectif** : FastAPI, PostgreSQL, entités domaine CRUD.

**Fonctionnalités**
- Scaffold `apps/api` (FastAPI, Pydantic, OpenAPI `/api/v1`)
- PostgreSQL + Alembic migrations
- Modèles : `User`, `WorkshopSession`, `Creation`, `ToolDesign`, `Asset`, `Job`
- CRUD : `POST/GET/PATCH` workshop sessions, creations, tool-designs
- Docker Compose : postgres, redis (redis utilisé Sprint 8)
- Génération `packages/sdk` depuis OpenAPI

**Dépendances** : Sprint 5 (types front)

**Critères de validation**
- Migrations appliquées
- CRUD testé (pytest + httpx)
- Front peut remplacer mocks par SDK (sessions, creations)

**Livrables** : API CRUD + SDK

---

### Sprint 7 — Upload & Assets

**Objectif** : Upload fichiers, modèle Asset, BlobStore.

**Fonctionnalités**
- Abstraction `BlobStore` (filesystem local)
- `POST /creations` + upload source
- Entité `Asset` (kind, checksum, storageKey, visibility)
- Signed URLs (dev : URLs locales sécurisées)
- Branchement front : dropzone → API

**Dépendances** : Sprint 6

**Critères de validation**
- Upload SVG/PNG/JPG validé (règles `validation_service`)
- Asset persisté, Creation liée
- Front affiche thumbnail depuis API

**Livrables** : import réel fichier → Creation en base

---

### Sprint 8 — Jobs & Worker scaffold

**Objectif** : Infrastructure async, worker séparé (deployable).

**Fonctionnalités**
- Scaffold `apps/worker`
- Redis + queue jobs (RQ ou équivalent)
- Entité `Job` (type, status, progress, result, error)
- `GET /jobs/{id}` polling
- Endpoints `analyze`, `generate` → enqueue (stub handler)

**Dépendances** : Sprint 7

**Critères de validation**
- Job créé, traité, statut pollable
- API reste responsive (pas de blocage sync)

**Livrables** : pipeline jobs opérationnel (handlers stub)

---

## Phase 3 — Moteur & fabrication

### Sprint 9 — ToolDefinition & Registry

**Objectif** : Couche déclarative outils + registry (cutter, stamp).

**Fonctionnalités**
- `ToolDefinition` (cutter, stamp) — YAML ou dataclass
- `ToolEngine` Protocol + Registry
- Wrappers `CutterEngine`, `StampEngine` (code existant)
- `packages/domain/material_intent/` — mapping matière → MaterialPolicy *(remplace usage → presets — [ADR-023](./docs/adr/023-material-intelligence-engine.md))*
- Catalogue outils : `GET /catalog/tools`

**Dépendances** : Sprint 8

**Critères de validation**
- Registry résout cutter + stamp
- `apps/api` n'importe pas trimesh/opencv
- Tests contractuels registry

**Livrables** : ToolDefinition + Registry opérationnels

---

### Sprint 10 — Vectorisation & analyse

**Objectif** : Connecter `image_vectorizer` au worker — **évoluera vers le Drawing Interpretation Engine (ADR-021)**.

**Fonctionnalités**
- Job `analyze` → vectorisation PNG/JPG ou parse SVG
- `CreationVersion` + Asset motif SVG
- Statut « Dessin analysé » côté front
- Gestion erreurs contour

**Dépendances** : Sprint 9

**Critères de validation**
- Upload photo → contour → SVG persisté
- Parité qualité acceptable vs Streamlit (smoke tests)
- `tests/test_core_smoke.py` verts

**Livrables** : analyse réelle branchée

> **Note juillet 2026 :** [ADR-021](./docs/adr/021-drawing-interpretation-engine.md) redéfinit la cible long terme — analyse = interprétation du dessin, pas seulement vectorisation. Voir track **Moteur — Drawing Interpretation** ci-dessous.

---

### Sprint 11 — Génération & Preview 3D réelle

**Objectif** : Génération STL, preview R3F depuis API.

**Fonctionnalités**
- Job `generate` → ToolEngine → STL simplifié
- `ToolDesignVersion`, Asset preview mesh
- `GET /assets/{id}` signed URL
- Front : `Preview3D` charge STL depuis API
- Pricing : `estimatedPriceEur` dans ToolDesign → OrderSummary

**Dépendances** : Sprint 10

**Critères de validation**
- Changement taille / usage → regénération → preview mise à jour
- Prix unique dans OrderSummary
- Génération < timeout job (ou feedback progress)

**Livrables** : Atelier avec preview 3D réelle

---

### Sprint 12 — Commande

**Objectif** : Flux commande bout-en-bout.

**Fonctionnalités**
- `ManufacturableAsset` immutable
- `POST /orders` → persistance `data/orders/` ou table Order
- Notification e-mail admin (`email_notify` existant)
- `OrderModal` front (nom, e-mail, message)
- User anonymous → merge strategy (schema)

**Dépendances** : Sprint 11

**Critères de validation**
- Commande crée dossier production + e-mail (si SMTP)
- OrderLine référence asset figé
- Confirmation UX + reset / nouveau projet

**Livrables** : **MVP V2 fonctionnel** — parcours complet réel

---

## Phase 4 — Consolidation

### Sprint 13 — Modifier le dessin (crop)

**Objectif** : Recadrage et relance analyse.

**Fonctionnalités**
- UI crop (react-easy-crop ou équivalent)
- `POST` crop box → re-analyze
- Mise à jour CreationVersion

**Dépendances** : Sprint 12

**Critères de validation**
- Modifier → recadrer → nouveau contour → regénération OK

**Livrables** : flux « Modifier » complet

---

### Sprint 14 — Autosave serveur & reprise session

**Objectif** : Autosave PATCH robuste, reprise multi-appareil (même sans compte).

**Dépendances** : Sprint 12

**Critères de validation**
- Debounce PATCH tool-design
- Reprise via `workshopSessionId` + GET API
- Message « projet retrouvé »

**Livrables** : autosave serveur production-ready

---

### Sprint 15 — Tests, observabilité, durcissement

**Objectif** : Beta interne stable.

**Fonctionnalités**
- Tests E2E (Playwright) parcours principal
- Logs structurés, Sentry (optionnel)
- Gestion erreurs UX (upload, génération, commande)
- Documentation déploiement

**Dépendances** : Sprint 14

**Critères de validation**
- CI : lint + pytest core + E2E parcours heureux
- Streamlit toujours fonctionnel
- Checklist PROJECT_STATUS sprints 1–15 cochés

**Livrables** : **beta interne prête**

---

## Au-delà du MVP V2 (backlog, non planifié en sprints)

### Sprint 5 — Living Workshop *(priorité produit — cœur Cutterlab)*

> **Décision juillet 2026** : connecter dessin, moteur Python, Hero, configurateur, prix, usages et fabrication en **un seul système live**.  
> Documentation complète : [**SPRINT_5_LIVING_WORKSHOP.md**](./docs/product/SPRINT_5_LIVING_WORKSHOP.md)

| Sous-sprint | Objectif | Statut |
|-------------|----------|--------|
| **5.1** | Import intelligent — contour détecté = source de vérité Hero | Planifié |
| **5.2** | Nettoyage intelligent — Hero comme outil de compréhension | Planifié |
| **5.3** | Dimensionnement vivant — slider ↔ moteur ↔ Hero ↔ prix | Planifié |
| **5.4** | Usage intelligent — moteur + Hero + [Journal d’optimisation](./docs/product/SPRINT_5_USAGE_OPTIMIZATION_JOURNAL.md) | **Gelé** — requalifié par [ADR-023](./docs/adr/023-material-intelligence-engine.md) → Sprint 6 MIE |
| **5.5** | Prix vivant — conséquence, pas valeur arbitraire | Planifié |
| **5.6** | Architecture Tampons — même boucle, deux ToolDefinitions | Planifié |

**Prérequis clôturés :** Sprint **4C** (Hero Moment) · Hero Renderer gelé.

**Chevauche** les Phases 2–3 infra (Upload, Jobs, Vectorisation, Génération GLB) — voir dépendances dans le doc Sprint 5.

---

### Sprint 6 — Material Intelligence *(priorité produit — pivot usage → matière)*

> **Décision juillet 2026 :** le configurateur pose « Que souhaitez-vous découper ? » — Material Intelligence™ adapte l'outil à la matière.  
> **ADR :** [023-material-intelligence-engine.md](./docs/adr/023-material-intelligence-engine.md)  
> **Spec produit :** [MATERIAL_INTELLIGENCE_ENGINE.md](./docs/product/MATERIAL_INTELLIGENCE_ENGINE.md)

| Sous-sprint | Objectif | Statut |
|-------------|----------|--------|
| **6.1** | Architecture — ADR-023 + spec MIE | **Doc clôturée** |
| **6.1 bis** | Raffinement produit — terminologie, cartes, Companion, vision Demain | **Doc clôturée** |
| **6.2** | Material Policies (interne) | **Livré** |
| **6.2 bis** | Cutterlab Engineering Handbook — 20 règles R-001→R-020 | **Doc clôturée** (v1.1 enrichie) |
| **6.3** | Engineering Intelligence — Responsibility Map | **Doc clôturée** — [ENGINEERING_INTELLIGENCE.md](./docs/product/ENGINEERING_INTELLIGENCE.md) |
| **6.3 bis** | Manufacturing & Production Intelligence | **Doc clôturée** — [MANUFACTURING_INTELLIGENCE.md](./docs/product/MANUFACTURING_INTELLIGENCE.md) · [PRODUCTION_INTELLIGENCE.md](./docs/product/PRODUCTION_INTELLIGENCE.md) |
| **6.4** | Engineering Decision Pipeline | **Doc clôturée** — [ENGINEERING_DECISION_PIPELINE.md](./docs/product/ENGINEERING_DECISION_PIPELINE.md) |
| **6.4 bis** | Engineering Resolution Loop | **Doc clôturée** — [ENGINEERING_RESOLUTION_LOOP.md](./docs/product/ENGINEERING_RESOLUTION_LOOP.md) |
| **6.4 ter** | Atelier Field Notes | **Doc clôturée** — [field_notes/](./docs/field_notes/README.md) |
| **6.5 P0** | Manufacturing Profiles — vocabulaire + enums | **Livré** — [MANUFACTURING_PROFILES.md](./docs/product/MANUFACTURING_PROFILES.md) · `core/manufacturing_profiles/` |
| **6.5.1** | Blade Solver — première implémentation EI | **Livré** |
| **6.5.1 bis** | Blade Solver — intégration Atelier | **Livré** |
| **6.5.1 ter** | Cutterlab Companion — bénéfices Atelier | **Livré** |
| **6.5.2 P0** | Structure Solver — architecture symbolique | **Livré** — [STRUCTURE_SOLVER.md](./docs/product/STRUCTURE_SOLVER.md) · `solve_structure()` |
| **6.5.2 bis** | Structure Solver — intégration Atelier | **Livré** |
| **6.5.2 ter** | Structure Validation & Companion Sync | **Livré** — [structure-validation/](./docs/product/structure-validation/index.html) |
| **6.5.2 mesh** | Nervures ancrées — Baseline 3 | **Clôturé** — [MESH-BASELINE-B3.md](./docs/product/MESH-BASELINE-B3.md) · Bambu + OrcaSlicer · validation dual status |
| **6.5.2 preview** | Production Preview Baseline (dev) | **Livré** — [PRODUCTION-PREVIEW-BASELINE.md](./docs/product/PRODUCTION-PREVIEW-BASELINE.md) · parité mesh/STL/GLB |
| **Preview V1** | Production mesh static — intégration Atelier `/workshop` | **Livré** — validation manuelle approuvée — [PRODUCTION-MESH-WORKSHOP-INTEGRATION.md](./docs/product/PRODUCTION-MESH-WORKSHOP-INTEGRATION.md) · dev : `production_mesh_static` · prod : `legacy` |
| **6.5.3 P0** | Ergonomics Solver — architecture symbolique | **Livré** — [ERGONOMICS_SOLVER.md](./docs/product/ERGONOMICS_SOLVER.md) · `solve_ergonomics()` |
| **6.5.3 bis** | Ergonomics Physical Mapping | **Livré** — [ERGONOMICS_PHYSICAL_MAPPING.md](./docs/product/ERGONOMICS_PHYSICAL_MAPPING.md) |
| **6.5.3 ter** | Engineering Resolution Pipeline | **Livré** — `resolve_cutter_engineering()` · `EngineeringResolvedCutter` |
| **6.5.4** | Ergonomics Integration — Phase 1 (poignée) | **Livré** — `apply_ergonomics_physical()` · `rim_thickness` / `rim_height` |
| **6.5.5** | Handle Comfort Geometry — chanfreins poignée | **Livré** — [HANDLE_COMFORT_GEOMETRY.md](./docs/product/HANDLE_COMFORT_GEOMETRY.md) |
| **6.5.3** | Ergonomics Solver — intégration mesh avancée (congés, relief) | Planifié |
| **6.5.2** | Manufacturing solvers (suite) | Planifié |
| **6.6** | UI Material Selector — 4 cartes matière | Planifié |
| **6.7** | Companion connecté — voix artisan | Planifié |
| **6.8** | Paramètres automatiques (pipeline complet) | Planifié |
| **6.9** | Tests — parcours Atelier + CBG | Planifié |

**Remplace :** usages / presets métier · **Requalifie :** Sprint 5.4 Usage intelligent.

**Pipeline :** Material Intent → Material Intelligence™ → MaterialPolicy → ToolPolicy → Manufacturing.

**Terminologie :** Material Intelligence™ = produit visible · MaterialPolicy = interne.

**Savoir-faire technique :** [Engineering Handbook](./docs/engineering/CUTTERLAB_ENGINEERING_HANDBOOK.md) · [Engineering Intelligence](./docs/product/ENGINEERING_INTELLIGENCE.md) · [Decision Pipeline](./docs/product/ENGINEERING_DECISION_PIPELINE.md) · [Manufacturing Intelligence](./docs/product/MANUFACTURING_INTELLIGENCE.md)

**Principe fabrication :** service atelier — l'utilisateur reçoit un **outil fabriqué**, pas un STL. Optimiser la **qualité produite**, pas le slicer maison.

**Gate :** 6.5 P0 manufacturing profiles ✅ · Rule Engine (6.5) peut démarrer.

**Prérequis :** ADR-020 (ToolDesign) · Living Workshop partiel (N3 regénération) · Registry stub ou Sprint 9.

---

### Track moteur — Drawing Interpretation Engine *(priorité architecture — ADR-021)*

> **Décision juillet 2026 :** le moteur passe de « vision → contour » à « interprétation → intention → fabrication ».  
> **ADR :** [021-drawing-interpretation-engine.md](./docs/adr/021-drawing-interpretation-engine.md)  
> **Spec technique :** [DRAWING_INTERPRETATION_ENGINE.md](./docs/product/DRAWING_INTERPRETATION_ENGINE.md)

| Phase | Objectif | Statut |
|-------|----------|--------|
| **0 — Instrumentation** | Shadow `interpretation.json`, DrawingInsights, logs scores | Planifié |
| **1 — Candidats & crop** | Multi-dessins, confiance API, sélection utilisateur | Planifié |
| **2 — Classification** | Géométrie sémantique, trait fin, fermeture, grille | Planifié |
| **3 — Pipeline SVG** | Strokes, paths ouverts, profils d'entrée | Planifié |
| **4 — Tool policies** | Cutter, tampon contour, tampon plein | Planifié |
| **5 — Corpus** | `benchmark/` — CBG M0 + **M1** (visualizer, scoring) | **M1 livré** |
| **M2 — Runner moteur** | `run_engine.py` + scoring `geometric_v1` | **Livré** |
| **M3+** | CI Boss gate, scoring sémantique | Planifié |

**Prérequis :** Living Workshop N1 opérationnel (Sprint 5.1–5.2 en cours).

**Invariant :** migration progressive — pas de big-bang ; parité cas simples ~90 %.

**Gate complétion :** aucune phase moteur terminée sans évaluation sur le [CBG](./benchmark/) — voir [ADR-021](./docs/adr/021-drawing-interpretation-engine.md).

---

### Sprints produit Atelier / Preview *(track parallèle — numérotation produit)*

| Sprint | Objectif | Statut |
|--------|----------|--------|
| **4C** | Hero Moment + Atelier Reveal + orbit | **Clôturé** — [SPRINT_4C_HERO_MOMENT_ATELIER.md](./docs/archive/sprint-reports/SPRINT_4C_HERO_MOMENT_ATELIER.md) |
| **Hero Runtime Ph.2** | Single product mesh — shader reveal, suppression clip | **Implémenté** — validation visuelle **pending** — [PHASE-2-HERO-RUNTIME.md](./docs/product/single-mesh-source-validation/PHASE-2-HERO-RUNTIME.md) · [REGRESSION-DIAGNOSIS.md](./docs/product/single-mesh-source-validation/REGRESSION-DIAGNOSIS.md) |
| **Preview V1** | `production_mesh_static` dans Atelier réel | **Livré** — grille + nervures B3 · sans Hero — [PRODUCTION-MESH-WORKSHOP-INTEGRATION.md](./docs/product/PRODUCTION-MESH-WORKSHOP-INTEGRATION.md) |
| **4C.4** | Bloc infos produit | **Annulé** (double emploi UI) |
| **5** *(produit)* | **Living Workshop** — Atelier live | **Planifié** — [SPRINT_5_LIVING_WORKSHOP.md](./docs/product/SPRINT_5_LIVING_WORKSHOP.md) |
| **6** *(produit)* | **Intelligence stack** — Material · Engineering · Manufacturing | **Doc clôturée** (6.1–6.3 bis) — [MIE](./docs/product/MATERIAL_INTELLIGENCE_ENGINE.md) · [EI](./docs/product/ENGINEERING_INTELLIGENCE.md) · [MI](./docs/product/MANUFACTURING_INTELLIGENCE.md) |
| **4.6** | Focal produit `cutting_edge` (renderer) | **Reporté** — renderer gelé — [HERO_PRODUCT_RENDERER.md](./docs/HERO_PRODUCT_RENDERER.md) §5bis |

*Ne pas confondre **Sprint 6 produit** (Material Intelligence) avec **Phase 2 Sprint 6 infra** (API foundation) ci-dessus.*  
*Ne pas confondre avec **Phase 1 Sprint 5** (Gallery & finition — **reporté**) ci-dessus.*

**Reporté après Living Workshop :**
- Gallery publique (publication Creation)
- Page Shop / boutique
- Bloc infos produit (4C.4)

**Autres backlog :**
- Comptes utilisateur & bibliothèque personnelle
- Outils « Bientôt » (rouleau, rib, profil, poignée)
- IA génération / édition dessin
- Marketplace & abonnement premium
- Mode pro (Organizations)
- `apps/admin` remplaçant Streamlit
- App mobile (Expo)
- Partenaires fabrication & webhooks

---

## Estimation globale

| Phase | Sprints | Durée indicative (1 dev) |
|-------|---------|---------------------------|
| Phase 1 — Front mocké | 1–5 | 4–6 semaines |
| Phase 2 — API | 6–8 | 3–4 semaines |
| Phase 3 — Moteur | 9–12 | 4–6 semaines |
| Phase 4 — Consolidation | 13–15 | 2–3 semaines |
| **Total MVP V2** | **15 sprints** | **~13–19 semaines** |

*Estimation indicative — ajuster après vélocité Sprint 1–2.*

---

*Mettre à jour [PROJECT_STATUS.md](./PROJECT_STATUS.md) à la clôture de chaque sprint.*
