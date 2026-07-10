# Engineering Intelligence — Responsibility Map

**Type :** architecture moteur / séparation des responsabilités  
**Date :** juillet 2026  
**Statut :** documentation clôturée — Sprint 6.3  
**Prépare :** Sprint 6.5 — Engineering Rule Engine (implémentation) · [ENGINEERING_DECISION_PIPELINE.md](./ENGINEERING_DECISION_PIPELINE.md) (Sprint 6.4)  
**Public :** moteur Python, produit, Companion, benchmark  
**Contexte :** [ADR-021](../adr/021-drawing-interpretation-engine.md) · [ADR-023](../adr/023-material-intelligence-engine.md) · [Engineering Handbook v1.1](../engineering/CUTTERLAB_ENGINEERING_HANDBOOK.md)

---

## Résumé

**Engineering Intelligence** est la couche qui répond :

> « Quelle géométrie d'outil est la meilleure pour ce contexte ? »

Elle **consomme** l'intention matière et le contexte outil/dessin.  
Elle **produit** des décisions justifiées (`EngineeringDecision`) en s'appuyant sur les règles **R-001 → R-020**.  
Elle **ne fabrique pas** le mesh, **n'imprime pas**, **ne parle pas** à l'utilisateur en paramètres techniques.

---

## Pipeline

```
Drawing Interpretation (ADR-021)
        ↓
Material Intelligence™ (ADR-023)
        ↓
Engineering Intelligence          ← ce document
        ↓
Tool Policy
        ↓
Manufacturing Intelligence        → ProductionRecipe
        ↓
Production Intelligence           → orchestration atelier (hors MVP)
        ↓
Shipping
        ↓
Companion / Benchmark
```

| Étape | Question | Sortie |
|-------|----------|--------|
| **Drawing Interpretation** | Qu'a-t-on compris du dessin ? | `DrawingInterpretation`, complexité, détail |
| **Material Intelligence™** | Dans quelle matière ? | `MaterialIntent`, contraintes matière |
| **Engineering Intelligence** | Quelle géométrie optimale ? | `EngineeringDecisionSet` |
| **Tool Policy** | Comment pour **cet** outil ? | Géométrie cutter / tampon / … |
| **Manufacturing Intelligence** | Comment fabriquer au mieux ? | `ProductionRecipe` |
| **Production Intelligence** | Comment organiser la prod ? | `ProductionPlan` *(futur)* |
| **Companion** | Qu'en retirer l'utilisateur ? | Bénéfices narrés |
| **Benchmark** | Est-ce validé ? | Confiance règles 🟠→🟢 |

→ [MANUFACTURING_INTELLIGENCE.md](./MANUFACTURING_INTELLIGENCE.md) · [PRODUCTION_INTELLIGENCE.md](./PRODUCTION_INTELLIGENCE.md)

---

## 1 — Material Intelligence™

**Question :** « Dans quelle matière l'utilisateur veut-il découper ? »

### Produit

- `MaterialIntent` (4 familles MVP)
- Messages Companion matière

### Produit (interne — MaterialPolicy)

| Produit | Exemple |
|---------|---------|
| Contraintes matière | Pression argile élevée, pâte fragile |
| Objectifs métier | Démoulage facile, détail fin polymère |
| Préférences générales | `reinforcement_level`, `detail_level`, `draft_angle_deg` |
| Niveau de détail attendu | `min_feature_size_mm`, `simplification_factor` |
| Exigences démoulage | Angles draft, chanfreins cibles |
| Contraintes pression / rigidité | Besoin renfort si matière + grande taille |

### Ne décide pas

| Hors scope Material Intelligence | Couche responsable |
|----------------------------------|------------------|
| Nombre exact de nervures | Engineering Intelligence (R-006, R-007) |
| Géométrie finale poignée | Engineering Intelligence (R-010 → R-015) |
| Épaisseur finale lame (mm) | Engineering Intelligence (R-002) + contexte taille |
| Buse, couche, orientation | recommandations | **Manufacturing Intelligence** (R-016 → R-019) → `ProductionRecipe` |

**Frontière :** Material Intelligence fixe **contraintes et objectifs**. Engineering Intelligence **résout** la géométrie concrète.

→ [MATERIAL_INTELLIGENCE_ENGINE.md](./MATERIAL_INTELLIGENCE_ENGINE.md)

---

## 2 — Engineering Intelligence

