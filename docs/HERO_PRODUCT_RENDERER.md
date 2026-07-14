# Hero Product Renderer — Architecture & protocole d'implémentation

> **Objectif :** atteindre une qualité visuelle comparable aux configurateurs produits d'Apple, Linear, Nothing ou Shopify Editions, en privilégiant un rendu calme, neutre et premium plutôt qu'un photoréalisme démonstratif. Chaque amélioration doit rapprocher le moteur de cette référence.

> **Statut :** Architecture validée — implémentation gated, une brique à la fois.  
> **Contexte :** ProductViewer, Preview Asset GLB, caméra et orbit restent inchangés. Seul le moteur de rendu est reconstruit.

---

## 1. Vision — ce n'est plus un viewer

Le **Hero Product Renderer** est un **sous-produit Cutterlab** : un moteur de rendu produit réutilisable, distinct de Three.js ou de R3F dans le discours et dans le code.

À terme, il alimente :

| Surface | Usage |
|---------|--------|
| Atelier | Preview interactive |
| Galerie | Vignettes et hero shots |
| Boutique | Configurateur produit |
| Emails / publicités | Captures cohérentes |
| Landing page | Visuels marketing |

**ProductViewer** devient un consommateur fin :

```
ProductViewer
    └── HeroRenderer      ← moteur de rendu (preset, quality tier)
            └── Canvas    ← R3F / WebGL (détail d'implémentation)
```

Le viewer gère : caméra, orbit, toolbar, révélation, Preview Asset.  
Le Hero Renderer gère : environment, ombres, matériau, AO, post-processing, qualité.

---

## 2. Structure cible (code)

Migration progressive — chaque brique validée vit dans :

```
apps/web/features/rendering/
  hero-renderer/
    HeroRenderer.tsx          # orchestrateur (preset, quality tier)
    index.ts
    environment/              # HDRI, PMREM, rig studio minimal
    contact-shadow/           # ContactShadows, ancrage sol
    mesh/                     # normales, crease angle (côté rendu, pas GLB)
    composer/                 # EffectComposer, AgX, sharpen, bloom
    ao/                       # N8AO / tier mobile off
    materials/                # profils PLA stabilisés (couleur = profil métier)
    presentation/             # Sprint 4.6 — focal produit, profils lumière/cadrage
    quality/                  # desktop / mobile / auto, perf budget
    presets/
      hero.ts                 # renderPreset "hero" — modules, pas 20 floats
```

**État actuel (legacy) :** logique dispersée dans `features/product-viewer/rigs/`, `config/render-presets.ts`, `material-config.ts`.  
**Règle :** à chaque étape validée, le code migre vers `features/rendering/` — pas de double stack temporaire.

---

## 3. Règles d'implémentation

### 3.1 Fin du tuning incrémental

- **Interdit :** ajuster intensités, couleurs, fresnel ou exposure pour simuler un pipeline manquant.
- **Autorisé :** activer/désactiver un **module** production-ready du Hero Renderer.

### 3.2 Une étape = une brique définitive

> **Chaque étape doit être capable de rester définitivement dans le project.**

- Pas de code « temporaire » ou « on nettoiera plus tard ».
- Chaque brique : propre, documentée, factorisée, prête production.
- Si une étape est rejetée → **revert complet**, pas de flag mort.

### 3.3 Protocole gated (Avant / Après)

Pour **chaque** étape :

1. **Capture Avant / Après** — même modèle (`sample-cutter`), même viewport Atelier, même cadrage.
2. **Commentaire gain visuel** — 1–2 phrases, œil nu (pas jargon technique).
3. **Métrique produit (test des 2 secondes)** — voir §4.
4. **Validation utilisateur explicite** avant l'étape suivante.
5. **Rollback** si gain non perceptible.

### 3.4 Périmètre inchangé

Ne pas modifier lors des étapes rendu :

- Pipeline Preview Asset / GLB export Python
- Caméra, cadrage, OrbitControls
- Layout Atelier, Home, toolbar
- Architecture ProductViewer (contrat props, store, révélation)

---

## 4. Métrique produit — test des 2 secondes

