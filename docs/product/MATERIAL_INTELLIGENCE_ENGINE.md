# Material Intelligence — Spec produit & architecture

**Type :** architecture produit / moteur  
**Date :** juillet 2026  
**Statut :** documentation clôturée (6.1 + 6.1 bis) — **aucune implémentation Sprint 6.2 avant validation doc**  
**Décision d'architecture :** [ADR-023 — Material Intelligence](../adr/023-material-intelligence-engine.md)  
**Public :** produit, moteur Python, Atelier web, Companion  
**Contexte :** ADR-008 (Registry), ADR-019 (Living Workshop), ADR-020 (ToolDesign), ADR-021 (DIE)

---

## Hiérarchie documentaire

| Document | Rôle |
|----------|------|
| **[ADR-023](../adr/023-material-intelligence-engine.md)** | Décision d'architecture — vision, terminologie produit vs interne |
| **Ce document** | Spec complète — cartes matière, Companion, policies internes, migration, Sprint 6 |

---

## Terminologie — à retenir

| Terme | Nature | Usage |
|-------|--------|-------|
| **Material Intelligence™** | Produit | Fonctionnalité visible — Companion, Atelier, marketing |
| **Material Intent** | Produit | Choix utilisateur dans le configurateur |
| **MaterialPolicy** | Architecture | Paramètres internes calculés — **jamais nommé à l'utilisateur** |
| **ToolPolicy** | Architecture | Traduction géométrique par type d'outil |

> **Material Intelligence™** = ce que l'utilisateur perçoit.  
> **MaterialPolicy** = ce que le moteur calcule.

---

## Material Intelligence™

Material Intelligence™ est l'une des **innovations principales** de Cutterlab.

L'utilisateur n'a pas besoin de connaître :

- l'épaisseur de lame,
- les renforts,
- les paramètres d'impression,
- les contraintes mécaniques.

Il décrit simplement son intention.

Material Intelligence™ transforme cette intention en outil optimisé.

**Exemple de formulation produit :**

> « Cutterlab Material Intelligence adapte automatiquement votre outil à la matière que vous souhaitez découper. »

---

## Résumé exécutif

Cutterlab abandonne l'organisation du configurateur autour des **métiers** (céramiste, pâtissier, hobbyiste…) au profit des **matières** que l'utilisateur souhaite découper ou modeler.

```
Avant :  Import → Outil → Usage (métier) → Réglages
Après :  Import → Outil → « Que souhaitez-vous découper ? » → Material Intelligence™ → Fabrication
```

L'utilisateur exprime une **Material Intent**.

Material Intelligence™ applique silencieusement les optimisations adaptées.

Le Companion (Journal Atelier) parle comme un **artisan expérimenté** — bénéfices uniquement.

---

## 1 — Les trois niveaux

```
Utilisateur
    ↓
Material Intent          ← « Que souhaitez-vous découper ? »
    ↓
Material Intelligence™   ← intelligence métier (fonctionnalité produit)
    ↓
MaterialPolicy           ← paramètres internes calculés (architecture)
    ↓
ToolPolicy               ← traduction par outil (architecture)
    ↓
Manufacturing Intelligence → ProductionRecipe
    ↓
Production Intelligence    ← orchestration (hors MVP)
```

| Niveau | Question | Visibilité |
|--------|----------|------------|
| **Material Intent** | Dans quelle matière veut-il travailler ? | Cartes UI — 4 familles MVP |
| **Material Intelligence™** | Comment optimiser pour cette matière ? | Perçu via Hero, prix, Companion |
| **MaterialPolicy** | Quels paramètres appliquer ? | **Interne — jamais exposé** |
| **ToolPolicy** | Comment traduire pour cet outil ? | **Interne** |
| **Manufacturing Intelligence** | Comment fabriquer au mieux ? | **Interne** — [MANUFACTURING_INTELLIGENCE.md](./MANUFACTURING_INTELLIGENCE.md) |
| **Production Intelligence** | Comment organiser la prod ? | **Interne** — hors MVP — [PRODUCTION_INTELLIGENCE.md](./PRODUCTION_INTELLIGENCE.md) |

Material Intelligence™ représente **l'intelligence métier**.

