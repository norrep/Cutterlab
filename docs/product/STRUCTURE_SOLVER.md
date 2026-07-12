# Structure Solver — Sprint 6.5.2 P0

Documentation de l'état initial. Toutes les règles sont des **hypothèses** à valider via impressions réelles et Field Notes.

## Question

> Comment obtenir un cutter suffisamment rigide, avec le minimum de matière supplémentaire ?

Le Structure Solver **n'exprime qu'un besoin symbolique**. Il ne génère jamais de nervures, barres, congés ou chanfreins. La traduction géométrique appartient à **Manufacturing Intelligence**.

## Architecture

```
EngineeringContext + BladeSolverDecision
        ↓
build_structure_inputs()     [structure_context.py — seuils & projection]
        ↓
solve_structure()            [structure_solver.py — règles MVP]
        ↓
StructureDecision            [structure_models.py — profils symboliques]
        ↓
(futur) Manufacturing Intelligence — mapping physique versionné
```

| Fichier | Rôle |
|---------|------|
| `structure_models.py` | `StructureDecision`, `StructureStrategy`, `ReinforcementOrientation`, `EvidenceLevel` |
| `structure_context.py` | Seuils provisoires, `StructureSolverInputs`, `build_structure_inputs()` |
| `structure_solver.py` | `solve_structure()` — cascade du moins au plus intrusif |

Profils réutilisés depuis `core/manufacturing_profiles/` : `ReinforcementProfile`, `HandleProfile`.

## Philosophie — cascade du moins intrusif

1. **Rien faire** — `Strategy.NONE` + `ReinforcementProfile.NONE`
2. **Transition lame ↔ poignée** — `Strategy.HANDLE_ONLY`
3. **Renforcer la poignée** — `HandleProfile` adapté
4. **Traverse unique** — `Strategy.SINGLE_RIB`
5. **Traverses multiples** — `Strategy.MULTI_RIB`
6. **Réseau complet** — `Strategy.GRID` (dernier recours)

Le solver ne saute jamais directement au palier le plus lourd.

## Règles MVP (hypothèses)

| Règle | EvidenceLevel | Seuil / condition | Décision |
|-------|---------------|-------------------|----------|
| R-006 | HYPOTHESIS | `max_dimension_mm < 80` et faible complexité | Aucun renfort |
| R-006 | HYPOTHESIS | `max_dimension_mm ≥ 80` | Évaluation structurelle |
| R-008 | HYPOTHESIS | Lame renforcée + format < 100 mm | `HANDLE_ONLY` + LIGHT |
| R-008 | HYPOTHESIS | `large_cutter` (≥ 100 mm) + < 130 mm | LIGHT + `SINGLE_RIB` |
| R-008 | HYPOTHESIS | `max_dimension_mm ≥ 130` | STANDARD + `MULTI_RIB` |
| R-007 | HYPOTHESIS | Associée aux paliers avec traverses | Densité symbolique |
| R-009 | HYPOTHESIS | Complexité élevée | +1 palier de renfort |
| R-009 | HYPOTHESIS | ≥ 150 mm + densité ≥ 0,85 | GRID + HEAVY |

Seuils définis dans `structure_context.py` — **provisoires**.

## Sortie `StructureDecision`

Champs symboliques uniquement — aucun mm, aucune géométrie :

- `reinforcement_profile` — `ReinforcementProfile`
- `handle_profile` — `HandleProfile`
- `orientation` — `ReinforcementOrientation`
- `strategy` — `StructureStrategy`
- `rule_refs` — références Handbook (R-006…R-009)
- `reasons` — justification interne (français)
- `confidence` — `ConfidenceLevel`
- `rule_evidence` — niveau de preuve par règle (`EvidenceLevel.HYPOTHESIS`)

## Tests

`tests/test_structure_solver.py` — cohérence du moteur, pas justesse physique.

## TODO — futures versions (Field Notes)

