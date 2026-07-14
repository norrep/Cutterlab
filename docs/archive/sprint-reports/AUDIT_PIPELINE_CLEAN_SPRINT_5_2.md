# Sprint 5.2 — Audit pipeline nettoyage Atelier

> Date : 2026-07-04  
> Statut : diagnostic + recommandation (pas de migration)  
> Instrumentation ajoutée : `core/workshop_clean_timer.py`, route `/api/workshop/clean`, logs client `[cleanup]`

---

## 1. Synthèse exécutive

**Le loader infini n’est pas un bug Python isolé.** C’est la collision de trois problèmes :

| # | Problème | Impact |
|---|----------|--------|
| A | **Architecture monolithique** — chaque slider déclenche contour + mesh + STL + GLB + Preview Asset complet | Latence 4–15 s par requête |
| B | **Timeout client (8 s) < travail serveur** (4,5 s à chaud, 10–20 s à froid avec spawn) | Abort côté UI, Python continue |
| C | **État React + debounce** — watchdog remis à zéro à chaque mouvement de slider ; état `cleaning` orphelin possible | Loader « Mise à jour du contour… » sans fin visible |

**Verdict architecture : l’approche actuelle n’est pas adaptée au produit temps réel.** Elle convient à une génération batch (commande), pas à un atelier interactif.

---

## 2. Cartographie du pipeline

```
DrawingCorrectionPanel (slider)
        ↓ 450 ms debounce
useWorkshopDraft.runCleanupJob()
        ↓ fetch POST (timeout 8 s)
/api/workshop/clean
        ↓ spawn Python (nouveau process à chaque requête)
scripts/workshop_clean_cli.py
        ↓
reprocess_workshop_session()
        ↓
┌─ _load_session_source()                    ~30 ms
├─ analyze_raster_to_svg / analyze_svg       ~710 ms  ← Niveau 1 possible
├─ generate_preview_tool()
│   ├─ generate_cutter() (mesh fabrication)  ~1064 ms ← Niveau 2
│   ├─ mesh_to_stl_bytes()                   (inutile pour preview web)
│   ├─ estimate_price()                      (inutile pour correction)
│   └─ _build_structure_preview_figure()     (Plotly debug, inutile)
├─ build_hero_presentation_regions()         ~2680 ms ← double géométrie
├─ build_preview_asset_from_regions()        (inclus ci-dessus)
└─ write_preview_asset_files()               ~3 ms
        ↓ JSON manifest
Client → previewRevision++ → ProductViewer recharge GLB
```

---

## 3. Mesures réelles (session `5f6cf012`, PNG, smooth=3→4)

Mesures via instrumentation `[clean]` (stderr Python), exécution directe CLI.

| Étape | Durée | Seuil 2 s | Commentaire |
|-------|-------|-----------|-------------|
| session loaded | ~30 ms | — | Lecture `session.json` + source |
| **contour vectorized** | **~710 ms** | — | OpenCV + vectorisation + lissage |
| **mesh generation** | **~1064 ms** | — | `generate_cutter` complet (renforts, watertight…) |
| **glb generation** | **~2682 ms** | **⚠ SLOW** | `build_hero_presentation_regions` + export GLB |
| **Total pipeline Python** | **~4500 ms** | — | Cohérent entre runs à chaud |
| Spawn process (API) | +3–15 s | variable | Import numpy/trimesh/shapely à froid |

### Répartition du temps

```
contour (16%)  ████
mesh    (24%)  ██████
GLB     (60%)  ████████████████
```

**Goulot d’étranglement principal : génération GLB / régions Hero** (~60 % du temps), pas la vectorisation.

---

## 4. Où le pipeline se bloque

### 4.1 Côté serveur (Python)

| Risque | État actuel | Constat |
|--------|-------------|---------|
| Promise / await bloqué | `runPythonScript` sans timeout | Le process Python peut vivre jusqu’à 120 s (`maxDuration` Next) |
| Subprocess orphelin | Abort fetch client **ne tue pas** le child Python | Requêtes concurrentes sur même session → contention `model.glb` (Windows) |
| Fichier verrouillé | Écriture directe `model.glb` | Deux spawns simultanés = risque de hang |
| Branche sans réponse HTTP | Route enveloppée dans `try/catch` | ✅ Toujours une réponse JSON |
| Erreur silencieuse | `parseCliJsonLine` retourne `null` si stdout illisible | → 422 avec message stderr |

**Le serveur ne bloque pas indéfiniment en conditions normales**, mais peut dépasser 8 s (surtout à froid ou sous charge concurrente).

### 4.2 Côté client (React)

