# Engineering Resolution Loop

**Type :** architecture moteur / résolution itérative  
**Date :** juillet 2026  
**Statut :** documentation prospective — Sprint 6.4 bis  
**Public :** développeurs moteur Python, benchmark, ops  
**Contexte :** [ENGINEERING_DECISION_PIPELINE.md](./ENGINEERING_DECISION_PIPELINE.md) · [ENGINEERING_INTELLIGENCE.md](./ENGINEERING_INTELLIGENCE.md) · [Engineering Handbook v1.1](../engineering/CUTTERLAB_ENGINEERING_HANDBOOK.md)

---

## Résumé

Le [Decision Pipeline](./ENGINEERING_DECISION_PIPELINE.md) décrit une séquence **volontairement simple** pour le MVP.

Ce document formalise l'**évolution naturelle** : un solver aval peut demander à un solver amont de **revoir** une décision. Le moteur **itère** jusqu'à un compromis satisfaisant — sans repartir de zéro.

**MVP : cette boucle n'est pas implémentée.** Le pipeline reste strictement séquentiel. Ce document prépare le système expert de demain.

---

## Philosophie

Engineering Intelligence **ne cherche pas une solution**.

Il cherche le **meilleur compromis**.

Une solution suit ce cycle :

```
proposée
    ↓
évaluée
    ↓
améliorée
    ↓
réévaluée
    ↓
validée
```

> **La première solution valide n'est pas forcément la meilleure.**

Le pipeline séquentiel produit une **première candidate**. La Resolution Loop **l'améliore** tant que le gain justifie le coût de calcul.

---

## Compatibilité MVP

| Mode | Comportement |
|------|--------------|
| **MVP (Sprint 6.5+)** | Pipeline séquentiel unique — Context → … → Validation → `EngineeringDecisionSet` |
| **Post-MVP** | Pipeline + Evaluation Loop — solvers ciblés relancés si score insuffisant |

**Invariant MVP :** aucune itération, aucun `CandidateSolution` persisté, aucun score multi-objectif runtime.

→ Le pipeline est conçu pour accueillir ultérieurement cette boucle sans refactor structurel.

---

## CandidateSolution

Objet conceptuel **interne au moteur** — jamais exposé au client, Companion ou UI.

Représente l'**état complet de conception** à un instant donné (itération *n*).

```typescript
interface CandidateSolution {
  /** Numéro d'itération — 0 = première passe pipeline */
  iteration: number;

  /** Identifiant stable pour traçabilité benchmark */
  candidateId: string;

  /** Artefacts pipeline — snapshot à cette itération */
  context: EngineeringContext;
  objectives: EngineeringObjectives;
  analysis: EngineeringAnalysis;
  blade: BladeDecisions;
  structure: StructureDecisions;
  ergonomics: ErgonomicsDecisions;
  productionRecipe: ProductionRecipe;  // draft

  /** Rempli après évaluation — absent avant premier evaluate() */
  evaluation?: EngineeringEvaluation;

  /** Solver relancé lors de la dernière amélioration — null si iteration 0 */
  lastRetriedSolver?: SolverId;

  createdAt: string;
}

type SolverId =
  | "blade"
  | "structure"
  | "ergonomics"
  | "manufacturing";
```

### Rôle

| Propriété | Usage |
|-----------|-------|
| `iteration` | Compteur garde-fou + benchmark |
| `candidateId` | Comparer Candidate 1 vs 2 vs 3 |
| Artefacts embarqués | Relance ciblée sans re-run complet |
| `evaluation` | Décision continuer / valider / fallback |
| `lastRetriedSolver` | Détection oscillation |

---

## EngineeringEvaluation

### Mission

Mesurer la **qualité** d'une `CandidateSolution`.

**Ne jamais produire un simple PASS / FAIL.**

L'évaluation est **graduée** — scores par objectif, conflits résiduels, suggestions d'amélioration.

```typescript
interface EngineeringEvaluation {
  /** Score par objectif actif — 0.0 (échec) à 1.0 (optimal relatif) */
  objectiveScores: Record<EngineeringObjective, number>;

  /** Agrégat pondéré — aligné EngineeringObjectives.weights */
  overallScore: number;

  /** Confiance agrégée — alignée Handbook 🟢🟡🟠🔵 */
  confidence: "high" | "medium" | "low" | "experimental";

  /** Conflits non résolus — ex. robustness vs fidelity */
  remainingConflicts: ConflictRecord[];

  /** Pistes pour la prochaine itération — cible un solver */
  improvementSuggestions: ImprovementSuggestion[];

  /** Seuils utilisés pour cette évaluation */
  thresholds: {
    overallMinimum: number;
    perObjectiveMinimum: Partial<Record<EngineeringObjective, number>>;
  };

  evaluatedAt: string;
}

interface ImprovementSuggestion {
  /** Solver à relancer en priorité */
  targetSolver: SolverId;

  /** Objectif(s) sous le seuil */
  objectives: EngineeringObjective[];

  /** Action conceptuelle — jamais affichée utilisateur */
  hint: string;

  /** Paramètre(s) à ajuster — ex. bladeThicknessMm +0.1 */
  parameterHints?: Record<string, unknown>;

  ruleRefs?: string[];
}
```

