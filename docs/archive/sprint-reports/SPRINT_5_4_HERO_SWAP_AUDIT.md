# Sprint 5.4 — Hero vivant : audit swap GLB / flash blanc

## Contexte

Pipeline N1 OK, contour 2D réactif. Après un slider, la 3D restait figée ~2,5 s (debounce N3), puis se remplaçait brutalement avec un flash blanc.

---

## 1. Audit du swap (avant correctif)

### Chaîne d’événements quand `previewRevision` / `modelRevision` change

| Étape | Composant | Comportement |
|-------|-----------|--------------|
| 1 | `useWorkshopDraft` | N3 `generate` → `previewRevision++`, `modelUrl?v=N` |
| 2 | `PreviewViewport` | `playHeroMoment = previewRevision <= 1` → pas de re-Hero après le 1er affinage |
| 3 | `ProductViewer` | `canvasKey = fixtureId` → **stable**, pas de remount |
| 4 | `ProductViewerBody` | `isFramed` reste `true` après le 1er cadrage |
| 5 | `ProductViewerCanvas` | `modelLoadKey = url@revision` change |
| 6 | `ProductModel` | **`key={modelLoadKey}` → remount complet** |
| 7 | `Suspense` / `useLoader` | nouveau GLB → suspend, fallback `null` |
| 8 | `loadedModelKey` | mismatch → **`modelVersion = 0`** |
| 9 | `HeroRenderer` | `modelReady=false` → ombre + N8AO désactivés |
| 10 | `DirectionalSoftShadow` | **`return null`** — ombre disparaît |
| 11 | `AtelierRevealScene` | `modelVersion <= 0` → **grille + labels masqués** |
| 12 | Scène Three.js | **aucun mesh** pendant le chargement |
| 13 | Fond DOM | dégradé `#fafaf8` visible → **flash blanc perçu** |
| 14 | GLB chargé | `modelVersion = 1`, caméra recadrée si version change |

### Réponses audit

| Question | Réponse |
|----------|---------|
| **1. Canvas remount ?** | **Non** — `canvasKey = fixtureId` stable entre révisions. |
| **2. ProductModel remount ?** | **Oui** — `key={modelLoadKey}` détruisait l’ancien mesh avant le nouveau. |
| **3. Caméra recalculée ?** | **Parfois** — `CameraRig` recadre quand `modelVersion` repasse 0→1 (`lastVersionRef`). Orbit conservé via `homeFrameRef`. |
| **4. Ancien modèle disparaît avant le nouveau ?** | **Oui** — Suspense fallback `null` + remount = trou visuel. |
| **5. D’où vient le flash blanc ?** | Combinaison : mesh absent + ombre retirée + grille Atelier retirée + fond clair DOM/Canvas transparent. |
| **6. `isFramed` / opacity ?** | **Non** sur les swaps slider (`isFramed` reste true). Flash **intra-Canvas**, pas le loader `opacity-0` initial. |

### Hero Moment / Atelier Reveal

- **Hero Moment** : déjà limité à `previewRevision <= 1` — pas rejoué sur slider.
- **Atelier Reveal** : disparaissait à chaque swap car `modelVersion` retombait à 0.

---

## 2. Correctif minimal (Sprint 5.4)

### Principe

Nouveau composant `ProductModelSwap` :

1. **Modèle affiché** (`attachToStore=true`) reste monté pendant le chargement.
2. **Modèle pending** charge en parallèle dans un groupe `visible={false}` (`attachToStore=false`).
3. `useLoader.preload` sur l’URL pending.
4. Quand pending prêt → swap silencieux (`setDisplayed`), sans remount Canvas.
5. **`modelReady` ne retombe jamais à 0** après le premier affichage → ombre, grille, lumières stables.
6. **`layoutGeneration`** incrémenté au swap → grille/labels Atelier recalculés sans toucher la caméra.

### Fichiers modifiés

- `apps/web/features/product-viewer/model/ProductModelSwap.tsx` (nouveau)
- `apps/web/features/product-viewer/model/ProductModel.tsx` — prop `attachToStore`
- `apps/web/features/product-viewer/ProductViewerCanvas.tsx` — intégration swap
- `apps/web/features/workshop/atelier-reveal/AtelierRevealScene.tsx` — `layoutGeneration`

### Non modifié (contrainte sprint)

- Hero Renderer, lumières, matériaux, DA
- Pipeline N1/N3 Python
- ADR-022 Live Preview / Live Geometry (hors scope)

---

## 3. Critère produit

Après modification d’un slider :

- [x] Contour 2D change (N1, inchangé)
- [x] 3D reste sur l’ancien GLB pendant l’affinage N3
- [x] Swap sans flash blanc ni reset de scène
- [x] Pas de re-Hero Moment (`previewRevision > 1`)
- [x] Caméra / orbit / grille conservés

---

## 4. Pistes post-sprint (ADR-022)

- Crossfade mesh 120 ms (opacité groupe)
- Live Hero Geometry (extrusion client, pas de GLB)
- Recadrage caméra optionnel si bounds changent fortement
