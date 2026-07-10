# Workshop — Taille & cote dans la Preview

Documentation de l’implémentation validée (Sprint UX Taille & cote). Décrit l’état final, pas les prototypes abandonnés.

## Besoin utilisateur

Dans le panneau **Taille** du Workshop, l’utilisateur règle la taille de l’outil (slider en cm) et voit les dimensions complètes `largeur × hauteur` en millimètres. Il peut cocher **« Voir la taille sur l’aperçu »** pour afficher en permanence une mesure sur la preview 3D. Sinon, la mesure apparaît temporairement pendant le réglage du slider.

## Source de vérité des données

| Donnée | Source officielle |
|--------|-------------------|
| `maxDimensionMm` | Manifest preview (`workshopSize.maxDimensionMm`) ou slider (`sizeCm × 10`) |
| `computedWidthMm` / `computedHeightMm` | Manifest preview |
| Label dialogue `largeur × hauteur` | `formatWorkshopDimensionsLabel()` — manifest prioritaire, sinon calcul depuis `maxDimensionMm` + `aspectRatio` |
| Label preview (mm) | `liveMaxDimensionMm` du contexte pendant le drag, sinon manifest |

Le backend (`core/workshop_size.py`) et le frontend (`workshop-types.ts`) partagent la même logique de dimension max et de ratio.

## Panneau Taille (UI)

- **Fichier** : `apps/web/features/workshop/DialogueSpace.tsx`
- Slider cm → `maxDimensionMmFromSizeCm(sizeCm)`
- Dimensions affichées via `formatWorkshopDimensionsLabel()`
- Checkbox « Voir la taille sur l’aperçu » → `setMeasurePinned()` dans `ContextualMeasureProvider`

## Visibilité temporaire / permanente

- **Contexte** : `apps/web/features/workshop/contextual-measure/`
- Pendant le drag du slider : `beginSizeAdjust` / `pulseSizeAdjust` / `endSizeAdjust` pilotent `opacity` (fondu in/out)
- Si checkbox cochée : `pinned === true` → opacité d’affichage = 1 en permanence
- `ContextualMeasureSizeSync` synchronise `liveMaxDimensionMm` depuis le slider pour le label preview

## Layout atelier (calcul géométrique)

- **Fichier** : `apps/web/features/workshop/atelier-reveal/compute-atelier-layout.ts`
- Empreinte 3D du mesh de coupe, conversion mm via `viewerUnitsPerMm`
- Appelle `buildMaxDimensionCote()` pour les points de mesure

### Taille max & axe de mesure

- **Fichier** : `apps/web/features/workshop/atelier-reveal/build-max-dimension-cote.ts`
- Échantillonne le contour 2D (XZ) du mesh de coupe
- OBB 2D (`computeOrientedBox2D`) pour l’orientation du dessin
- Mesure sur l’axe le plus long (U ou V)
- Points A/B aux extrémités réelles du contour
- Hauteur Y : `footprint.max.y + attachedMeasureFloatAboveMm` (flottement au-dessus de la lame)
- Label texte : `formatMeasureLabelMm(maxDimensionMm)` — valeur mm arrondie

## Rendu de la mesure (Preview 3D)

```
WorkshopPage
  → ContextualMeasureProvider + ContextualMeasureSizeSync
  → PreviewViewport → ProductViewerCanvas
  → AtelierRevealScene
      → AtelierMetricGrid (grille 10 mm)
      → MaxDimensionCote
      → ContextualMeasureSceneEffects
```

- **Composant** : `apps/web/features/workshop/atelier-reveal/MaxDimensionCote.tsx`
- Ligne : mesh box étiré entre les points (fiable dans le pipeline Hero)
- Points : sphères aux extrémités
- Label : texture canvas, orienté le long de la ligne, décalé perpendiculairement (`maxDimensionCoteLabelGapPx`)

### Épaisseur constante à l’écran

Les largeurs en **pixels** (`atelier-reveal-config.ts`) sont converties en unités monde selon la distance caméra :

- **Helper** : `compute-screen-space-scale.ts`
- `screenPixelsToWorldUnits(px, camera, worldPoint, viewportHeight)`
- Appliqué à la ligne (`maxDimensionCoteLineWidthPx`), aux points (`attachedMeasurePointSizePx`) et au label (scale via `worldUnitsPerScreenPixel`)

Résultat : épaisseur visuelle stable quel que soit le zoom.

## Grille métrique

- Carreaux 10 × 10 mm, repères 50 mm et 100 mm
- Labels distance tous les 50 mm sur le tapis
- **Fichiers** : `build-metric-grid-lines.ts`, `build-metric-grid-labels.ts`, `AtelierRevealLines.tsx`

## Configuration

`apps/web/features/workshop/atelier-reveal/atelier-reveal-config.ts` — constantes grille et mesure (px, mm, opacités, vitesses de lerp).

## Limites connues

- La mesure suit la **dimension max** (plus grand côté), pas les deux côtés simultanément.
- L’orientation repose sur l’OBB 2D du contour ; formes très irrégulières peuvent légèrement décaler les extrémités.
- Le label preview pendant le drag utilise la valeur slider, pas le manifest en cours de regénération.
- `Line2` / matériaux pointillés ont été écartés pour fiabilité de rendu dans le Hero renderer.

## Tests

| Fichier | Couverture |
|---------|------------|
| `workshop-size.test.ts` | Calculs mm, labels, bornes outil |
| `build-max-dimension-cote.test.ts` | OBB, layout mesure, `resolveMaxDimensionMm` |
| `contextual-measure.test.ts` | Visibilité temporaire / fondu opacité |
| `compute-screen-space-scale.test.ts` | Conversion px → monde |
| `tests/test_workshop_size.py` | Pipeline backend manifest & scaling |