> **Référence DA :** [DA_PHOTO_TARGET.md](./rendering/DA_PHOTO_TARGET.md) — *« Le dessin est le héros »*

### Gate technique (briques renderer 1–5)

> **Si je montre uniquement une capture d'écran à quelqu'un pendant 2 secondes, verra-t-il immédiatement la différence ?**

| Réponse | Décision |
|---------|----------|
| « Oui, tout de suite » | **Validé** — on garde, on passe à la suite |
| « Oui mais il faut zoomer / comparer côte à côte » | **Raté** — revert ou rework |
| « Je ne vois pas » | **Raté** — revert |

### Gate hiérarchie (lumière, composition, cadrage)

Afficher le rendu **1 seconde** :

> *Quelle forme avez-vous retenue ?*

| Réponse | Décision |
|---------|----------|
| « J'ai reconnu mon dessin » | **Validé** |
| « J'ai vu un joli emporte-pièce » | **Raté** — rework lumière / cadrage |

Ce n'est pas une métrique FPS ni ms/frame (utile en support, pas en gate).

**Matériau PLA figé** — passes hiérarchie : lumière, ombre, AO, composition uniquement.

---

## 5. Ordre d'implémentation validé

Ordre par **impact psychologique immédiat**, pas par ordre technique.

### Phase A — Briques renderer gated (priorité actuelle)

| Étape | Module | Statut | Gain attendu |
|-------|--------|--------|--------------|
| **1** | HDRI / Environment | ✅ validé | ★★★★★ |
| **2** | ContactShadows | ✅ validé | ★★★★☆ |
| **3** | Normales / crease angle | ✅ validé | ★★★★☆ |
| **4** | AgX + EffectComposer | ✅ implémenté | ★★★★☆ |
| **5** | N8AO (desktop) | 🔄 en cours / gate | ★★★★★ |
| **6** | MeshPhysicalMaterial | pending | ★★★☆☆ |
| **7** | Sharpen subtil | pending | ★★★☆☆ |
| **8** | Bloom sélectif | pending | ★★☆☆☆ |

**Règle :** terminer et valider les étapes **1 → 5** avant tout sprint focal produit.

### Phase B — Sprint 4.6 Focal produit / `cutting_edge` (planifié, **non démarré**)

> **Décision DA validée (juillet 2026)** : le point focal du rendu n'est pas l'objet entier de manière uniforme. Pour un **cutter**, l'élément qui doit ressortir en premier est la **lame / arête de coupe extérieure** — la partie qui correspond au dessin utilisateur.

**Objectif utilisateur :** en 2 secondes, comprendre *« mon dessin est devenu le contour tranchant de cet outil »*.

| Sprint | Nom | Dépend de | GLB |
|--------|-----|-----------|-----|
| **4.6** | MVP-DA-1 — Focal produit | Étapes 1–5 validées | **Inchangé** (mesh unique) |
| **4.6+** | Cible — régions géométriques | MVP-DA-1 validé | Scene multi-nœuds + `geometryRegions` |

Voir §5bis (détail MVP vs cible) et [PREVIEW_ASSET_SPEC §8ter](./PREVIEW_ASSET_SPEC.md).

**Note étape 3 :** les normales ne passent pas le test des 2 secondes **isolées** — c'est attendu. Elles restent à l'étape 3 car le gain cumulatif après HDRI + ombre est net au zoom orbit ; la gate exige alors une comparaison **orbit rapproché** documentée, ou validation « cumul acceptable » après 1–2.

---

## 5bis. Focal produit — intention de présentation (Sprint 4.6)

### Décision actée

| toolType | `focusFeature` | Lecture visuelle prioritaire |
|----------|----------------|------------------------------|
| **cutter** | `cutting_edge` | Lame / contour extérieur = dessin utilisateur extrudé |
| **stamp** | `imprint` | Face empreinte |
| **handle** (futur) | `handle` | Poignée |
| **default** | `full_object` | Objet entier (fallback rétrocompat) |

**Hiérarchie visuelle cible (cutter) :**

1. Silhouette / arête de coupe extérieure  
2. Volume global de l'outil  
3. Renforts et intérieur (secondaires)

