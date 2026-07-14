# Politique des contours intérieurs — Cutterlab

**Type :** décision produit + architecture  
**Date :** juillet 2026  
**Statut :** Accepté (MVP cutter) — **alignement code couche 1–3 (juillet 2026)**  
**Décision formelle :** [ADR-025 — Politique par défaut des contours intérieurs](../adr/025-inner-contour-default-policy.md)  
**Public :** produit, UX, moteur Python, Atelier web

---

## Résumé

Un contour intérieur fermé peut signifier : zone à **ignorer**, à **découper**, ou à **marquer**. La topologie seule ne permet pas de trancher.

**Décision :** conserver tous les contours intérieurs dans la géométrie source, mais **ne pas les activer par défaut** dans le parcours cutter standard. Seul le **contour extérieur principal** pilote la lame de découpe MVP.

> *Les contours intérieurs ne sont pas inutiles — leur intention est ambiguë ; Cutterlab ne doit pas imposer une interprétation destructrice par défaut.*

---

## 1 — Contexte

### 1.1 Ce qu’un dessin peut contenir

| Élément | Exemple |
|---------|---------|
| Contour extérieur principal | Silhouette du personnage, forme du cookie |
| Contours intérieurs fermés | Yeux, bouche, plis, boutons |
| Trous topologiques réels | Anneau (donut), lettre O |
| Détails graphiques | Hachures, ombres vectorisées |
| Artefacts | Bruit, double trait, composants parasites |

### 1.2 Ambiguïté d’intention

| Exemple | Interprétation plausible A | Interprétation plausible B |
|---------|---------------------------|---------------------------|
| Donut | Trou à découper (`cut`) | — |
| Lettre A / O / P | Ouverture intérieure (`cut`) | Détail à ignorer si stylisé |
| Personnage illustré | Yeux = marquage (`mark`) | Yeux = découpe (`cut`) ou bruit (`ignore`) |
| Artefact vectorisation | Ignorer (`ignore`) | Parfois confondu avec un vrai détail |

**L’algorithme ne peut pas toujours déduire l’intention utilisateur sans contexte ou choix explicite.**

### 1.3 Problème observé (juillet 2026)

Pipeline actuel (cutter) :

1. Vectorisation → plusieurs polygones fermés.
2. `load_polygons` : plus grande aire = **main**, tous les autres paths = **îlots**.
3. Chaque îlot → poinçon creux ou plein + **pont secondaire** vers la cavité principale.

Conséquences sur des dessins illustrés :

- Détails internes deviennent de la **géométrie fonctionnelle** non voulue.
- Ponts invalides → erreurs de génération (`RibAnchorValidationError`).
- Parcours import dégradé alors que le contour extérieur est correct.

**Mitigation transitoire codée :** ponts secondaires invalides → warning + skip (phase A). **Décision produit :** les contours intérieurs ne doivent plus alimenter ce chemin par défaut.

---

## 2 — Décision produit

### 2.1 Principe directeur

```
Simple par défaut.
Puissant lorsque nécessaire.
```

La richesse du modèle de données **ne doit pas** devenir de la complexité visible dans l’interface par défaut.

### 2.2 Comportement MVP — `toolType = cutter`

| Couche | Comportement |
|--------|--------------|
| **Contour extérieur principal** | Utilisé pour la lame de découpe, la cavité, la silhouette preview, la fabrication |
| **Contours intérieurs** | Détectés, **conservés** dans la source, **désactivés par défaut** |
| **Parcours standard** | `dessin → détection → outil généré` — **aucune question** sur les détails internes |

Les contours intérieurs **ne doivent pas**, par défaut :

- devenir des îlots fonctionnels ;
- générer des bridge ribs ;
- provoquer des erreurs de génération ;
- modifier la silhouette de découpe.

Ils **doivent** être préservés pour les usages futurs `cut` et `mark`.

---

## 3 — Modèle de données cible

### 3.1 Séparation conceptuelle

```
source geometry
├── outerContour              → active pour cutter MVP
│                              (lame, mesh principal, Hero contour)
└── innerContours[]
        ├── geometry          (conservée)
        ├── detectionMeta     (aire, bbox, parent géométrique, confiance…)
        └── intent            (MVP: implicit "ignore" / inactive)
                ├── ignore    → aucune influence sur l’outil
                ├── cut       → découpe intérieure / motif ajouré (futur)
                └── mark      → marquage / relief (futur tampon)
```

### 3.2 Type d’intention (évolution)

Forme cible (TypeScript / Python équivalent) :

