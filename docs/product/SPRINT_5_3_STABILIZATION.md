# Sprint 5.3 — Stabilisation Atelier

**Objectif :** canvas irréprochable — confiance dans le dessin avant le configurateur.  
**Périmètre :** orientation, alignement Drawing/Hero, UI calme (ADR-022), mesures latence perçue.

---

## 1 — Audit orientation

Voir [`ORIENTATION_CONVENTION.md`](./ORIENTATION_CONVENTION.md) — convention unique documentée.

### Transformations identifiées

| Couche | Transform | Fichier |
|--------|-----------|---------|
| OpenCV | Y-down raster | `image_vectorizer.py` |
| SVG export | `(x-minx, y-miny)`, viewBox Y-down | `polygons_to_contour_outline_svg` |
| Mesh | `flip_for_printing` (X π) | `cutter_engine.py` |
| Frame | `(minx, -maxy, z)` | `cutting_frame_from_main` |
| GLB | Z-up | `preview_asset.py` |
| Viewer | `rotateX(-90°)` | `normalize-geometry.ts` |
| Atelier | `rotateY180` | `workshop-viewer-orientation.ts` |
| Hero contour | Y→Z flip mapping | `hero-moment-contour-math.ts` |

### Correction Sprint 5.3

**Bug :** `hero_contour_points_from_polygon` forçait un **viewBox carré** (`max(w,h)`), étirant les formes non carrées — overlay Hero ≠ thumbnail 2D.

**Fix :** `hero_contour_descriptor_from_polygon` — ratio `viewBoxWidth/Height` identique à `contour-detected.svg` ; propagé au Hero via manifest + `HeroMomentContext`.

---

## 2 — Cohérence Drawing / Hero

| Vérification | Résultat |
|--------------|----------|
| Contour SVG et points Hero même polygone | ✓ même `_polygons_for_contour_display` |
| Ratio aspect SVG = viewBox Hero | ✓ test `test_hero_contour_viewbox_matches_svg_aspect` |
| Mesh GLB même `motif.svg` | ✓ après phase generate |
| Overlay Hero `mapSvgContourToMeshXZ` | ✓ utilise viewBoxWidth/Height |
| Désync N1/N3 | Attendu — contour 2D avant GLB (documenté) |

**Critère superposition :** après generate complet, contour Hero (tube vert) calé sur empreinte cutting edge — ratio corrigé Sprint 5.3.

---

## 3 — Nettoyage UI (Sprint 5.3 — aligné ADR-022)

### Supprimé

| Message | Emplacement |
|---------|-------------|
| « Mise à jour du contour… » | PreviewViewport, DrawingPanel, DrawingCorrectionPanel |
| « Contour détecté » (carte pipeline) | DrawingPanel |
| « Préparation de l'aperçu… » | ProductViewer |
| Sous-texte pipeline import Hero | PreviewViewport |
| Opacity 0.95 pendant cleaning | PreviewViewport |

### Conservé

| Message | Raison |
|---------|--------|
| « Envoi… » / « Analyse… » | Import utilisateur |
| Erreurs réelles + Réessayer | Action requise |
| « Affinage 3D… » (bas Hero) | N3 discret ADR-022 |
| « Corriger le dessin » | Action utilisateur |
| Erreurs analyse | Import échoué |

---

## 4 — Chronologie latence perçue (mesures)

**Fixture :** `fixtures/test-star.png`, 80 mm, daemon warm, Windows local.

### Serveur (Python, ms)

| Phase | Durée mesurée |
|-------|---------------|
| Import initial (contour + GLB) | ~1116 |
| N1 contour (reprocess) | ~103 |
| N3 generate (GLB) | ~1277 |

### Client (ms cumulés depuis dernier mouvement slider)

| Étape | Délai | Cumul | Visible utilisateur |
|-------|-------|-------|---------------------|
| Slider commit | 0 | 0 | Slider bouge |
| Debounce N1 | 300 | 300 | *(silencieux post-S5.3)* |
| RTT + N1 serveur | ~150–400 | ~450–700 | Thumbnail contour change |
| Debounce N3 | 2500 | ~2950–3200 | *(silencieux)* |
| N3 generate serveur | ~1277 | ~4200–4500 | Badge « Affinage 3D… » |
| RTT + GLB load + frame | ~200–800 | ~4400–5300 | Hero swap |

