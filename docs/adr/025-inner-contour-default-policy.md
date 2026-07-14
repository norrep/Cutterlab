# ADR-025 — Politique par défaut des contours intérieurs (cutter MVP)

**Statut :** Accepté — décision produit  
**Date :** juillet 2026  
**Décideurs :** produit + architecture  
**Prérequis :** [ADR-021](./021-drawing-interpretation-engine.md) (Drawing Interpretation Engine), [ADR-019](./019-living-workshop-pipeline.md) (Living Workshop), [ADR-020](./020-tool-design-entity.md) (ToolDesign)  
**Document associé :** [INNER_CONTOUR_POLICY.md](../product/INNER_CONTOUR_POLICY.md) — spécification complète, UX, moteur, non-objectifs

---

## Contexte

Un dessin importé peut contenir un contour extérieur principal et plusieurs contours intérieurs fermés. Leur **intention** est ambiguë : trou de découpe (donut, lettre O), détail graphique (yeux d’un personnage), artefact de vectorisation, ou futur marquage.

L’algorithme ne peut pas déduire de façon fiable cette intention **uniquement** à partir de la topologie.

**État juillet 2026 (avant alignement complet) :** le moteur cutter traite encore tout path SVG séparé (hors plus grand) comme un **îlot fonctionnel** — poinçon, pont secondaire, impact sur la cavité. Cette interprétation implicite provoque des échecs de génération et une complexité non désirée sur des dessins illustrés.

---

## Décision

Pour **`toolType = cutter`**, le comportement **MVP par défaut** est :

| Élément | Comportement |
|---------|--------------|
| **Contour extérieur principal** | Seule source de la lame de découpe et de la silhouette outil |
| **Contours intérieurs** | **Conservés** dans la géométrie source, **inactifs** par défaut |
| **Interprétation automatique** | **Aucune** transformation en îlot, poinçon ou pont sans intention explicite future |

> Les contours intérieurs ne sont pas inutiles — leur intention est ambiguë ; Cutterlab **ne doit pas imposer une interprétation destructrice par défaut**.

Parcours cible :

```
dessin → détection → outil généré
```

sans décision supplémentaire de l’utilisateur sur les détails internes.

---

## Modèle conceptuel (cible)

```
source geometry
├── outerContour          → cutter geometry (active)
└── innerContours[]
        └── future intent: ignore | cut | mark
```

Les contours intérieurs restent disponibles pour des usages futurs (`cut`, `mark`) sans polluer le parcours standard.

---

## Conséquences

### Produit / UX

- **Simple par défaut, puissant lorsque nécessaire** — voir [UX_PHILOSOPHY.md](../product/UX_PHILOSOPHY.md).
- Les choix `ignore` / `cut` / `mark` n’apparaissent **pas** dans le parcours principal MVP.
- Emplacement futur recommandé : **Ajuster le dessin → Détails intérieurs** (options avancées).

### Moteur (cible MVP)

Les contours intérieurs **inactifs** ne doivent **pas** :

- devenir automatiquement des îlots fonctionnels ;
- générer des bridge ribs ;
- provoquer des erreurs de génération ;
- modifier la silhouette de découpe par défaut.

Ils **doivent** être préservés dans les données source autant que possible.

### Mitigation transitoire (juillet 2026)

En attendant l’alignement complet du pipeline : **skip explicite des ponts secondaires invalides** (phase A) — la génération du cutter principal continue ; diagnostic dans `rib_messages`. Voir field note / implémentation `build_ribs`.

### Drawing Interpretation Engine

Cette décision **affine** ADR-021 : la couche d’interprétation distingue désormais explicitement **contour actif de découpe** vs **contours intérieurs stockés avec intention différée**. La classification automatique parfaite n’est **pas** un objectif MVP.

---

## Non-objectifs MVP (rappel)

- Classification automatique fiable cut vs mark vs ignore ;
- Édition contour par contour dans le parcours principal ;
- Tampon de marquage complet ;
- UI avancée permanente dans le flux standard.

Liste complète : [INNER_CONTOUR_POLICY.md § Non-objectifs](../product/INNER_CONTOUR_POLICY.md#non-objectifs-actuels).

---

## Documents liés

| Document | Rôle |
|----------|------|
| [INNER_CONTOUR_POLICY.md](../product/INNER_CONTOUR_POLICY.md) | Référence produit + architecture |
| [DRAWING_INTERPRETATION_ENGINE.md](../product/DRAWING_INTERPRETATION_ENGINE.md) | Pipeline interprétation — migration |
| [021-drawing-interpretation-engine.md](./021-drawing-interpretation-engine.md) | Vision DIE |

---

*Numéro ADR : 025 — ne pas committer sans validation produit.*
