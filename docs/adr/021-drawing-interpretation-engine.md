# ADR-021 — Drawing Interpretation Engine

**Statut :** Accepté — direction produit et architecture  
**Date :** juillet 2026  
**Décideurs :** produit + architecture moteur  
**Prérequis :** [ADR-008](./README.md) (ToolEngine Registry), [ADR-019](./019-living-workshop-pipeline.md) (Living Workshop Pipeline), [ADR-020](./020-tool-design-entity.md) (ToolDesign Entity)  
**Document technique associé :** [DRAWING_INTERPRETATION_ENGINE.md](../product/DRAWING_INTERPRETATION_ENGINE.md) — algorithmes, heuristiques, migration

---

## Philosophie

> **Cutterlab ne vectorise pas une image. Il comprend un dessin.**

Jusqu’ici, le moteur a été conçu comme une chaîne de vision appliquée :

```
image → contours → outil
```

Cette chaîne suffit pour les cas simples — trait noir, fond clair, forme fermée, un seul sujet. Elle ne suffira pas pour les cas réels : plusieurs dessins, papier quadrillé, traits fins, contours ouverts, détails internes ambigus, SVG complexes.

Nous validons une évolution **fondamentale** :

```
image
  ↓
interprétation du dessin
  ↓
intention du dessin
  ↓
politique selon le type d’outil
  ↓
fabrication
```

Le moteur cesse d’être **uniquement** un moteur de vision.

Il devient un **moteur de compréhension du dessin**.

La fabrication n’est plus une étape de détection.

Elle est une **conséquence** de ce que nous avons compris — et de ce que l’utilisateur a choisi de fabriquer.

---

## Contexte

### Ce que le moteur fait aujourd’hui (constat juillet 2026)

| Capacité | Niveau de maturité |
|----------|-------------------|
| Auto-crop photo, auto-binarisation | Bon sur cas simples (~90 %) |
| Extraction polygones + trous | Opérationnel (cutter) |
| Reprocess Atelier N1/N3 | Opérationnel (Living Workshop) |
| Multi-candidats, confiance exposée | **Absent** |
| Classification sémantique (détail / bruit / décor) | **Absent** |
| Politique par type d’outil (tampon, rouleau…) | **Absent** (cutter seul en workshop) |
| Messages produit structurés | **Absent** (`warnings` vide) |

Le code produit des polygones et un SVG. Il ne produit pas encore une **représentation interprétée** du dessin, indépendante de la fabrication.

### Pourquoi maintenant

Le Living Workshop (ADR-019) et le ToolDesign (ADR-020) ont posé **comment** l’Atelier réagit et **quoi** l’utilisateur édite.

Il manque la couche qui répond à :

> « Qu’a-t-on réellement compris dans ce dessin — et avec quelle certitude ? »

Sans cette couche, Product Intelligence, Atelier Companion et le configurateur futur devront continuer à deviner à partir d’un contour brut.

---

## Décision

Créer officiellement le **Drawing Interpretation Engine** (DIE) — nouvelle couche moteur, **source de vérité sémantique** de tous les futurs outils.

| Propriété | Engagement |
|-----------|------------|
| **Indépendance fabrication** | La sortie du DIE décrit le dessin compris — pas encore un STL, pas encore une lame |
| **Universalité outils** | Cutter, tampon contour, tampon plein, rouleau, rib, futurs outils consomment la même interprétation |
| **Séparation des préoccupations** | Géométrie détectée ≠ interprétation sémantique ≠ intention outil ≠ fabrication |
| **Explicabilité** | Le moteur raconte ce qu’il a compris — pas seulement ce qui a échoué |
| **Évaluation continue** | Toute évolution moteur est mesurée sur un corpus de référence permanent |

**Aucune implémentation n’est prescrite dans cet ADR.**  
La migration est documentée dans [DRAWING_INTERPRETATION_ENGINE.md](../product/DRAWING_INTERPRETATION_ENGINE.md).

---

## Nouvelle architecture — rôle des couches

