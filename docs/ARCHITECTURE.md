# Architecture Cutterlab V2

Document de synthèse — pour le détail des décisions, voir [docs/adr/](../docs/adr/).

> Architecture **figée**. Ce document ne remplace pas les ADR ; il en donne une vue d'ensemble.

---

## Vue d'ensemble

Cutterlab V2 est une plateforme web composée de :

| Brique | Rôle | Emplacement |
|--------|------|-------------|
| **Web** | Interface utilisateur (Home, Atelier, Gallery) | `apps/web` |
| **API** | HTTP, auth, orchestration légère | `apps/api` |
| **Worker** | Génération, vectorisation, jobs CPU | `apps/worker` |
| **Domain** | Entités, règles métier, invariants | `packages/domain` |
| **Engines** | Moteurs de fabrication + registry | `packages/engines` |
| **Storage** | BlobStore, repositories | `packages/storage` |
| **SDK** | Client TypeScript généré (OpenAPI) | `packages/sdk` |
| **Legacy** | Prototype Streamlit interne | `legacy/streamlit` |

Les moteurs Python historiques (`cutter_engine`, `stamp_engine`, `image_vectorizer`) sont **conservés** et encapsulés derrière le **ToolEngine Registry**. Ils ne sont pas réécrits.

```
┌─────────────┐     ┌─────────────┐
│  apps/web   │     │ apps/mobile │  (futur)
└──────┬──────┘     └──────┬──────┘
       │    packages/sdk   │
       ▼                   ▼
┌──────────────────────────────────┐
│           apps/api               │  ← jamais trimesh/opencv
└──────────────┬───────────────────┘
               │
       ┌───────┼───────┐
       ▼       ▼       ▼
   PostgreSQL  Redis  BlobStore
               │
       ┌───────▼───────┐
       │  apps/worker  │  ← ToolEngine Registry
       └───────┬───────┘
               ▼
        packages/engines
        (cutter, stamp, …)
```

---

## Modèle de données

### Entités et responsabilités

| Entité | Rôle | Durée de vie |
|--------|------|--------------|
| **User** | Compte (anonymous ou enregistré) | Permanent |
| **WorkshopSession** | Contexte UX de l'Atelier, autosave | Éphémère (TTL) |
| **Creation** | Le dessin — héros produit | Permanent, versionné |
| **CreationVersion** | Snapshot vectorisation / source | Immutable par version |
| **ToolDesign** | Intention de fabrication (outil, taille, usage) | Permanent |
| **ToolDesignVersion** | Paramètres résolus + preview | Versionné |
| **Asset** | Fichier (source, SVG, STL, thumbnail) | Permanent |
| **ManufacturableAsset** | STL figé pour fabrication | **Immutable** |
| **Job** | Opération async (analyze, generate) | Éphémère |
| **Order** | Commande fabrication | Permanent |

### Relations (simplifié)

```
User
 └── WorkshopSession ──► Creation ──► CreationVersion ──► Asset(s)
                              │
                              └── ToolDesign ──► ToolDesignVersion ──► Asset(s)
                                              └── ManufacturableAsset
                                                        │
Order ──► OrderLine ──► ManufacturableAsset (figé)
```

**Règle fabrication** : une commande référence toujours un `ManufacturableAsset` immutable — jamais une regénération à la volée.

**Règle réutilisation** : une `Creation` peut produire plusieurs `ToolDesign` (cutter + tampon + rouleau futur).

MVP : relations **1:1:1** implémentables ; schéma **1:N** dès le départ.

---

## ToolEngine et ToolDefinition

Chaque type d'outil est décrit par une **ToolDefinition** (manifest déclaratif) :

- identifiant, nom, icône, famille ;
- usages compatibles (céramique, pâtisserie, …) ;
- bornes taille, stratégie pricing ;
- référence moteur, mode preview.

Le **ToolEngine Registry** indexe les definitions et dispatch la génération. Ajouter un outil = **1 definition + 1 module engine** — pas modifier l'orchestrateur.

`apps/api` ne importe **jamais** les moteurs directement. Seul `apps/worker` exécute la génération.

---

## Flux principaux

### 1. Import et analyse

```
Upload fichier
  → validation (type, taille, MIME)
  → Asset (source) en BlobStore
  → Creation + CreationVersion
  → Job analyze (async)
  → vectorisation (PNG/JPG) ou parse (SVG)
  → Asset (motif SVG) + statut « dessin analysé »
```

### 2. Configuration Atelier (autosave) — cible Living Workshop

```
WorkshopSession
  → PATCH ToolDesign (productType, sizeCm, useCase, nettoyage…)
  → debounce → Job generate / analyze (async)
  → Preview Asset + métadonnées (dimensions, pricing)
  → Hero ProductViewer (retour visuel immédiat)
```

**Principe (Sprint 5 Living Workshop)** : aucune action configurateur sans conséquence visible dans le Hero. Le panneau modifie l'état ; le Hero affiche le résultat moteur. Voir [SPRINT_5_LIVING_WORKSHOP.md](./product/SPRINT_5_LIVING_WORKSHOP.md).

