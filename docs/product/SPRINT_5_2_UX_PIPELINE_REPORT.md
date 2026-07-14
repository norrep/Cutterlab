# Sprint 5.2 — Rapport pipeline UX (post-fix)

> Date : 2026-07-04  
> Statut : N1/N3 séparés, fidélité contour corrigée en preview 2D

---

## 1. Diagnostic — pourquoi `contourFidelity` ne fonctionnait pas

### Cause racine

| Couche | Problème |
|--------|----------|
| **N1 contour** (`/api/workshop/contour`) | Vectorisait le dessin **sans** appliquer l'offset fidélité — le SVG 2D était identique pour inside/center/outside |
| **N3 generate** (`generate_cutter`) | Appliquait `apply_contour_fidelity_offset` **uniquement au mesh 3D** — invisible tant que le GLB (~4 s) ne terminait pas |
| **UX** | L'utilisateur regardait le contour 2D (panneau gauche + Hero points) pendant que la fidélité n'existait qu'en fabrication |

### Propagation payload — OK

- UI `cleaning.contourFidelity` → API `cleaning.contourFidelity` → Python `WorkshopCleaningSettings.contour_fidelity` → session.json
- Aucun écrasement par default côté client (default `inside` confirmé)
- Le bug n'était **pas** un payload manquant — c'était l'**absence d'application 2D en N1**

### Correction

1. **`_polygons_for_contour_display()`** — applique `apply_contour_fidelity_to_shapes()` (même logique que `generate_cutter`) aux polygones échelonnés avant export SVG/points Hero
2. **Fast path fidélité** — si seul `contourFidelity` change, réutilise `motif.svg` sans re-vectoriser (~50 ms Python hors spawn)
3. **`build_preview_for_motif()`** — aligne le contour SVG/points manifest N3 sur la même fidélité

### Comportement moteur

- **outside** : contour = trait détecté (référence dessin) — pas d'offset
- **center** : offset = `blade_thickness / 2`
- **inside** : offset = `blade_thickness` (buffer Shapely outward sur le polygone de coupe)

Impact **visible** sur forme simple : inside < outside en taille apparente du contour preview.

---

## 2. Architecture N1 / N3 appliquée (ADR-019)

```
Slider / radio fidélité
  ↓ 300 ms debounce
POST /api/workshop/contour          ← N1 Drawing Engine
  → motif.svg (source vectorisée, sans offset)
  → contour-detected.svg (avec offset fidélité)
  → manifest.detectedContour.points
  ↓ status: ready (contour visible)
  ↓ 2500 ms trailing debounce (reset à chaque nouveau réglage)
POST /api/workshop/generate         ← N3 Manufacturing
  → model.glb + manifest complet
  ↓ badge discret « Affinage 3D… » (non bloquant)
```

### N1 — sans

- STL, GLB, pricing, Plotly, mesh fabrication

### N3 — différé

- Debounce **2,5 s** après dernier contour réussi
- Annulé si nouvel réglage dessin
- Dernière preview 3D conservée pendant N3

---

## 3. UX — fin du double-loader bloquant

| Avant | Après |
|-------|-------|
| `cleaning` dès le slider (debounce inclus) | `cleaning` **uniquement** pendant fetch N1 |
| « Mise à jour du contour… » pendant GLB | Message réservé au N1 (~0,3–1 s perçu + spawn) |
| Panneau correction bloqué pendant GLB | Sliders actifs pendant « Affinage 3D… » |
| Generate debounce 800 ms | Generate debounce **2500 ms** |
| Watchdog 50 s sur toute la chaîne | Watchdog **25 s** N1 seulement |

### Overlays

- **Hero haut** : « Mise à jour du contour… » → `pipelineStatus === cleaning`
- **Hero bas** (discret) : « Affinage 3D… » → `pipelineStatus === generatingPreview`

---

## 4. Mesures (star.svg, venv, CLI direct)

Commande : `venv\Scripts\python.exe scripts/workshop_contour_cli.py` / `workshop_generate_cli.py`

| Étape | Durée typique (à chaud) | Seuil cible |
|-------|-------------------------|-------------|
| **N1 full** (re-vectorisation) | ~700–900 ms Python | < 500 ms perçu* |
| **N1 fast** (fidélité seule) | ~30–80 ms Python | ✅ |
| **N3 GLB** (generate) | ~3,5–4,5 s Python | différé, non bloquant |
| **Spawn API** (cold) | +2–8 s | hors scope Sprint 5.2 |

\*Le spawn Python par requête Next.js restait le goulot principal du < 500 ms perçu.

**Mise à jour — ADR-019 Phase 1 bis** : daemon persistant pour `/contour` — voir [ADR-019-PHASE-1-BIS-DRAWING-WORKER.md](./ADR-019-PHASE-1-BIS-DRAWING-WORKER.md). Spawn warm ~2,5 s → daemon contour ~90–700 ms (hors warm import unique).

---

## 5. Comportement UX observé (cible)

1. Bouger **lissage** → badge contour bref → SVG gauche mis à jour → sliders restent actifs
2. Changer **fidélité** → fast path → contour se déplace visiblement (< 1 s hors cold spawn)
3. Pause 2,5 s → badge discret « Affinage 3D… » en bas → GLB swap sans bloquer correction
4. Bouger slider pendant affinage → generate annulé, nouveau contour N1

---

## 6. Non implémenté (volontaire)

- **Live Hero Geometry N2** — extrusion Three.js live (prochain sprint)
- **Worker Python persistant** — réduction spawn
- **Bouton « Appliquer à la 3D »** — debounce 2,5 s suffit pour cette phase

---

## 7. Fichiers modifiés

| Fichier | Changement |
|---------|------------|
| `core/workshop_import_service.py` | Fidélité N1, fast path, manifest |
| `apps/web/features/workshop/useWorkshopDraft.ts` | UX N1/N3, watchdog, debounces |
| `apps/web/features/workshop/workshop-cleanup-pipeline.ts` | Constantes, helpers busy |
| `DrawingCorrectionPanel` / `PreviewViewport` / `DrawingPanel` | Overlays séparés |
| `scripts/workshop_contour_cli.py` | width-mm, product-type |
| `tests/test_workshop_import_service.py` | Tests fidélité N1 |