**Question :** « Quelle géométrie d'outil est la meilleure pour ce contexte ? »

### Consomme

| Entrée | Source |
|--------|--------|
| `MaterialIntent` | Atelier / ToolDesign |
| `MaterialParameters` | MaterialPolicy (interne) |
| `toolType` | cutter, stamp, … |
| Taille outil (`width_mm`, `height_mm`) | Slider Atelier |
| Complexité dessin | Drawing Interpretation (futur) |
| Niveau de détail | DIE + MaterialPolicy |
| Robustesse utilisateur | Slider / override (optionnel) |
| Règles **R-001 → R-020** | [Engineering Handbook](../engineering/CUTTERLAB_ENGINEERING_HANDBOOK.md) |

### Produit

Un **`EngineeringDecisionSet`** — ensemble de décisions unitaires, chacune traçable vers une ou plusieurs règles Handbook.

### Exemples de décisions

| Décision | Règle(s) | Raison (interne) |
|----------|---------|------------------|
| Lame épaissie | R-002, R-008 | Outil large + argile |
| Renforts activés | R-006 | `reinforcement_level` > seuil |
| Nervures ajoutées | R-007 | Portée couronne > 80 mm |
| Poignée diamètre ajusté | R-011 | Largeur coupe 120 mm |
| Taille min feature relevée | R-005 | Pâte alimentaire coarse |
| Détail simplifié | R-004, R-009 | Goulet filaire détecté |
| Buse recommandée 0,4 mm | R-016 | Production default |
| Marge sécurité paroi | R-020 | Tolérance FDM |

### Ne fait pas

- Extrusion mesh 3D → Tool Policy + générateur Python
- Profil slicer complet → Manufacturing
- Narration utilisateur → Companion

---

## 3 — Tool Policy

**Question :** « Comment appliquer ces décisions pour **cet** outil précis ? »

| Outil | Traduction EngineeringDecision |
|-------|-------------------------------|
| **Cutter** | `CutterParams`, offset contour, nervures mesh |
| **Tampon contour** | Profondeur relief, paroi outline |
| **Tampon plein** | Épaisseur face, dos renforcé |
| **Rouleau** *(futur)* | Diamètre, répétition périodique |
| **Rib** *(futur)* | Profil courbe, flexibilité |

**Frontière :** Engineering Intelligence produit des **valeurs et flags décisionnels** agnostiques outil. Tool Policy les **mappe** en opérations géométriques propres à chaque moteur.

**Invariant ADR-023 :** MaterialPolicy amont de ToolPolicy ; Engineering Intelligence **s'alimente** de MaterialParameters et **alimente** ToolPolicy.

---

## 4 — Manufacturing

**Question :** « Comment produire physiquement cet outil ? »

| Responsabilité | Règles Handbook | Exemple |
|----------------|-----------------|---------|
| Matériau imprimé (filament) | R-018 | PLA / PETG food-contact |
| Buse | R-016 | 0,4 mm |
| Hauteur de couche | R-017 | 0,20 mm |
| Orientation plateau | R-019 | Base Z, lame verticale |
| Marges production | R-020 | +0,2 mm paroi |
| Export STL / 3MF | — | OrderLine, ManufacturableAsset |
| Supports slicer | R-019 | < 45° sans support |
| Temps / coût | futur R-022 | Pricing Sprint 5.5 |

**Frontière :** Engineering Intelligence peut **recommander** buse/orientation (decisions `recommendedNozzle`, `printOrientation`) ; Manufacturing **exécute** le profil slicer et calcule délai/prix.

---

## 5 — Formats

### EngineeringDecision

```typescript
interface EngineeringDecision {
  /** Identifiant stable — ex. "bladeThickness" */
  id: string;

  /** Règles Handbook — ex. ["R-002", "R-008"] */
  ruleRefs: string[];

  /** Justification interne — jamais affichée telle quelle à l'utilisateur */
  reason: string;

  /** Valeurs décidées — clés stables, typées par id */
  parameters: Record<string, unknown>;

  /** Confiance agrégée — alignée Handbook 🟢🟡🟠🔵 */
  confidence: "high" | "medium" | "low" | "experimental";
}
```

**Exemple :**

```json
{
  "id": "bladeThickness",
  "ruleRefs": ["R-002", "R-008"],
  "reason": "Argile + largeur coupe 110 mm → solidité Renforcée, blade 1.3 mm",
  "parameters": {
    "bladeThicknessMm": 1.3,
    "solidityLabel": "Renforcée"
  },
  "confidence": "medium"
}
```