```
┌─────────────────────────────────────────────────────────────┐
│  Image / SVG (SourceDrawing)                                 │
└────────────────────────────┬────────────────────────────────┘
                             ▼
┌─────────────────────────────────────────────────────────────┐
│  Drawing Interpretation Engine (DIE)                         │
│  Profil d’entrée · détection · candidats · sémantique       │
│  → DrawingInterpretation + DrawingInsights                     │
└────────────────────────────┬────────────────────────────────┘
                             ▼
┌─────────────────────────────────────────────────────────────┐
│  Drawing Intent                                              │
│  Intention produit selon ToolDesign (type, usage, contraintes)│
└────────────────────────────┬────────────────────────────────┘
                             ▼
┌─────────────────────────────────────────────────────────────┐
│  Tool Interpretation Policy                                  │
│  Cutter · Tampon contour · Tampon plein · Rouleau · Rib …    │
└────────────────────────────┬────────────────────────────────┘
                             ▼
┌─────────────────────────────────────────────────────────────┐
│  Manufacturing (ADR-019 N1/N3, ToolEngine Registry)         │
│  motif.svg · contour affiché · Preview Asset · STL           │
└─────────────────────────────────────────────────────────────┘
```

### Drawing Interpretation Engine

**Mission :** comprendre le dessin source.

Répond à :

- Quel est le sujet principal ?
- Y a-t-il plusieurs candidats crédibles ?
- Qu’est-ce qu’un détail, un trou, une décoration, du bruit ?
- Où incertitude — crop, fermeture, épaisseur de trait ?
- Quel profil d’entrée (photo téléphone, scan, logo SVG…) ?

**Ne répond pas à :** quelle lame, quel relief, quel prix.

### Drawing Intent

**Mission :** traduire l’interprétation géométrique en **intention produit**.

L’interprétation géométrique est **indépendante** du type d’outil.

L’intention dépend de :

- `ToolDesign.toolType` ;
- contraintes de fabrication ;
- attentes utilisateur (usage, dimensions).

**Exemple — une feuille dessinée :**

| Type d’outil | Intention |
|--------------|-----------|
| Cutter | Contour extérieur fermé ; détails internes ignorés par défaut |
| Tampon contour | Contour + nervures internes lisibles |
| Tampon plein | Surfaces pleines + nervures en relief |

Le dessin source est **identique**.

L’intention **change**.

### Tool Interpretation Policy

**Mission :** appliquer l’intention à la géométrie interprétée.

Produit une **Normalized Motif** — entrée des moteurs de fabrication existants (`motif.svg`, mesh, pricing).

Une policy par famille d’outil, enregistrée dans le ToolEngine Registry (ADR-008).

### Manufacturing

**Inchangé dans sa mission** (ADR-019) : vectorisation finale si nécessaire, contour affiché, GLB, STL, bundle commande.

**Changement :** la fabrication **consomme** l’intention + motif normalisé — elle ne **détecte** plus seule.

---

## Géométrie vs sémantique vs outil

Trois niveaux distincts — jamais confondus.

### Niveau 1 — Detected Geometry

**Aucune interprétation.** Mesure et extraction brute.

- contours fermés et ouverts ;
- régions remplies ;
- chemins ;
- trous topologiques ;
- îlots connectés ;
- bbox, aire, épaisseur estimée.

Sortie interne : `DetectedGeometry` (working model moteur).

### Niveau 2 — Semantic Interpretation

**Compréhension du dessin** — indépendante de l’outil.

| Classe | Signification |
|--------|---------------|
| `mainContour` | Sujet principal probable |
| `islands` | Composants séparés au même niveau |
| `holes` | Vides contenus dans le sujet |
| `internalLines` | Traits internes (yeux, nervures…) |
| `filledRegions` | Surfaces compactes |
| `openPaths` | Tracés non fermés |
| `decoration` | Hachures, ombres, motifs répétitifs |
| `ignoredNoise` | Composants rejetés (bruit, ombre, gribouillis) |

Sortie : `DrawingInterpretation` (contrat domaine — voir document technique).

### Niveau 3 — Tool Interpretation

**Fabricabilité** — comment les classes deviennent de l’objet :

