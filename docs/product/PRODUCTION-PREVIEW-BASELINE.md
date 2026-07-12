# Production Preview Baseline

**Statut :** livré dev-only (juillet 2026)  
**Pipeline :** `production_preview_baseline_v1`

## Objectif

Exporter et visualiser le **même** `summary.mesh` B3 en GLB et STL, sans reconstruction métier (pas de split, clip, shader, functionalBand).

## Principe

```
generate_preview_tool()  →  summary.mesh (unique génération)
       │
       ├── production.stl   ← export_production_stl_bytes(mesh)
       ├── production.glb   ← build_production_preview_asset(mesh)
       └── parity-report.json
```

La Preview Baseline **ne dépend pas** de `PREVIEW_PIPELINE_MODE` (`legacy` / `single_product_mesh`).

## Page dev

| Route | Rôle |
|-------|------|
| `/workshop/dev-production-preview` | Viewer minimal + liens assets |

**Environnement :** `NODE_ENV=development` uniquement.

## Export

```bash
python scripts/export_production_preview_baseline.py
python scripts/export_production_preview_baseline.py fixtures/test-star.svg --width 80 --fixture-id test-star
```

### Sorties par fixture

```
apps/web/public/preview/dev-production/<fixture-id>/
  production.glb
  production.stl
  parity-report.json
  parameters.json
  manifest.preview.json
```

Copie locale (non versionnée) : `tmp/production-preview-baseline/<fixture-id>/`

## Parité attendue

| Métrique | mesh source | STL | GLB (espace impression) |
|----------|-------------|-----|-------------------------|
| Faces significatives | identiques | identiques | identiques |
| Composants STL reload | 1 | 1 | — |
| Surface / volume | identiques | identiques | identiques |
| Bbox | identiques | identiques | identiques |

Module : `core/mesh_parity.py` · export STL : `core/mesh_stl_export.py`

## Validation associée

Le rapport de parité inclut `meshSourceProof.stlFromSameMesh: true`.

La validation fabrication du mesh source suit le modèle dual de [MESH-BASELINE-B3.md](./MESH-BASELINE-B3.md) — les 19 faces colinéaires Manifold n'empêchent pas `manufacturingValidation.status = approved`.

## Tests

`tests/test_production_preview_baseline.py` — manifest, no-rebuild, parité mesh/STL/GLB, export script, indépendance pipeline mode.

## Hors périmètre

- Workshop public / Hero / Engineering
- `assemble_cutter()` modifications
- Preview `single_product_mesh` production
- Nettoyage post-reload STL (devenu inutile — weld source dans `make_watertight`)

## Références

- [MESH-BASELINE-B3.md](./MESH-BASELINE-B3.md)
- [PREVIEW_ASSET_SPEC.md](../PREVIEW_ASSET_SPEC.md)
- `preview_asset.build_production_preview_asset()`
