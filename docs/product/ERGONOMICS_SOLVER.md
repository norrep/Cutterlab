# Ergonomics Solver — Sprint 6.5.3 P0

Documentation de l'état initial. Toutes les règles sont des **hypothèses** à valider via impressions réelles et Field Notes.

## Question

> Quelle stratégie de prise en main permet d'utiliser cet outil confortablement et sans douleur inutile ?

L'Ergonomics Solver **n'exprime qu'une stratégie symbolique**. Il ne génère jamais de poignée, rayon, chanfrein ni géométrie. La traduction physique appartient à **Manufacturing Intelligence** (sprint futur).

## Séparation avec Structure Solver

| Solver | Question | Sortie |
|--------|----------|--------|
| **Structure** | Rigidité minimale | Nervures, parois, renforts |
| **Ergonomics** | Confort de prise | Geste, poignée symbolique, pression, arêtes |

Le Structure Solver décide **avant** l'Ergonomics Solver. L'ergonomie **consomme** `StructureDecision` mais ne la modifie pas.

## Architecture

```
EngineeringContext + BladeSolverDecision + StructureDecision
        ↓
build_ergonomics_inputs()     [ergonomics_context.py — seuils & projection]
        ↓
solve_ergonomics()            [ergonomics_solver.py — règles MVP]
        ↓
ErgonomicsDecision            [ergonomics_models.py — profils symboliques]
        ↓
(futur) Manufacturing Intelligence — mapping physique versionné
```

| Fichier | Rôle |
|---------|------|
| `ergonomics_models.py` | `ErgonomicsDecision`, `GripIntent`, enums confort |
| `ergonomics_context.py` | Seuils provisoires, `ErgonomicsSolverInputs`, `build_ergonomics_inputs()` |
| `ergonomics_solver.py` | `solve_ergonomics()` — cascade du plus simple au plus intrusif |

Réutilise `HandleProfile` depuis `core/manufacturing_profiles/` — pas de second enum concurrent.

## Philosophie — cascade du plus simple

1. Une poignée minimale suffit-elle ?
2. Faut-il élargir la zone d'appui ?
3. Faut-il adoucir les arêtes supérieures ?
4. Faut-il renforcer la prise en main ?
5. Faut-il répartir la pression sur la paume ?
6. Le format impose-t-il un usage à deux mains ?

Ne pas surdimensionner les petites pièces.

## Geste utilisateur — `GripIntent`

| Geste | Hypothèse de taille | Interprétation |
|-------|---------------------|----------------|
| `PINCH` | < 35 mm | Très petit outil — deux doigts |
| `FINGERTIPS` | 35–70 mm | Petit outil — multi-doigts |
| `HAND` | 70–120 mm | Prise classique d'une main |
| `PALM` | 120–180 mm | Pression répartie sur la paume |
| `TWO_HANDS` | ≥ 180 mm (ratio modéré) | Très grand outil ou pression importante |

Forme très allongée (`aspect_ratio ≥ 1,75`) : `PALM` plutôt que `TWO_HANDS` — hypothèse provisoire.

## Sortie `ErgonomicsDecision`

Champs symboliques uniquement :

- `grip_intent` — `GripIntent`
- `handle_profile` — `HandleProfile` (réutilisé)
- `pressure_distribution` — `PressureDistribution`
- `edge_comfort` — `EdgeComfort`
- `cleaning_profile` — `CleaningProfile`
- `visibility_priority` — `VisibilityPriority`
- `rule_refs` — R-010 → R-015
- `reasons` — justification interne (français)
- `confidence` — `ConfidenceLevel`
- `rule_evidence` — `EvidenceLevel.HYPOTHESIS` par défaut
- `conflicts` / `warnings` — tensions structure ↔ ergonomie (non résolues)

Aucun mm, rayon, angle, hauteur ni épaisseur.

## Règles MVP (hypothèses)

| Règle | EvidenceLevel | Domaine |
|-------|---------------|---------|
| R-010 | HYPOTHESIS | Handle comfort |
| R-011 | HYPOTHESIS | Handle width scaling |
| R-012 | HYPOTHESIS | Handle visibility |
| R-013 | HYPOTHESIS | Finger pressure |
| R-014 | HYPOTHESIS | Upper chamfer |
| R-015 | HYPOTHESIS | Lower chamfer |

Seuils centralisés dans `ergonomics_context.py` — **provisoires**.

## Matières

| MaterialIntent | Tendance ergonomique |
|----------------|----------------------|
| Argile | Confort, pression répartie, arêtes adoucies |
| Pâte alimentaire | Prise confortable, nettoyage facilité |
| Pâte créative | Confort enfant, arêtes max, poignée kid_safe |
| Argile polymère | Poignée compacte, visibilité prioritaire |

## Coordination Structure Solver

- `GRID` → pas de poignée massive supplémentaire ; warning zone de prise réduite
- Poignée structurelle existante → base ergonomique
- Traverses → **pas** des zones de prise (warning)
- Conflits documentés, **pas** de boucle d'optimisation

## Tests

`tests/test_ergonomics_solver.py` — cohérence architecturale, pas vérité ergonomique physique.

## Mapping physique (Sprint 6.5.3 bis) ✅

`resolve_ergonomics_physical()` — [ERGONOMICS_PHYSICAL_MAPPING.md](./ERGONOMICS_PHYSICAL_MAPPING.md)

Tables versionnées : `ergonomics_profiles_v1.py` · mapping : `ergonomics_mapping.py`

## TODO — futures versions (Field Notes)

- [ ] Calibrer les seuils `ERGONOMICS_*_MM` empiriquement
- [x] Mapping Manufacturing Intelligence (`resolve_ergonomics_physical`) — V1 hypothèses
- [ ] Intégration pipeline Atelier (sprint dédié post-validation)
- [ ] Companion — messages bénéfices ergonomiques
- [ ] Résolution des conflits structure ↔ ergonomie (Resolution Loop)
- [ ] Promouvoir règles de HYPOTHESIS → CONFIRMED via Field Notes

## Hors périmètre Sprint 6.5.3 P0

- Intégration Workshop / preview / Companion
- Génération de poignée ou modification `CutterParams`
- Mapping physique mm
- Réglages utilisateur
- Modification des règles Blade ou Structure
- Boucle de résolution Engineering
