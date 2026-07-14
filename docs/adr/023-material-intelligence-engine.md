# ADR-023 — Material Intelligence

**Statut :** Accepté — direction produit et architecture (raffiné Sprint 6.1 bis, juillet 2026)  
**Date :** juillet 2026  
**Décideurs :** produit + architecture  
**Prérequis :** [ADR-008](./README.md) (ToolEngine Registry), [ADR-019](./019-living-workshop-pipeline.md) (Living Workshop Pipeline), [ADR-020](./020-tool-design-entity.md) (ToolDesign Entity), [ADR-021](./021-drawing-interpretation-engine.md) (Drawing Interpretation Engine)  
**Document technique associé :** [MATERIAL_INTELLIGENCE_ENGINE.md](../product/MATERIAL_INTELLIGENCE_ENGINE.md)  
**Remplace :** notion d’« usages » et de « presets métier » dans le configurateur Atelier

---

## Terminologie produit vs architecture

| Couche | Terme | Visibilité |
|--------|-------|------------|
| **Produit** | **Material Intelligence™** | Fonctionnalité visible — Companion, marketing, Atelier |
| **Produit** | **Material Intent** | Choix utilisateur — « Que souhaitez-vous découper ? » |
| **Architecture** | **MaterialPolicy** | Implémentation interne — paramètres calculés, jamais nommés à l'utilisateur |
| **Architecture** | **ToolPolicy** | Traduction géométrique par outil |

> **Material Intelligence™** adapte automatiquement l'outil à la matière que l'utilisateur souhaite découper.  
> **MaterialPolicy** est le mécanisme interne qui calcule les paramètres — invisible et jamais mentionné au produit.

---

## Philosophie

> **L'utilisateur n'configure pas son cutter. Il explique son intention. Material Intelligence™ transforme cette intention en outil optimisé.**

Jusqu'ici, Cutterlab organisait le parcours autour du **métier** :

```
Import → Outil → Usage (métier) → Réglages
```

Céramiste, pâtissier, hobbyiste… Le choix semblait naturel en UX, mais il ne reflète pas ce qui influence réellement la fabrication.

Ce n'est pas le métier qui détermine l'épaisseur de lame, la hauteur de coupe, les renforts ou le démoulage.

Ce sont les **propriétés physiques de la matière** que l'utilisateur souhaite découper, modeler ou estamper.

Nous validons un pivot **fondamental** :

```
Import → Outil → « Que souhaitez-vous découper ? » → Material Intelligence™ → Fabrication
```

Le configurateur ne demande plus « Quel est votre métier ? ».

Il demande **« Que souhaitez-vous découper ? »**

Le choix utilisateur est une **intention** (`MaterialIntent`).

Material Intelligence™ décide ensuite, silencieusement, des optimisations.

---

## Material Intelligence™ — positionnement produit

Material Intelligence™ est l'une des **innovations principales** de Cutterlab.

L'utilisateur n'a pas besoin de connaître :

- l'épaisseur de lame,
- les renforts,
- les paramètres d'impression,
- les contraintes mécaniques.

Il décrit simplement son intention.

Material Intelligence™ transforme cette intention en outil optimisé — cutter, tampon, rouleau ou rib.

Le Companion peut employer cette terminologie :

> « Cutterlab Material Intelligence adapte automatiquement votre outil à la matière que vous souhaitez découper. »

---

## Question officielle du configurateur

**Formulation retenue :**

> **« Que souhaitez-vous découper ? »**

### Pourquoi pas les alternatives ?

| Formulation écartée | Problème |
|---------------------|----------|
| « Quel est votre métier ? » | Identité professionnelle — pas ce qui influence la fabrication |
| « Quel est votre usage ? » | Jargon produit — l'utilisateur ne pense pas en « usage » |
| « Quel matériau utilisez-vous ? » | Expertise technique — demande de connaître le matériau d'impression 3D |

Cutterlab demande une **intention**, pas une expertise.

L'utilisateur reconnaît sa matière dans des exemples concrets — *terre, biscuits, Fimo®* — pas dans un vocabulaire technique.

---

## Contexte

### Ce que « usage » impliquait (constat juillet 2026)

| Élément legacy | Problème |
|----------------|----------|
| Presets `useCase` (céramique, pâtisserie…) | Vocabulaire métier, pas matière |
| Mapping usage → presets moteur | Duplication, difficile à étendre |
| Journal d'optimisation (Sprint 5.4 prévu) | Risque de narration vide si lié au métier |
| Panneau droit Atelier | « Usage » mocké — pas de Material Intelligence réelle |
| ToolDefinition / Registry | Paramètres outil sans couche matière |

