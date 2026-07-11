# Hero Runtime Phase 2 — Single Product Mesh

> **Statut : clôturé et validé visuellement** (juin 2026)  
> **Chemin officiel** : `config.PREVIEW_PIPELINE_MODE = "single_product_mesh"`  
> Comparaison dev : `/workshop/dev-preview-compare` (3 modes)

## Architecture

```
Manufacturing → mesh fabrication
    ├── STL
    └── GLB (nœud product unique)
         ↓
       Three.js + shader (reveal + bande fonctionnelle)
```

**Règle** : la géométrie de preview est toujours le mesh de fabrication. Animations et distinctions visuelles = responsabilité du renderer.

## Animation — Révélation verticale

Séquence (~3,26 s, timings Hero Moment conservés) :

1. Contour détecté (0–550 ms)
2. Pause (550–780 ms)
3. **Révélation verticale** — `revealT` 0→1, discard shader bas → haut
4. **Couleur fonctionnelle** — `functionalColorT` sur bande lame (départ ~55 % montée)
5. Envol / rotation / chute — inchangés
6. Orbit libre

**Compromis animation** : plus d’extrusion lame / épaississement poignée / croissance nervures séparés — le volume complet apparaît ensemble.

## Pipelines preview (`PREVIEW_PIPELINE_MODE`)

| Mode | Rôle | Statut |
|------|------|--------|
| **`single_product_mesh`** | Chemin **officiel** Atelier — mesh fabrication unique | **Actif** |
| `single_source_regions` | Comparaison Phase 1 — régions + clip | Conservé temporairement |
| `legacy` | Rebuild Hero 4C | Conservé temporairement |

**Suppression prévue** de `legacy` et `single_source_regions` après **~4 semaines de stabilité** en production (condition : aucune régression fidélité/perf signalée sur l’Atelier live).

## Performances mesurées

### test-star 80 mm

| Pipeline | Prep+export | GLB | Faces |
|----------|-------------|-----|-------|
| legacy | ~155 ms | 168 Ko | 4 172 (rebuild) |
| single_source_regions | ~841 ms | 552 Ko | 8 358 + régions |
| **single_product_mesh** | **~4 ms** | **151 Ko** | **8 358** |

- `clip_cutting_edge_zone` : **supprimé** (−778 ms)
- Draw calls Hero : **1** (vs 5 legacy multi-régions)

### Validation multi-cas (`scripts/validate_single_product_mesh_phase2.py`)

| Cas | Prep+export | GLB | Fidélité |
|-----|-------------|-----|----------|
| simple (étoile 80 mm) | 4,2 ms | 151 Ko | ✅ |
| courbe (cœur 70 mm) | 9,1 ms | 369 Ko | ✅ |
| rib-visible (120 mm) | 4,4 ms | 154 Ko | ✅ |
| petit (40 mm) | 3,7 ms | 130 Ko | ✅ |
| complexe (monstera 90 mm) | 9,7 ms | 388 Ko | ✅ |

Tous : **1 nœud `product`**, bbox identique au STL, bande fonctionnelle ancrée sur la paroi sémantique (pas la poignée).

## Manifest Phase 2

```json
{
  "previewGeometry": {
    "source": "production_mesh",
    "pipelineVersion": "single_product_mesh_v2",
    "regionStrategy": "shader",
    "faceCount": 8358
  },
  "functionalBand": {
    "enabled": true,
    "heightMm": 1.0,
    "color": "#c5ef00",
    "bandTopPreviewZ": 7.0,
    "bandBottomPreviewZ": 6.0
  }
}
```

## Tests

```bash
python -m pytest tests/test_single_product_mesh_preview.py tests/test_single_mesh_source_preview.py tests/test_preview_asset_validation.py -q
python scripts/validate_single_product_mesh_phase2.py
python scripts/profile_single_product_mesh_phase2.py
```

## Fichiers clés

| Zone | Fichier |
|------|---------|
| Flag | `config.py` — `PREVIEW_PIPELINE_MODE` |
| Export | `preview_asset.py` — `build_single_product_mesh_regions`, `build_preview_asset_from_product` |
| Atelier | `core/workshop_import_service.py` |
| Shader | `create-hero-product-material.ts` |
| Animation | `HeroMomentRig.tsx`, `compute-hero-moment-state.ts` |
| Compare dev | `PreviewSourceComparePage.tsx` |

## Références

- [PREVIEW_ASSET_SPEC.md](../../PREVIEW_ASSET_SPEC.md) §1bis Phase 2
- [phase-2-validation.json](./phase-2-validation.json)
- [phase-2-report.json](./phase-2-report.json)
