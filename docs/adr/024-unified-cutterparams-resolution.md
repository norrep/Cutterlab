# ADR-024 — Unified CutterParams Resolution

**Statut :** Proposé — document de réflexion, **aucune décision figée**  
**Date :** juillet 2026  
**Décideurs :** architecture moteur (à valider)  
**Prérequis :** [ADR-023](./023-material-intelligence-engine.md) (Material Intelligence), sprints Engineering 6.5.1 → 6.5.4  
**Documents associés :** [ENGINEERING_INTELLIGENCE.md](../product/ENGINEERING_INTELLIGENCE.md) · [ERGONOMICS_PHYSICAL_MAPPING.md](../product/ERGONOMICS_PHYSICAL_MAPPING.md)

> **Note de numérotation :** l’identifiant « ADR-009 » évoqué en discussion interne correspond à un sujet *différent* déjà indexé (*Pourquoi cacher la complexité technique*). Ce document utilise le prochain numéro libre : **ADR-024**.

---

## Contexte

Depuis les sprints 6.5.1 → 6.5.4, la résolution cutter Atelier suit un pipeline unifié côté **intelligence métier** :

```
resolve_cutter_engineering()
        ↓
Material Intelligence → Blade Solver → Structure Solver → Ergonomics Solver
        ↓
Manufacturing Mapping
        ↓
EngineeringResolvedCutter → Workshop / Companion
```

En revanche, la **traduction physique vers `CutterParams`** reste fragmentée en trois bridges indépendants :

| Bridge | Fichier | Champs `CutterParams` touchés |
|--------|---------|-------------------------------|
| **Blade** | `workshop_bridge.py` | `blade_height`, `blade_thickness` |
| **Structure** | `structure_bridge.py` | `rim_thickness`, `rim_height`, `rib_width`, `main_ribs_max`, `rib_orientation_mode` |
| **Ergonomics** | `ergonomics_bridge.py` | `rim_thickness`, `rim_height` |

Chaque bridge applique un `dataclasses.replace()` sur une copie de `CutterParams`. L’ordre d’application est aujourd’hui **implicite** dans `cutter_engineering_resolver.py` :

1. Material Intelligence (base)
2. Blade
3. Structure
4. Ergonomics (écrase `rim_*` si différent)

La coordination structure ↔ ergonomie sur la poignée est partiellement anticipée **en amont** (`resolve_ergonomics_physical` + `StructurePhysicalParameters`), mais la **résolution finale des champs** reste séquentielle et sans contrat explicite de propriété des champs.

---

## Question centrale

> **Les bridges Blade, Structure et Ergonomics doivent-ils évoluer vers un `CutterParamsResolver` unique basé sur des patches ?**

Autrement dit : au lieu de trois fonctions `apply_*_physical(params) → CutterParams` enchaînées, introduire une couche unique qui :

1. Reçoit les paramètres physiques de chaque domaine (Blade, Structure, Ergonomics).
2. Produit un **plan de patches** déclaratif sur `CutterParams`.
3. Résout les **conflits de champs** (ex. `rim_thickness` revendiqué par Structure et Ergonomics).
4. Applique le résultat en une seule passe traçable.

---

## État actuel — forces et limites

### Ce qui fonctionne

- **Séparation des responsabilités** : chaque bridge est une traduction pure Manufacturing → mm, sans logique solver.
- **Pipeline métier unifié** : Workshop ne connaît que `EngineeringResolvedCutter`.
- **Tests ciblés** par domaine (blade, structure, ergonomics integration).
- **Comportement prévisible** : ordre fixe Material → Blade → Structure → Ergonomics.

### Ce qui fragilise

| Risque | Exemple |
|--------|---------|
| **Chevauchement de champs** | `rim_thickness` / `rim_height` : Structure puis Ergonomics — qui « gagne » si la coordination mapping échoue ? |
| **Ordre implicite** | Ajouter un 4e domaine (ex. Manufacturing print margins) impose de choisir où l’insérer sans règle formalisée. |
| **Traçabilité patch** | Difficile de répondre à : « quel domaine a fixé `rim_thickness` à 5,75 mm ? » sans relire la chaîne. |
| **Duplication de `replace()`** | Trois patterns identiques ; pas de registre des champs autorisés par domaine. |
| **Tests d’intégration croisés** | Vérifier « Ergonomics n’a pas touché Blade » repose sur des assertions champ par champ, pas sur un contrat central. |

---

## Option A — Conserver les bridges séparés (statu quo enrichi)

Garder `apply_blade_physical`, `apply_structure_physical`, `apply_ergonomics_physical` comme aujourd’hui, avec :

- Un **document de propriété des champs** (tableau Blade / Structure / Ergonomics / Material).
- L’ordre d’application **figé et testé** dans le resolver.
- La coordination structure ↔ ergonomie **uniquement** dans Manufacturing Mapping (pas de merge dans le bridge).

**Avantage :** minimal, aligné avec le sprint 6.5.4 livré.  
**Inconvénient :** la question des conflits `rim_*` reste implicite.

---

## Option B — `CutterParamsResolver` à patches déclaratifs

Introduire un module unique, par ex. `cutter_params_resolver.py` :

