# Sprint Preview V2 — Hero sur mesh de production

> **Historique sprint** — implémentation livrée en V2.2 Product Presentation Arc.  
> **Doc active :** [PREVIEW-ARCHITECTURE.md](./PREVIEW-ARCHITECTURE.md) · [tmp/PREVIEW-V2.2-PRODUCT-PRESENTATION-ARC.md](../../tmp/PREVIEW-V2.2-PRODUCT-PRESENTATION-ARC.md)

**Statut :** V2.2 stabilisé (dev) · juillet 2026  
**Prérequis livrés :** [PRODUCTION-MESH-WORKSHOP-INTEGRATION.md](./PRODUCTION-MESH-WORKSHOP-INTEGRATION.md) (Preview V1)

## Objectif sprint

Réintroduire le **Hero Moment** dans l’Atelier (`/workshop`) **sans reconstruire la géométrie**.

Le mesh B3 (`summary.mesh` → GLB `product` unique) reste la **seule source de vérité**. Le Hero devient **100 % rendu** : shader, transforms de groupe, post-processing, éclairage — jamais clip, discard, extrusion ni régions GLB supplémentaires.

```text
SVG → assemble_cutter() → summary.mesh (inchangé)
  → build_production_mesh_static_preview_asset() (inchangé)
  → GLB nœud product unique (inchangé)
  → normalizeProductionMeshForWorkshop() (topologie inchangée)
  → Hero V2 viewer : bande shader + reveal + contour + lumière + orbit
```

**Hors périmètre :** toute modification de `assemble_cutter()`, `summary.mesh`, export STL/GLB, normales, topologie, `build_production_mesh_static_preview_asset()`.

---

## Contraintes absolues

| Zone | Interdit | Autorisé |
|------|----------|----------|
| Python géométrie | clip, split, rebuild Hero, decimation, nouvelles régions GLB | `functionalBand` dans le **manifest** uniquement (seuils shader) |
| Export GLB | second nœud, `cutting_zone`, `cutting_edge`, `handle`, `rib_*` | nœud `product` seul, face count = `summary.mesh` |
| Viewer mesh | `mergeVertices`, split runtime, `splitCuttingZoneGeometries` sur production static | `rotateX`, scale uniforme, translate (normalisation viewer) |
| Shader Hero | `discard`, clipping fragment, modification attributs géométrie | bande couleur, opacity, uniforms |
| Animation | reveal multi-mesh, extrusion par région | opacity + scaleY + lift sur **un** mesh / groupe |

Fichiers **gelés** (agents 1–4 ne doivent pas les modifier) :

- `cutter_engine.py` — `assemble_cutter()`, `build_wall()`, solvers
- `preview_asset.py` — `build_production_mesh_static_preview_asset()` (corps export)
- `core/mesh_stl_export.py` — export STL fabrication
- `normalizeProductionMeshForWorkshop()` — pas de changement topologie/normales

---

## Étapes 1–5 (checklist)

### Étape 1 — Functional Band (Agent 2)

- [ ] Bande verte **shader only** sur mesh production monobloc
- [ ] Manifest : `functionalBand.enabled`, `bandTopPreviewZ`, `bandBottomPreviewZ` (convention Z preview existante)
- [ ] `createHeroProductMaterial` avec `bandTopY` / `bandBottomY` dérivés côté viewer (pas de clip)
- [ ] GLB inchangé : `regionStrategy: "none"`, pas de nœud `cutting_zone`
- [ ] Aucun `discard`, aucune extrusion, aucune région reconstruite

**Fichiers cibles :** `ProductModel.tsx`, `workshop_import_service.py` (manifest seulement), `use-case-material-profile.ts`

### Étape 2 — Contour Cutterlab (Agent 3)

- [ ] Contour jaune **sans** mesh secondaire ni SVG 2D séparé du dessin
- [ ] Source : depth buffer, `OutlinePass`, ou second rendu du **même** mesh légèrement agrandi
- [ ] Silhouette = mesh production réel après normalisation viewer
- [ ] Remplacement progressif de `HeroMomentContourLine` (approche 2D actuelle)

