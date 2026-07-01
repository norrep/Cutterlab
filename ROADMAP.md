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

**Objectif** : Page Gallery placeholder, polish responsive, revue Phase 1.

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
- `packages/domain/use_case/` — mapping usage → presets
- Catalogue outils : `GET /catalog/tools`

**Dépendances** : Sprint 8

**Critères de validation**
- Registry résout cutter + stamp
- `apps/api` n'importe pas trimesh/opencv
- Tests contractuels registry

**Livrables** : ToolDefinition + Registry opérationnels

---

### Sprint 10 — Vectorisation & analyse

**Objectif** : Connecter `image_vectorizer` au worker.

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

- Gallery publique (publication Creation)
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
