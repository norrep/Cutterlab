# Contribuer à Cutterlab

Merci de contribuer à Cutterlab. Ce document définit les règles pour que chaque développeur — et chaque outil (Cursor inclus) — produise du code cohérent avec la [vision](./VISION.md) et l'[architecture](./docs/ARCHITECTURE.md).

**Avant de coder** : lire [VISION.md](./VISION.md) et [docs/ARCHITECTURE.md](./docs/ARCHITECTURE.md).

---

## Philosophie de développement

1. **Le produit passe avant le code.** Si une implémentation contredit la VISION, elle est mauvaise — même si elle « marche ».
2. **Ne rien casser.** Les moteurs Python et le prototype Streamlit sont un patrimoine. Toute régression moteur est bloquante.
3. **Minimal scope.** Le diff le plus petit qui résout le problème. Pas de refactor non demandé.
4. **Sprints, pas refonte.** Une PR = un sprint ou une partie de sprint clairement identifiée.
5. **Documenter les exceptions.** Toute décision qui contredit un ADR → nouvel ADR.

---

## Git & branches

| Règle | Détail |
|-------|--------|
| Branche V2 | `next-frontend-migration` — tout développement V2 |
| Branche prototype | `main` — Streamlit stable ; fixes moteur uniquement si urgent |
| Branches feature | `feat/sprint-N-description` ou `fix/description` depuis `next-frontend-migration` |
| Commits | Messages clairs en français ou anglais — **pourquoi**, pas seulement quoi |
| PR | Une PR par sujet ; description + lien sprint ROADMAP |
| Pas de force push | Sur `main` — jamais sans accord explicite |

### Messages de commit (exemples)

```
feat(web): Sprint 2 — Hero import et navigation Home
fix(api): validation upload HEIC message clair
docs: ADR-016 ToolDefinition
```

---

## Conventions de nommage

### Vocabulaire produit (obligatoire)

| ✅ Utiliser | ❌ Éviter |
|-------------|-----------|
| Atelier, Workshop | Configurateur, Configurator |
| CreationPanel | ToolConfigurator, SettingsPanel |
| OrderSummary | PricePanel, CheckoutConfig |
| Creation, ToolDesign, WorkshopSession | Project (comme entité domaine) |
| Gallery | Inspirations (dans le code) |

### Code

| Élément | Convention | Exemple |
|---------|------------|---------|
| Composants React | PascalCase | `DrawingPanel.tsx` |
| Hooks | camelCase, préfixe `use` | `useProject.ts` |
| Routes Next.js | kebab-case, anglais | `/workshop`, `/gallery` |
| Wording UI | français | « Créons votre outil » |
| Fichiers Python | snake_case | `tool_definition.py` |
| Classes Python | PascalCase | `ToolDefinition` |
| Constantes | UPPER_SNAKE | `MAX_UPLOAD_BYTES` |
| Tables SQL | snake_case pluriel | `tool_designs` |
| API endpoints | kebab ou snake, `/api/v1` | `/tool-designs/{id}` |

---

## Structure des dossiers

Respecter le monorepo défini dans [ARCHITECTURE.md](./docs/ARCHITECTURE.md).

```
apps/web/features/{domain}/    # un dossier par domaine UX
apps/api/routes/               # routes HTTP minces
apps/worker/handlers/          # handlers jobs
packages/domain/               # entités, pas de FastAPI/React
packages/engines/definitions/  # ToolDefinition par outil
```

**Interdit** :
- logique géométrie (trimesh, opencv) dans `apps/api` ou `apps/web`
- imports Streamlit dans `packages/domain`
- nouveau code Streamlit pour features V2 publiques

---

## Composants React (`apps/web`)

### Créer un composant

1. Placer dans `features/{domain}/` — pas dans un dossier `components/` global fourre-tout.
2. Nommer en **PascalCase**, sans « Configurator ».
3. Composant = présentation + hooks locaux ; logique métier → `features/project/` ou `lib/api-client`.
4. Marquer `'use client'` uniquement si nécessaire (Three.js, interactivité).
5. Pas de paramètres techniques exposés (épaisseur, PLA, résistance).

### Checklist composant Atelier

- [ ] Respecte layout 3 colonnes (WorkshopLayout)
- [ ] Pas de double affichage prix
- [ ] Preview 3D reste centrale
- [ ] Wording métier, pas technique