| Risque | Constat |
|--------|---------|
| Promise jamais résolue | `fetch` + `AbortController` — résout via abort ou timeout 8 s |
| État `cleaning` orphelin | Debounce annulé (Strict Mode, unmount) sans `applyCleaning` → **loader permanent** jusqu’à recovery effect |
| Watchdog inefficace | `useEffect` watchdog **reset à chaque changement** de `pipelineStatus` → mouvements slider continus repoussent l’échéance |
| Job supersédé sans settlement | Job N aborté quand job N+1 démarre — OK si N+1 termine ; **bloqué si N+1 ne démarre jamais** (debounce seul) |
| `previewRevision` | Incrémenté uniquement au succès — OK |
| Cache GLB | `withPreviewCacheBust(url, revision)` — OK si revision change |

### 4.3 Cause exacte du loader infini (UX)

**Cause primaire : découplage timeout client / durée serveur + architecture synchrone.**

Scénario typique :

1. Utilisateur bouge le slider → `pipelineStatus = cleaning`
2. Debounce 450 ms → `runCleanupJob` → `generatingPreview`
3. Fetch démarre ; Python spawn + 4,5 s de travail (ou 10+ s à froid)
4. **À t+8 s** : client abort → devrait passer `ready` avec fallback
5. **Python continue** en arrière-plan ; écrit `model.glb`
6. Utilisateur bouge encore le slider → nouveau job → **deuxième spawn**
7. Contention fichier / charge CPU → requête 2 pend
8. Watchdog reset car status repasse `cleaning`
9. **Boucle perçue comme infinie** : badge « Mise à jour du contour… » + pas de preview mise à jour

**Cause secondaire : état `cleaning` sans job actif** (debounce tué, pas de recovery immédiat).

**Ce n’est pas ProductViewer qui bloque** — l’overlay vient de `pipelineStatus`, pas de `isFramed`.

---

## 5. Vérifications demandées

| Vérification | Résultat |
|--------------|----------|
| Promise ouverte | Non — abort/timeout résout le fetch ; finally safety net présent |
| await bloquant | Oui côté API sur `runPythonScript` (by design) |
| Subprocess vivant après abort client | **Oui — bug structurel** |
| Export GLB en attente | Non — synchrone, ~2,7 s |
| Fichier temp verrouillé | Possible sur `model.glb` session (concurrence) |
| Route sans réponse | Non — try/catch global ✅ |
| Travail inutile par requête | **Oui** — STL, pricing, figure Plotly debug |

---

## 6. Audit critique de l’architecture actuelle

### Ce qui est fait aujourd’hui pour un changement de lissage

```
slider +1
  → debounce 450 ms
  → re-vectorisation image (~700 ms)
  → generate_cutter mesh complet (~1 s)
  → STL en mémoire (inutile)
  → estimate_price (inutile)
  → figure Plotly debug (inutile)
  → build_hero_presentation_regions — REGÉNÈRE parois/poignée (~2,7 s)
  → export GLB (~1,2 Mo)
  → reload viewer Three.js
```

**Coût total : ~4,5 s minimum, ~60 % pour regénérer des géométries déjà calculées.**

### Problèmes structurels

1. **Pas de séparation preview / fabrication** — le chemin Atelier = chemin commande.
2. **Double génération géométrique** — mesh dans `generate_cutter`, puis re-build dans `build_hero_presentation_regions`.
3. **Spawn process par requête** — pas de worker persistant, cold start variable.
4. **Pas d’annulation serveur** — abort HTTP ≠ kill subprocess.
5. **Un seul artefact** — pas de preview légère intermédiaire.
6. **Couplage Hero Moment** — régions GLB séparées (cutting_edge, handle, ribs) imposées à chaque correction.

### Ce qui est défendable

- Source session persistée (`source/original.*`) — bon pour reprocess.
- Preview Asset spec (GLB + manifest) — bon contrat viewer.
- Debounce concept — bon, mais mal couplé au timeout.

---

## 7. Architecture cible proposée (deux niveaux)

### Niveau 1 — Temps réel (<100 ms perçu, <500 ms serveur)

**Déclencheurs :** lissage, bruit, inversion, recadrage, fidélité contour (offset 2D).

**Opérations :**
- Re-vectorisation / re-lissage polygone ( WASM ou Python worker chaud )
- Retour **contour SVG** + points Hero + éventuellement **extrusion 2.5D simplifiée côté client**

**Artefacts :**
- `contour-detected.svg` (écrase)
- JSON polygone / paths (nouveau)
- **Pas de GLB**

