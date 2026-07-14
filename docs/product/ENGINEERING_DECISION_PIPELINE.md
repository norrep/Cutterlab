# Engineering Decision Pipeline

**Type :** architecture moteur / séquence de réflexion  
**Date :** juillet 2026  
**Statut :** documentation clôturée — Sprint 6.4  
**Public :** développeurs moteur Python, produit, Companion, benchmark  
**Contexte :** [ENGINEERING_INTELLIGENCE.md](./ENGINEERING_INTELLIGENCE.md) · [Engineering Handbook v1.1](../engineering/CUTTERLAB_ENGINEERING_HANDBOOK.md) · [MANUFACTURING_INTELLIGENCE.md](./MANUFACTURING_INTELLIGENCE.md)

---

## Résumé

Ce document décrit **comment Engineering Intelligence réfléchira** — la séquence complète de résolution d'un problème de conception.

Il constitue la **feuille de route directe** du futur moteur Python (`resolve(context) → EngineeringDecisionSet`).

**Aucune implémentation dans ce sprint.** Seule la logique de raisonnement est formalisée.

---

## Philosophie

Engineering Intelligence **n'applique pas** des règles mécaniquement.

Il **résout progressivement** un problème de conception :

1. Chaque étape répond à **une question** précise.
2. La sortie d'une étape devient l'**entrée** de la suivante.
3. Chaque étape **enrichit le contexte** — rien n'est jeté en amont.

Le Handbook (R-001 → R-020) n'est pas une checklist. C'est une **bibliothèque de savoir** que chaque solver consulte au moment pertinent.

---

## Principes fondamentaux

### Principe 1 — Meilleur compromis, pas première solution

> **Le moteur ne cherche jamais la première solution valide. Il cherche le meilleur compromis entre les objectifs actifs.**

Plusieurs configurations peuvent satisfaire les contraintes minimales. Le pipeline **évalue**, **compare** et **arbitre** :

- un objectif renforcé (ex. robustesse argile) peut accepter une perte sur un autre (ex. fidélité détail) ;
- les priorités viennent de Material Intelligence — pas de valeurs codées en dur ;
- chaque solver propose une ou plusieurs candidates ; la validation finale tranche les conflits résiduels.

**Conséquence implémentation :** les solvers retournent des **propositions justifiées** avec score ou ranking interne — pas un seul booléen « appliqué / ignoré ».

### Principe 2 — Décisions explicables

> **Toutes les décisions doivent être explicables.**

Chaque décision produite doit pouvoir citer :

| Dimension | Contenu |
|-----------|---------|
| **Règles Handbook** | `ruleRefs` — ex. `["R-002", "R-008"]` |
| **Objectifs concernés** | ex. robustesse, découpe, fabricabilité |
| **Contraintes satisfaites** | ex. `min_feature_size_mm`, pression argile |

Cette traçabilité alimente :

- le **Companion** (bénéfices utilisateur — jamais les refs brutes) ;
- le **Benchmark** (confiance 🟠→🟢 par règle) ;
- le **debug atelier** (manifest, session).

