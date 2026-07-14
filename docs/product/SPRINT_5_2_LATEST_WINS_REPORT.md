# Sprint 5.2 — Latest-wins contour + badge N3

## Diagnostic (temps long)

### Cause racine confirmée

1. **File d’attente daemon** — `workshop_drawing_daemon.py` lisait stdin séquentiellement : chaque `/contour` était traité même si le client avait déjà abort. Un slider rapide enfilait N jobs Python (~90–500 ms chacun) alors que seul le dernier comptait.
2. **Double compteur pipeline** — `runCleanupPipeline` incrémentait `pipelineEpochRef` à chaque mouvement **et** `runContourPhase` le ré-incrémentait. Les réponses contour « valides » étaient rejetées côté client → `scheduleGeneratePhase` jamais appelé → **badge « Affinage 3D… » absent**.
3. **Abort client ≠ annulation Python** — `AbortController` côté fetch annulait la route Node, mais le message JSON restait dans le buffer stdin du daemon.

### Mesures (raster warm, `test-star.png`)

| Étape | Avant (spawn / file) | Après (daemon + latest-wins) |
|-------|----------------------|------------------------------|
| Warm import (1×) | ~2450 ms | ~2200 ms (pid stable) |
| N1 contour (1 job) | ~2450 ms (spawn) / ~90–162 ms (daemon seul) | ~90–162 ms |
| Rafale 5 sliders | ~450–2500 ms (5 jobs séquentiels) | ~90–200 ms (1 job + 4× superseded) |
| N3 generate | ~3–5 s (spawn CLI) | inchangé (~3–5 s) |
| Perçu UI après pause | contour bloqué + pas de N3 | contour ~300 ms debounce + ~150 ms N1, badge N3 après 2,5 s |

## Preuve daemon persistant

- Singleton Node : `globalThis.__cutterlabDrawingWorker` — même instance entre requêtes `/contour`.
- Logs route : `dispatch pid=<pid>` — pid identique après warm.
- Logs daemon stderr : `[drawing-daemon] ready warm_ms=… pid=…` une seule fois par processus.
- Test : `test_daemon_contour_raster_warm` — 2e contour `< 500 ms` sans respawn.

## Correctifs latest-wins

### Python (`scripts/workshop_drawing_daemon.py`)

- Thread `ContourCoalescer` : fenêtre 25 ms, garde uniquement le dernier contour en attente.
- Réponses `errorCode: "superseded"` pour les jobs remplacés.
- Logs : `contour start/end id=… rev=… duration=…`, `contour superseded`.

### Node (`apps/web/lib/workshop-drawing-worker.ts`)

- Single-flight + slot coalescing : un seul contour in-flight vers le daemon.
- Filtrage des lignes contour en attente dans `writeQueue`.
- Rejet des réponses stale (`revision < latestRevision`).

### Client (`useWorkshopDraft.ts`)

- `contourIntentRevisionRef` / `generateIntentRevisionRef` séparés (plus de double epoch).
- `revision` passé à `/contour` ; superseded/aborted ignorés sans erreur UI.
- `scheduleGeneratePhase` après contour **ok** uniquement ; debounce N3 2500 ms avec garde `contourRev`.
- `pipelineStatus: "generatingPreview"` → badge « Affinage 3D… » (`PreviewViewport.tsx`).

### Route (`workshop-clean-api.ts`)

- HTTP 499 pour `superseded` / `aborted`.
- Logs : `request <id> received / parsed / dispatch pid / response ok`.

## Badge « Affinage 3D… »

**Cause** : epoch invalidé à chaque slider → contour jamais `ok` → `scheduleGeneratePhase` jamais déclenché.

**Fix** : compteurs séparés + generate planifié après dernier contour réussi. Le badge s’affiche quand `pipelineStatus === "generatingPreview"` (overlay bas, `PreviewViewport.tsx` L182–190).

## Logs à activer (dev)

| Zone | Préfixe | Exemples |
|------|---------|----------|
| Browser | `[workshop-cleanup]` | `settings changed`, `contour start/ready`, `generate scheduled/debounce fired/start/ready` |
| Route `/contour` | `[contour]` | `request abc123 dispatch pid=12345 rev=7` |
| Worker Node | `[drawing-worker]` | `contour queued/dispatch/response rev=7` |
| Daemon Python | `[drawing-daemon]` | `contour start id=c1 rev=7 duration=142ms` |
| Route `/generate` | `[generate]` | `request def456 done total=4200ms` |

## Tests

```
pytest tests/test_workshop_drawing_daemon.py tests/test_workshop_import_service.py  → 16 passed
cd apps/web && npx tsc --noEmit && npm run build  → OK
```

Nouveau test : `test_daemon_contour_coalesces_rapid_requests` — 5 submits → 4 superseded + 1 ok (dernier gagne).

---

## Régression post-latest-wins (fix)

### Symptôme
Sliders ne mettaient plus à jour le dessin après le correctif coalescing.

### Cause
`WorkshopDrawingWorker.latestRevision` (singleton Node persistant en dev) comparait `job.revision === latestRevision` avant de livrer la réponse HTTP. Après rechargement page ou session, le client repartait à `rev=1` alors que le worker gardait `latestRevision=50+` → **toute réponse valide rejetée comme stale côté Node**, jamais appliquée au draft.

Double coalescing Node (slot + writeQueue filter + stale check) + Python renforçait le problème.

### Fix
- **Node worker** : supprime `latestRevision` et toute décision stale ; transporte uniquement la revision client ; livre toujours la réponse daemon au handler HTTP.
- **Client seul** : `intentRev < contourIntentRevisionRef.current` → ignore ; `intentRev === current` + `ok` → apply.
- **Route** : echo `revision` dans la réponse ok.
- Coalescing Python conservé (rafales) ; coalescing Node réduit au slot pre-dispatch uniquement.

### Logs changement isolé (attendu)
```
[cleanup] settings changed id=1
[cleanup] contour start id=1
[contour] request … dispatch rev=1
[drawing-worker] contour dispatch id=1 rev=1
[drawing-daemon] contour start id=1 rev=1
[drawing-daemon] contour end id=1 rev=1 ok=true duration=…ms
[drawing-worker] contour response id=1 rev=1 ok=true
[contour] request … response ok rev=1
[cleanup] contour ready id=1
[cleanup] draft updated rev=1 contourRevision=…
[cleanup] schedule generate id=1
[cleanup] generate scheduled
```

### Logs rafale 5 sliders (attendu)
```
settings changed id=1..5
contour start id=5          ← seul exécuté après debounce
contour ignored (stale intent) id=1..4  ← si requêtes antérieures encore en vol
contour ready id=5
draft updated rev=5
```
(Daemon : 4× superseded + 1× ok pour burst stdin rapide.)