MaterialPolicy représente **les paramètres internes calculés**.

---

## 2 — Question officielle du configurateur

**Formulation retenue :**

> **« Que souhaitez-vous découper ? »**

### Pourquoi cette formulation ?

Cutterlab demande une **intention**, pas une expertise technique.

| Formulation écartée | Pourquoi l'éviter |
|---------------------|-------------------|
| « Quel est votre métier ? » | Le métier ne détermine pas la fabrication — deux céramistes en porcelaine et paper clay ont des besoins opposés |
| « Quel est votre usage ? » | Vocabulaire produit interne — l'utilisateur ne pense pas en « usage » |
| « Quel matériau utilisez-vous ? » | Confond matière de travail et matériau d'impression 3D — demande une expertise technique |

La bonne question invite l'utilisateur à **se reconnaître** dans des exemples concrets :

*Terre, biscuits, pâte à modeler, Fimo®…*

---

## 3 — Les quatre cartes matière du MVP

Le MVP expose **quatre cartes**. Les **exemples** sont l'élément principal — ils permettent à l'utilisateur de s'identifier immédiatement.

---

### 🏺 Argile

**Terre, grès, porcelaine…**

*Profil interne (architecture — non visible) :* pression élevée, renforts structurels, démoulage modéré, bon niveau de détail.

**Companion :**
> « Votre outil a été adapté pour l'argile. »  
> « Nous avons renforcé votre outil pour mieux supporter la pression sur la terre. »

---

### 🍪 Pâte alimentaire

**Biscuits, pâte à sucre, pâte d'amande…**

*Profil interne :* parois adaptées, démoulage facilité, détails limités post-cuisson, matériaux imprimables alimentaires.

**Companion :**
> « Material Intelligence a adapté votre outil à la pâte alimentaire. »  
> « Les parois ont été ajustées pour un démoulage plus fiable après cuisson. »

---

### 🎨 Pâte créative

**Pâte à modeler, pâte autodurcissante, pâte à sel…**

*Profil interne :* outil léger, renforts modérés, simplification micro-détails, usage loisir.

**Companion :**
> « Votre outil a été pensé pour la pâte créative. »  
> « Il reste léger à l'usage tout en conservant une forme nette. »

---

### 🧩 Argile polymère

**Fimo®, Cernit®, Sculpey®…**

*Profil interne :* lame fine, coupe nette, hauteur réduite, détails fins autorisés.

**Companion :**
> « Votre outil a été adapté pour l'argile polymère. »  
> « Nous avons privilégié une découpe plus nette. »

---

## 4 — Philosophie

### 4.1 Intention, pas configuration

| Principe | Description |
|----------|-------------|
| **Intention matière** | L'utilisateur dit *ce qu'il veut créer*, pas *qui il est* |
| **Intelligence silencieuse** | Material Intelligence™ dérive la majorité des paramètres sans les exposer |
| **Contrôle limité** | Taille, hauteur, robustesse (si conservée), réglages avancés optionnels |
| **Narration artisan** | Le Companion explique les bénéfices — jamais l'architecture interne |
| **Indépendance outil** | Cutter, tampon, rouleau, rib — même Material Intelligence™ |

### 4.2 Ce que la matière change réellement

Ce n'est pas le métier qui influence l'épaisseur de lame ou les renforts — ce sont les propriétés physiques :

| Propriété matière | Impact fabrication typique |
|-------------------|---------------------------|
| Dureté / fragilité | Épaisseur paroi, renforts |
| Adhérence / démoulage | Angles de draft, hauteur de coupe |
| Épaisseur de travail | Hauteur utile, profondeur de coupe |
| Déformation au pressage | Robustesse structurelle |
| Niveau de détail réaliste | Taille minimale de feature, simplification |

### 4.3 Invariants

- **Drawing Interpretation (ADR-021)** — indépendante de la matière.
- **Hero Renderer** gelé — présentation visuelle séparée.
- **Prix = conséquence** (Sprint 5.5) — Material Intelligence influence le prix, pas l'inverse.
- **ADR-009** — cacher la complexité technique.

---

## 5 — Companion & Journal Atelier

### 5.1 Voix artisan

Le Companion parle comme un **artisan expérimenté**.