**UI :**
- Mise à jour immédiate panneau « Votre dessin »
- Preview 3D : garde dernière géométrie valide OU extrusion client légère (Three.js `ExtrudeGeometry` depuis paths)

**Endpoint proposé :** `POST /api/workshop/contour` (~200–700 ms mesuré)

### Niveau 2 — Génération produit (2–5 s, différée)

**Déclencheurs :**
- Fin de réglage (debounce 800 ms sans changement)
- Changement taille cm
- Changement profondeur / solidité (futur)
- Export / commande

**Opérations :**
- Mesh fabrication complet
- GLB Preview Asset final
- STL (seulement si export demandé)

**Endpoint proposé :** `POST /api/workshop/generate` (existant clean, allégé)

**UI :**
- Badge discret « Affinage 3D… » (non bloquant)
- Swap GLB quand prêt ; pas de loader plein écran

---

## 8. Avantages / inconvénients

| | Niveau 1 seul d’abord | Deux niveaux complet |
|--|----------------------|----------------------|
| **Avantages** | UX immédiate ; 80 % des sliders couverts ; moins de charge serveur | Produit cohérent ; Hero Moment alimenté correctement |
| **Inconvénients** | Preview 3D pas exacte pendant réglage | Deux chemins à maintenir ; sync contour ↔ mesh |
| **Effort** | ~1 sprint | ~2–3 sprints |
| **Risque** | Écart visuel temporaire 2D vs 3D | Complexité orchestration jobs |

---

## 9. Migration progressive proposée (ne pas commencer maintenant)

### Phase 0 — Stabilisation (0,5 sprint)
- [ ] Timeout client aligné serveur (30 s) **ou** worker Python persistant
- [ ] Kill subprocess on abort (signal / job queue)
- [ ] Watchdog **non reset** par debounce (timer absolu par job)
- [ ] Retirer STL / pricing / Plotly du chemin Atelier

### Phase 1 — Contour rapide (1 sprint)
- [ ] `POST /api/workshop/contour` — vectorisation seule
- [ ] UI : contour SVG instantané ; 3D inchangée pendant drag
- [ ] Mesurer <500 ms p95

### Phase 2 — Génération différée (1 sprint)
- [ ] `POST /api/workshop/generate` — mesh + GLB, debounce trailing 800 ms
- [ ] Job queue par session (1 job actif max)
- [ ] Éliminer double build dans `build_hero_presentation_regions` (réutiliser mesh)

### Phase 3 — Preview client légère (optionnel, 1 sprint)
- [ ] Extrusion Three.js depuis polygone pour feedback intermédiaire
- [ ] Swap GLB final sans reload complet viewer

---

## 10. Instrumentation ajoutée

### Python (`core/workshop_clean_timer.py`)

Logs stderr horodatés :

```
[clean] [5f6cf012] contour vectorized +706ms (total 707ms)
[clean] [5f6cf012] mesh generation done +1018ms (total 1725ms)
[clean] [5f6cf012] glb generation start +2815ms WARNING SLOW STEP (2815ms)
[clean] [5f6cf012] pipeline summary total=4550.6ms
```

### API (`/api/workshop/clean`)

Logs serveur Next :

```
[clean] request received +0ms (total 0ms)
[clean] python spawn done +4521ms (total 4523ms)
[clean] response sent (ok)
```

### Client (dev)

```
[cleanup] settings changed
[cleanup] debounce start
[cleanup] job start id=1
[cleanup] preview generation start id=1
[cleanup] state -> ready id=1
```

---

## 11. Recommandation

**Arrêter d’empiler des correctifs React.** Le problème est architectural :

1. **Court terme (avant migration)** : aligner timeout, tuer subprocess, retirer travail inutile du chemin clean (~30 % gain), fix watchdog absolu.
2. **Moyen terme** : séparer `/contour` (Niveau 1) et `/generate` (Niveau 2).
3. **Critère succès UX** : slider → contour SVG <500 ms ; GLB <5 s en arrière-plan non bloquant.

L’architecture actuelle **ne peut pas** deliver `<100 ms` perçu avec regénération GLB complète à chaque pixel de slider. C’est mathématiquement incompatible avec les mesures (~4,5 s minimum).

---

## Annexe — Fichiers instrumentés

| Fichier | Rôle |
|---------|------|
| `core/workshop_clean_timer.py` | Chronomètre étapes Python |
| `core/workshop_import_service.py` | Points de mesure intégrés |
| `apps/web/app/api/workshop/clean/route.ts` | Logs spawn / réponse |
| `apps/web/features/workshop/workshop-cleanup-debug.ts` | Logs client dev |
| `scripts/benchmark_workshop_clean.py` | Benchmark CLI standalone |
