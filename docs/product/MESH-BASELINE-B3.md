# Mesh Baseline 3 — Nervures ancrées

**Statut :** clôturé — fabrication approuvée (juillet 2026) · impression physique en attente

## Objectif

Nervures traversant la cavité, ancrées dans les deux parois de lame, section et hauteur alignées sur la poignée — sans modifier l'assemblage B2 ni la poignée legacy.

## Paramètres retenus (V1)

| Paramètre | Valeur | Rôle |
|-----------|--------|------|
| `rib_effective_width` | `rim_thickness` | Section = poignée |
| `rib_height_bounds` | `z_top = rim_z_start + rim_height` | Hauteur utile poignée |
| `z_bottom` | `rim_z_start - HANDLE_Z_OVERLAP_MM` | Chevauchement Z **uniquement** pour union avec paroi |
| `RIB_ANCHOR_OVERLAP_MM` | **1.2 mm** | Ancrage minimal par extrémité (hypothèse V1) |
| `_rib_anchor_overlap()` | `rib_penetration + RIB_ANCHOR_OVERLAP_MM` | Extension de construction le long de la portée |
| `HANDLE_Z_OVERLAP_MM` | 0.3 mm | Inchangé — poignée legacy |

## Géométrie

```
corde cavité (rib_span_through_blade)
  → extension _rib_anchor_overlap aux deux bouts
  → buffer demi-largeur = rim_thickness / 2
  → clip rib_span_allowed_zone + rib_clip_envelope
  → extrusion z_bottom → z_top
```

## Assemblage (Baseline 2 — inchangé)

```
shell = union(wall, rib[0], rib[1], …)   # séquentiel, engine=manifold
final = union(shell, handle)
```

Aucun fallback `concatenate` sur les booléens wall / nervures / poignée.

## Validation fabrication vs qualité numérique

Deux statuts **distincts** — ne pas bloquer la fabrication sur les seules faces colinéaires :

```json
{
  "manufacturingValidation": {
    "status": "approved",
    "bambuSlicingOk": true,
    "secondSlicerOk": true,
    "watertight": true,
    "nonManifoldEdges": 0,
    "boundaryEdges": 0,
    "componentCount": 1
  },
  "numericalQuality": {
    "status": "warning",
    "zeroAreaFaces": 19,
    "source": "manifold_boolean_seams",
    "impact": "none_observed_in_slicers"
  }
}
```

### Slicers validés (test-star, 80 mm)

| Slicer | Fichier | Résultat |
|--------|---------|----------|
| Bambu Studio | `final_production.stl` | OK |
| OrcaSlicer | `final_production.stl` | OK |

Contrôles : ouverture centrale, couches sans parasites, nervures continues, jonctions cohérentes, un shell utile, volume et périmètres cohérents.

### Triangles colinéaires acceptés (19 faces)

**Origine :** moteur booléen **Manifold natif**, dès `wall + rib_0` (12), puis +2 à `rib_1`, +8 à `shell + handle` → 22 avant cleanup → **19** après `clean_boolean_union_mesh`.

**Non issus de :** adaptateur Trimesh (Δ=0), quantification float32 finale (`becameZeroOnlyInFloat32=0`), extrusion seule.

| Seam | Nombre | Rôle |
|------|--------|------|
| `base_z0` | 11 | Slivers verticaux de seam lame/nervure — redondants géométriquement |
| `top_cap` | 6 | Slivers de cap nervure |
| jonction z≈5.3 mm | 2 | Slivers de jonction nervure/paroi |

**Rôle topologique :** faces redondantes mais **connectées** au corps principal ; suppression aveugle ouvre 42–50 arêtes frontière.

**Décision :** accepter comme **warning numérique** — pas de retriangulation des seams, pas de suppression aveugle.

**Risques des correctifs :**
- Adaptateur Trimesh seul : masque un artefact réel du booléen, gain nul (Δ=0).
- Réparation seams : risque élevé sur mesh watertight actuellement stable.

Audit : `scripts/audit_manifold_trimesh_origin.py` · rapport local `tmp/manifold-trimesh-audit/` (non versionné).

## Artefacts

| Artefact | Chemin |
|----------|--------|
| Export 7 cas | `scripts/export_mesh_baseline_b3.py` → `tmp/mesh-baseline-b3/` |
| Rapport ancrage | `rib-anchor-report.json` |
| Tests | `tests/test_mesh_baseline_b3.py` |
| Validation externe | `core/mesh_external_validation.py` |
| Cleanup post-union | `core/mesh_union_cleanup.py` |
| Field Note ancrage | [2026-07-12_mesh-baseline-b3-rib-anchor.md](../field_notes/2026-07-12_mesh-baseline-b3-rib-anchor.md) |
| Field Note clôture | [2026-07-12_mesh-baseline-b3-closure.md](../field_notes/2026-07-12_mesh-baseline-b3-closure.md) |

### Cas exportés

`star-80` · `star-120` · `heart-70` · `elongated-90` · `concave-80` · `star-80-one-rib` · `star-80-two-ribs`

## Hors périmètre (baselines suivantes)

- Chanfreins poignée
- Loft poignée
- Transition ergonomique lame–poignée
- `HANDLE_Z_OVERLAP_MM = 0`
- Preview `single_product_mesh` public

## Chronologie baselines mesh

| Baseline | Contenu | Statut |
|----------|---------|--------|
| B1 | `3cc70d4` — concat nervures | ✅ Bambu |
| B2 | Union stricte wall → ribs → handle | ✅ Bambu |
| **B3** | Nervures ancrées section/hauteur poignée | ✅ Bambu + OrcaSlicer |
| B4+ | Overlap poignée 0, confort, etc. | Planifié |

→ Détail restauration : [MESH-BASELINE-RESTORATION.md](./single-mesh-source-validation/MESH-BASELINE-RESTORATION.md)  
→ Preview production : [PRODUCTION-PREVIEW-BASELINE.md](./PRODUCTION-PREVIEW-BASELINE.md)  
→ Intégration Atelier : [PRODUCTION-MESH-WORKSHOP-INTEGRATION.md](./PRODUCTION-MESH-WORKSHOP-INTEGRATION.md)