**Fichiers cibles :** `HeroMomentContourLine.tsx`, stack `HeroRenderer` / composer, prototype plan documenté

### Étape 3 — Hero Reveal (Agent 4)

- [ ] Reveal sur **un** mesh : `ProductModelProductionProduct`
- [ ] Animation cible : opacity 0→1 ~150 ms + scaleY 0,94→1 + lift −4 mm→0 + fade court
- [ ] **Pas** de discard, clipping, trous, reveal multi-mesh
- [ ] Réactiver `heroMoment` pour `production_mesh_static` (aujourd’hui désactivé dans `PreviewViewport`)
- [ ] `HeroMomentRig` reconnaît `ProductModelProductionProduct` dans `CUTTING_MESH_NAMES`
- [ ] Mode animation `single_product` (scale + fade, pas legacy discard)

**Fichiers cibles :** `PreviewViewport.tsx`, `ProductViewerCanvas.tsx`, `HeroMomentRig.tsx`, `compute-atelier-reveal-state.ts`, `hero-moment-config.ts`

### Étape 4 — Hero Lighting (après étapes 1–3)

- [ ] Réintroduire progressivement HDRI, AO (N8AO), key light, rim light
- [ ] **Sans** modifier le matériau PLA de base ni la géométrie
- [ ] Compatible mesh production static (un seul draw call produit)

**Fichiers cibles :** `HeroEnvironment.tsx`, `HeroStudioLighting.tsx`, `HeroComposer.tsx`

### Étape 5 — Orbit handoff

- [ ] Fin Hero → transition → `OrbitControls` sur le **même** mesh
- [ ] `snapHeroMomentRestPose` : scale (1,1,1), opacity 1, pas de discard actif
- [ ] Grille + cote Atelier restent actifs (`computeAtelierRevealState`)

**Fichiers cibles :** `hero-moment-rest-snap.ts`, `HeroInteractionHandoff.tsx`, `ProductViewerCanvas.tsx`

---

## Critères de validation (définition of done)

Le Hero V2 est **validé** si et seulement si :

| # | Critère | Vérification |
|---|---------|--------------|
| 1 | Mesh affiché = mesh de production B3 | Parité STL/GLB (`build_parity_report`), face count identique |
| 2 | STL et GLB export inchangés vs V1 | `pytest tests/test_preview_v2_hero_production_mesh.py` |
| 3 | Aucun shader ne modifie la géométrie | Tests TS : attributs `position`/`index` inchangés après matériau |
| 4 | Aucune région reconstruite | GLB = seul nœud `product` ; pas d’appel `build_hero_presentation_regions` |
| 5 | Aucune animation ne crée de trous | Pas de `discard` en production ; checklist manuelle milieu reveal |
| 6 | Aspect visuel proche Hero V4 (4C) | Validation humaine `/workshop` — voir `tmp/PREVIEW-V2-TEST-PLAN.md` |

`manualVisualValidation.status` reste **`pending`** tant qu’un humain n’a pas approuvé sur les 6 fixtures dev-production.

---

## Ordre d’intégration

```text
Agent 1 (audit)     → baseline fidélité mesh (read-only)
        ↓
Agent 2 (étape 1)   → functional band shader + manifest
        ↓
Agent 4 (étape 3)   → reveal single mesh (dépend bande pour functionalColorT)
        ↓
Agent 3 (étape 2)   → contour mesh-derived (indépendant du reveal, après bande stable)
        ↓
Étape 4 lighting    → HDRI / AO / studio (après reveal stable)
        ↓
Étape 5 orbit       → handoff (déjà partiellement en 4C.3)
        ↓
Agent 5 (docs/tests)→ non-régression + checklist manuelle
```

**Règle de merge :** chaque étape doit passer la suite de non-régression avant la suivante. Ne pas activer `production_mesh_static` + Hero en production publique avant validation manuelle complète.

---

## État actuel vs cible