```python
@dataclass(frozen=True)
class CutterParamsPatch:
    domain: Literal["blade", "structure", "ergonomics"]
    fields: dict[str, float | int | str]
    priority: int  # ou règle de merge explicite

def resolve_cutter_params(
    base: CutterParams,
    patches: Sequence[CutterParamsPatch],
) -> ResolvedCutterParams:
    ...
```

### Règles de merge possibles

| Stratégie | Quand l’envisager |
|-----------|-------------------|
| **Dernier gagnant** (ordre fixe) | Équivalent actuel, mais explicite |
| **Max par champ** | `rim_thickness` = max(structure, ergonomics) — robustesse structurelle |
| **Propriétaire par champ** | Structure possède `rib_*` ; Ergonomics possède `rim_*` ; Blade possède `blade_*` |
| **Résolution Loop** | Renvoi vers [ENGINEERING_RESOLUTION_LOOP.md](../product/ENGINEERING_RESOLUTION_LOOP.md) si conflit non résolvable |

### Exemple de propriété cible

| Champ | Propriétaire primaire | Override autorisé |
|-------|----------------------|-------------------|
| `blade_height`, `blade_thickness` | Blade | — |
| `rib_width`, `main_ribs_max`, `rib_orientation_mode` | Structure | — |
| `rim_thickness`, `rim_height` | Ergonomics (poignée) | Structure si `reinforcement_profile` impose un plancher |
| `base_height`, `samples`, … | Material Intelligence | — |

**Avantage :** contrat explicite, traçabilité manifest (`appliedBy: { rim_thickness: "ergonomics" }`), extensible.  
**Inconvénient :** nouvelle abstraction à maintenir ; risque de sur-ingénierie tant que seuls trois domaines coexistent.

---

## Option C — Hybride : bridges conservés, merge centralisé pour les conflits

Les bridges continuent de produire des **propositions** (`BladeParamsProposal`, `StructureParamsProposal`, …) sans toucher `CutterParams`. Un seul `merge_cutter_params_proposals()` applique les patches et journalise les conflits.

**Avantage :** migration progressive ; les bridges restent testables isolément.  
**Inconvénient :** deux couches (proposal + merge) au lieu d’une.

---

## Décision

**Aucune décision à ce stade.**

Le sprint 6.5.4 a validé l’approche **bridges séquentiels** pour la Phase 1 ergonomie (poignée via `rim_*`). Le pipeline métier unifié (`resolve_cutter_engineering`) répond déjà au besoin produit immédiat.

La question du `CutterParamsResolver` à patches devient pertinente **lorsque** :

- un 4e domaine modifiera `CutterParams` (ex. congés, transitions, manufacturing margins) ;
- des conflits structure ↔ ergonomie devront être arbitrés dans le moteur plutôt que dans le mapping ;
- le manifest devra exposer **par champ** la source de la valeur finale.

---

## Recommandation de travail (non bloquante)

| Horizon | Action |
|---------|--------|
| **Court terme** | Documenter la **table de propriété des champs** dans `ENGINEERING_INTELLIGENCE.md` (sans refactor). |
| **Moyen terme** | Prototype Option C sur `rim_*` uniquement — merge explicite Structure vs Ergonomics. |
| **Long terme** | Évaluer Option B si ≥ 4 domaines touchent `CutterParams` ou si Resolution Loop est implémentée. |

---

## Alternatives envisagées

1. **Statu quo** — bridges + ordre implicite (Option A).
2. **Resolver patches central** (Option B).
3. **Proposals + merge** (Option C).
4. **Étendre `CutterParams` avec namespaces** (`params.blade`, `params.structure`, `params.ergonomics`) — rejeté pour l’instant : le générateur consomme un objet plat ; migration coûteuse.

---

## Pourquoi aucune option n’est retenue maintenant

- Le comportement utilisateur est **stable** après 6.5.4.
- Les bridges actuels respectent la règle « pas de logique métier dans le générateur ».
- Un resolver patches ajoute de la complexité **avant** d’avoir un second conflit de champs réel en production (hors `rim_*` déjà coordonné en mapping).
- La priorité produit reste l’**intégration mesh avancée** (congés, transitions), pas la refactor interne de merge.

---

## Conséquences si Option B est adoptée plus tard

**Positives**

- Traçabilité champ par champ dans `engineeringIntelligence`.
- Tests de merge centralisés (« même patches → même `CutterParams` »).
- Extension Manufacturing sans modifier l’ordre du resolver métier.

**Négatives assumées**

- Migration des trois bridges + tests existants.
- Risque de dupliquer la Resolution Loop si les règles de merge deviennent trop riches.
- Courbe d’apprentissage pour les contributeurs.

---

## Peut-on revenir dessus plus tard ?

**Oui.** Les bridges actuels sont des fonctions pures faciles à envelopper dans un resolver patches sans changer les solvers ni les mappings. Aucun engagement générateur ne verrouille l’Option A.

---

## Documents liés

- [cutter_engineering_resolver.py](../../core/engineering_intelligence/cutter_engineering_resolver.py)
- [workshop_bridge.py](../../core/engineering_intelligence/workshop_bridge.py)
- [structure_bridge.py](../../core/engineering_intelligence/structure_bridge.py)
- [ergonomics_bridge.py](../../core/engineering_intelligence/ergonomics_bridge.py)
- [ENGINEERING_RESOLUTION_LOOP.md](../product/ENGINEERING_RESOLUTION_LOOP.md)
