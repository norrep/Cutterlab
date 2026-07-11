# Hero Runtime Phase 2 — Single Product Mesh

> **Statut** : implémenté, **non validé visuellement** — régressions constatées en Atelier (juin 2026)  
> **Chemin public** : `config.PREVIEW_PIPELINE_MODE = "legacy"` (stable)  
> **Chemin dev** : `single_product_mesh` — `/workshop/dev-preview-compare` uniquement  
> **Diagnostic** : [REGRESSION-DIAGNOSIS.md](./REGRESSION-DIAGNOSIS.md)

## Architecture

```
Manufacturing → mesh fabrication
    ├── STL
    └── GLB (nœud product unique)
         ↓
       Three.js + shader (reveal + bande fonctionnelle)
```

**Règle** : la géométrie de preview est toujours le mesh de fabrication. Animations et distinctions visuelles = responsabilité du renderer.

## Animation — Révélation verticale (provisoire)

Séquence (~3,26 s, timings Hero Moment conservés) :

1. Contour détecté (0–550 ms)
2. Pause (550–780 ms)
3. **Révélation verticale** — `revealT` 0→1, discard shader bas → haut
4. **Couleur fonctionnelle** — `functionalColorT` sur bande lame (départ ~55 % montée)
5. Envol / rotation / chute — inchangés
6. Orbit libre

**État** : animation **non validée** — régression visuelle signalée. Voir [REGRESSION-DIAGNOSIS.md](./REGRESSION-DIAGNOSIS.md) §C pour alternatives recommandées.

## Pipelines preview (`PREVIEW_PIPELINE_MODE`)

| Mode | Rôle | Statut |
|------|------|--------|
| **`legacy`** | Chemin **public** Atelier — rebuild Hero 4C | **Actif (défaut)** |
| `single_source_regions` | Comparaison Phase 1 — régions + clip | Dev / comparaison |
| **`single_product_mesh`** | Mesh fabrication unique + shader | **Dev-only** — validation visuelle pending |

## Performances mesurées (géométrie / export)

### test-star 80 mm

| Pipeline | Prep+export | GLB | Faces |
|----------|-------------|-----|-------|
| legacy | ~155 ms | 168 Ko | 4 172 (rebuild) |
| single_source_regions | ~841 ms | 552 Ko | 8 358 + régions |
| **single_product_mesh** | **~4 ms** | **151 Ko** | **8 358** |

- `clip_cutting_edge_zone` : **supprimé** dans single_product (−778 ms)
- Draw calls Hero : **1** (vs 5 legacy multi-régions)

### Validation géométrique multi-cas (`scripts/validate_single_product_mesh_phase2.py`)

| Cas | Prep+export | GLB | Fidélité bbox |
|-----|-------------|-----|---------------|
| simple (étoile 80 mm) | 4,2 ms | 151 Ko | ✅ automatisé |
| courbe (cœur 70 mm) | 9,1 ms | 369 Ko | ✅ automatisé |
| rib-visible (120 mm) | 4,4 ms | 154 Ko | ✅ automatisé |
| petit (40 mm) | 3,7 ms | 130 Ko | ✅ automatisé |
| complexe (monstera 90 mm) | 9,7 ms | 388 Ko | ✅ automatisé |

**Non validé** : rendu bande verte, contour, animation, mesh perçu intact — voir checklist manuelle sur `/workshop/dev-preview-compare`.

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
  },
  "manualVisualValidation": {
    "status": "pending",
    "validatedBy": null,
    "validatedAt": null,
    "notes": []
  }
}
```

## Types de validation

| Type | Qui | Statut Phase 2 |
|------|-----|----------------|
| Géométrique automatisée | pytest / scripts | ✅ |
| Contrat transform (bande Z → Y viewer) | pytest | ✅ partiel |
| Visuelle manuelle Atelier | humain | ⏳ pending |
| UX manuelle Hero / orbit | humain | ⏳ pending |

## Tests

```bash
python -m pytest tests/test_single_product_mesh_preview.py tests/test_single_mesh_source_preview.py tests/test_preview_asset_validation.py -q
python scripts/validate_single_product_mesh_phase2.py
python scripts/profile_single_product_mesh_phase2.py
```

Les tests **ne remplacent pas** le contrôle visuel Atelier.

## Fichiers clés

| Zone | Fichier |
|------|---------|
| Flag | `config.py` — `PREVIEW_PIPELINE_MODE` |
| Export | `preview_asset.py` — `build_single_product_mesh_regions`, `build_preview_asset_from_product` |
| Atelier | `core/workshop_import_service.py` |
| Shader | `create-hero-product-material.ts` |
| Animation | `HeroMomentRig.tsx`, `compute-hero-moment-state.ts` |
| Compare dev | `PreviewSourceComparePage.tsx` |
| Diagnostic | `REGRESSION-DIAGNOSIS.md` |

## Références

- [PREVIEW_ASSET_SPEC.md](../../PREVIEW_ASSET_SPEC.md) §1bis Phase 2
- [phase-2-validation.json](./phase-2-validation.json)
- [phase-2-report.json](./phase-2-report.json)
- [REGRESSION-DIAGNOSIS.md](./REGRESSION-DIAGNOSIS.md)
