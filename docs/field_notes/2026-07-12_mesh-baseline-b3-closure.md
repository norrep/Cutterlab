# Field Note — Clôture Baseline B3 mesh

**Date :** 2026-07-12  
**Statut :** clôturé  
**Baseline :** B3 — nervures ancrées

## Décision

Les **19 faces colinéaires** issues du moteur booléen Manifold sont acceptées comme **warning numérique**. Elles ne constituent pas un défaut de fabrication à ce stade.

**Interdit :**
- retriangulation des seams ;
- suppression aveugle de ces faces.

## Validation slicers

Fichier : mesh final test-star 80 mm (`final_production.stl`)

| Slicer | Résultat |
|--------|----------|
| Bambu Studio | OK |
| OrcaSlicer | OK |

Contrôles : ouverture centrale, pas de surfaces parasites, nervures continues, jonctions cohérentes, un shell, volume/périmètres cohérents.

## Origine des slivers

1. **Première apparition :** union `wall + rib_0` — 12 triangles colinéaires dans Manifold natif.
2. **Adaptateur Trimesh :** Δ=0 à chaque union — pas d'introduction.
3. **float32 :** 0 face devenue nulle uniquement par quantification sur le mesh final.
4. **Cleanup post-union :** 22 → 19 (réduit, n'introduit pas).
5. **Rôle :** slivers redondants géométriquement, topologiquement actifs sur les seams — suppression ouvre 42–50 boundary edges.

## Modèle de validation

`manufacturingValidation.status` bloque uniquement sur défaut réel (non-manifold, boundary, composant parasite, etc.).  
`numericalQuality.status = warning` pour `zeroAreaFaces > 0` avec `source: manifold_boolean_seams`.

`slicerReady` = fabrication approuvée (rétrocompat) — **pas** bloqué par zeroAreaFaces seul.

## Scripts de diagnostic réutilisables

- `scripts/audit_manifold_trimesh_origin.py`
- `scripts/audit_degenerate_faces_pipeline.py`

Rapports dans `tmp/` — non versionnés.

## Suite

- Production Preview Baseline : [PRODUCTION-PREVIEW-BASELINE.md](../product/PRODUCTION-PREVIEW-BASELINE.md)
- Baseline B4+ : overlap poignée 0, confort — planifié