---

## Routes API (`apps/api`)

### Ajouter une route

1. Route **mince** : validation HTTP → service → réponse.
2. Préfixe `/api/v1` — breaking change = `/api/v2`.
3. Schémas Pydantic dans `schemas/` ; entités domaine dans `packages/domain`.
4. Opération > ~2 s → **Job async**, pas handler synchrone.
5. Fichiers → **Asset** + signed URL, jamais chemin disque en réponse.
6. Mettre à jour OpenAPI → regénérer `packages/sdk`.
7. Test pytest (`httpx`) pour le happy path + erreurs principales.

---

## Ajouter un nouvel outil

Un nouvel outil (ex. rouleau à empreinte) suit **toujours** cette checklist :

1. **ToolDefinition** — `packages/engines/definitions/{tool_id}.yaml` (ou `.py`)
   - id, label, icon, family, use_cases, size bounds, pricing strategy, engine ref
2. **ToolEngine** — `packages/engines/{tool_id}/engine.py` implémentant le Protocol
3. **Tests contractuels** — registry + génération smoke
4. **Catalogue API** — apparaît via `GET /catalog/tools`
5. **Front** — carte Home + option CreationPanel si `available: true`
6. **CreationPanel** reste **default** sauf ADR spécifique pour UX atypique

**Ne pas** :
- ajouter un `if tool == "roller"` dans l'orchestrateur API
- appeler le moteur directement depuis `apps/api`
- exposer paramètres techniques dans l'UI

---

## ADR (Architecture Decision Records)

### Quand écrire un ADR

- Nouvelle brique infra (base, queue, CDN)
- Changement modèle de données
- Contredit un ADR existant
- Décision durable (> 6 mois)

### Format

Fichier : `docs/adr/NNN-titre-court.md`

```markdown
# ADR-NNN — Titre

## Contexte
## Décision
## Alternatives envisagées
## Pourquoi cette décision a été retenue
## Conséquences positives
## Inconvénients assumés
## Peut-on revenir dessus plus tard ? (Oui / Non)
```

Numérotation séquentielle. Index : [docs/adr/README.md](./docs/adr/README.md).

---

## Tests

| Couche | Outil | Quand |
|--------|-------|-------|
| Domain / engines | pytest | Toute logique métier ou moteur |
| API | pytest + httpx | Toute route |
| Core legacy | `tests/test_core_smoke.py` | **Toujours vert** avant merge |
| Front | Vitest (unit) + Playwright (E2E) | Sprint 15+ E2E parcours principal |
| Streamlit | smoke existants | Fixes moteur touchant order_system |

### Règles

- Ne pas committer `data/orders/` ni secrets (`.streamlit/secrets.toml`).
- Régression moteur STL = **bloquant**.
- `python scripts/check_core_no_streamlit.py` doit passer pour `packages/domain`.

---

## Cursor & IA assistée

- Lire [VISION.md](./VISION.md) et le sprint courant dans [ROADMAP.md](./ROADMAP.md) avant toute tâche.
- Ne pas proposer de nouvelle architecture — exécuter le sprint.
- Ne pas réintroduire configurateur, barre de progression, paramètres techniques.
- Diff minimal ; pas de refactor « opportuniste ».
- Commits **uniquement sur demande** explicite.
- En cas de doute produit → VISION ; technique → ARCHITECTURE + ADR.

---

## Revue de code

Checklist reviewer :

- [ ] Conforme VISION (vocabulaire, simplicité, pas de tech visible)
- [ ] Conforme ARCHITECTURE (découplage api/worker/web)
- [ ] Tests passent
- [ ] Pas de scope creep
- [ ] Documentation mise à jour si comportement public change

---

## Questions

| Sujet | Document |
|-------|----------|
| Pourquoi on fait ça ? | [VISION.md](./VISION.md) |
| Comment c'est câblé ? | [docs/ARCHITECTURE.md](./docs/ARCHITECTURE.md) |
| Quoi faire maintenant ? | [ROADMAP.md](./ROADMAP.md) / [PROJECT_STATUS.md](./PROJECT_STATUS.md) |
| Pourquoi cette techno ? | [docs/adr/](./docs/adr/) |

---

*Merci de construire Cutterlab avec soin.*