| Classe sémantique | Cutter | Tampon plein | Tampon contour |
|-------------------|--------|--------------|----------------|
| mainContour | lame extérieure | silhouette | ligne |
| holes | découpe | creux relief | ligne |
| internalLines | ignoré (défaut) | relief si large | conservé |
| openPaths | rejet ou fermeture | fermeture si surface | accepté |
| decoration | ignoré | warning | info |

Sortie : `ToolIntent` + `ManufacturabilityAssessment`.

---

## Principe fondamental — ce que le moteur cherche

Le moteur ne cherche plus **seulement des contours**.

Il cherche à comprendre :

| Question | Conséquence produit |
|----------|---------------------|
| Quel est le sujet principal ? | Candidat sélectionné ou choix utilisateur |
| Qu’est-ce qu’un détail ? | Inclus ou ignoré selon intention |
| Qu’est-ce que du bruit ? | Filtré avant fabrication |
| Qu’est-ce qu’une décoration ? | Ignorée ou warning |
| Qu’est-ce qui est ambigu ? | Choix utilisateur, pas erreur silencieuse |
| Qu’est-ce qui nécessite une décision ? | Insight + remediation Atelier |

**Règle :** en cas d’ambiguïté crédible, le moteur **expose** — il ne tranche pas silencieusement au détriment de l’utilisateur.

---

## Confiance — plusieurs confiances, pas une seule

L’idée d’une confiance unique est **abandonnée**.

Le moteur expose des confiances **par dimension** :

| Confiance | Question |
|-----------|----------|
| **Crop Confidence** | La zone analysée contient-elle le bon dessin ? |
| **Candidate Confidence** | Le candidat sélectionné est-il clairement le bon ? |
| **Contour Confidence** | Le contour principal est-il fiable ? |
| **Closure Confidence** | Le contour est-il fermé — ou refermé avec prudence ? |
| **Stroke Confidence** | L’épaisseur de trait est-elle compatible fabrication ? |
| **Interpretation Confidence** | L’ensemble sémantique est-il cohérent ? |
| **Tool Confidence** | L’intention outil est-elle réalisable sans compromis majeur ? |

Chaque score est **explicable** — pas une boîte noire.

Product Intelligence et Atelier Companion consommeront ces scores pour décider **quoi dire**, pas seulement **quoi bloquer**.

---

## DrawingInsights — au-delà des alertes

Le terme `DrawingWarning` est **trop restrictif**.

Nous migrons vers **`DrawingInsights`** — le moteur raconte ce qu’il a compris.

### Types

| Type | Rôle |
|------|------|
| `success` | Ce qui a bien fonctionné (« Contour principal identifié avec clarté. ») |
| `info` | Fait neutre utile (« Fichier SVG — résultat généralement plus fidèle qu’une photo. ») |
| `recommendation` | Suggestion actionnable (« Papier quadrillé détecté — filtre appliqué. ») |
| `warning` | Risque sans blocage (« Les détails sont fins pour un cutter. ») |
| `blocking` | Fabrication impossible sans correction (« Contour ouvert — fermeture requise. ») |

### Exemples de messages (Product Intelligence / Companion)

- « Le quadrillage du papier a été ignoré. »
- « Nous avons refermé automatiquement le contour — écart minime. »
- « Deux dessins semblent possibles — lequel souhaitez-vous fabriquer ? »
- « Les détails internes seront ignorés pour cet emporte-pièce. Vous pouvez les conserver pour un tampon. »
- « Votre trait est très fin — le rendu peut perdre des détails. »

Les insights alimentent demain :

- **Product Intelligence** (ADR-019) ;
- **Atelier Companion** ;
- le panneau correction dessin (remediation guidée).

---

## Profils d’entrée

Ne plus distinguer uniquement **Raster** vs **SVG**.

Introduire des **profils d’entrée** — hypothèses sur la nature de la source, activant des stratégies avant la détection :