Il explique les **bénéfices**. Jamais les paramètres. Jamais les noms d'architecture.

| ❌ Interdit | ✅ Autorisé |
|------------|------------|
| « Épaisseur de lame = 0,8 mm » | « Votre outil a été adapté pour l'argile. » |
| « Nous avons appliqué ClayPolicy. » | « Les parois ont été renforcées pour améliorer la découpe. » |
| « Material Policy appliquée. » | « Nous avons privilégié une découpe plus nette. » |
| « wall_thickness = 2,1 mm » | « Material Intelligence a adapté votre outil à la pâte alimentaire. » |
| « draft_angle = 3° » | « Les parois ont été adaptées pour un démoulage plus fiable. » |

### 5.2 Événements Journal (concept)

Les messages utilisateur sont dérivés de Material Intelligence™ — les noms d'événements restent internes :

| Événement interne | Message Companion (exemple) |
|-------------------|----------------------------|
| `MaterialSelected` | « Vous travaillez avec de l'argile — l'outil s'adapte en conséquence. » |
| `MaterialPolicyApplied` | « Les parois ont été renforcées pour améliorer la découpe. » |
| `MaterialConflictResolved` | « Certains détails très fins ont été légèrement simplifiés pour tenir dans la matière choisie. » |

### 5.3 Lien Sprint 5.4

[SPRINT_5_USAGE_OPTIMIZATION_JOURNAL.md](./SPRINT_5_USAGE_OPTIMIZATION_JOURNAL.md) définit le **ton** artisan.

Sprint 6.4 reconnecte le Journal à Material Intelligence™ — plus à « usage métier ».

---

## 6 — Paramètres visibles vs cachés

### 6.1 Paramètres visibles (MVP)

| Paramètre | Contrôle | Notes |
|-----------|----------|-------|
| **Taille** | Slider (ex. 6–15 cm) | Inchangé — Sprint 5.3 |
| **Hauteur** | Slider ou preset | Peut être partiellement guidé par Material Intelligence™ |
| **Robustesse** | Slider ou toggle | Agrège renforts + parois — *point ouvert ADR-023* |
| **Réglages avancés** | Panneau repliable (optionnel) | Sous-ensemble explicite — pas dump technique |

### 6.2 Paramètres cachés (Material Intelligence™ — jamais affichés)

- Épaisseur de lame
- Épaisseur minimale imprimable
- Angles de démoulage
- Simplification contour
- Taille minimale de feature
- Profil poignée
- Niveau de détail interne
- Coefficients pricing matière

L'utilisateur perçoit l'effet via Hero, robustesse et prix — pas via une liste de réglages.

### 6.3 Interaction visible ↔ intelligence

| Action utilisateur | Effet Material Intelligence™ |
|--------------------|------------------------------|
| Change taille | Recalcule parois, renforts, prix |
| Change hauteur | Recalcule lame, hauteur de coupe, prix |
| Change robustesse | Ajuste le niveau de renfort |
| Change matière | **Reset complet** — regénération obligatoire |

---

## 7 — Architecture interne

*Cette section est destinée aux développeurs. Les termes MaterialPolicy et ToolPolicy n'apparaissent jamais dans l'UI.*

### 7.1 Pipeline complet (avec ADR-021)

```
Image / SVG
    ↓
Drawing Interpretation Engine (ADR-021)
    ↓
Drawing Intent + ToolDesign.toolType
    ↓
MaterialIntent
    ↓
Material Intelligence™
    ↓
MaterialPolicy
    ↓
ToolPolicy
    ↓
Manufacturing Intelligence → ProductionRecipe
    ↓
Production Intelligence (hors MVP)
```

### 7.2 Modèle ToolDesign (ADR-020)

```typescript
type MaterialIntent =
  | "clay"
  | "food_dough"
  | "creative_dough"
  | "polymer_clay";

interface ToolDesign {
  // … champs existants
  materialIntent: MaterialIntent;  // remplace useCase / usage preset
}
```

### 7.3 Material Policies (implémentation interne)

Chaque famille possède une policy interne — **jamais nommée à l'utilisateur** :

| MaterialIntent | Policy interne |
|----------------|----------------|
| `clay` | `ClayPolicy` |
| `food_dough` | `FoodDoughPolicy` |
| `creative_dough` | `CreativeDoughPolicy` |
| `polymer_clay` | `PolymerClayPolicy` |

