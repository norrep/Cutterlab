# Diagnostic — Régressions visuelles Single Product Mesh

> **Date** : juin 2026  
> **Commit concerné** : `6297e8bd` — `refactor(preview): use production mesh as single hero geometry`  
> **Statut pipeline public** : `legacy` restauré par défaut — `single_product_mesh` **dev-only**  
> **Validation visuelle** : `manualVisualValidation.status = pending` — aucune approbation humaine Atelier

---

## Synthèse

Les tests automatisés Phase 2 valident la **fidélité géométrique** (bbox, faces, nœuds GLB) et la **cohérence sémantique serveur** des seuils de bande en espace preview Z-up. Ils **ne valident pas** le rendu Hero (shader, animation, contour 2D, alignement perçu).

Quatre régressions distinctes ont été identifiées. **Ne pas appliquer de correctif global** avant traitement séparé.

| ID | Symptôme | Cause probable | Couche |
|----|----------|----------------|--------|
| **A** | Bande verte décalée | `cuttingProfileBox` + seuils bande en repère partiel ; bande calculée depuis paroi sémantique mais affichée sur mesh product complet | Client shader + normalisation |
| **B** | Mesh « cassé » | `discard` fragment shader pendant `revealT < 1` + `DoubleSide` → trous / z-fighting | Client shader |
| **C** | Animation peu convaincante | Révélation verticale sur bbox **produit entier** (lame + poignée + nervures) | Client animation |
| **D** | Contour décalé | `cuttingProfileBox` = empreinte XZ **produit complet** + hauteur ~1 mm au lieu de l'union lame/zone legacy | Client contour |

---

## A — Bande verte mal positionnée

### Constat

La bande `#c5ef00` n'apparaît pas sur la zone coupante perçue dans l'Atelier.

### Chaîne de coordonnées

1. **Serveur** (`build_functional_band_descriptor`) : seuils `bandTopPreviewZ` / `bandBottomPreviewZ` en espace preview **Z-up**, ancrés sur `semantic_regions.wall.bounds[1][2]` — **correct sémantiquement**.
2. **Client** (`normalizeSingleProductMesh`) : `rotateX(-π/2)` puis scale/translate depuis la **bbox produit entier** (poignée incluse).
3. **Mapping bande** : `bandTopY = bandTopPreviewZ * scale + translate.y` — suppose que preview Z → viewer Y **après** la même chaîne que les vertices.

### Hypothèses de décalage

| Hypothèse | Détail |
|-----------|--------|
| **H1 — Repère partiel** | Seuils issus de la paroi sémantique pré-union ; vertices rendus = mesh fusionné. Écart possible si la lame fusionnée ne coïncide plus exactement avec `wall.z_max`. |
| **H2 — Translate depuis bbox globale** | `translate.y` ancré sur `min.y` du **produit complet**, pas de la lame. Les seuils Z×scale+translate peuvent ne pas coïncider avec le tranchant visible. |
| **H3 — Transition shader trop fine** | `smoothstep` sur ±0,0008 unités viewer — bande quasi invisible ou décalée sur grands cutters. |
| **H4 — Confusion Z preview / Y viewer** | La rotation est appliquée aux vertices avant scale ; le mapping linéaire Z→Y est correct **si** les seuils restent en mm preview pré-rotation. À vérifier cas par cas sur mesh réel. |

### Ce que les tests automatisés couvrent

- Bande dans la plage Z de la paroi sémantique, hors poignée (**espace serveur preview**).
- Bande transformée cohérente avec `rotateX + scale + translate` (**simulation Python**).

### Ce qu'ils ne couvrent pas

- Alignement **perçu** bande / tranchant après éclairage PLA, perspective caméra, et fusion handle/wall.

### Piste correctif (non implémentée)

Exprimer les seuils **après** normalisation complète, à partir des vertices lame du mesh rendu (ou métadonnées `cutting_edge` pré-union exportées dans le manifest), pas uniquement depuis `wall.z_max` sémantique.

---

## B — Mesh visuellement cassé

### Définition opérationnelle

Artefacts observés : faces manquantes, trous pendant l'animation, fragments qui clignotent.

### Plan de comparaison (à exécuter sur `/workshop/dev-preview-compare`)