### Objectifs scorés (exemples)

| Objectif | Indice de qualité (conceptuel) |
|----------|-------------------------------|
| **fidelity** | Préservation détail vs simplification appliquée |
| **cutting** | Cohérence lame / chanfreins / tranchant |
| **robustness** | Rigidité estimée, renforts, épaisseur lame |
| **comfort** | Poignée, prise, pression doigts |
| **cleaning** | Démoulage, rayons, chanfreins bas |
| **safety** | Marges, arêtes *(futur Kid Safe)* |
| **manufacturability** | Orientation, supports, min feature |
| **cost** | Volume matière, temps impression estimés |

Chaque score ∈ **[0, 1]**. Le calcul exact est **heuristique par matière** — à implémenter post-MVP ; la forme est figée ici.

### `overallScore`

Moyenne pondérée des `objectiveScores` selon `EngineeringObjectives.active[].weight`.

Une candidate peut avoir `overallScore` acceptable mais un objectif critique sous seuil (ex. **safety**) → **non validable** malgré l'agrégat.

---

## Boucle de résolution

### Flux

```
Decision Pipeline (première passe)
        ↓
CandidateSolution (iteration 0)
        ↓
Engineering Evaluation
        ↓
    Score suffisant ?
    /              \
  oui              non
   ↓                ↓
Validation      Identifier solver responsable
finale               ↓
   ↓            Relancer UNIQUEMENT ce solver
   ↓                 ↓
   ↓            Nouvelle CandidateSolution (iteration n+1)
   ↓                 ↓
   ↓            Nouvelle Evaluation
   ↓                 ↓
   └───────── (retour score suffisant ?)
        ↓
EngineeringDecisionSet
        ↓
Tool Policy → Manufacturing Intelligence → …
```

### Règles de la boucle

| Règle | Description |
|-------|-------------|
| **Pas de restart complet** | Context, Objectives, Analysis ne sont **pas** recalculés sauf invalidation explicite amont |
| **Solver ciblé** | Une suggestion pointe **un** `targetSolver` — pas tous les solvers |
| **Cascade locale** | Relancer Structure peut invalider Ergonomics + Manufacturing **en aval** de ce solver — pas Blade si non impliqué |
| **Meilleur candidat conservé** | Si limite atteinte, émettre le candidat au **meilleur `overallScore`** rencontré |
| **Traçabilité** | Chaque itération loguée — benchmark futur |

### Identification du solver responsable

Priorité des `improvementSuggestions` :

1. Objectif le plus sous seuil (poids × écart)
2. `targetSolver` explicite dans la suggestion
3. Graphe de dépendances pipeline (Blade → Structure → Ergonomics → Manufacturing)

Exemple : `robustness` faible + lame fine → **Blade Solver**  
Exemple : `manufacturability` faible + orientation impossible → **Manufacturing Solver** (sans toucher Blade si scores lame OK)

---

## Exemple complet — épaisseur lame

Scénario : cutter argile, largeur 110 mm.

```
Itération 0 — Pipeline séquentiel
──────────────────────────────────
Blade Solver        → bladeThickness = 0.5 mm
Structure Solver    → renforts standard
Evaluation          → robustness = 0.63  (seuil 0.75)
                      suggestion: "Augmenter légèrement l'épaisseur"
                      targetSolver: blade

Itération 1 — Relance Blade uniquement
──────────────────────────────────────
Blade Solver        → bladeThickness = 0.6 mm  (+0.1 mm)
Structure Solver    → (recalcul si cascade — renforts inchangés)
Evaluation          → robustness = 0.89
                      overallScore = 0.84
                      remainingConflicts: []

Validation finale   → EngineeringDecisionSet
                      trace: 2 candidates, retained iteration 1
```

**Companion (futur) :** « Nous avons renforcé votre outil pour mieux supporter la pression sur la terre. » — une seule narration, pas deux itérations visibles.

---

## Architecture globale

```
Engineering Context
        ↓
Decision Pipeline (première candidate)
        ↓
Candidate Solution
        ↓
Engineering Evaluation
        ↓
    Suffisant ?
    /         \
  oui          non
   ↓            ↓
   ↓       Solver ciblé
   ↓            ↓
   ↓       Nouvelle Candidate Solution
   ↓            ↓
   └────── (boucle)
        ↓
EngineeringDecisionSet
        ↓
Tool Policy
        ↓
Manufacturing Intelligence
```

---

## Limites et garde-fous

### Nombre maximum d'itérations

| Paramètre | Valeur proposée | Notes |
|-----------|-----------------|-------|
| `MAX_ITERATIONS` | **5** | Au-delà — fallback meilleur candidat |
| `MAX_RETRIES_PER_SOLVER` | **2** | Évite ping-pong Blade ↔ Structure |

Configurable par matière / toolType en production.

### Prévention des boucles infinies

