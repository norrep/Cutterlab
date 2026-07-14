# Preview — README officiel

Base stable V2.2. Point d'entree unique pour l'architecture Preview Atelier.

## Pipeline Atelier dev (chemin unique)

```text
summary.mesh
    ↓  assemble_cutter()
STL
    ↓  fabrication / fixtures (pas en workshop_fast live)
GLB
    ↓  build_production_mesh_static_preview_asset()
    ↓  normalizeProductionMeshForWorkshop()
Hero
    ↓  createStaticProductionMaterial() + functionalBand
    ↓  [dev] Product Presentation Arc
    ↓  OrbitControls
```

## Documentation

- [PREVIEW-ARCHITECTURE.md](./PREVIEW-ARCHITECTURE.md)
- [PREVIEW-STABLE-CHECKLIST.md](./PREVIEW-STABLE-CHECKLIST.md)
- [PRODUCTION-MESH-WORKSHOP-INTEGRATION.md](./PRODUCTION-MESH-WORKSHOP-INTEGRATION.md)

## Tests

```bash
pytest tests/test_preview_v2_hero_production_mesh.py -q
cd apps/web && npx tsx features/workshop/hero-moment/compute-production-static-levitation-state.test.ts
```