| Profil | Exemples | Adaptations typiques |
|--------|----------|---------------------|
| `photo_phone` | Photo smartphone, fond variable | Auto-crop agressif, EXIF, contraste adaptatif |
| `scan` | Scan plat, fond blanc | Binarisation Otsu, marge blanche |
| `illustration` | Dessin numérique exporté | Peu de bruit, traits propres |
| `logo` | Logo vectoriel ou raster | Formes simples, peu de détails |
| `svg_native` | SVG upload direct | Pipeline SVG dédié, strokes expand |
| `screen_capture` | Capture écran | Compression, aliasing |
| `grid_paper` | Photo sur papier quadrillé | Suppression grille, warning |
| `color_marker` | Feutre coloré sur papier | Masques HSV, centerline |

Le profil peut être :

- **inféré** automatiquement (metadata, heuristiques) ;
- **confirmé** ou corrigé par l’utilisateur si ambigu.

Un même fichier PNG peut être traité différemment selon le profil inféré.

---

## Candidats et décisions utilisateur

### Stratégie produit (décision)

| Situation | Comportement |
|-----------|--------------|
| Un candidat, confiance forte | Auto-sélection — pas de friction |
| Plusieurs candidats crédibles | Exposer choix — vignettes sur la source |
| Aucun candidat crédible | Insight `blocking` + remediation (recadrage, autre fichier) |

**Auto-pick** uniquement si la confiance le justifie.

**Choix utilisateur** dès que l’ambiguïté est réelle — pas une erreur du moteur, une **feature**.

---

## Corpus de validation — décision produit

Créer un **benchmark permanent** — condition de robustesse du moteur.

**Implémentation :** [Cutterlab Benchmark Generator (CBG)](../../benchmark/) — M0 corpus + **M1** visualizer/scoring.

### Structure

```
benchmark/
  fixtures/
    synthetic/        # ~500 cas générés, annotés
    real_world/       # vrais dessins utilisateurs
    boss/             # 25 cas gate release
    failure_cases/    # cas adverses
  benchmark.json      # manifest
  generator/          # YAML + templates + script
```

Chaque fixture : `prompt.md` + `expected.json` + `meta.json` + `notes.md` (+ image ajoutée manuellement).

### Règle d’évolution — invariant produit

> **Aucune évolution du Drawing Interpretation Engine ne peut être considérée comme terminée tant qu’elle n’a pas été évaluée sur le CBG.**

| Portée | Exigence |
|--------|----------|
| Phase moteur (0–5) | Run CBG + rapport avant clôture |
| PR / merge moteur significatif | Évaluation CBG obligatoire |
| Release moteur | Boss fixtures (`fixtures/boss/`) doivent passer |
| Exception | Correctif typo / log sans impact interprétation — documenter l’exemption |

**Toute évolution du Drawing Interpretation Engine** doit être évaluée sur ce corpus avant merge moteur significatif — et **ne peut être déclarée terminée** sans ce run.

| Objectif | Mesure |
|----------|--------|
| Suivre les régressions | Parité ou amélioration par catégorie |
| Mesurer les progrès | Taux auto-résolution, insights pertinents |
| Robustesse | Le moteur devient un système évaluable — pas une boîte magique |

Le corpus est un **actif produit** — pas un dossier de tests jetable.

---

## Relation avec les ADR existants

| ADR | Relation |
|-----|----------|
| **ADR-008** ToolEngine Registry | Les Tool Interpretation Policies s’enregistrent dans le Registry |
| **ADR-019** Living Workshop | N1 consomme l’interprétation ; N3 inchangé dans sa mission ; Product Intelligence consomme les Insights |
| **ADR-020** ToolDesign | `SourceDrawingRef` + `drawingSettings` alimentent le DIE ; `ToolDesign.toolType` pilote Drawing Intent |
| **ADR-022** Live Preview Layer | Couche UX **au-dessus** — réactivité pendant que le DIE recalcule en arrière-plan |

### Hiérarchie documentaire

```
ADR-021 (ce document)
  vision · philosophie · principes · décisions produit
        ↓
DRAWING_INTERPRETATION_ENGINE.md
  audit · algorithmes · heuristiques · phases migration
        ↓
implémentation future (Python core/drawing_interpretation/)
```