Une policy produit un **MaterialParameters** exécutable par le moteur.

#### Dimensions — exemple ClayPolicy (interne)

| Paramètre | Visible UI |
|-----------|------------|
| `cutting_height_mm` | Partiellement (slider hauteur) |
| `blade_thickness_mm` | Non |
| `min_printable_thickness_mm` | Non |
| `wall_thickness_mm` | Non (agrégat → robustesse) |
| `reinforcement_level` | Partiellement (robustesse) |
| `min_feature_size_mm` | Non |
| `draft_angle_deg` | Non |
| `simplification_factor` | Non |

#### Matrice MVP (synthèse interne)

| Dimension | Argile | Pâte alimentaire | Pâte créative | Argile polymère |
|-----------|--------|------------------|---------------|-----------------|
| Renforts | Élevé | Modéré | Faible | Modéré |
| Lame | Standard | Standard | Standard | Fine |
| Hauteur coupe | Élevée | Modérée | Modérée | Faible |
| Détail min | Modéré | Grossier | Modéré | Fin |
| Démoulage | Modéré | Facile | Facile | Net |

*Valeurs numériques — calibration Sprint 6.2.*

**Référence règles :** chaque paramètre Material Policy doit pouvoir être relié au [Cutterlab Engineering Handbook](../engineering/CUTTERLAB_ENGINEERING_HANDBOOK.md) (R-001→R-020).

**Engineering Intelligence :** résolution géométrique — voir [ENGINEERING_INTELLIGENCE.md](./ENGINEERING_INTELLIGENCE.md) (Sprint 6.3). Material Policy fournit contraintes ; Engineering Intelligence produit `EngineeringDecisionSet`.

#### Résolution silencieuse

```
MaterialIntent (UI)
    ↓
MaterialPolicy.resolve(intent, toolType, userVisibleOverrides)
    ↓
MaterialParameters (interne)
    ↓
ToolPolicy.apply(drawingIntent, materialParameters)
    ↓
Regénération Hero + prix
    ↓
Companion → message bénéfice (pas de référence policy)
```

### 7.4 Tool Policies

| Outil | Influence Material Intelligence™ | ToolPolicy spécifique |
|-------|----------------------------------|------------------------|
| **Cutter** | Lame, hauteur, renforts, démoulage | Contour fidelity, inside/outside |
| **Tampon contour** | Profondeur estampage, parois | Relief, bord net |
| **Tampon plein** | Épaisseur face, renforts dos | Surface plane, attache |
| **Rouleau** *(futur)* | Diamètre, profondeur motif | Répétition périodique |
| **Rib** *(futur)* | Épaisseur lame, flexibilité | Profil courbe |

**Invariant :** MaterialPolicy amont de ToolPolicy. Cutter et tampon sur la même argile partagent la même résolution interne.

### 7.5 Registry (ADR-008)

```
MaterialPolicyRegistry          ← interne
  ├── ClayPolicy
  ├── FoodDoughPolicy
  ├── CreativeDoughPolicy
  └── PolymerClayPolicy

ToolPolicyRegistry              ← interne
  ├── CutterToolPolicy
  ├── StampContourToolPolicy
  └── StampSolidToolPolicy
```

---

## 8 — Migration depuis « usage » / presets métier

### 8.1 Mapping legacy

| Usage legacy | MaterialIntent MVP |
|--------------|-------------------|
| Céramique / poterie | `clay` |
| Pâtisserie / biscuit | `food_dough` |
| Loisirs créatifs / pâte à sel | `creative_dough` |
| Fimo / polymère | `polymer_clay` |

### 8.2 Impact code (plan — hors scope doc)

| Zone | Action future |
|------|---------------|
| `packages/domain/use_case/` | Deprecated → `material_intent/` |
| `CreationPanel` usage mock | Remplacé par Material Selector (4 cartes) |
| `ToolDesign.useCase` | Remplacé par `materialIntent` |
| Presets moteur Python | Derrière MaterialPolicy (interne) |

### 8.3 Sprint 5.4 — requalification

Sprint **5.4 Usage intelligent** gelé en implémentation legacy.

