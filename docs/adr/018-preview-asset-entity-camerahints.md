# ADR-018 — PreviewAsset entité domaine et cameraHints moteur

## Contexte

ADR-017 a validé le dual asset (STL fabrication + GLB preview web). Le Sprint 0 a posé Preview Asset comme concept produit central — contrat de présentation entre moteur, Atelier, Galerie, Boutique et Admin.

Deux questions restaient ouvertes :

1. Preview Asset = fichier GLB ou entité métier ?
2. Qui produit les `cameraHints` — moteur ou ProductViewer ?

## Décision

### 1. PreviewAsset = entité domaine de première classe

Le GLB est un **payload blob** référencé par l'entité. Les métadonnées (bounds, orientation, metrics, cameraHints) vivent dans le **manifest / record domaine**, pas uniquement dans le fichier 3D.

MVP local : manifest JSON (`*.preview.json`) conforme au futur DTO API `PreviewAssetView`.

### 2. cameraHints — séparation sémantique / résolution

> **cameraHints = output sémantique du moteur, input optionnel du ProductViewer.  
> La position caméra finale reste toujours calculée côté viewer.**

| Couche | Responsabilité |
|--------|----------------|
| **Moteur Python** (`presentation_profiles.py`) | Intention de cadrage par `toolType` : azimuth, elevation, fills, targetAnchor, priority |
| **ProductViewer** (`frame-camera.ts`) | Résolution viewport : fit NDC, distance, target, orbit limits |
| **Fallback** | Si `cameraHints` absents → `viewer-config.ts` |

### 3. Defaults par outil côté Python

Les profils cutter / stamp ne sont **pas** définis uniquement dans le viewer. Le viewer conserve des fallbacks identiques pour compatibilité legacy STL.

## Alternatives envisagées

| Alternative | Verdict |
|-------------|---------|
| GLB seul, sans entité | ❌ Pas de contrat multi-surfaces |
| Caméra finale calculée par le moteur | ❌ Ignore le viewport réel |
| cameraHints uniquement dans viewer-config | ❌ Duplique la connaissance outil |
| Sidecar JSON permanent en prod | ⚠️ Pont dev OK ; prod = record DB |

## Pourquoi cette décision a été retenue

- Preview Asset = cœur PI Cutterlab : lien algorithme ↔ expérience ↔ commerce.
- Évolutif (rouleaux, moules, ribs) sans patcher le viewer par outil.
- Galerie / Boutique réutilisent bounds + hints sans parser GLB.
- Pipeline local validable sans API (fixture JSON + GLB statique).

## Conséquences positives

- Contrat TypeScript `PreviewAssetView` stable.
- `build_preview_asset()` Python produit GLB + manifest atomique.
- ProductViewer reste générique.

## Inconvénients assumés

- Double artefact par preview (GLB + JSON) en dev local.
- Légère duplication fallbacks Python / viewer-config (volontaire, documentée).
- GLB MVP plus lourd qu’avec decimation (~300 Ko / ~17k faces sur le sample cutter) — acceptable pour topologie propre.

## Géométrie preview MVP (juillet 2026)

Aligné [ADR-017 amendement](./017-preview-asset-glb-web.md) et [PREVIEW_ASSET_SPEC §2.3–2.4](../PREVIEW_ASSET_SPEC.md) :

- `build_preview_asset(..., simplify=False)` par défaut.
- Hard limit 25 000 faces côté worker.
- Le manifest `metrics.faceCount` reflète le mesh complet exporté.
- Optimisation (Draco, meshopt, decimation) = post-MVP — **ne pas modifier** sans ADR dédié.

## Peut-on revenir dessus plus tard ? (Oui / Non)

**Oui** pour le format du manifest et les champs optionnels.  
**Non** pour le principe : hints moteur, caméra finale viewer.

---

## Documents liés

- [ADR-017](./017-preview-asset-glb-web.md)
- [PREVIEW_ASSET_SPEC.md](../PREVIEW_ASSET_SPEC.md)
- `presentation_profiles.py`, `preview_asset.py`