Un pâtissier qui travaille du **biscuit** et un hobbyiste qui modelent de la **pâte à sel** partagent des contraintes proches — mais des presets « métier » les séparent artificiellement.

À l'inverse, un céramiste en **porcelaine** et un autre en **paper clay** ont des besoins opposés — mais le même preset « céramique ».

### Pourquoi maintenant

Le Living Workshop (ADR-019), le ToolDesign (ADR-020) et le Drawing Interpretation Engine (ADR-021) posent **comment** le dessin est compris et **comment** l'Atelier réagit.

Avant d'implémenter le Sprint 6.2, il faut figer **sur quoi** Material Intelligence™ optimise après l'interprétation du dessin :

> la matière visée — pas le métier déclaré.

**Aucune implémentation Sprint 6.2+ sans cet ADR et sans [MATERIAL_INTELLIGENCE_ENGINE.md](../product/MATERIAL_INTELLIGENCE_ENGINE.md).**

---

## Décision

Créer officiellement **Material Intelligence™** — fonctionnalité produit qui traduit une **Material Intent** en outil optimisé.

| Propriété | Engagement |
|-----------|------------|
| Question configurateur | « Que souhaitez-vous découper ? » — formulation officielle |
| Nom produit | **Material Intelligence™** — visible Companion, Atelier, marketing |
| MVP | **4 familles** de matière — cartes avec exemples proéminents |
| Paramètres visibles | Taille, hauteur, robustesse (si conservée), réglages avancés optionnels |
| Paramètres cachés | Tout ce que Material Intelligence™ dérive en interne (lame, renforts, démoulage…) |
| Companion / Journal | Voix **artisan expérimenté** — bénéfices, jamais paramètres ni policies |
| Extensibilité | Sous-types (faïence, grès, biscuit…) sans changer l'architecture |
| Indépendance outil | Cutter, tampon, rouleau, rib — même Material Intelligence™ |

### Les quatre cartes matière du MVP

Les **exemples** aident l'utilisateur à s'identifier immédiatement — ils priment sur toute description technique.

---

**🏺 Argile**  
Terre, grès, porcelaine…

---

**🍪 Pâte alimentaire**  
Biscuits, pâte à sucre, pâte d'amande…

---

**🎨 Pâte créative**  
Pâte à modeler, pâte autodurcissante, pâte à sel…

---

**🧩 Argile polymère**  
Fimo®, Cernit®, Sculpey®…

---

Le MVP expose **quatre cartes** — pas la granularité fine des sous-types.

La hiérarchie fine viendra en V2+ sans refonte.

---

## Les trois niveaux (produit → architecture)

```
Utilisateur
    ↓
Material Intent          ← choix visible (« Que souhaitez-vous découper ? »)
    ↓
Material Intelligence™   ← intelligence métier (fonctionnalité produit)
    ↓
MaterialPolicy           ← paramètres internes calculés (architecture)
    ↓
ToolPolicy               ← traduction par outil (architecture)
    ↓
Manufacturing            ← mesh, STL, prix
```

| Niveau | Rôle |
|--------|------|
| **Material Intent** | Ce que l'utilisateur exprime |
| **Material Intelligence™** | L'intelligence métier — transforme l'intention en optimisations |
| **MaterialPolicy** | Les paramètres internes calculés — invisible |
| **ToolPolicy** | Comment chaque outil applique ces paramètres |

---

## Architecture cible (avec ADR-021)

```
Image / SVG
    ↓
Drawing Interpretation Engine (ADR-021)
    ↓
Drawing Intent + ToolDesign.toolType
    ↓
MaterialIntent (4 familles MVP)
    ↓
Material Intelligence™
    ↓
MaterialPolicy
    ↓
ToolPolicy (cutter, tampon contour, tampon plein, rouleau, rib…)
    ↓
Manufacturing (N3 — mesh, STL, prix)
```

### Rôle de chaque couche (architecture)

| Couche | Question | Sortie |
|--------|----------|--------|
| **Drawing Interpretation** | Qu'a-t-on compris du dessin ? | `DrawingInterpretation`, Insights |
| **MaterialIntent** | Dans quelle matière l'utilisateur veut-il travailler ? | 4 valeurs MVP |
| **Material Intelligence™** | Comment optimiser pour cette matière ? | Résolution policy + narration Companion |
| **MaterialPolicy** | Quels paramètres internes appliquer ? | Paramètres dérivés (visibles + cachés) |
| **ToolPolicy** | Comment traduire pour **cet** outil ? | Géométrie fabrication par outil |
| **Manufacturing** | Produire mesh / STL / prix | Preview Asset, commande |

**Invariant :** `MaterialPolicy` est **amont** de `ToolPolicy`.

