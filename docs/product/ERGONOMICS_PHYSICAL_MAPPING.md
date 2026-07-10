# Ergonomics Physical Mapping — Sprint 6.5.3 bis

Documentation du mapping Manufacturing Intelligence V1. Toutes les valeurs sont des **hypothèses** à valider via Field Notes.

## Mission

> Comment traduire une intention ergonomique en paramètres géométriques fabriquables ?

`resolve_ergonomics_physical()` traduit une `ErgonomicsDecision` déjà résolue — **aucune décision métier**.

## Responsabilités

| Couche | Rôle |
|--------|------|
| **Engineering Intelligence** | Geste, confort, pression, nettoyage, visibilité, `HandleProfile` |
| **Manufacturing Intelligence** | mm, rayons, transitions, facteurs — ce document |
| **Générateur** | Exécute les paramètres reçus |

## Architecture

```
ErgonomicsDecision (+ contexte taille optionnel + StructurePhysicalParameters)
        ↓
resolve_ergonomics_physical()     [ergonomics_mapping.py]
        ↓
ErgonomicsPhysicalMapping         [parameters + unsupported_features + warnings]
```

| Fichier | Rôle |
|---------|------|
| `ergonomics_profiles_v1.py` | Tables hypothétiques versionnées |
| `ergonomics_mapping.py` | Traduction pure, coordination Structure |

Version : `ergonomics_profile_v1`

## Sortie `ErgonomicsPhysicalParameters`

| Champ | Rôle |
|-------|------|
| `handle_width_mm` | Largeur zone d'appui |
| `handle_height_mm` | Hauteur poignée (indépendante de la largeur) |
| `upper_edge_radius_mm` | Adoucissement bord supérieur (cible congé) |
| `lower_transition_radius_mm` | Transition lame ↔ poignée |
| `lower_chamfer_mm` | Chanfrein inférieur poignée |
| `grip_relief_depth_mm` | Relief préhension (désactivé V1) |
| `grip_relief_enabled` | `false` en V1 |
| `cleaning_clearance_mm` | Espace nettoyage transitions |
| `open_handle` | Architecture ouverte (`CleaningProfile.OPEN`) |
| `pressure_spread_factor` | Facteur répartition pression |
| `source` / `profile_version` | Traçabilité |
| `assumptions` | Hypothèses documentées |

## Compatibilité générateur actuel

Audit `CutterParams` / `cutter_engine.py` (juillet 2026) :

| Décision ergonomique | Paramètre physique | Support générateur |
|----------------------|-------------------|-------------------|
| Largeur poignée | `handle_width_mm` | **Oui** — `rim_thickness` (Sprint 6.5.4) |
| Hauteur poignée | `handle_height_mm` | **Oui** — `rim_height` (Sprint 6.5.4) |
| Bord supérieur arrondi | `upper_edge_radius_mm` | **Absent** — fallback chanfrein documenté |
| Transition lame–poignée | `lower_transition_radius_mm` | **Absent** — `HANDLE_Z_OVERLAP_MM` fixe uniquement |
| Chanfrein inférieur | `lower_chamfer_mm` | **Absent** |
| Relief de prise | `grip_relief_*` | **Absent** — désactivé V1 |
| Nettoyage | `cleaning_clearance_mm`, `open_handle` | **Non** — warning explicite, comportement inchangé |
| Répartition pression | `pressure_spread_factor` | **Non** — warning explicite, comportement inchangé |

Le générateur construit la poignée via `handle_profile()` = `outer.buffer(rim_thickness)` — pas de congé ni chanfrein paramétrable aujourd'hui.

## Fallbacks explicites

| Feature | Fallback V1 |
|---------|-------------|
| Congé supérieur | `upper_edge_radius_mm` comme cible chanfrein |
| Relief préhension | `grip_relief_enabled = false` |
| Deux zones de prise | warning + `dual_grip_zones` unsupported |
| Transition lame–poignée | rayon progressif documenté, non appliqué au mesh |

`unsupported_features` et `warnings` sont toujours renseignés quand pertinent.

## Interaction Structure

Le mapping reçoit optionnellement `StructurePhysicalParameters` :

- Réutilise `rim_thickness_mm` / `rim_height_mm` si suffisants
- Plafonne la croissance en présence de `GRID`
- Avertit que les nervures ne sont pas des zones de prise
- Ne modifie pas silencieusement les paramètres Structure

## Facteur d'échelle taille

Modulation bornée (`0,75` → `1,25`) depuis `REFERENCE_SIZE_MM = 80` — **ne décide jamais** du profil poignée.

## Contraintes PLA / FDM (Bambu P2S)

- Arêtes supérieures non coupantes (rayon minimal garanti)
- Pas de relief fin difficile à imprimer
- Transitions imprimables (< 45° surplomb cible)
- Volumes massifs plafonnés (`MAX_HANDLE_WIDTH_MM`, `MAX_HANDLE_HEIGHT_MM`)
- Pas de cavités fermées artificielles en V1

Taux de remplissage, périmètres, buse, couche : **Print Profiles** (hors scope).

## Hypothèses V1

Toutes dans `ergonomics_profiles_v1.py`, commentées « Hypothèse actuelle ».

Exemples :

- `HANDLE_WIDTH_BY_PROFILE` — 3,0 → 7,0 mm
- `UPPER_RADIUS_BY_EDGE_COMFORT` — 0,8 → 2,5 mm
- `GRIP_WIDTH_SCALE` par `GripIntent`

## Tests

`tests/test_ergonomics_mapping.py` — 10 scénarios (PINCH → GRID, versioning, centralisation).

## Limites connues

- Paramètres poignée branchés via `apply_ergonomics_physical()` (Sprint 6.5.4)
- Pas de congé réel dans le mesh
- Relief préhension désactivé
- Validation physique impossible sans imprimante

## TODO

- [ ] Intégration Atelier (6.5.3) — fusion Structure + Ergonomics → `CutterParams`
- [ ] Extension `CutterParams` pour chanfreins / rayons
- [ ] Field Notes — calibrer tables V1
- [ ] Companion — bénéfices ergonomiques

## Documents liés

- [ERGONOMICS_SOLVER.md](./ERGONOMICS_SOLVER.md)
- [STRUCTURE_SOLVER.md](./STRUCTURE_SOLVER.md)
- [MANUFACTURING_INTELLIGENCE.md](./MANUFACTURING_INTELLIGENCE.md)
- [Engineering Handbook R-010 → R-015](../engineering/ERGONOMICS/README.md)