*État actuel (juillet 2026)* : configurateur et Hero en place ; preview Atelier encore sur fixture — connexion moteur live = objectif 5.1+.

### 3. Preview 3D

```
POST generate → Job
  → ToolEngine.resolve_params()
  → ToolEngine.generate()
  → ManufacturableAsset (.stl) + Preview Asset (.glb)
  → Assets en BlobStore
  → URL signée preview.glb → ProductViewer (apps/web)
```

### 4. Commande

```
POST order
  → vérif ManufacturableAsset existe
  → Order + OrderLine (asset figé)
  → persistance + notification admin (e-mail)
```

---

## Persistance

| Donnée | Stockage |
|--------|----------|
| Métadonnées relationnelles | **PostgreSQL** |
| Fichiers (blobs) | **BlobStore** (filesystem dev → S3 prod) |
| Jobs, cache | **Redis** |
| ~~JSON fichiers~~ | ❌ pas source de vérité |

Accès fichiers : **signed URLs** courtes — jamais chemins disque exposés.

---

## Découplage — règles non négociables

1. **`apps/api`** : HTTP, validation, enqueue jobs, signed URLs. Pas de géométrie.
2. **`apps/worker`** : CPU, moteurs, vectorisation. Pas de HTML/UI.
3. **`apps/web`** : UX, preview R3F, autosave client. Pas de logique fabrication.
4. **`packages/domain`** : invariants purs. Pas de Streamlit, pas de FastAPI.
5. **Streamlit** (`legacy/`) : prototype interne gelé. Ne pas étendre pour la V2 publique.

---

## Preview 3D

- **MVP** : **Preview Asset** GLB (mesh preview non simplifié, ~17k faces sample) produit par le worker, servi via signed URL. Voir [ADR-017](./adr/017-preview-asset-glb-web.md) et [PREVIEW_ASSET_SPEC.md](./PREVIEW_ASSET_SPEC.md).
- **Rendu web** : `ProductViewer` (interaction, caméra, orbit) consomme le **Hero Product Renderer** — moteur de rendu produit réutilisable (Atelier, Galerie, Boutique…). Voir [HERO_PRODUCT_RENDERER.md](./HERO_PRODUCT_RENDERER.md).
- **Fabrication** : STL (`ManufacturableAsset`) — jamais affiché directement dans le viewer web.
- **Thumbnail PNG** : hors MVP — sprint dédié (galerie, partage, emails).
- Plotly reste pour exports admin legacy (e-mail `preview.html`) — pas pour le web V2.

---

## API

- Préfixe : `/api/v1`
- OpenAPI = source de vérité → `packages/sdk`
- Opérations longues (> ~2 s) : **Job async** + polling `GET /jobs/{id}`

Endpoints centrés entités (pas de mega-`Project`) — voir ADR-005.

---

## Living Workshop (Sprint 5 — architecture produit)

Boucle cible de l'Atelier — le Hero n'est plus une animation isolée mais la **représentation live** du moteur :

```
Utilisateur → Configurateur → API → Worker → Moteur Python
    → Preview Asset (GLB) → Hero → feedback immédiat
```

| Règle | Description |
|-------|-------------|
| Contour source de vérité | Hero affiche le dessin **détecté** par Cutterlab, jamais le fichier importé brut |
| Contours intérieurs (cutter MVP) | **Conservés** en source, **inactifs** par défaut — seul le contour extérieur pilote la lame ; voir [INNER_CONTOUR_POLICY.md](./product/INNER_CONTOUR_POLICY.md) |
| Single pipeline | Import, nettoyage, taille, usage, prix partagent le même état `ToolDesign` |
| ToolDefinition | Cutter et tampon = même boucle, definitions différentes (5.6) |
| Renderer gelé | Pas de logique métier dans `apps/web/features/rendering` |

Documentation : [SPRINT_5_LIVING_WORKSHOP.md](./product/SPRINT_5_LIVING_WORKSHOP.md)

---

## Philosophie de l'architecture

- **Ambitieuse dans le domaine**, pragmatique dans l'infra (Postgres + Redis + BlobStore au MVP).
- **Ne rien casser** : moteurs existants wrappés, Streamlit parallèle.
- **Front mocké d'abord** (Phase 1), API ensuite (Phase 2), moteur en dernier (Phase 3).
- **Documenter via ADR** toute décision future qui contredit ce document.

---

## Documents liés

| Document | Contenu |
|----------|---------|
| [VISION.md](../VISION.md) | Pourquoi Cutterlab existe |
| [ROADMAP.md](../ROADMAP.md) | Sprints de développement |
| [CONTRIBUTING.md](../CONTRIBUTING.md) | Règles de contribution |
| [docs/adr/](./adr/) | Architecture Decision Records |
| [INNER_CONTOUR_POLICY.md](./product/INNER_CONTOUR_POLICY.md) | Contours intérieurs — politique MVP cutter |
| [PROJECT_STATUS.md](../PROJECT_STATUS.md) | Tableau de bord |
| [SPRINT_5_LIVING_WORKSHOP.md](./product/SPRINT_5_LIVING_WORKSHOP.md) | Atelier live — cœur produit |