Un tampon et un cutter sur la **même** argile partagent la même résolution interne ; seul `ToolPolicy` diffère.

### MaterialPolicy (concept interne)

Chaque famille possède une policy interne — ex. `ClayPolicy` — **jamais exposée à l'utilisateur** :

| Dimension | Typiquement dérivé | Visible utilisateur |
|-----------|-------------------|---------------------|
| Hauteur de coupe | oui | hauteur (partiellement) |
| Épaisseur de lame | oui | non |
| Épaisseur minimale imprimable | oui | non |
| Renforts / parois | oui | robustesse (agrégat) |
| Poignée / prise | selon outil | non |
| Taille minimale détail | oui | non |
| Niveau de détail autorisé | oui | non |
| Angles de démoulage | oui | non |

La majorité reste **invisible**.

L'utilisateur voit l'effet (Hero, robustesse, prix) — pas la liste des paramètres.

---

## Journal Atelier & Companion

Le Companion parle comme un **artisan expérimenté**.

Il explique les **bénéfices**. Jamais les paramètres internes. Jamais les noms d'architecture.

| ❌ Interdit | ✅ Autorisé |
|------------|------------|
| « Épaisseur de lame = 0,8 mm » | « Votre outil a été adapté pour l'argile. » |
| « Nous avons appliqué ClayPolicy. » | « Les parois ont été renforcées pour améliorer la découpe. » |
| « Material Policy appliquée. » | « Nous avons privilégié une découpe plus nette. » |
| « wall_thickness = 2.1 mm » | « Nous avons renforcé votre outil pour mieux supporter la pression sur la terre. » |

Le Companion peut nommer **Material Intelligence™** :

> « Material Intelligence a adapté votre outil à la pâte alimentaire. »

Il ne nomme **jamais** MaterialPolicy, ClayPolicy ou un paramètre technique.

Source technique (interne) : événements `MaterialPolicyApplied` — spec dans le document technique.

---

## Demain *(prospectif — aucune implémentation)*

Material Intelligence™ pourra :

- **suggérer automatiquement** une matière adaptée à partir du dessin ;
- **détecter des incompatibilités** entre matière et niveau de détail ;
- **recommander une taille minimale** selon la matière choisie ;
- **recommander une robustesse** adaptée ;
- **proposer des optimisations** selon les retours du [Cutterlab Benchmark Generator](../../benchmark/) ;
- **apprendre progressivement** grâce au corpus benchmark.

L'architecture Material Intent → Material Intelligence™ → MaterialPolicy → ToolPolicy **ne change pas**.

Seules les capacités de l'intelligence métier s'enrichissent.

---

## Évolutivité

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
  ├── Pâte à sucre
  └── …
```

L'architecture **Material Intent → MaterialPolicy → ToolPolicy** ne change pas.

Seul le sélecteur UI et le catalogue de policies s'enrichissent.

### Nouveaux outils

Rouleau, rib, pochoir : chaque outil enregistre un **ToolPolicy** qui consomme la résolution Material Intelligence™ active.

Pas de duplication par métier.

---

## Relation avec les ADR existants

| ADR | Relation |
|-----|----------|
| **ADR-008** Registry | MaterialPolicy + ToolPolicy s'enregistrent ; ToolDefinition référence matière supportée |
| **ADR-015** Décrire son besoin | **Renforcé** — Material Intent = besoin utilisateur |
| **ADR-019** Living Workshop | N3 Manufacturing consomme MaterialPolicy après interprétation |
| **ADR-020** ToolDesign | Champ `materialIntent` remplace `useCase` / usage preset |
| **ADR-021** DIE | Interprétation dessin **indépendante** de la matière ; Material Intelligence intervient après |
| **ADR-022** Live Preview | Preview réagit à MaterialIntent sans exposer paramètres cachés |

### Hiérarchie documentaire

```
ADR-023 (ce document)
  vision · philosophie · terminologie produit
        ↓
MATERIAL_INTELLIGENCE_ENGINE.md
  cartes matière · Companion · policies internes · migration · Sprint 6
        ↓