```typescript
type InternalContourMode = "ignore" | "cut" | "mark";
```

| Mode | Effet cutter (futur) | Effet tampon (futur) |
|------|---------------------|----------------------|
| `ignore` | Aucun — stockage seulement | Aucun |
| `cut` | Trou / îlot actif dans la lame | N/A ou relief négatif |
| `mark` | Aucun sur cutter MVP | Trait de marquage / emboss |

**MVP :** tous les `innerContours` sont traités comme **`ignore` (inactifs)** sauf décision explicite ultérieure.

**Sémantique `intent` vs `active` (implémenté) :**

| Champ | Rôle MVP |
|-------|----------|
| `active` | Détermine si le contour entre dans `motif.svg` et la fabrication |
| `intent` | Mode futur `cut` / `mark` — **principalement pour secondary/orphan** |

L'outer actif peut avoir `"intent": "ignore"` : c'est **volontaire**. L'outer n'a pas de mode alternatif au MVP ; `active=true` suffit pour la fabrication cutter.

### 3.3 Distinction topologique importante

| Cas | Représentation | Traitement MVP cible |
|-----|----------------|----------------------|
| Trou dans un **même** path SVG (anneau) | `Polygon` avec `interiors` | Peut rester **inactif** par défaut ; activation `cut` explicite plus tard |
| **Path SVG séparé** à l’intérieur du main | Entrée dans `innerContours[]` | **Inactif** — ne devient pas un îlot moteur |
| Path séparé **non contenu** dans le main | Candidat multi-sujet (autre décision DIE) | Hors scope — voir ADR-021 |

---

## 4 — UX

### 4.1 Parcours principal (MVP)

- Aucun choix `ignore` / `cut` / `mark` après import.
- L’utilisateur voit son outil formé à partir du **contour extérieur**.
- Les détails intérieurs peuvent rester **visibles** sur le contour détecté (Hero / overlay) sans être **fabriqués**.

### 4.2 Évolution — options avancées

Emplacement recommandé (non MVP) :

```
Ajuster le dessin
  └── Détails intérieurs   (section avancée)
        ○ Ignorer
        ○ Découper
        ○ Marquer
```

Puis, à terme : choix **par contour** si le cas l’exige (personnage avec un seul œil à marquer, etc.).

### 4.3 Lien UX_PHILOSOPHY

- Décisions **simples** dans l’Espace Dialogue (matière, taille, usage).
- Détails internes = **progressive disclosure** — jamais bloquants au premier import.
- Le Companion peut mentionner : *« Nous avons détecté des détails intérieurs ; votre outil utilise la forme principale. Vous pourrez les ajuster plus tard. »* (wording à valider).

### 4.4 Overlay Atelier — display hybride (implémenté)

`contour-detected.svg` est construit ainsi :

| Couche | Source | Contenu |
|--------|--------|---------|
| Outer actif | `motif.svg` | Préparé produit (centerline cutter, lissage) + offset fidélité lame |
| Secondaries inactifs | `drawing-source.svg` paths `[1:]` | Géométrie source brute, sans offset lame |

Visualisation **hybride volontaire** : montrer la richesse du dessin sans fabriquer les détails. Un seul outer est tracé (pas de double rendu).

---

## 5 — Implications moteur

### 5.1 Cible MVP (cutter)

| Composant | Rôle |
|-----------|------|
| `outerContour` | Entrée unique de `generate_cutter` / mesh principal |
| `innerContours[]` | Persistés (session, ToolDesign, SVG source enrichi) — **non passés** à `islands[]` |
| `build_ribs` | Nervures sur cavité du **main** uniquement ; **pas** de bridge vers innerContours inactifs |
| `build_island_parts` | **Non invoqué** pour innerContours inactifs |

### 5.2 État actuel vs cible

| Étape | Statut juillet 2026 |
|-------|---------------------|
| `classify_drawing_contours` | ✅ `core/drawing_contours.py` |
| Persistance `contours.json` + `drawing-source.svg` | ✅ avant `prepare_polygons_for_product` |
| `select_active_contours_for_product` | ✅ cutter : outer seul actif |
| `motif.svg` | ✅ fabrication active uniquement |
| `load_polygons` / `generate_cutter` | ✅ inchangés — pas de politique produit implicite |
| `assemble_cutter` islands | ✅ `[]` par défaut (cutter MVP) |
| Phase A (pont skip) | ✅ palliatif transitoire — moins sollicité |
| UI `cut` / `mark` | ⏳ modèle préparé, non exposé |
| Draft frontend `contours[]` | ⏳ hors scope MVP |