- [ ] Calibrer `STRUCTURE_NONE_MAX_MM` / `STRUCTURE_VERY_LARGE_MIN_MM` empiriquement
- [ ] Lier `estimated_stiffness` à un palier structurel validé
- [ ] Intégrer `robustness_override` utilisateur
- [ ] Détection goulets R-009 (géométrie filaire) via DIE
- [ ] Mapping Manufacturing Intelligence (`resolve_structure_physical`)
- [ ] Intégration pipeline Atelier (sprint dédié post-validation)
- [ ] Règles combinées taille × matière (gap R-008 connu)
- [ ] Promouvoir règles de HYPOTHESIS → CONFIRMED via Field Notes

## Hors périmètre Sprint 6.5.2

- Intégration Workshop / génération GLB
- Valeurs mm (nervures, espacements, parois)
- Analyse géométrique Three.js

---

## Intégration Atelier (Sprint 6.5.2 bis)

Pipeline cutter :

```
Material Intelligence → Blade Solver → Structure Solver → CutterParams → générateur
```

| Module | Rôle |
|--------|------|
| `structure_bridge.py` | `integrate_structure_solver_from_material()` — applique le mapping, fallback explicite |
| `structure_mapping.py` | `resolve_structure_physical()` — profils → `rim_*`, `rib_*`, `main_ribs_max` |
| `cutter_engine.py` | `main_ribs_max`, `rib_orientation_mode` — exécution géométrique |
| `workshop_import_service.py` | Chaîne Blade + Structure, manifest `engineeringIntelligence.structure` |

Manifest structure :

```json
{
  "structure": {
    "reinforcementProfile": "light",
    "strategy": "single_rib",
    "orientation": "horizontal",
    "source": "engineering",
    "fallbackUsed": false,
    "physical": { "source": "structure_profile_v1" }
  }
}
```

Fallback : `source: "legacy_fallback"`, `fallbackUsed: true`, `warning` explicite.

---

## Synchronisation Companion (Sprint 6.5.2 ter)

Source de vérité unique :

```
resolve_cutter_engineering()   [cutter_engineering_resolver.py]
        ↓
Preview (CutterParams + manifest engineeringIntelligence)
Companion API (companionMessages via companion_structure_decision)
```

| Chemin | Entrée | Structure |
|--------|--------|-----------|
| Preview Atelier | `size_spec` depuis SVG + `fine_details=true` | `engineeringIntelligence.structure` |
| Companion API | `width_mm` (+ dimensions optionnelles CLI) + `fine_details=true` | `companionMessages` |
| Manifest preview | même résolution que Preview | `companionMessages` + `engineeringIntelligence` |

Règles Companion :

- `Strategy.NONE` → aucun message de renfort
- `fallbackUsed: true` → aucun message Engineering structure (warning manifest uniquement)
- Jamais d'exposition de `strategy`, `reinforcementProfile`, `ruleRefs` ni mm dans les messages utilisateur

Validation visuelle paliers (motif `test-star`, argile) :

- Script : `scripts/validate_structure_visual.py`
- Rapport : [structure-validation/index.html](./structure-validation/index.html)
- Tailles : 40 / 90 / 120 / 150 / 220 mm — previews SVG + `report.json`

Tests : `tests/test_companion_structure_sync.py`

---

## Géométrie mesh — Baseline 3 (juillet 2026)

Le Structure Solver reste **symbolique** ; la traduction physique des nervures est dans `cutter_engine.py` :

| Paramètre symbolique → physique | Source mesh B3 |
|--------------------------------|----------------|
| `main_ribs_max` | nombre de traverses |
| `rib_orientation_mode` | angle principal / perpendiculaire |
| `rim_thickness` | **section nervure** (`rib_effective_width`) |
| `rim_height` | **hauteur utile nervure** |

**Ancrage V1 (hypothèse) :** `RIB_ANCHOR_OVERLAP_MM = 1.2` — chaque extrémité pénètre la lame d'au moins 1,2 mm. Extension de construction : `rib_penetration + RIB_ANCHOR_OVERLAP_MM`.

**Assemblage :** union volumétrique stricte Baseline 2 (`wall → ribs → handle`) — pas de concaténation silencieuse.

Documentation : [MESH-BASELINE-B3.md](./MESH-BASELINE-B3.md) · Field Note [2026-07-12](../field_notes/2026-07-12_mesh-baseline-b3-rib-anchor.md)

Tests mesh : `tests/test_mesh_baseline_b2.py` (union stricte) · `tests/test_mesh_baseline_b3.py` (ancrage)