### EngineeringDecisionSet

```typescript
interface EngineeringDecisionSet {
  /** Contexte figé au moment de la résolution */
  context: {
    materialIntent: string;
    toolType: string;
    widthMm: number;
    heightMm?: number;
    robustness?: number;
    drawingComplexity?: string;
  };

  /** Décisions ordonnées — une par paramètre métier */
  decisions: EngineeringDecision[];

  /** Hash / version Handbook — traçabilité */
  handbookVersion: string;

  /** Horodatage résolution */
  resolvedAt: string;
}
```

**Usage :** Tool Policy consomme le `DecisionSet` entier ; Manufacturing filtre les ids `recommendedNozzle`, `layerHeight`, `printOrientation` ; Companion consomme `decisions[].ruleRefs` → messages bénéfice.

---

## 6 — Premières décisions (Sprint 6.5 — implémentation)

| Decision `id` | Description | Règles Handbook |
|---------------|-------------|-----------------|
| `bladeHeight` | Hauteur lame utile | [R-001](../engineering/RULES/R-001-blade-height.md) |
| `bladeThickness` | Épaisseur lame | [R-002](../engineering/RULES/R-002-blade-thickness.md) |
| `bladeBevel` | Angle / profil tranchant | [R-003](../engineering/RULES/R-003-blade-bevel.md) |
| `minRadius` | Rayon intérieur min | [R-004](../engineering/RULES/R-004-minimum-radius.md) |
| `minFeatureSize` | Feature min conservée | [R-005](../engineering/RULES/R-005-minimum-printable-feature.md) |
| `reinforcementLevel` | Seuil renfort | [R-006](../engineering/STRUCTURE/R-006-reinforcement-threshold.md) |
| `reinforcementCount` | Nombre nervures | [R-007](../engineering/STRUCTURE/R-007-reinforcement-density.md) |
| `reinforcementPattern` | Disposition nervures | [R-007](../engineering/STRUCTURE/R-007-reinforcement-density.md), [R-009](../engineering/STRUCTURE/R-009-flexible-geometry.md) |
| `largeCutterStiffness` | Adaptation grande taille | [R-008](../engineering/STRUCTURE/R-008-large-cutter-stiffness.md) |
| `handleProfile` | Forme poignée | [R-010](../engineering/ERGONOMICS/R-010-handle-comfort.md) |
| `handleWidth` | Diamètre / échelle poignée | [R-011](../engineering/ERGONOMICS/R-011-handle-width-scaling.md) |
| `handleVisibility` | Cadrage Hero (spec) | [R-012](../engineering/ERGONOMICS/R-012-handle-visibility.md) |
| `fingerPressure` | Prise / force attendue | [R-013](../engineering/ERGONOMICS/R-013-finger-pressure.md) |
| `upperChamfer` | Chanfrein haut couronne | [R-014](../engineering/ERGONOMICS/R-014-upper-chamfer.md) |
| `lowerChamfer` | Chanfrein bas lame | [R-015](../engineering/ERGONOMICS/R-015-lower-chamfer.md) |
| `recommendedNozzle` | Buse FDM | [R-016](../engineering/MANUFACTURING/R-016-recommended-nozzle.md) |
| `layerHeight` | Hauteur couche | [R-017](../engineering/MANUFACTURING/R-017-layer-height.md) |
| `preferredFilament` | Filament impression | [R-018](../engineering/MANUFACTURING/R-018-preferred-filament.md) |
| `printOrientation` | Orientation plateau | [R-019](../engineering/MANUFACTURING/R-019-print-orientation.md) |
| `safetyMargin` | Marges tolérance | [R-020](../engineering/MANUFACTURING/R-020-safety-margins.md) |

**MVP Sprint 6.5 (priorité impact ⭐⭐⭐⭐⭐ / ⭐⭐⭐⭐☆) :**  
`bladeHeight`, `bladeThickness`, `minFeatureSize`, `reinforcementLevel`, `reinforcementCount`, `recommendedNozzle`, `printOrientation`, `safetyMargin`.

---

## 7 — Companion

Engineering Intelligence **ne parle pas** à l'utilisateur.

Le Companion transforme `EngineeringDecision` → **bénéfice** via la section Handbook « Pourquoi l'utilisateur en bénéficie » :