Objectif produit repris par Sprint 6 :

- 6.2 Material Policies (interne)
- 6.4 Companion connecté
- 6.5 Paramètres automatiques

---

## 9 — Demain *(prospectif — aucune implémentation)*

Material Intelligence™ pourra :

- **suggérer automatiquement** une matière adaptée à partir du dessin ;
- **détecter des incompatibilités** entre matière et niveau de détail ;
- **recommander une taille minimale** selon la matière choisie ;
- **recommander une robustesse** adaptée ;
- **proposer des optimisations** selon les retours du [Cutterlab Benchmark Generator](../../benchmark/) ;
- **apprendre progressivement** grâce au corpus benchmark.

L'architecture Material Intent → Material Intelligence™ → MaterialPolicy → ToolPolicy **ne change pas**.

### Hiérarchie matière (V2+)

```
Argile
  ├── Faïence
  ├── Grès
  ├── Porcelaine
  └── Paper clay

Pâte alimentaire
  ├── Biscuit
  ├── Pâte sablée
  └── …
```

Sous-type = variante de MaterialPolicy — même pipeline.

---

## 10 — Sprint 6 — Material Intelligence

| Sous-sprint | Objectif | Statut |
|-------------|----------|--------|
| **6.1** | Architecture — ADR-023 | ✅ Clôturé |
| **6.1 bis** | Raffinement produit — terminologie, cartes, Companion, Demain | ✅ Clôturé |
| **6.2** | Material Policies (interne) | Planifié |
| **6.3** | UI Material Selector — 4 cartes | Planifié |
| **6.4** | Companion connecté — voix artisan | Planifié |
| **6.5** | Paramètres automatiques | Planifié |
| **6.6** | Tests | Planifié |

**Gate :** documentation 6.1 bis clôturée ✅ — Sprint 6.2 peut démarrer.

### Critères de clôture Sprint 6

| Critère | Validation |
|---------|------------|
| Terminologie | Material Intelligence™ visible · MaterialPolicy interne |
| Question matière | « Que souhaitez-vous découper ? » |
| 4 cartes | Exemples proéminents · ToolDesign persisté |
| Companion | Voix artisan — jamais policy ni paramètre |
| ToolPolicy | Cutter + tampon consomment MaterialPolicy (interne) |
| Migration | `useCase` deprecated |

---

## 11 — Points ouverts

| # | Question | Owner |
|---|----------|-------|
| 1 | Robustesse : slider visible ou profil implicite ? | Produit |
| 2 | Changement matière → regénération Hero obligatoire ? | Produit + moteur |
| 3 | Pricing : coefficient par famille ou partagé ? | Produit |
| 4 | Tampons : même sélecteur MVP que cutter ? | Produit |
| 5 | Migration localStorage `useCase` | Front |
| 6 | Calibration numérique policies — CBG ? | Moteur |

---

## Documents liés

- [ADR-023 — Material Intelligence](../adr/023-material-intelligence-engine.md)
- [ADR-021 — Drawing Interpretation Engine](../adr/021-drawing-interpretation-engine.md)
- [DRAWING_INTERPRETATION_ENGINE.md](./DRAWING_INTERPRETATION_ENGINE.md)
- [SPRINT_5_LIVING_WORKSHOP.md](./SPRINT_5_LIVING_WORKSHOP.md)
- [SPRINT_5_USAGE_OPTIMIZATION_JOURNAL.md](./SPRINT_5_USAGE_OPTIMIZATION_JOURNAL.md)
- [ROADMAP.md](../../ROADMAP.md)

---

## Résumé

| | |
|---|---|
| **Produit** | Material Intelligence™ — fonctionnalité visible |
| **Architecture** | MaterialPolicy — paramètres internes, jamais exposés |
| **Question UX** | « Que souhaitez-vous découper ? » |
| **MVP** | 4 cartes matière · Companion artisan |
| **Pipeline** | Intent → Intelligence → Policy → ToolPolicy → Manufacturing Intelligence → ProductionRecipe |
| **Implémentation** | Sprint 6.2+ — gate 6.1 bis clôturée |

**Cutterlab adapte l'outil à la matière — l'utilisateur n'a qu'à expliquer son intention.**