- Compteur global `iteration` hard stop
- Compteur par `SolverId` dans la session de résolution
- Hash signature `(solver + paramètres clés)` — si identique à itération précédente → **stop**

### Détection d'oscillation

Pattern détecté :

```
iteration n:   blade 0.5 mm → robustness 0.63
iteration n+1: blade 0.6 mm → fidelity 0.55  (simplification inverse demandée)
iteration n+2: blade 0.5 mm → …
```

Actions :

1. Marquer conflit **structurel** dans `remainingConflicts`
2. Appliquer **arbitrage objectifs** (priorité Material Intelligence)
3. Conserver meilleur `overallScore` — ne pas osciller indéfiniment

### Fallback

Si après `MAX_ITERATIONS` le seuil n'est pas atteint :

| Situation | Fallback |
|-----------|----------|
| Meilleur candidat ≥ seuil « acceptable » (ex. 0.70) | Émettre avec `confidence: medium` + log |
| Meilleur candidat < seuil acceptable | Émettre avec warning ops — gate production selon matière |
| Violation ManufacturingProfile Constraint | **Échec** — pas de fallback silencieux |
| Oscillation non résolue | Meilleur candidat + conflit documenté |

**Toujours conserver** `bestCandidate` en mémoire pendant la boucle — jamais perdre une solution meilleure que la dernière itération.

---

## Relation avec le Benchmark (CBG)

Le benchmark pourra **comparer plusieurs candidates** d'une même résolution :

| Usage | Description |
|-------|-------------|
| **Candidate 1 vs 2 vs 3** | Pourquoi le moteur a retenu la solution finale |
| **Scores par objectif** | Corréler `objectiveScores` avec métriques mesh / gold |
| **Itérations vs qualité** | Courbe convergence — tuning heuristiques |
| **Oscillations détectées** | Corpus `failure_cases/` — améliorer Handbook |
| **Confiance remontée** | Runs stables sur N candidates → 🟠→🟢 |

Artefacts exportables (interne) :

```typescript
interface ResolutionTrace {
  contextId: string;
  candidates: CandidateSolution[];   // toutes itérations
  retainedCandidateId: string;
  stopReason: "threshold_met" | "max_iterations" | "oscillation" | "constraint_failure";
  totalIterations: number;
}
```

→ [benchmark/README.md](../../benchmark/README.md)

Le Companion **ne voit jamais** cette trace — uniquement la décision retenue.

---

## Interface cible (post-MVP)

Extension conceptuelle du pipeline MVP :

```python
def resolve_engineering(context: EngineeringContext) -> EngineeringDecisionSet:
    candidate = run_pipeline_once(context)          # MVP path
    candidate = candidate_from_pipeline(context)    # iteration 0

    best = candidate
    for iteration in range(MAX_ITERATIONS):
        evaluation = evaluate(candidate)
        candidate.evaluation = evaluation

        if is_sufficient(evaluation):
            return validate_and_emit(candidate)

        if evaluation.overallScore > best.evaluation.overallScore:
            best = candidate

        if detect_oscillation(candidate, history):
            break

        candidate = retry_solver(
            candidate,
            evaluation.improvementSuggestions[0].targetSolver,
        )

    return validate_and_emit(best, fallback=True)
```

**MVP :** `run_pipeline_once` + `validate_and_emit` — pas de boucle.

---

## Points ouverts

| # | Question |
|---|----------|
| 1 | Seuils `overallMinimum` / par objectif — constants Handbook ou MaterialProfile ? |
| 2 | Relancer Structure après Blade — recalc Ergonomics automatique ou lazy ? |
| 3 | Persistance `ResolutionTrace` — manifest debug vs PostgreSQL commande |
| 4 | Gate production : fallback `confidence: medium` autorisé ou non ? |
| 5 | Coût CPU — budget temps max par résolution Atelier live |

---

## Documents liés

- [ENGINEERING_DECISION_PIPELINE.md](./ENGINEERING_DECISION_PIPELINE.md) — séquence MVP (non modifiée)
- [ENGINEERING_INTELLIGENCE.md](./ENGINEERING_INTELLIGENCE.md) — formats, responsabilités
- [MANUFACTURING_INTELLIGENCE.md](./MANUFACTURING_INTELLIGENCE.md) — lock ProductionRecipe
- [FUTURE_IDEAS.md](../../FUTURE_IDEAS.md) — idées hors fabrication immédiate
- [ROADMAP.md](../../ROADMAP.md)

---

## Résumé

| | |
|---|---|
| **Nature** | Amélioration itérative — pas recherche de première solution valide |
| **Artefacts** | `CandidateSolution`, `EngineeringEvaluation` |
| **Boucle** | Evaluate → suffisant ? → sinon solver ciblé → nouvelle candidate |
| **MVP** | **Hors scope** — pipeline séquentiel inchangé |
| **Benchmark** | Comparaison multi-candidates + `ResolutionTrace` |
| **Garde-fous** | Max iterations, anti-oscillation, meilleur candidat conservé |

**Le Decision Pipeline pose la question une fois. La Resolution Loop améliore la réponse jusqu'au compromis optimal.**