### 5.2b Pipeline implémenté

```
import → polygones bruts
  → classify (outer / secondary / orphan)
  → persist drawing-source.svg + contours.json
  → select_active_contours_for_product
  → prepare_polygons_for_product (actifs seulement)
  → motif.svg → generate_cutter
```

### 5.3 Préservation source

- Conserver le SVG / polygones complets en session pour reprocess et futurs modes `cut` / `mark`.
- Ne pas **supprimer** silencieusement les contours intérieurs à l’import.

### 5.4 Tampon / marquage (hors MVP cutter)

Le mode `mark` alimentera ultérieurement le pipeline tampon (ADR-021, stamp engine). **Hors scope** de cette décision MVP cutter.

---

## 6 — Exemples produit

| Dessin | Contour extérieur | Contours intérieurs (détectés) | MVP cutter |
|--------|-------------------|--------------------------------|------------|
| Donut | Cercle extérieur | Cercle intérieur (trou) | **Silhouette pleine** (anneau non découpé par défaut) — activation `cut` en advanced |
| Lettre O | Contour lettre | Trou central | Idem — `cut` explicite futur |
| Personnage | Silhouette | Yeux, bouche, plis | **Silhouette seule** — détails stockés, inactifs |
| Nuage simple | Nuage | (aucun) | Comportement actuel OK |

*Note :* le donut et la lettre O montrent que le MVP **priorise la simplicité** sur la découpe ajourée automatique — l’utilisateur activera `cut` quand il le souhaite.

---

## 7 — Risques à éviter

| Risque | Mitigation |
|--------|------------|
| Supprimer définitivement les inners à l’import | Toujours stocker ; mode `ignore` ≠ delete |
| Classifier automatiquement cut vs mark avec faible confiance | MVP = inactif ; pas de heuristique imposée |
| Exposer cut/mark dans le parcours principal | Progressive disclosure uniquement |
| Réintroduire les inners comme îlots « par accident » | Tests : `islands == []` par défaut ; pas de bridge ribs |
| Casser les cas donut explicites utilisateur | Futur : opt-in `cut` par contour ou global |
| Masquer les erreurs moteur | Warnings explicites (ex. ponts skipped en transition) |

---

## 8 — Non-objectifs actuels

Les éléments suivants **ne font pas partie** du MVP décrit par cette politique :

| Non-objectif | Commentaire |
|--------------|-------------|
| **Classification automatique parfaite** cut vs mark vs ignore | Intention ambiguë ; choix utilisateur ou advanced plus tard |
| **Édition contour par contour** dans le parcours principal | Trop complexe pour le public cible au premier import |
| **Tampon de marquage complet** | Mode `mark` documenté, non livré |
| **UI avancée permanente** dans le flux standard | Détails intérieurs = section « Ajuster le dessin » |
| **Multi-sujet / candidats** (plusieurs dessins sur une photo) | Couvert par ADR-021, décision distincte |
| **Fusion automatique** yeux + visage en un seul contour | Interprétation sémantique — hors MVP |
| **Alignement code complet** immédiat | Documentation validée d’abord ; migration pipeline planifiée |

---

## 9 — Plan d’alignement technique (référence)

1. ✅ Phase A — skip pont secondaire invalide + diagnostic (`rib_messages`).
2. ✅ Couches 1–3 — `DrawingContours`, persistance source, sélection produit, `motif.svg` filtré.
3. ⏳ Draft / ToolDesign : exposer `contours.json` côté frontend.
4. ⏳ Affichage différencié actif/inactif (style overlay).
5. ⏳ UI « Détails intérieurs » + `InternalContourMode`.
6. ⏳ Pipeline `cut` puis `mark`.

---

## 10 — Documents liés

| Document | Lien |
|----------|------|
| [ADR-025](../adr/025-inner-contour-default-policy.md) | Décision formelle |
| [ADR-021 — Drawing Interpretation Engine](../adr/021-drawing-interpretation-engine.md) | Couche interprétation |
| [DRAWING_INTERPRETATION_ENGINE.md](./DRAWING_INTERPRETATION_ENGINE.md) | Audit pipeline |
| [WORKSHOP_EDITOR_MODEL.md](./WORKSHOP_EDITOR_MODEL.md) | Tool Design |
| [UX_PHILOSOPHY.md](./UX_PHILOSOPHY.md) | Simple par défaut |
| [ARCHITECTURE.md](../ARCHITECTURE.md) | Synthèse architecture |

---

*Document rédigé juillet 2026 — ne pas committer sans validation produit.*