| Decision | `ruleRefs` | Message Companion (exemple) |
|----------|------------|----------------------------|
| `bladeThickness` | R-002 | « Nous avons renforcé votre outil pour mieux supporter la pression sur la terre. » |
| `reinforcementLevel` | R-006 | « Les parois ont été renforcées pour améliorer la découpe. » |
| `minFeatureSize` | R-005 | « Certains détails très fins ont été légèrement simplifiés pour tenir dans la matière choisie. » |
| `lowerChamfer` | R-015 | « Nous avons privilégié une découpe plus nette. » |

**Règles Companion :**

- Jamais `id`, `parameters`, `ruleRefs`, `reason` bruts
- Jamais « R-002 appliquée »
- Un message = un bénéfice lié à une décision observable (Hero, usage, prix)

**Source future :** `EngineeringDecisionSet` → événements Journal (`EngineeringDecisionApplied`).

---

## 8 — Benchmark (CBG)

Le benchmark **valide** les décisions — pas seulement la géométrie finale.

| Decision | Signal validation | Corpus CBG |
|----------|-------------------|------------|
| `minFeatureSize`, `minRadius` | IoU contour vs gold ; failure_cases traits fins | `failure_cases/`, boss |
| `reinforcementLevel` | Mesh watertight ; pas de flexion simulée (futur) | smoke + boss large |
| `bladeHeight`, `bladeThickness` | Parité mesh vs baseline ; diff intentional par matière | `geometric_v1` |
| `printOrientation` | Production rebut rate (hors CBG — terrain) | — |
| `confidence` | Remontée 🟠→🟢 après N runs stables | rapports benchmark |

**Gate Sprint 6.5 :** toute décision `confidence: experimental` exclue du parcours production default.

→ [benchmark/README.md](../../benchmark/README.md) · [ADR-021 gate CBG](../adr/021-drawing-interpretation-engine.md)

---

## 9 — Matrice responsabilités (synthèse)

| Paramètre | Material | Engineering | Tool Policy | Manufacturing |
|-----------|:--------:|:-------------:|:-----------:|:-------------:|
| Matière intention | ✅ | — | — | — |
| Pression / démoulage objectifs | ✅ | — | — | — |
| `bladeHeight` mm | contrainte | ✅ | applique | — |
| `bladeThickness` mm | contrainte | ✅ | applique | — |
| Nervures count/pattern | objectif | ✅ | mesh | — |
| Poignée profil | — | ✅ | mesh | — |
| Contour simplification | seuil | ✅ | offset | — |
| Buse / couche | — | recommande | — | ✅ exécute |
| Filament | hint alimentaire | — | — | ✅ |
| Orientation | — | recommande | — | ✅ |
| Prix / délai | influence | influence volume | mesh | ✅ |

---

## 10 — Points ouverts

| # | Question | Impact |
|---|----------|--------|
| 1 | MaterialPolicy actuelle **anticipe** déjà lame/renforts — migrer vers Engineering Intelligence ou composer ? | Sprint 6.5 |
| 2 | `recommendedNozzle` / `printOrientation` : decision Engineering ou Manufacturing pure ? | **Proposé :** Engineering recommande, Manufacturing valide/exécute |
| 3 | Drawing complexity : quel score DIE minimum pour activer R-009 ? | DIE phase 2 |
| 4 | `EngineeringDecisionSet` persisté dans manifest / session.json ? | Atelier debug |
| 5 | Robustesse slider : override Engineering ou Material uniquement ? | Produit |
| 6 | Tampons : même DecisionSet ou sous-ensemble par toolType ? | Tool Policy |
| 7 | Handbook version pinning — invalidation cache decisions ? | Ops |

---

## 11 — Sprint 6.4 — Engineering Decision Pipeline ✅

**Document :** [ENGINEERING_DECISION_PIPELINE.md](./ENGINEERING_DECISION_PIPELINE.md)

Décrit **comment** le moteur réfléchira — 8 étapes, solvers, validation, principes compromis / explicabilité.

**Gate doc :** Sprint 6.4 clôturé ✅

---

## 12 — Sprint 6.5 — Engineering Rule Engine (suivant)

| Élément | Livrable code |
|---------|---------------|
| Résolveur | `resolve(context) → EngineeringDecisionSet` |
| Règles | Implémentation MVP ids prioritaires |
| Intégration | Amont MaterialPolicy · aval ToolPolicy |
| Tests | Unit par decision id + ref R-XXX |
| Companion | Hook `EngineeringDecisionApplied` |
| Gate | CBG smoke sur 4 matières × cutter |