→ Format : [EngineeringDecision](./ENGINEERING_INTELLIGENCE.md#5--formats) dans [ENGINEERING_INTELLIGENCE.md](./ENGINEERING_INTELLIGENCE.md).

---

## Pipeline global

```
Drawing Interpretation + Material Intelligence™
        ↓
┌───────────────────────────────────────────────────────────┐
│              Engineering Decision Pipeline                 │
│                                                           │
│  1. Engineering Context      « Que fabriquer ? »          │
│         ↓                                                 │
│  2. Engineering Objectives   « Qu'optimiser ? »           │
│         ↓                                                 │
│  3. Engineering Analysis     « Quels problèmes ? »        │
│         ↓                                                 │
│  4. Blade Solver             « Quelle lame ? »            │
│         ↓                                                 │
│  5. Structure Solver         « Quelle robustesse ? »      │
│         ↓                                                 │
│  6. Ergonomics Solver        « Quel confort ? »           │
│         ↓                                                 │
│  7. Manufacturing Solver     « Quelle recette ? »       │
│         ↓                                                 │
│  8. Validation               « Cohérent ? »               │
│         ↓                                                 │
│  EngineeringDecisionSet (+ ProductionRecipe validée)    │
└───────────────────────────────────────────────────────────┘
        ↓
Tool Policy → Manufacturing Intelligence (lock) → …
```

### Diagramme des dépendances entre solvers

```
                    Objectives
                         ↓
                    Analysis
                         ↓
                      Blade ──────────────────┐
                         ↓                    │
                    Structure                 │  la lame fixe l'enveloppe
                         ↓                    │  structurelle de base
                   Ergonomics ←───────────────┘
                         ↓
                  Manufacturing
```

**Pourquoi cet ordre est volontaire :**

| Ordre | Raison |
|-------|--------|
| **Context → Objectives → Analysis** | Comprendre avant de décider — aucune géométrie tant que le problème n'est pas formulé |
| **Blade avant Structure** | La lame définit hauteur, épaisseur, rayons min — la structure s'appuie sur cette enveloppe (R-006, R-008 dépendent de la taille lame) |
| **Structure avant Ergonomics** | Les renforts et simplifications modifient le volume disponible pour la poignée ; l'ergonomie ne peut pas ignorer la rigidité obtenue |
| **Ergonomics avant Manufacturing** | Profil poignée et chanfreins influencent orientation plateau et supports (R-019) ; fabricabilité dépend de la forme finale |
| **Manufacturing en dernier solver** | Buse, couche et orientation supposent une géométrie **figée conceptuellement** — on fabrique ce qu'on a conçu, pas l'inverse |

**Invariant :** aucun solver aval ne modifie une décision amont sans **re-validation** (étape 8) et trace de conflit résolu.

---

## Artefacts du pipeline

| Artefact | Étape | Rôle |
|----------|-------|------|
| `EngineeringContext` | 1 | Snapshot figé du problème à résoudre |
| `EngineeringObjectives` | 2 | Objectifs actifs + priorités |
| `EngineeringAnalysis` | 3 | Diagnostic — risques, métriques, indicateurs |
| `BladeDecisions` | 4 | Paramètres lame |
| `StructureDecisions` | 5 | Renforts, simplification, marges structurelles |
| `ErgonomicsDecisions` | 6 | Poignée, prise, chanfreins |
| `ProductionRecipe` | 7 | Recette fabrication (draft) |
| `EngineeringDecisionSet` | 8 | Sortie validée — référence Tool Policy |

---

# Étape 1 — Engineering Context

## Mission

Assembler un **snapshot unique et immutable** de tout ce que le moteur doit savoir avant de réfléchir. Aucune optimisation, aucune règle appliquée — uniquement **contextualiser**.

## Entrées

| Entrée | Source |
|--------|--------|
| Drawing Interpretation | Drawing Intelligence (ADR-021) |
| `MaterialIntent` | Atelier / ToolDesign |
| `toolType` | cutter, stamp, … |
| Dimensions | `width_mm`, `height_mm`, sliders Atelier |
| User Settings | robustesse, overrides optionnels |
| `MaterialProfile` | MaterialPolicy — contraintes, objectifs matière, ManufacturingProfile |

## Sorties

**`EngineeringContext`** — structure figée :

```typescript
interface EngineeringContext {
  /** Identifiant session / design — traçabilité */
  contextId: string;

  drawing: {
    interpretationRef?: string;
    complexity?: "low" | "medium" | "high";
    detailLevel?: number;
    featureDensity?: number;       // pré-calcul DIE si disponible
    aspectRatio?: number;
    contourLengthMm?: number;
  };

  material: {
    intent: MaterialIntent;
    profileRef: string;
    parameters: MaterialParameters;  // MaterialPolicy
    manufacturingProfile?: ManufacturingProfile;
  };

  tool: {
    type: string;
    widthMm: number;
    heightMm?: number;
  };

  user: {
    robustnessOverride?: number;
    settings: Record<string, unknown>;
  };

  handbookVersion: string;
  capturedAt: string;
}
```

## Questions auxquelles elle répond

> **« Que devons-nous fabriquer ? »**

## Décisions produites

**Aucune** — cette étape ne produit que du contexte. Toute « décision » ici serait prématurée.

## Documents consommés

- [ADR-021 — Drawing Interpretation Engine](../adr/021-drawing-interpretation-engine.md)
- [ADR-023 — Material Intelligence](../adr/023-material-intelligence-engine.md)
- [MATERIAL_INTELLIGENCE_ENGINE.md](./MATERIAL_INTELLIGENCE_ENGINE.md)
- [DRAWING_INTERPRETATION_ENGINE.md](./DRAWING_INTERPRETATION_ENGINE.md)

## Documents générés

- `EngineeringContext` (interne pipeline)
- Référence future dans `EngineeringDecisionSet.context`

## Dépendances

- Amont : Drawing Intelligence, Material Intelligence™, Atelier
- Aval : toutes les étapes 2 → 8

## Conditions de validation

| Condition | Action si échec |
|-----------|-----------------|
| `MaterialIntent` défini | Erreur — pipeline bloqué |
| `toolType` supporté MVP | Erreur ou fallback cutter documenté |
| `width_mm` > 0 | Erreur |
| Handbook version résolue | Warning + version default |

## Évolutions futures

- Score DIE complet (complexité, goulots, symétrie)
- Historique commandes utilisateur (préférences implicites)
- Multi-outil dans une même session
- Context diff / invalidation partielle (regénération ciblée)

---

# Étape 2 — Engineering Objectives

## Mission

Déterminer **quels objectifs** le moteur doit optimiser et **dans quel ordre de priorité** — sans toucher à la géométrie.

## Entrées

- `EngineeringContext`
- Objectifs Material Profile (Material Intelligence)
- Priorités métier par `MaterialIntent`

## Sorties

**`EngineeringObjectives`** :

```typescript
type EngineeringObjective =
  | "fidelity"           // fidélité au dessin
  | "cutting"            // qualité découpe
  | "robustness"         // rigidité, tenue en usage
  | "comfort"            // ergonomie poignée
  | "cleaning"           // démoulage, nettoyage
  | "safety"             // arêtes, usage enfant (futur)
  | "manufacturability"  // fabricabilité FDM atelier
  | "cost";              // coût matière / temps (pondération interne)

interface ObjectiveWeight {
  objective: EngineeringObjective;
  weight: number;          // 0.0 – 1.0, somme normalisée
  source: "material" | "user" | "default";
  ruleRefs?: string[];
}

interface EngineeringObjectives {
  active: ObjectiveWeight[];
  primary: EngineeringObjective;
  suppressed: EngineeringObjective[];  // explicitement hors scope
  rationale: string;
}
```

### Exemple — argile (`clay`)

| Objectif | Poids relatif | Source |
|----------|---------------|--------|
| robustness | élevé | Material Profile |
| cutting | élevé | Material Profile |
| fidelity | moyen | default |
| comfort | moyen | default |
| manufacturability | moyen | atelier |
| cost | bas | default |

### Exemple — pâte alimentaire (`food_dough`)

| Objectif | Poids relatif | Source |
|----------|---------------|--------|
| safety | élevé *(futur)* | ManufacturingProfile |
| cleaning | élevé | Material Profile |
| fidelity | bas | coarse grain — R-005 |
| cost | bas | default |

## Questions auxquelles elle répond

> **« Qu'essayons-nous d'optimiser ? »**

## Décisions produites

**Aucune géométrique** — uniquement la **fonction objectif** du pipeline.

## Documents consommés

- [MATERIAL_INTELLIGENCE_ENGINE.md](./MATERIAL_INTELLIGENCE_ENGINE.md) — objectifs par matière
- [MANUFACTURING_INTELLIGENCE.md](./MANUFACTURING_INTELLIGENCE.md) — ManufacturingProfile Objectives
- Material Policy profiles (`policy_profiles.py` — référence future)

## Documents générés

- `EngineeringObjectives`

## Dépendances

- Amont : Étape 1 (Context)
- Aval : Analysis, tous les solvers (pondération compromis)

## Conditions de validation

| Condition | Action |
|-----------|--------|
| Au moins un objectif actif | Erreur |
| Poids normalisés | Recalcul auto |
| Conflit safety vs cost | Safety gagne — trace dans `rationale` |

## Évolutions futures

- Objectifs utilisateur explicites (slider « détail vs solidité »)
- Objectifs événementiels (série, rush — sans baisser safety)
- Apprentissage benchmark — ajuster poids par matière

---

# Étape 3 — Engineering Analysis

## Mission

**Diagnostiquer** le problème avant toute résolution géométrique. Calculs **conceptuels** — métriques, risques, indicateurs — alimentant les solvers sans imposer de valeurs finales.

## Entrées

- `EngineeringContext`
- `EngineeringObjectives`

## Sorties

**`EngineeringAnalysis`** :

```typescript
interface EngineeringAnalysis {
  metrics: {
    featureDensity: number;
    aspectRatio: number;
    estimatedStiffness: "low" | "medium" | "high";
    handlePressureEstimate: number;      // N conceptuel
    manufacturabilityScore: number;      // 0 – 1
    detailPreservationScore: number;     // 0 – 1
    estimatedPrintVolumeCm3?: number;
  };

  riskIndicators: RiskIndicator[];

  flags: AnalysisFlag[];   // ex. "large_cutter", "thin_walls", "high_detail"

  notes: string[];         // interne — jamais utilisateur
}

interface RiskIndicator {
  id: string;
  severity: "low" | "medium" | "high";
  domain: "blade" | "structure" | "ergonomics" | "manufacturing";
  description: string;
  ruleRefs?: string[];
}
```

### Exemples de calculs conceptuels

| Métrique | Usage aval |
|----------|------------|
| feature density | R-005, R-009 — simplification |
| aspect ratio | R-008 — grande taille |
| estimated stiffness | R-006 — seuil renfort |
| handle pressure | R-013 — prise doigts |
| manufacturability | R-016, R-019 — solver Manufacturing |
| detail preservation | R-004, R-005 — Blade Solver |
| risk indicators | Validation étape 8 |

## Questions auxquelles elle répond

> **« Quels sont les problèmes potentiels ? »**

## Décisions produites

**Aucune** — diagnostic uniquement. Les solvers **interprètent** l'analyse ; ils ne la remplacent pas.

## Documents consommés

- Drawing Interpretation (complexité, contours)
- Handbook — sections Dépendances / Influence par règle
- [ENGINEERING_INTELLIGENCE.md](./ENGINEERING_INTELLIGENCE.md) — matrice responsabilités

## Documents générés

- `EngineeringAnalysis`

## Dépendances

- Amont : Context, Objectives
- Aval : Blade, Structure, Ergonomics, Manufacturing solvers

## Conditions de validation

| Condition | Action |
|-----------|--------|
| Métriques calculables ou defaults | Warning + flag `incomplete_analysis` |
| Au moins un risk indicator si complexity high | Warning |
| Cohérence flags vs dimensions | Recalcul |

## Évolutions futures

- Simulation flexion simplifiée (mesh futur)
- Détection goulots filaires automatique (DIE phase 2)
- Analyse comparative benchmark (similar designs)

---

# Étape 4 — Blade Solver

## Mission

Résoudre la **lame** — premier solver géométrique. Détermine les paramètres de découpe optimaux au regard des objectifs et de l'analyse.

## Entrées

- `EngineeringContext`
- `EngineeringObjectives`
- `EngineeringAnalysis`

## Sorties

**`BladeDecisions`** — liste de `EngineeringDecision` :

| Decision `id` | Paramètres | Règles Handbook |
|---------------|------------|-----------------|
| `bladeHeight` | `bladeHeightMm` | [R-001](../engineering/RULES/R-001-blade-height.md) |
| `bladeThickness` | `bladeThicknessMm`, `solidityLabel` | [R-002](../engineering/RULES/R-002-blade-thickness.md) |
| `bladeBevel` | `bevelAngleDeg`, `bevelProfile` | [R-003](../engineering/RULES/R-003-blade-bevel.md) |
| `minRadius` | `minRadiusMm` | [R-004](../engineering/RULES/R-004-minimum-radius.md) |
| `minFeatureSize` | `minFeatureSizeMm`, `simplificationApplied` | [R-005](../engineering/RULES/R-005-minimum-printable-feature.md) |

## Questions auxquelles elle répond

> **« Quelle lame répond le mieux aux objectifs ? »**

## Décisions produites

- Hauteur lame utile
- Épaisseur lame (solidité Standard / Renforcée)
- Biseau / tranchant
- Rayon intérieur minimum
- Taille minimale de feature conservée ou simplifiée

Chaque décision : `ruleRefs`, `reason`, `parameters`, `confidence`, objectifs pondérés.

## Documents consommés

- [R-001 → R-005](../engineering/RULES/README.md)
- `EngineeringAnalysis.flags` — ex. `high_detail`, `thin_features`
- MaterialProfile — pression, grain matière

## Documents générés

- `BladeDecisions`

## Dépendances

- Amont : Context, Objectives, Analysis
- Aval : Structure Solver (enveloppe lame), Manufacturing (orientation)

## Conditions de validation

| Condition | Règle |
|-----------|-------|
| `bladeThicknessMm` ≥ minimum Handbook | R-002 |
| `minFeatureSizeMm` ≥ floor matière | R-005 + MaterialProfile |
| `minRadiusMm` ≥ floor FDM | R-004 |
| Conflit fidelity vs minFeatureSize | Compromis explicite — Principe 1 |
| `confidence: experimental` | Flag validation étape 8 |

## Évolutions futures

- Profils lame par `toolType` (tampon vs cutter)
- Lame variable selon zone contour
- Optimisation multi-candidate avec scoring

---

# Étape 5 — Structure Solver

## Mission

Garantir que l'outil sera **suffisamment robuste** pour l'usage visé — renforts, simplifications structurelles, marges — en s'appuyant sur la lame déjà résolue.

## Entrées

- `EngineeringContext`
- `EngineeringObjectives`
- `EngineeringAnalysis`
- `BladeDecisions`

## Sorties

**`StructureDecisions`** :

| Decision `id` | Paramètres | Règles Handbook |
|---------------|------------|-----------------|
| `reinforcementLevel` | `level`, `enabled` | [R-006](../engineering/STRUCTURE/R-006-reinforcement-threshold.md) |
| `reinforcementCount` | `ribCount` | [R-007](../engineering/STRUCTURE/R-007-reinforcement-density.md) |
| `reinforcementPattern` | `pattern`, `spacingMm` | R-007, [R-009](../engineering/STRUCTURE/R-009-flexible-geometry.md) |
| `largeCutterStiffness` | `stiffnessMode` | [R-008](../engineering/STRUCTURE/R-008-large-cutter-stiffness.md) |
| `geometrySimplification` | `factor`, `regions` | R-009, R-004 |

## Questions auxquelles elle répond

> **« Comment rendre l'outil suffisamment robuste ? »**

## Décisions produites

- Niveau de renfort (seuil activé ou non)
- Nombre et disposition des nervures
- Adaptation grande taille (> seuil mm)
- Simplification géométrique éventuelle (goulots, flexibilité)
- Marges de sécurité structurelles *(complétées par R-020 en Manufacturing)*

## Documents consommés

- [R-006 → R-009](../engineering/STRUCTURE/README.md)
- `BladeDecisions` — épaisseur, hauteur
- `EngineeringAnalysis.metrics.estimatedStiffness`
- MaterialProfile — `reinforcement_level`, pression

## Documents générés

- `StructureDecisions`

## Dépendances

- Amont : Blade Solver (**obligatoire**)
- Aval : Ergonomics (volume poignée), Manufacturing (volume matière)

## Conditions de validation

| Condition | Règle |
|-----------|-------|
| Renfort si stiffness low + large cutter | R-006, R-008 |
| `ribCount` cohérent avec largeur | R-007 |
| Simplification documentée si fidelity impactée | Principe 2 — trace objectifs |
| Pas de renfort si inutile (sur-ingénierie) | Compromis cost / manufacturability |

## Évolutions futures

- Renforts adaptatifs mesh (Tool Policy)
- Simulation déformation
- Patterns nervures par outil (tampon dos creux)

---

# Étape 6 — Ergonomics Solver

## Mission

Rendre l'outil **agréable à utiliser** — poignée, prise, chanfreins, visibilité Hero — sans compromettre la robustesse obtenue en amont.

## Entrées

- `EngineeringContext`
- `EngineeringObjectives`
- `EngineeringAnalysis`
- `BladeDecisions`
- `StructureDecisions`

## Sorties

**`ErgonomicsDecisions`** :

| Decision `id` | Paramètres | Règles Handbook |
|---------------|------------|-----------------|
| `handleProfile` | `profile`, `crossSection` | [R-010](../engineering/ERGONOMICS/R-010-handle-comfort.md) |
| `handleWidth` | `widthMm`, `scaleFactor` | [R-011](../engineering/ERGONOMICS/R-011-handle-width-scaling.md) |
| `handleVisibility` | `heroFraming`, `offsetMm` | [R-012](../engineering/ERGONOMICS/R-012-handle-visibility.md) |
| `fingerPressure` | `expectedForceN`, `gripZone` | [R-013](../engineering/ERGONOMICS/R-013-finger-pressure.md) |
| `upperChamfer` | `angleDeg`, `depthMm` | [R-014](../engineering/ERGONOMICS/R-014-upper-chamfer.md) |
| `lowerChamfer` | `angleDeg`, `depthMm` | [R-015](../engineering/ERGONOMICS/R-015-lower-chamfer.md) |

## Questions auxquelles elle répond

> **« Comment rendre l'outil agréable à utiliser ? »**

## Décisions produites

- Profil et largeur poignée (échelle vs largeur coupe)
- Zones de prise et pression doigts estimée
- Chanfreins haut (couronne) et bas (démoulage / découpe)
- Cadrage visibilité Hero (spec produit — pas mesh seul)

## Documents consommés

- [R-010 → R-015](../engineering/ERGONOMICS/README.md)
- `StructureDecisions` — encombrement nervures
- `EngineeringAnalysis.metrics.handlePressureEstimate`
- Objectif `comfort` — pondération étape 2

## Documents générés

- `ErgonomicsDecisions`

## Dépendances

- Amont : Structure Solver (**obligatoire**)
- Aval : Manufacturing Solver (orientation, encombrement Z)

## Conditions de validation

| Condition | Règle |
|-----------|-------|
| Poignée compatible largeur outil | R-011 |
| Chanfrein bas cohérent objectif cutting | R-015 |
| Conflit comfort vs robustness (poignée fine) | Compromis explicite |
| Hero visibility sans masquer lame | R-012 — spec UI |

## Évolutions futures

- Profils poignée personnalisés (empreinte main — futur)
- Ergonomie tampon (prise différente cutter)
- A/B Hero framing benchmark

---

# Étape 7 — Manufacturing Solver

## Mission

Déterminer la **meilleure recette de fabrication atelier** pour la géométrie conceptuellement figée — buse, filament, orientation, qualité, contrôles.

Cette étape **ne planifie pas** l'atelier. Elle ne produit **pas** de `ProductionPlan`. Elle résout **comment** fabriquer — pas **quand** ni **sur quelle machine**.

## Entrées

- `EngineeringContext`
- `EngineeringObjectives`
- `EngineeringAnalysis`
- `BladeDecisions`
- `StructureDecisions`
- `ErgonomicsDecisions`
- `ManufacturingProfile` (Material Profile)

## Sorties

**`ProductionRecipe`** (draft — verrouillage final après Validation + Manufacturing Intelligence) :

| Champ / Decision | Source Handbook |
|------------------|-----------------|
| `nozzle` | [R-016](../engineering/MANUFACTURING/R-016-recommended-nozzle.md) |
| `filament` | [R-018](../engineering/MANUFACTURING/R-018-preferred-filament.md) |
| `qualityProfile` / layer | [R-017](../engineering/MANUFACTURING/R-017-layer-height.md) |
| `orientation` | [R-019](../engineering/MANUFACTURING/R-019-print-orientation.md) |
| `qualityChecks` | R-020, ManufacturingProfile |
| `manufacturingNotes` | ManufacturingProfile Warnings / Recommendations |
| `estimatedPrintTime`, `estimatedMaterial`, `estimatedCost` | agrégats internes |
| `riskLevel` | agrégat solvers + analysis |

→ Schéma complet : [MANUFACTURING_INTELLIGENCE.md](./MANUFACTURING_INTELLIGENCE.md#sortie--productionrecipe)

Les decisions Engineering correspondantes :

| Decision `id` | Règle |
|---------------|-------|
| `recommendedNozzle` | R-016 |
| `layerHeight` | R-017 |
| `preferredFilament` | R-018 |
| `printOrientation` | R-019 |
| `safetyMargin` | R-020 |

## Questions auxquelles elle répond

> **« Quelle est la meilleure recette de fabrication ? »**

## Décisions produites

- Buse recommandée
- Filament et profil qualité
- Orientation plateau et supports
- Contrôles qualité atelier
- Notes fabrication (internes)
- Estimations temps / matière / coût

**Jamais :** `ProductionPlan`, choix imprimante, batch, expédition.

## Documents consommés

- [R-016 → R-020](../engineering/MANUFACTURING/README.md)
- [MANUFACTURING_INTELLIGENCE.md](./MANUFACTURING_INTELLIGENCE.md)
- Géométrie conceptuelle cumulée (Blade + Structure + Ergonomics)
- `ManufacturingProfile` — Food Contact, Kid Safe, …

## Documents générés

- `ProductionRecipe` (draft)
- Decisions Manufacturing (`recommendedNozzle`, …)

## Dépendances

- Amont : Ergonomics Solver (**obligatoire** — forme finale)
- Aval : Validation (étape 8)
- Post-pipeline : Manufacturing Intelligence **lock** recipe + ToolPolicy geometry ref

## Conditions de validation

| Condition | Règle |
|-----------|-------|
| Buse compatible min feature | R-016 + R-005 |
| Orientation sans support excessif | R-019 |
| Filament conforme ManufacturingProfile | Constraints |
| Food Contact → buse dédiée, QC FC | ManufacturingProfile |
| Estimations > 0 | Warning sinon |

## Évolutions futures

- 3MF multi-matériau
- Profils qualité Standard / Fine / Rush
- Post-traitement dans `futureOperations`
- Coût dynamique pricing Sprint 5.5

---

# Étape 8 — Validation

## Mission

Vérifier que l'ensemble de la chaîne est **cohérent**, **complet** et **atteint les objectifs** dans les contraintes — puis émettre la sortie officielle du pipeline.

## Entrées

- `EngineeringContext`
- `EngineeringObjectives`
- `EngineeringAnalysis`
- `BladeDecisions`
- `StructureDecisions`
- `ErgonomicsDecisions`
- `ProductionRecipe` (draft)

## Sorties

**`EngineeringDecisionSet`** — référence Tool Policy :

```typescript
interface EngineeringDecisionSet {
  context: EngineeringContext;       // snapshot figé
  objectives: EngineeringObjectives;
  analysis: EngineeringAnalysis;

  decisions: EngineeringDecision[];  // fusion Blade + Structure + Ergonomics + Manufacturing ids

  productionRecipe: ProductionRecipe; // validée — draft → validated

  validation: {
    passed: boolean;
    conflicts: ConflictRecord[];
    unsatisfiedConstraints: string[];
    objectivesScore: Record<EngineeringObjective, number>;
    aggregateConfidence: "high" | "medium" | "low" | "experimental";
  };

  handbookVersion: string;
  resolvedAt: string;
}
```

## Questions auxquelles elle répond

> **« La solution est-elle cohérente ? »**

## Décisions produites

**Aucune nouvelle décision géométrique** — consolidation, arbitrage final, rejet ou acceptation.

Actions possibles :

| Résultat | Action |
|----------|--------|
| Conflit résoluble | Ajuster paramètre + trace `ConflictRecord` |
| Conflit irresoluble | `passed: false` — pipeline échoue proprement |
| Objectif non atteint | Warning + baisse `objectivesScore` |
| `experimental` dominant | Gate production default off |

## Documents consommés

- Tous les artefacts étapes 1 → 7
- Handbook — graphe Dépendances / Influence
- [ENGINEERING_INTELLIGENCE.md](./ENGINEERING_INTELLIGENCE.md) — formats

## Documents générés

- `EngineeringDecisionSet`
- `ProductionRecipe` statut `validated` (embedded)
- Logs validation / conflits (debug)

## Dépendances

- Amont : **toutes** les étapes 1 → 7
- Aval : Tool Policy, Companion, Benchmark, Manufacturing Intelligence

## Conditions de validation

### Conflits de règles

| Exemple | Résolution |
|---------|------------|
| R-005 simplification vs R-004 rayon min | Priorité objectifs + trace |
| R-008 renfort vs R-011 poignée large | Compromis robustness / comfort |
| R-019 orientation vs R-012 Hero | Orientation production gagne — Hero adapté |

### Contraintes non satisfaites

- ManufacturingProfile Constraints violées → **échec**
- Dimensions hors limites atelier → **échec**
- Material floor feature size non respecté → **échec**

### Objectifs atteints

Score par objectif (0 – 1) — seuil minimum configurable par matière.

### Niveau de confiance

Agrégation des `confidence` par decision — règle 🟠/🔵 majoritaire → gate benchmark.

## Évolutions futures

- Boucle de re-solve ciblée (re-run solver conflictuel uniquement)
- Validation simulation mesh
- Signature cryptographique DecisionSet commande
- Rapport validation PDF atelier

---

## Relation avec les autres couches

| Couche | Rôle vs ce pipeline |
|--------|---------------------|
| **Tool Policy** | Consomme `EngineeringDecisionSet.decisions` → mesh |
| **Manufacturing Intelligence** | Reçoit DecisionSet + mesh figé → **lock** `ProductionRecipe` |
| **Production Intelligence** | **Hors pipeline** — `ProductionPlan` uniquement |
| **Companion** | Consomme `decisions[].ruleRefs` + Handbook bénéfices |
| **Benchmark** | Valide decisions + confiance |

```
Engineering Decision Pipeline
        ↓
EngineeringDecisionSet + ProductionRecipe (validated)
        ↓
Tool Policy (mesh)
        ↓
Manufacturing Intelligence (recipe locked, geometry ref)
        ↓
Production Intelligence (futur)
```

---

## MVP implémentation (sprint code suivant)

Priorité decisions — alignée Handbook impact :

| Priorité | Solver | Decision ids |
|----------|--------|--------------|
| P0 | Blade | `bladeHeight`, `bladeThickness`, `minFeatureSize` |
| P0 | Structure | `reinforcementLevel`, `reinforcementCount` |
| P0 | Manufacturing | `recommendedNozzle`, `printOrientation`, `safetyMargin` |
| P1 | Blade | `minRadius`, `bladeBevel` |
| P1 | Structure | `largeCutterStiffness`, `reinforcementPattern` |
| P2 | Ergonomics | `handleProfile`, `handleWidth`, `lowerChamfer` |
| P2 | Manufacturing | `layerHeight`, `preferredFilament` |
| P3 | Ergonomics | R-010 → R-015 restants |

**Interface cible :**

```python
def resolve_engineering(context: EngineeringContext) -> EngineeringDecisionSet:
    objectives = derive_objectives(context)
    analysis = analyze(context, objectives)
    blade = solve_blade(context, objectives, analysis)
    structure = solve_structure(context, objectives, analysis, blade)
    ergonomics = solve_ergonomics(context, objectives, analysis, blade, structure)
    recipe = solve_manufacturing(context, objectives, analysis, blade, structure, ergonomics)
    return validate_and_assemble(
        context, objectives, analysis,
        blade, structure, ergonomics, recipe,
    )
```

---

## Points ouverts

| # | Question |
|---|----------|
| 1 | Re-solve loop : combien d'itérations max en validation ? |
| 2 | `ProductionRecipe` dans DecisionSet vs artefact séparé — persistance manifest |
| 3 | Tampons : pipeline complet ou sous-ensemble solvers ? |
| 4 | Analysis sans DIE mature — defaults acceptables MVP ? |
| 5 | Scoring objectifs : formule explicite ou heuristique par matière ? |

---

## Documents liés

- [ENGINEERING_INTELLIGENCE.md](./ENGINEERING_INTELLIGENCE.md) — responsabilités, formats
- [CUTTERLAB_ENGINEERING_HANDBOOK.md](../engineering/CUTTERLAB_ENGINEERING_HANDBOOK.md) — R-001 → R-020
- [MANUFACTURING_INTELLIGENCE.md](./MANUFACTURING_INTELLIGENCE.md) — ProductionRecipe, lock atelier
- [MATERIAL_INTELLIGENCE_ENGINE.md](./MATERIAL_INTELLIGENCE_ENGINE.md) — objectifs matière
- [ROADMAP.md](../../ROADMAP.md)

---

## Résumé

| | |
|---|---|
| **Nature** | Résolution progressive — pas application mécanique de règles |
| **Étapes** | 8 — Context → Objectives → Analysis → 4 solvers → Validation |
| **Sortie** | `EngineeringDecisionSet` + `ProductionRecipe` validée |
| **Principe 1** | Meilleur compromis entre objectifs actifs |
| **Principe 2** | Chaque décision explicable — ruleRefs, objectifs, contraintes |
| **Usage** | Plan d'implémentation direct du moteur Engineering Intelligence |

**Ce document est la feuille de route du futur moteur — le Handbook dit *quoi* savoir ; ce pipeline dit *comment* réfléchir.**

---

## Évolution — Engineering Resolution Loop

Le pipeline est conçu pour accueillir ultérieurement une [Engineering Resolution Loop](./ENGINEERING_RESOLUTION_LOOP.md) — résolution itérative par solvers ciblés, sans repartir de zéro. **Hors scope MVP** ; séquence séquentielle inchangée pour l'implémentation initiale.