implémentation future (registry, UI, moteur)
```

---

## Conséquences

### Ce qui change conceptuellement

| Avant | Après |
|-------|-------|
| Usage / métier | Material Intent (4 familles MVP) |
| Presets usage → moteur | Material Intelligence™ → MaterialPolicy (interne) |
| Configurateur « céramique / pâtisserie » | Cartes matière avec exemples |
| Journal = risque marketing | Journal = voix artisan, bénéfices |
| Extension = nouveaux usages | Extension = sous-types matière |

### Ce qui ne change pas (invariants)

| Invariant | Raison |
|-----------|--------|
| Hero Renderer gelé | Présentation visuelle séparée |
| Drawing Interpretation (ADR-021) | Compréhension dessin indépendante de la matière |
| ToolDesign = source de vérité Atelier (ADR-020) | `materialIntent` devient champ officiel |
| Prix = conséquence (Sprint 5.5) | Material Intelligence influence pricing — pas l'inverse |
| Paramètres visibles limités | ADR-009 — cacher la complexité |
| MaterialPolicy = interne | Jamais nommée à l'utilisateur |

### Impact Sprint 5.4 historique

Le sous-sprint **5.4 — Usage intelligent** est **requalifié** :

- Objectif historique « usage → moteur » devient **Material Intelligence™**
- [SPRINT_5_USAGE_OPTIMIZATION_JOURNAL.md](../product/SPRINT_5_USAGE_OPTIMIZATION_JOURNAL.md) reste valide en **ton** artisan — déclencheur = changement matière
- **Implémentation 5.4 usage legacy** : **gelée** jusqu'à Sprint 6

---

## Sprint 6 — Material Intelligence (plan produit)

| Sous-sprint | Objectif | Statut doc |
|-------------|----------|------------|
| **6.1** | Architecture | ✅ Clôturé |
| **6.1 bis** | Raffinement produit — terminologie, cartes, Companion, vision Demain | ✅ Clôturé |
| **6.2** | Material Policies (interne) | Planifié |
| **6.3** | UI Material Selector | Planifié |
| **6.4** | Companion connecté | Planifié |
| **6.5** | Paramètres automatiques | Planifié |
| **6.6** | Tests | Planifié |

→ Détail : [ROADMAP.md](../../ROADMAP.md) · [MATERIAL_INTELLIGENCE_ENGINE.md](../product/MATERIAL_INTELLIGENCE_ENGINE.md)

**Gate :** pas de code Sprint 6.2+ avant clôture documentation 6.1 bis ✅.

---

## Critères de validation (acceptation de la direction)

| Critère | Description |
|---------|-------------|
| Terminologie | Material Intelligence™ = produit · MaterialPolicy = interne |
| Question unique | « Que souhaitez-vous découper ? » — formulation officielle |
| Quatre cartes MVP | Exemples proéminents — Argile, Pâte alimentaire, Pâte créative, Argile polymère |
| Trois niveaux | Intent → Intelligence → Policy documentés |
| Companion | Voix artisan — jamais policy ni paramètre |
| Pipeline architecture | MaterialIntent → MaterialPolicy → ToolPolicy → Manufacturing |
| Remplacement usage | `useCase` / presets métier deprecated — migration planifiée |

---

## Points ouverts

| # | Question produit |
|---|------------------|
| 1 | « Robustesse » reste-t-elle un slider visible ou devient-elle un profil implicite (standard / renforcé) ? |
| 2 | Material Intent modifiable après première génération — regénération Hero obligatoire ? |
| 3 | Pricing : coefficient par famille ou partagé ? |
| 4 | Tampons : même sélecteur matière que cutter au MVP ? |
| 5 | Migration `useCase` existant en base / localStorage — mapping vers MaterialIntent ? |

---

## Documents liés

- [MATERIAL_INTELLIGENCE_ENGINE.md](../product/MATERIAL_INTELLIGENCE_ENGINE.md) — spec produit & architecture Sprint 6
- [DRAWING_INTERPRETATION_ENGINE.md](../product/DRAWING_INTERPRETATION_ENGINE.md) — couche amont
- [SPRINT_5_USAGE_OPTIMIZATION_JOURNAL.md](../product/SPRINT_5_USAGE_OPTIMIZATION_JOURNAL.md) — ton Companion (à reconnecter)
- [ADR-020 — ToolDesign Entity](./020-tool-design-entity.md)
- [ADR-021 — Drawing Interpretation Engine](./021-drawing-interpretation-engine.md)

---

## Résumé

| | |
|---|---|
| **Décision** | Material Intelligence™ — le configurateur s'organise autour des matières, pas des métiers |
| **Produit** | Material Intelligence™ = fonctionnalité visible |
| **Architecture** | MaterialPolicy = paramètres internes — jamais exposés |
| **Question UX** | « Que souhaitez-vous découper ? » |
| **MVP** | 4 cartes matière · Companion artisan · optimisations silencieuses |
| **Remplace** | Usages / presets métier |
| **Implémentation** | Sprint 6.2+ — après clôture doc 6.1 bis |

**Cutterlab ne demande plus à l'utilisateur qui il est. Il lui demande ce qu'il veut créer — Material Intelligence™ adapte l'outil à la matière.**