**Gate doc :** Sprint 6.3 clôturé ✅ — Sprint 6.4 pipeline doc ✅ — Sprint 6.5 impl autorisé.

---

## 13 — Solvers Engineering livrés (symboliques)

| Sprint | Solver / couche | Doc | Code |
|--------|-----------------|-----|------|
| 6.5.1 | Blade | — | `solve_blade()` |
| 6.5.2 P0 | Structure | [STRUCTURE_SOLVER.md](./STRUCTURE_SOLVER.md) | `solve_structure()` |
| 6.5.3 P0 | Ergonomics | [ERGONOMICS_SOLVER.md](./ERGONOMICS_SOLVER.md) | `solve_ergonomics()` |
| 6.5.3 bis | Ergonomics mapping | [ERGONOMICS_PHYSICAL_MAPPING.md](./ERGONOMICS_PHYSICAL_MAPPING.md) | `resolve_ergonomics_physical()` |
| 6.5.3 ter | Resolution Pipeline | — | `resolve_cutter_engineering()` → `EngineeringResolvedCutter` |

### Pipeline Atelier cutter (Sprint 6.5.3 ter)

```
resolve_cutter_engineering()
        ↓
Material Intelligence → Blade Solver → Structure Solver → Ergonomics Solver
        ↓
Manufacturing Mapping (blade / structure / ergonomics physique)
        ↓
EngineeringResolvedCutter
        ↓
Workshop (preview + manifest) · Companion (messages)
```

**Point d'entrée unique** pour l'intelligence métier cutter : Workshop et Companion n'orchestrent plus les solvers séparément.

**Source de vérité :** `EngineeringResolvedCutter` — décisions, paramètres physiques, `engineeringIntelligence`, `companionMessages`, `warnings`, `fallbackUsed`.

**Alias temporaires (rétrocompat) :** `CutterEngineeringResolution`, property `engineering_fragment` → à retirer après migration des appelants.

**Intégration mesh :** Blade ✅ · Structure ✅ · Ergonomics poignée (largeur/hauteur) ✅ · congés / relief — planifié.

### Intégration ergonomie Phase 1 (Sprint 6.5.4)

| Paramètre ergonomique | Champ générateur | Statut |
|-----------------------|------------------|--------|
| `handle_width_mm` | `rim_thickness` | ✅ Appliqué |
| `handle_height_mm` | `rim_height` | ✅ Appliqué |
| `pressure_spread_factor` | — | Warning, non appliqué |
| `open_handle` | — | Warning, non appliqué |
| `cleaning_clearance_mm` | — | Warning si profil ≠ STANDARD |
| `upper_edge_radius_mm` | — | Unsupported (documenté) |
| `grip_relief_*` | — | Unsupported (documenté) |

---

## Documents liés

- [ENGINEERING_DECISION_PIPELINE.md](./ENGINEERING_DECISION_PIPELINE.md)
- [STRUCTURE_SOLVER.md](./STRUCTURE_SOLVER.md)
- [ERGONOMICS_SOLVER.md](./ERGONOMICS_SOLVER.md)
- [ERGONOMICS_PHYSICAL_MAPPING.md](./ERGONOMICS_PHYSICAL_MAPPING.md)
- [CUTTERLAB_ENGINEERING_HANDBOOK.md](../engineering/CUTTERLAB_ENGINEERING_HANDBOOK.md)
- [MATERIAL_INTELLIGENCE_ENGINE.md](./MATERIAL_INTELLIGENCE_ENGINE.md)
- [ADR-021 — Drawing Interpretation Engine](../adr/021-drawing-interpretation-engine.md)
- [ADR-023 — Material Intelligence](../adr/023-material-intelligence-engine.md)
- [ROADMAP.md](../../ROADMAP.md)

---

## Résumé

| Couche | Question |
|--------|----------|
| **Material Intelligence™** | Quelle matière ? |
| **Engineering Intelligence** | Quelle géométrie optimale ? (R-001→R-020) |
| **Tool Policy** | Comment pour cet outil ? |
| **Manufacturing** | Comment produire ? |

**Engineering Intelligence = le moteur de règles documentées — pas encore codé ; responsabilités figées ici.**