ADR-021 doit pouvoir être relu dans deux ans et expliquer **pourquoi** Cutterlab est devenu un moteur de compréhension — pas un simple vectoriseur.

---

## Conséquences

### Ce qui change conceptuellement

| Avant | Après |
|-------|-------|
| `image_vectorizer` = cœur produit | DIE = cœur sémantique ; vectorizer = brique géométrique |
| Contour = sortie | Interprétation = sortie ; contour = vue dérivée |
| Erreur binaire | Insights gradués + confiances |
| Cutter implicitement | Policies explicites par outil |
| Raster / SVG binaire | Profils d’entrée riches |

### Ce qui ne change pas (invariants)

| Invariant | Raison |
|-----------|--------|
| Hero Renderer gelé | Présentation visuelle séparée |
| Preview Asset = sortie N3 (ADR-017) | Contrat web inchangé |
| ToolDesign = source de vérité Atelier (ADR-020) | Le DIE informe ; l’utilisateur confirme |
| Streamlit / legacy | Migration progressive, pas big-bang |
| **CBG obligatoire** | Aucune évolution DIE terminée sans évaluation sur le [CBG](../../benchmark/) |

### Impact roadmap

- Nouvelle **track moteur** parallèle au Living Workshop — voir [ROADMAP.md](../../ROADMAP.md)
- Sprint 10 historique (« Vectorisation & analyse ») **enrichi** par l’intention DIE
- Corpus [CBG](../../benchmark/) — Sprint M0 livré ; runner d'évaluation à venir

---

## Critères de validation (acceptation de la direction)

| Critère | Description |
|---------|-------------|
| Modèle documenté | `DrawingInterpretation`, `DrawingIntent`, Insights, confiances — contrats stables |
| Séparation claire | Géométrie / sémantique / outil / fabrication — quatre couches nommées |
| Multi-outils | Même interprétation → policies cutter / tampon / futur |
| Explicabilité | Insights consommables par Companion sans logique ad hoc |
| Corpus | Benchmark permanent défini et peuplé — évaluation CBG obligatoire pour clôturer toute évolution |
| Migration | Phases 0–5 dans document technique — pas de refonte unique |

---

## Points ouverts

| # | Question produit |
|---|------------------|
| 1 | Seuils auto-pick candidats — valider avec corpus |
| 2 | Filtre grille : silencieux vs opt-in utilisateur |
| 3 | Détails internes cutter : toujours ignorés vs opt-in « découper les détails » |
| 4 | Fermeture auto contour ouvert : seuil gap en mm ou relatif au trait |
| 5 | Profils d’entrée : combien exposer dans l’UI vs inférence seule |

---

## Documents liés

- [Cutterlab Benchmark Generator (CBG)](../../benchmark/) — corpus et gate d’évaluation
- [DRAWING_INTERPRETATION_ENGINE.md](../product/DRAWING_INTERPRETATION_ENGINE.md) — spec technique et plan migration
- [WORKSHOP_EDITOR_MODEL.md](../product/WORKSHOP_EDITOR_MODEL.md) — modèle éditeur
- [ADR-019 — Living Workshop Pipeline](./019-living-workshop-pipeline.md)
- [ADR-020 — ToolDesign Entity](./020-tool-design-entity.md)
- [ADR-022 — Live Preview Layer](./022-live-preview-layer.md)
- [ADR-023 — Material Intelligence](./023-material-intelligence-engine.md) — Material Intelligence™ amont de Tool Policy

---

## Résumé

| | |
|---|---|
| **Décision** | Créer le Drawing Interpretation Engine comme couche officielle entre source et fabrication |
| **Changement d’ère** | Vision → compréhension → intention → policy → fabrication |
| **Confiance** | Multi-dimensionnelle et explicable |
| **Feedback** | DrawingInsights — le moteur raconte, pas seulement alerte |
| **Qualité** | Corpus permanent obligatoire — **CBG = gate de complétion** |
| **Implémentation** | Hors scope ADR — voir document technique |

**Cutterlab ne cherche plus seulement des contours. Il cherche à comprendre ce que l’utilisateur veut transformer en outil.**