### Ce qu'on ne veut pas

- Pas de highlight coloré, outline noir, surlignage artificiel  
- Pas de matériau différent visible  
- Pas de compensation specular / fresnel pour « embellir » une zone  

La mise en avant vient de : **caméra**, **direction de lumière**, **occlusion**, **contraste naturel** — pas d'effet marketing cheap.

### Solution MVP (Sprint 4.6 — sans GLB multi-régions)

**Périmètre :** manifest + Hero Renderer uniquement. **GLB inchangé** (mesh unique).

| Couche | Action |
|--------|--------|
| **Manifest** | `cameraHints.focusFeature` (+ bande verticale optionnelle) produit par `presentation_profiles.py` |
| **Caméra** | `frame-camera.ts` — target sur bande haute bbox (cutter), pas le centre objet |
| **Lumière** | Profils par `focusFeature` dans `hero-renderer/presentation/` — key / rim orientés pour accrocher l'arête extérieure ; fill réduit pour reculer l'intérieur |
| **N8AO** | Tuning config par profil (éviter que les creux internes dominent la lame) |
| **Matériau** | **Inchangé** — PLA mat stabilisé, couleur = profil métier |

**Gate Sprint 4.6 :** test 2 s — *« je vois mon contour / mon dessin »* sans zoom.

### Solution cible (post MVP-DA-1)

| Élément | Description |
|---------|-------------|
| **GLB Scene** | Nœuds nommés : `cutting_edge`, `handle`, `ribs`, `inner_walls` (export depuis `build_cutter_parts`) |
| **`geometryRegions`** | Manifest — mapping région → `nodeName`, `faceCount` |
| **`presentationIntent`** | `focusFeature`, `primaryRegion`, `secondaryRegions` |
| **Renderer** | Cadrage hybride (fit global + target région), rim ciblé, AO baked interne optionnel (Python) |

**Contrat :** champs optionnels, `schemaVersion` 2 — fallback `full_object` si absents. Voir [PREVIEW_ASSET_SPEC §8ter](./PREVIEW_ASSET_SPEC.md).

### Matériau — socle figé

Le matériau PLA est **stabilisé** (profils couleur métier, shader unique). Les prochains gains visuels viennent du **studio** (HDRI, lumière, ombre, AO, tone mapping, **focal**) — pas de retuning matériau continu.

---

## 6. Livrable par étape (template)

```markdown
## Étape N — [Nom du module]

### Captures
- Avant : [fichier]
- Après : [fichier]

### Gain visuel
« … »

### Test 2 secondes
- [ ] Différence immédiate sans zoom
- [ ] Nécessite zoom → statut : raté / accepté cumul (justifier)

### Technique (minimal)
- Fichiers / module `features/rendering/...`
- Dépendances ajoutées (si any)
- Tier mobile : on / off / N/A

### Décision
- [ ] Validé — production, étape N+1
- [ ] Rejeté — revert PR
```

---

## 7. Audit — diagnostic du renderer actuel (référence)

### 7.1 Ce qui limite la qualité aujourd'hui

| Problème | Impact |
|----------|--------|
| Pas d'IBL (HDRI) | ★★★★★ — rendu « mesh Three.js » |
| Ombre 2D canvas (blob fixe) | ★★★★☆ — objet flotte |
| Pas d'AO réelle | ★★★★★ — volume plat |
| Normales facettées (`toNonIndexed`) | ★★★★☆ — low-poly visible |
| Pas de post pipeline | ★★★★☆ — pas de finition photo |
| Shader `onBeforeCompile` (fake AO, fresnel) | Fragile, plafond tuning atteint |

### 7.2 Ce qui est inutile ou à retirer progressivement

- 4 directionals + hemisphere simulant un studio à la main → remplacés par Environment (étape 1).
- `ShadowRig` canvas 2D → remplacé par ContactShadows (étape 2).
- Hacks shader (`edgeCatch`, `curvatureAo` fwidth) → retirés au profit AO + Physical (étapes 5–6).

### 7.3 Matériau actuel

`MeshStandardMaterial` + patches shader — **pas** MeshPhysicalMaterial. Le PLA premium viendra à l'étape 6, une fois IBL + AO en place.

