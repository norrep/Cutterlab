# Preview — Architecture officielle V2.2

> **Statut :** base stable dev · Product Presentation Arc  
> **Dernière révision :** juillet 2026

## Principe directeur

```text
Le mesh de production est la vérité.
Le Hero met en scène un objet déjà fabriqué — il ne simule pas la fabrication.
```

---

## Schéma pipeline

```mermaid
flowchart TD
  A[SVG / contour détecté] --> B[Engineering]
  B --> C[Manufacturing]
  C --> D["assemble_cutter()"]
  D --> E["summary.mesh B3"]
  E --> F["STL (fabrication / fixtures)"]
  E --> G["build_production_mesh_static_preview_asset()"]
  G --> H["model.glb — nœud product unique"]
  H --> I["ProductViewer / HeroRenderer"]
  I --> J["normalizeProductionMeshForWorkshop()"]
  J --> K["StaticProductionMesh"]
  K --> L["createStaticProductionMaterial()"]
  L --> M{"Hero activé ?"}
  M -->|Non — défaut| N[Orbit statique]
  M -->|Oui — dev panel| O[Product Presentation Arc]
  O --> P[Orbit handoff]
```

---

## Chemin de rendu unique (Atelier dev)

Quand `isProductionMeshStaticPipeline(preview) === true` :

1. **Une seule géométrie** — `ProductModelProductionProduct` (GLB `product`)
2. **Un seul matériau** — `createStaticProductionMaterial()` (+ `uFunctionalBandMix` shader)
3. **Un seul mode animation** — `animationMode: "production_static"`
4. **Pas de branches actives** — `CuttingEdgeMesh`, `RegionMesh`, `StlMesh`, `splitCuttingZoneGeometries` contournés

### Routage (`ProductViewer.tsx`)

```typescript
animationMode = isProductionMeshStaticPipeline(preview)
  ? "production_static"
  : isSingleProductShaderPipeline(preview)
    ? "single_product"   // dev compare uniquement
    : "multi_region";    // legacy production
```

### Gates

| Gate | Fichier | Condition |
|------|---------|-----------|
| Pipeline Python | `workshop_import_service.py` | `pipeline_mode == "production_mesh_static"` |
| Pipeline TS | `preview-asset-context.tsx` | `isProductionMeshStaticPipeline()` |
| Hero dev | `PreviewViewport.tsx` | `resolveHeroEnabledForRevealTest()` + panel dev |
| Matériau | `ProductModel.tsx` | branche `productionMeshStatic` |

---

## Hero V2.2 — Product Presentation Arc

### Variables pilotées (3)

| Variable | Source | Courbe |
|----------|--------|--------|
| `positionY` | `computePresentationArcLiftY()` | `easeOutQuint` montée · `easeInOutSine` retour |
| `rotation` | `computePresentationHeroRotation()` | Interpolation linéaire `final ↔ presentation` |
| `functionalBand` | `uFunctionalBandMix` uniform | `easeOutQuint` pendant `presentation_arc` |

### Phases

| Phase | Label | ms |
|-------|-------|-----|
| Contour | `drawing` | 0–550 |
| Jump cut | `pre_cut` → cut | 620 |
| Arc présentation | `presentation_arc` | 620–1180 |
| Hold packshot | `hold` | 1180–1380 |
| Retour | `return_arc` | 1380–2180 |
| Orbit | `landed` | 2180 |

### Supprimé (V2.2 vs héritage)

- Micro-flottement / oscillation / vibration
- Squash/stretch jump cut
- `liftZ` secondaire
- Recalcul caméra (`computeCameraFacingHeroRotation`)
- Courbes organiques multiples
- Phases `levitation` / `suspend` / `rise`

---

## Code legacy (conservé, non utilisé en production_mesh_static)

| Chemin | Statut | Suppression |
|--------|--------|-------------|
| `multi_region` Hero | Prod `legacy` | Après bascule prod |
| `single_product` | Dev compare | Après retrait page compare |
| `single_source_regions` | Dev scripts | Phase B |
| `createHeroProductMaterial` discard | Dev `hero_current` | Avec legacy |
| `create-cutting-zone-material` | Legacy GLB | Avec legacy |
| `hero-moment-rib-grow.ts` | Multi-région | Avec legacy |

---

## Fichiers source de vérité

```
apps/web/features/
  product-viewer/
    model/ProductModel.tsx          # branche production static
    materials/create-static-production-material.ts
    state/preview-asset-context.ts
  workshop/
    PreviewViewport.tsx             # Atelier entry
    hero-moment/
      production-static-levitation-config.ts
      compute-production-static-motion-curves.ts
      compute-production-static-levitation-state.ts
      compute-presentation-hero-rotation.ts
      HeroMomentRig.tsx
  rendering/hero-renderer/            # éclairage / post (partagé)

core/
  workshop_import_service.py
preview_asset.py
cutter_engine.py
```

---

## Références sprint

- V1 intégration : [PRODUCTION-MESH-WORKSHOP-INTEGRATION.md](./PRODUCTION-MESH-WORKSHOP-INTEGRATION.md)
- V2.2 arc : [tmp/PREVIEW-V2.2-PRODUCT-PRESENTATION-ARC.md](../../tmp/PREVIEW-V2.2-PRODUCT-PRESENTATION-ARC.md)
- Checklist stable : [PREVIEW-STABLE-CHECKLIST.md](./PREVIEW-STABLE-CHECKLIST.md)
