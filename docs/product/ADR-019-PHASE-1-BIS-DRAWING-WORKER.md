# ADR-019 Phase 1 bis — Drawing Engine worker persistant

> Date : 2026-07-04  
> Statut : implémenté (transition validée)

---

## Objectif

Supprimer le coût de **spawn Python par requête** pour le N1 contour, viser **< 500 ms perçu** sur photos raster, sans revenir au monolithe ni relancer le GLB à chaque micro-réglage.

---

## Architecture

```
POST /api/workshop/contour
  ↓
WorkshopDrawingWorker (singleton Node, globalThis)
  ↓ JSON line stdin/stdout
scripts/workshop_drawing_daemon.py  ← imports lourds une fois
  ↓
reprocess_workshop_contour()  ← N1 existant (fidélité 2D, fast path)
```

| Route | Moteur | Notes |
|-------|--------|-------|
| `/contour` | **Daemon persistant** | N1 Drawing Engine |
| `/generate` | Spawn CLI (inchangé) | N3 différé 2,5 s — non bloquant |
| `/clean` | Spawn CLI legacy | Déprécié |

---

## Protocole daemon

**Entrée** (une ligne JSON) :

```json
{"id":"42","command":"contour","payload":{"sessionId":"…","outputDir":"…","widthMm":80,"productType":"cutter","cleaning":{…}}}
```

**Sortie** :

```json
{"id":"42","ok":true,"preview":{…},"_daemonMs":712.3}
```

**Démarrage** :

```json
{"event":"ready","warmMs":2340.1,"pid":12345}
```

Logs : stderr uniquement. Arrêt idle : 5 min (`WORKSHOP_DRAWING_IDLE_MS`).

---

## Fallback

`WORKSHOP_CONTOUR_SPAWN=1` → spawn CLI `workshop_contour_cli.py` (debug / comparaison).

---

## Mesures benchmark (test-star.png, Windows venv)

Commande : `venv\Scripts\python.exe scripts\benchmark_drawing_daemon.py`

| Mode | Temps typique |
|------|---------------|
| Spawn cold | ~3–8 s |
| Spawn warm | ~1,5–3 s |
| Daemon warm import | ~2–3 s (une fois) |
| Daemon contour raster (1er) | ~700–900 ms |
| Daemon contour raster (suivants) | ~700 ms |
| Daemon fidélité seule (fast path) | ~40 ms |

Le daemon élimine le spawn répété ; la vectorisation raster reste ~700 ms. Objectif < 500 ms : optimisations vectorisation futures ou worker pool parallèle — hors scope 1 bis.

---

## Prochaines étapes

1. **Phase 2** — Live Hero Geometry (extrusion légère N2)
2. Optionnel — daemon aussi pour `/generate` ou pool 2 workers
3. Optimisation vectorisation raster (downscale, cache session)

---

## Fichiers

| Fichier | Rôle |
|---------|------|
| `scripts/workshop_drawing_daemon.py` | Processus persistant N1 |
| `apps/web/lib/workshop-drawing-worker.ts` | Client singleton Next.js |
| `apps/web/lib/workshop-clean-api.ts` | `runWorkshopContourRoute` |
| `tests/test_workshop_drawing_daemon.py` | Tests intégration |
| `scripts/benchmark_drawing_daemon.py` | Mesures spawn vs daemon |
