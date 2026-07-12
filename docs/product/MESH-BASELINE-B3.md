# Mesh Baseline 3 — Nervures ancrées

**Statut :** validé slicer (Bambu Studio, juillet 2026) · impression physique en attente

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
shell = union(wall, rib[0], rib[1], …)   # séquentiel
final = union(shell, handle)
```

Aucun fallback `concatenate` sur les booléens wall / nervures / poignée.

## Validation

| Artefact | Chemin |
|----------|--------|
| Export 7 cas | `scripts/export_mesh_baseline_b3.py` → `tmp/mesh-baseline-b3/` |
| Rapport ancrage | `rib-anchor-report.json` |
| Tests | `tests/test_mesh_baseline_b3.py` |
| Field Note | [2026-07-12_mesh-baseline-b3-rib-anchor.md](../field_notes/2026-07-12_mesh-baseline-b3-rib-anchor.md) |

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
| **B3** | Nervures ancrées section/hauteur poignée | ✅ Bambu slicer |
| B4+ | Overlap poignée 0, confort, etc. | Planifié |

→ Détail restauration : [MESH-BASELINE-RESTORATION.md](./single-mesh-source-validation/MESH-BASELINE-RESTORATION.md)