| Étape | Configuration | Interprétation |
|-------|---------------|----------------|
| 1 | GLB `single_product` + matériau Three.js standard (pas Hero shader) | Si cassé → problème GLB / normales |
| 2 | Hero shader + `revealT = 1` (pas d'animation) | Si cassé → shader hors discard |
| 3 | Hero shader + `revealT` animé | Si OK en 2, cassé en 3 → **discard** animation |
| 4 | Legacy même fixture | Référence stable |

### Cause probable

```111:113:apps/web/features/product-viewer/materials/create-hero-product-material.ts
        if (vLocalPos.y > revealPlane + 0.00015) {
          discard;
        }
```

Pendant `revealT ∈ ]0,1[`, toute face dont `y > revealPlane` est **supprimée** — effet de « coupe nette » sur un mesh non séparé. Combiné à `side: THREE.DoubleSide`, risque de z-fighting et d'artefacts de profondeur.

### Règle

Ne **pas** modifier le mesh de fabrication pour masquer un problème renderer.

---

## C — Animation de révélation peu convaincante

### Constat

La montée verticale par discard sur le volume **complet** (poignée haute + lame basse) ne reproduit pas la lecture « le dessin se dresse » du pipeline legacy (extrusion `cutting_edge` seule).

### Contraintes produit

- Aucune modification géométrique
- Aucun sous-mesh requis
- Pas de clipping agressif
- Animation courte ; dessin = point de départ ; volume final lisible

### Options compatibles mesh unique (recommandation avant implémentation)

| Option | Principe | Avantages | Risques |
|--------|----------|-----------|---------|
| **1 — Fade + scale Y doux** (recommandée) | `opacity` 0→1 + `scale.y` 0.02→1 depuis la base, sans discard | Pas de trous ; lisible ; proche legacy | Moins « magique » qu'une extrusion |
| **2 — Dissolve shader** | Noise threshold sur `revealT` — apparition progressive | Effet premium, mesh intact | Plus coûteux GPU ; réglage fin |
| **3 — Contour → volume morph** | Contour tube épaissi + cross-fade vers mesh solide | Narration forte « dessin → outil » | Plus complexe shader ; sync contour (lien D) |

**Recommandation** : **Option 1** en premier — la plus prévisible, sans discard, testable visuellement en une session Atelier. Option 2 en alternative si la direction artistique exige un reveal non linéaire.

---

## D — Contour détecté décalé

### Constat

Le tube contour Hero ne coïncide pas avec l'empreinte lame du volume.

### Cause identifiée (code)

Legacy — `cuttingProfileBox` = union bbox `cutting_edge` + `cutting_zone` :

```220:225:apps/web/features/product-viewer/model/normalize-geometry.ts
    const profileBox = new THREE.Box3();
    result.cutting_edge.computeBoundingBox();
    zoneEntry.geometry.computeBoundingBox();
    if (result.cutting_edge.boundingBox) profileBox.union(result.cutting_edge.boundingBox);
    if (zoneEntry.geometry.boundingBox) profileBox.union(zoneEntry.geometry.boundingBox);
```

Single product — `cuttingProfileBox` = bbox XZ **produit entier**, Y = tranche bande ~1 mm :

```298:301:apps/web/features/product-viewer/model/normalize-geometry.ts
  const profileBox = new THREE.Box3(
    new THREE.Vector3(scaledBox.min.x + translate.x, bandBottomY, scaledBox.min.z + translate.z),
    new THREE.Vector3(scaledBox.max.x + translate.x, bandTopY, scaledBox.max.z + translate.z),
  );
```

`mapSvgContourToMeshXZ` étire le SVG sur `profileBox` XZ — avec le produit entier, le contour est **réduit/élargi** pour inclure poignée et nervures.

### Effet secondaire

`profile.height ≈ 1 mm` → `cuttingEdgeY` et animation contour quasi plates ; `extrudeT` mappé sur `revealT` en mode `single_product` ne reproduit pas l'extrusion legacy.

### Piste correctif (non implémentée)

Conserver le mesh unique pour le rendu, mais alimenter le contour depuis :

- bbox lame sémantique exportée dans le manifest (`cuttingFootprint` ou régions metadata), **ou**
- empreinte XZ vertices dans la plage Z de la bande fonctionnelle.

### Mode debug dev

Page `/workshop/dev-preview-compare` — panneau « Repères debug » : `frameOrigin`, bounds manifest, seuils bande, note sur `cuttingProfileBox` client.

---

## Validations — ce qui est automatisé vs manuel

| Type | Statut | Exemples |
|------|--------|----------|
| **Géométrique automatisée** | ✅ Couvert | bbox STL = bbox GLB, face count, 1 nœud product, bande Z dans paroi |
| **Contrat transform automatisé** | ✅ Partiel | Simulation rotateX + scale + translate (Python) |
| **Visuelle manuelle** | ⏳ **pending** | Bande, mesh intact, contour, animation, caméra |
| **UX manuelle** | ⏳ **pending** | Hero Moment complet, handoff orbit, correction décor |

```json
"manualVisualValidation": {
  "status": "pending",
  "validatedBy": null,
  "validatedAt": null,
  "notes": []
}
```

Seul un humain peut passer `status` à `"approved"`.

---

## État des tests (après sécurisation)

```bash
python -m pytest tests/test_single_product_mesh_preview.py tests/test_single_mesh_source_preview.py -q
```

| Test | Mesure réellement |
|------|-------------------|
| `test_pipeline_mode_default_is_legacy` | Workshop sert legacy par défaut |
| `test_manifest_includes_manual_visual_validation_pending` | Manifest déclare validation visuelle en attente |
| `test_functional_band_within_wall_z_not_handle` | Seuils Z serveur dans paroi, hors poignée |
| `test_band_thresholds_in_viewer_y_space` | Seuils cohérents après transform viewer |
| `test_glb_preserves_all_faces_with_standard_load` | GLB complet (pas de decimation cachée) |

**Non couvert par les tests** : discard shader, alignement contour perçu, qualité animation, validation Atelier live.

---

## Captures comparatives

À produire manuellement sur `/workshop/dev-preview-compare` pour chaque fixture disponible :

1. `legacy` — référence stable
2. `single_product` — `revealT = 1` (shader sans animation)
3. `single_product` — animation Hero complète
4. Zoom bande verte + contour au timecode révélation

Stockage suggéré : `docs/product/single-mesh-source-validation/captures/` (non généré automatiquement).

---

## Prochaines étapes (ordre recommandé)

1. ✅ Restaurer `legacy` par défaut — commit `fix(preview): restore stable pipeline after visual regression`
2. Corriger **D** (contour footprint) — impact le plus visible au début Hero
3. Corriger **A** (seuils bande post-normalisation)
4. Remplacer animation **C** par Option 1 (fade + scale)
5. Valider **B** disparaît avec suppression discard
6. Checklist manuelle → `manualVisualValidation.status = approved` (humain uniquement)