---

## 8. Analyses techniques (référence rapide)

### Contact shadow

| Option | Verdict |
|--------|---------|
| Blob canvas actuel | Remplacer |
| **ContactShadows (drei)** | **Compromis MVP** — suit la forme, perf OK |
| AccumulativeShadows | Qualité top, trop lourd en orbit permanent — marketing statique only |

### Ambient occlusion

| Option | Verdict |
|--------|---------|
| Hack fwidth shader | Retirer |
| **N8AO desktop** | **Étape 5** — half-res, off mobile |
| Baked AO Python | Post-MVP Preview Asset |

### Environment

| Option | Verdict |
|--------|---------|
| Directionals seuls | Plafond atteint |
| **`Environment` + HDRI neutre** | **Étape 1** — plus gros gain unitaire |

### Tone mapping

AgX dans composer (étape 4) — neutre, calme, aligné Linear/Figma. ACES seul = plafond atteint.

### Anti-aliasing

MSAA + DPR adaptatif suffisent ; pas de TAA (smear en orbit). Sharpen étape 7, pas FXAA global.

---

## 9. Performance (budget indicatif)

Cible spec : ≥ 55 fps desktop, ≥ 30 fps mobile (PREVIEW_ASSET_SPEC §3.10).

| Module | Desktop | Mobile |
|--------|---------|--------|
| Environment | PMREM once + ~0.5 ms | PMREM 256 |
| ContactShadows | 1–3 ms | 512 res |
| N8AO | 3–7 ms half-res | **off** |
| Composer AgX | < 1 ms | < 1 ms |
| Bloom / sharpen | desktop only | off |

Quality tier `auto` dans `rendering/hero-renderer/quality/`.

---

## 10. Risques

| Risque | Mitigation |
|--------|------------|
| Empilement sans gate | Protocole §3.3 strict |
| Dette « temporaire » | Règle §3.2 |
| HDRI teinté doré | HDRI neutre maison (phase 2 brand) |
| AO halo sur fond blanc | radius scale, half-res |
| Étapes faible gain (bloom) | Test 2 s → revert |
| Focal trop serré (Sprint 4.6) | Fit bbox global + target bande lame ; gate utilisateur |
| Rim focal trop fort | Pas de specular matériau ; profils lumière modérés |
| GLB multi-régions (cible) | ADR + tests faceCount ; STL fabrication inchangé |

---

## 11. Documents liés

| Document | Lien |
|----------|------|
| Preview Asset / GLB | [PREVIEW_ASSET_SPEC.md](./PREVIEW_ASSET_SPEC.md) |
| Dual asset STL/GLB | [ADR-017](./adr/017-preview-asset-glb-web.md) |
| ProductViewer / cameraHints | [ADR-018](./adr/018-preview-asset-entity-camerahints.md) |
| Focal produit / focusFeature | [PREVIEW_ASSET_SPEC §8ter](./PREVIEW_ASSET_SPEC.md) |
| Palette UI | `apps/web/app/globals.css` (`#fafaf8`, accent lime) |

---

## 12. Prochaine action

**Priorité immédiate :** terminer la gate **Étape 5 — N8AO (desktop)** (captures, test 2 s, validation utilisateur).

**Ensuite :** étapes **6–8** (Physical, Sharpen, Bloom si utile) selon protocole gated.

**Planifié après étapes 1–5 validées :** **Sprint 4.6 — Focal produit / `cutting_edge`** (MVP-DA-1). Documenté §5bis — **non implémenté** tant que la phase A n'est pas close.

**Hors scope Hero Renderer :** overlays UI Atelier (journal d’optimisation Living Workshop 5.4, dimensions 4C.2) — le renderer ne porte pas de copy produit ni de fiche technique. Voir [SPRINT_5_LIVING_WORKSHOP.md](./product/SPRINT_5_LIVING_WORKSHOP.md) · [SPRINT_5_USAGE_OPTIMIZATION_JOURNAL.md](./product/SPRINT_5_USAGE_OPTIMIZATION_JOURNAL.md).

**Ne pas mélanger** focal produit et briques renderer en cours dans la même PR.