| Comportement | Preview V1 (livré) | Preview V2 (cible) |
|--------------|---------------------|-------------------|
| Pipeline mode dev | `production_mesh_static` | identique |
| GLB | 1 nœud `product` | identique |
| Hero Moment | **désactivé** (`heroMomentEnabled = !productionMeshStatic`) | **activé** (render-only) |
| Matériau | `createStaticProductionMaterial` (DoubleSide) | `createHeroProductMaterial` (FrontSide, bande shader) |
| `functionalBand` manifest | absent | présent (seuils Z, pas de géométrie) |
| Contour | N/A (pas de Hero) | silhouette mesh (étape 2) |
| Reveal | immédiat, statique | opacity + scale + lift (étape 3) |

Points d’ancrage code V1 :

- `PreviewViewport.tsx` L142–143 — `heroMomentEnabled` bloqué si `productionMeshStatic`
- `ProductModel.tsx` — branche `StaticProductionMesh` vs `SingleProductMesh`
- `preview-asset-context.tsx` — `isProductionMeshStaticPipeline()` force `isSingleProductShaderPipeline` à false

---

## Tests de non-régression

### Python (SVG uniquement — PIL non requis pour la suite V2)

```bash
python -m pytest tests/test_preview_v2_hero_production_mesh.py tests/test_production_mesh_workshop_integration.py tests/test_hero_product_shader_contract.py -q
```

| Fichier | Couverture |
|---------|------------|
| `tests/test_preview_v2_hero_production_mesh.py` | Contrats V2 : single node, face count, manifest, functionalBand sans GLB |
| `tests/test_production_mesh_workshop_integration.py` | Intégration V1 workshop (baseline) |
| `tests/test_hero_product_shader_contract.py` | Pas de discard prod, FrontSide, animation scale |

**Import workshop complet** (PNG/JPG) : nécessite **Pillow** — marqué `@pytest.mark.skipif` dans les tests concernés. Voir `tests/test_workshop_structure_integration.py` pour le pattern.

### TypeScript (viewer contracts)

```bash
cd apps/web
npx tsx features/product-viewer/materials/create-hero-product-material.test.ts
npx tsx features/product-viewer/model/preview-v2-production-hero-contract.test.ts
```

| Fichier | Couverture |
|---------|------------|
| `create-hero-product-material.test.ts` | Face count inchangé, defaults no-discard / FrontSide |
| `preview-v2-production-hero-contract.test.ts` | Normalisation production, noms mesh Hero, pipeline flags |

### Validation manuelle

Voir [tmp/PREVIEW-V2-TEST-PLAN.md](../../tmp/PREVIEW-V2-TEST-PLAN.md).

---

## Gaps pour les autres agents

| Agent | Gap | Bloquant pour |
|-------|-----|---------------|
| **2** | `functionalBand` absent du manifest `production_mesh_static` ; `ProductModel` utilise encore `createStaticProductionMaterial` | Bande verte en Atelier |
| **3** | Contour toujours 2D (`HeroMomentContourLine`) | Silhouette fidèle au mesh |
| **4** | `heroMomentEnabled = false` si `productionMeshStatic` ; `ProductModelProductionProduct` absent de `CUTTING_MESH_NAMES` | Reveal Hero |
| **4** | Timings V2 (150 ms opacity, scale 0,94) vs config 4C (~3,2 s) — à harmoniser dans `hero-moment-config.ts` | Parité visuelle V4 |
| **Lighting** | Hero environment désactivé pour production static dans `ProductViewerCanvas` | Étape 4 |
| **CI** | Pas de job dédié `npx tsx …test.ts` — exécution manuelle ou script à ajouter | Automatisation |

---

## Références

- [PRODUCTION-MESH-WORKSHOP-INTEGRATION.md](./PRODUCTION-MESH-WORKSHOP-INTEGRATION.md) — Preview V1
- [hero-moment/PREVIEW_HERO_JOURNAL.md](./hero-moment/PREVIEW_HERO_JOURNAL.md) — Hero 4C
- [single-mesh-source-validation/RENDER-ARTIFACT-FIX.md](./single-mesh-source-validation/RENDER-ARTIFACT-FIX.md) — suppression discard
- [PREVIEW_ASSET_SPEC.md](../PREVIEW_ASSET_SPEC.md) — contrat manifest / GLB
