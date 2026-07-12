# Sprint Preview V1 — Production Mesh Workshop Integration

**Statut :** livré · validation manuelle Atelier approuvée (juillet 2026)

## Objectif

Afficher dans l’Atelier réel (`/workshop`) le GLB issu directement du mesh B3 (`summary.mesh`), sans reconstruction Hero.

## Activation du pipeline

| Environnement | Mode actif | Mécanisme |
|---------------|------------|-----------|
| **Production / CI** | `legacy` | `config.py` — défaut si `CUTTERLAB_PREVIEW_PIPELINE_MODE` absent |
| **Dev local** (`npm run dev`) | `production_mesh_static` | `apps/web/lib/workshop-python.ts` injecte `CUTTERLAB_PREVIEW_PIPELINE_MODE=production_mesh_static` quand `NODE_ENV=development` |

Override manuel possible : `CUTTERLAB_PREVIEW_PIPELINE_MODE=legacy npm run dev`

Modes coexistants :

| Mode | Usage |
|------|--------|
| `legacy` | Public actuel — rebuild Hero multi-régions |
| `single_product_mesh` | Dev compare — shader + bande verte |
| `single_source_regions` | Dev compare — régions GLB |
| `production_mesh_static` | **Sprint Preview V1** — mesh B3 fidèle, viewer statique |

## Pipeline

```text
SVG → Engineering → Manufacturing → assemble_cutter()
  → summary.mesh B3 (monobloc, nervures incluses)
  → build_production_mesh_static_preview_asset()
  → GLB nœud product unique
  → normalizeProductionMeshForWorkshop()
  → StaticProductionMesh + createStaticProductionMaterial()
  → Atelier (grille + cote + orbit, sans Hero)
```

**Hors périmètre :** `assemble_cutter()`, géométrie B3, solvers, mappings, `CutterParams`, Hero, bande verte, animation.

## Manifest

```json
{
  "previewGeometry": {
    "source": "production_mesh",
    "pipelineVersion": "production_mesh_static_v1",
    "regionStrategy": "none",
    "faceCount": 8378,
    "reconstructed": false,
    "decimated": false
  },
  "workshopPreview": {
    "rotateY180": true,
    "rotateZ180": false,
    "productionMeshStatic": true
  }
}
```

## Viewer Atelier

### Détection pipeline

- `isProductionMeshStaticPipeline()` — manifest ou flag `workshopPreview.productionMeshStatic`
- Désactive Hero, contour animé, shader single-product, bande verte

### Mesh

- `normalizeProductionMeshForWorkshop()` — Z-up mm → Y-up viewer, échelle métrique conservée
- Topologie préservée : pas de `mergeVertices`, split, clip ni rebuild des nervures
- Nœud Three.js : `ProductModelProductionProduct`

### Matériau statique

- `createStaticProductionMaterial()` — PLA Atelier avec **`DoubleSide`**
- **Justification :** après `rotateX(-π/2)` et `computeVertexNormals()`, les faces internes fines des nervures horizontales peuvent être cullées en `FrontSide`. `DoubleSide` est un correctif **viewer uniquement**, temporaire, sans modification géométrique.
- Le matériau legacy Hero (`createHeroProductMaterial`) et le shader Hero ne sont pas modifiés.

### Grille et cote (indépendantes du Hero)

- `ProductModelProductionProduct` reconnu par `findCuttingEdgeMesh()` / `computeAtelierLayout()`
- Sans Hero : `computeAtelierRevealState(heroEnabled=false)` → plateau + grille immédiats (`gridLevel: 1`)
- `viewerUnitsPerMm` propagé via `geometry.userData` → grille 10 mm et cote partagent la même échelle

### Debug (dev only)

- Panneau « Debug mesh production » dans `PreviewViewport` (`NODE_ENV === "development"`)
- Bascule `atelier_static` / `standard_raw` — parité visuelle des nervures
- Console `[production-mesh-debug]` : face count, bbox, `unitsPerMm`, culling, étapes de normalisation
- Aucun impact sur l’UI production

## Fixtures dev

`apps/web/public/preview/dev-production/<fixture>/` — 6 motifs + 3 échelles (40/80/150 mm).

Export : `CUTTERLAB_PREVIEW_PIPELINE_MODE=production_mesh_static python scripts/export_production_validation_fixtures.py`

Comparaison : `/workshop/dev-preview-compare` — source `production_mesh_static`.

## Tests

| Suite | Fichier |
|-------|---------|
| Intégration workshop | `tests/test_production_mesh_workshop_integration.py` |
| Baseline production | `tests/test_production_preview_baseline.py` |
| B3 fabrication | `tests/test_mesh_baseline_b3.py` |
| Layout production mesh | `apps/web/features/workshop/atelier-reveal/compute-atelier-layout-production-mesh.test.ts` |
| Reveal sans Hero | `apps/web/features/workshop/atelier-reveal/compute-atelier-reveal-state.test.ts` |
| Matériau DoubleSide | `apps/web/features/product-viewer/materials/create-static-production-material.test.ts` |

## Validation manuelle (approuvée)

Dans `/workshop` : grille métrique visible, nervures B3 visibles, mesh fidèle au STL, pas de reconstruction legacy, orbit/zoom OK.

## Limites restantes

- `DoubleSide` temporaire — à réévaluer si normales/winding sont corrigés côté export GLB
- `production_mesh_static` non activé en production publique (reste `legacy`)
- Hero, bande verte et animation hors scope de ce sprint
- Warnings numériques faces colinéaires (Manifold) — acceptés, non bloquants fabrication

## Références

- [PRODUCTION-PREVIEW-BASELINE.md](./PRODUCTION-PREVIEW-BASELINE.md)
- [MESH-BASELINE-B3.md](./MESH-BASELINE-B3.md)
