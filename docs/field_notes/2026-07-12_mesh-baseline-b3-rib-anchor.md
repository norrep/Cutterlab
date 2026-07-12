# Atelier Note — Ancrage nervures 1,2 mm (Baseline 3)

## Métadonnées

| Champ | Valeur |
|-------|--------|
| **Date** | 2026-07-12 |
| **Commande** | `mesh-baseline-b3` — validation slicer interne |
| **Version moteur** | Baseline 3 — union stricte B2 + nervures ancrées |
| **Version Handbook** | 1.1 |
| **Matière** | — *(validation fichier STL uniquement)* |
| **Type d'outil** | cutter |
| **Dimensions** | étoile 70–120 mm, cœur 70 mm, formes test |

### ProductionRecipe

Validation **Bambu Studio** sur `tmp/mesh-baseline-b3/final.stl` et 7 cas exportés — pas encore d'impression argile physique.

| Check | Attendu | Observé | OK |
|-------|---------|---------|:--:|
| Renforts visibles sur toute la portée | oui | oui | ☑ |
| Ancrage aux deux extrémités | oui | oui | ☑ |
| 0 face parasite | oui | oui | ☑ |
| 0 débord extérieur | oui | oui | ☑ |
| Ouverture centrale + slicing cohérent | oui | oui | ☑ |

**Résultat utilisateur :** validation slicer manuelle — pas de retour terrain argile à ce stade.

---

## Observations

### Ce qui fonctionne

- `RIB_ANCHOR_OVERLAP_MM = 1.2` produit un ancrage mesuré ≥ 1,2 mm aux deux extrémités sur les 7 cas STL automatisés.
- Section nervure = `rim_thickness` (5 mm preset Renforcée) — continuité visuelle avec la poignée dans Bambu.
- Hauteur utile = `rim_height` — les renforts ne descendent pas dans la zone de coupe.
- Chevauchement Z `HANDLE_Z_OVERLAP_MM = 0.3` — uniquement pour fusion booléenne avec la paroi.

### Ce qui surprend

- Les arêtes frontière Trimesh (~32) incluent l'ouverture annulaire — ne pas les confondre avec des défauts slicer.

### Ce qui pose problème

- Aucun sur cette passe slicer.

---

## Analyse

### Quelle règle semble concernée

| RuleRef | Lien supposé |
|---------|--------------|
| R-007 | Densité / ancrage des renforts |
| R-008 | Renforts sur grands formats |

### Autres hypothèses possibles

- 1,2 mm suffisant en slicer mais insuffisant en flexion réelle argile — à confirmer par impression.

---

## Impact

| Couche | Impact potentiel |
|--------|------------------|
| **Engineering Intelligence** | Structure Solver → `main_ribs_max` inchangé |
| **Manufacturing** | `resolve_structure_physical()` mappe vers `rim_*` ; géométrie mesh B3 |
| **Benchmark** | Cas CBG nervures ancrées à ajouter après prints physiques |

---

## Décision

- [x] **Créer une hypothèse** — `RIB_ANCHOR_OVERLAP_MM = 1.2` retenu V1
- [ ] **Modifier une règle** — après ≥ 3 impressions argile conformes
- [ ] **Créer un benchmark** — cas ancrage 1,2 mm post-print

**Décision retenue :** conserver 1,2 mm comme hypothèse V1 validée slicer ; promouvoir vers CONFIRMED uniquement après impressions physiques et retours atelier.

**Responsable / échéance :** prochain lot Field Notes argile — TBD

---

## Niveau de confiance

- [ ] 🟢
- [x] 🟡 — plausible slicer ; confirmation physique nécessaire
- [ ] 🟠
- [ ] 🔵

**Justification :** Bambu Studio propre sur 7 géométries — pas encore de preuve mécanique terrain.

---

*Baseline 3 — [STRUCTURE_SOLVER.md](../product/STRUCTURE_SOLVER.md) · [MESH-BASELINE-B3.md](../product/MESH-BASELINE-B3.md)*