### Causes classées (latence perçue)

| Rang | Cause | ms typiques | Nature |
|------|-------|-------------|--------|
| 1 | **Debounce N3** (2500 ms) | 2500 | Intentionnel — pause utilisateur |
| 2 | **Generate GLB** | ~1277 | Moteur — mesh + export |
| 3 | **Debounce N1** | 300 | Anti-rafale |
| 4 | **Import initial** | ~1116 | One-shot |
| 5 | **N1 contour** | ~103 | Acceptable (daemon) |
| 6 | **RTT réseau** | ~50–200 | Dev local bas |
| 7 | **Frame Hero / GLB parse** | ~200–500 | Viewer |
| 8 | **Désync N1/N3** | variable | Perçu « cassé » si 2D ≠ 3D |

> **Conclusion :** le moteur N1 n'est plus le goulot. La latence perçue vient surtout du **debounce N3**, du **generate**, et du **modèle pipeline** (2D réagit avant 3D). ADR-022 (Live Preview Layer) adresse la suite — pas ce sprint.

---

## 5 — Pass UX « céramiste »

| Observation | Verdict |
|-------------|---------|
| Badges « Mise à jour contour » pendant sliders | **Bug UX** — supprimé |
| Carte « Contour détecté » redondante | **Bug UX** — supprimé |
| « Préparation aperçu » sur Hero | **Bug UX** — supprimé (pulse seul) |
| 2D change avant 3D après slider | **Attendu** — silencieux ; N3 discret |
| Messages erreur avec actions | **OK** |
| Import Envoi/Analyse | **OK** |

---

## 6 — Fichiers modifiés

| Fichier | Changement |
|---------|------------|
| `core/workshop_import_service.py` | `hero_contour_descriptor_from_polygon`, viewBoxWidth/Height |
| `hero-moment-contour-math.ts` | parse/build avec ratio réel |
| `HeroMomentContext.tsx` | viewBox props |
| `HeroMomentContourLine.tsx` | viewBox au profil |
| `ProductViewer.tsx` | viewBox depuis manifest ; pulse sans texte |
| `PreviewViewport.tsx` | Suppression overlay contour |
| `DrawingPanel.tsx` | Suppression messages pipeline |
| `DrawingCorrectionPanel.tsx` | Suppression busy state |
| `tests/test_workshop_import_service.py` | test ratio aspect |
| `docs/product/ORIENTATION_CONVENTION.md` | **nouveau** |

---

## 7 — Séparation Correction / Réglages outil (UX Sprint 5.3)

### Règle produit

| | Correction du dessin | Réglages de l'outil |
|--|---------------------|---------------------|
| **Question** | Cutterlab a-t-il bien compris mon dessin ? | Comment ce contour devient-il un cutter ? |
| **Contrôles** | Recadrage, lissage, bruit, inversion | Fidélité contour (défaut : intérieur), taille, usage… |
| **Hero** | Décor (~25 % opacité), reste visible | Premier plan, grille technique |
| **Contour 2D** | Overlay au premier plan | Ligne verte Hero + vignette gauche |
| **Colonne droite** | Estompée (~28 %), non interactive | Active |

### Parenthèse correction (pas un mode séparé)

- Layout 3 colonnes **inchangé** — l'utilisateur ne quitte jamais la création.
- `CorrectionContourOverlay` au-dessus du Hero (pas de remplacement 3D).
- « Terminer les corrections » → overlay disparaît, Hero Moment rejoue (`heroReplayKey`).

### Implémentation

| Fichier | Changement |
|---------|------------|
| `CorrectionContourOverlay.tsx` | Overlay contour sur Hero atténué |
| `ProductViewer.tsx` | `correctionDecor` → opacité ~25 % |
| `PreviewViewport.tsx` | Overlay + replay Hero Moment |
| `WorkshopLayout.tsx` | Assistant estompé, jamais masqué |
| `WorkshopPage.tsx` | `pendingHeroReplay` à la fermeture |
| `ToolSettingsSection.tsx` | Fidélité dans réglages outil |

---

## 8 — Validation

```
pytest tests/test_workshop_import_service.py tests/test_workshop_drawing_daemon.py
cd apps/web && npx tsc --noEmit && npm run build
```
