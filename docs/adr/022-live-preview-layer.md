# ADR-022 — Live Preview Layer

**Statut :** Proposé  
**Date :** juillet 2026  
**Décideurs :** produit + architecture  
**Prérequis :** [ADR-019](./019-living-workshop-pipeline.md) (Living Workshop Pipeline), [ADR-020](./020-tool-design-entity.md) (ToolDesign Entity), [ADR-021](./021-drawing-interpretation-engine.md) (Drawing Interpretation Engine — contexte moteur)  
**Contexte immédiat :** conclusions debug Sprint 5.2 — pipeline N1/N3 amélioré, ressenti utilisateur encore trop lent

---

## Philosophie

> **Pendant l'interaction, le Hero doit répondre avant le serveur.**

Le serveur n'est plus la première source de feedback visuel.

Il devient une source de **validation** et de **fabrication**.

Le temps de réponse perçu ne se gagne pas uniquement en accélérant Python, Next ou le daemon. Il se gagne en **changeant le modèle UX** : l'interface réagit immédiatement à l'intention utilisateur ; le serveur confirme, affine ou corrige ensuite.

---

## Contexte

### Pipeline actuel (post Sprint 5.2)

```
slider
  → POST /contour
  → attente serveur
  → mise à jour React
  → affichage contour
  → N3 différé
```

Même lorsque le daemon N1 répond en ~100–200 ms, l'utilisateur **ressent encore une latence** : le slider ne « vit » qu'après le round-trip réseau + sérialisation + réconciliation React.

Le problème n'est plus seulement technique.

**Le serveur pilote encore le ressenti de l'interface.**

### Constat debug Sprint 5.2

| Amélioration | Limite restante |
|--------------|-----------------|
| Split N1 / N3 | Le contour 2D attend toujours le serveur |
| Daemon persistant N1 | Latence perçue > latence mesurée |
| Latest-wins / coalescing | Évite les files obsolètes, pas le modèle « attendre pour voir » |
| Badge discret N3 | Bon pour N3, insuffisant pour N1 |

Nous ne voulons plus optimiser uniquement l'infrastructure.

Nous voulons introduire une **couche UX** entre l'intention utilisateur et le pipeline serveur.

---

## Décision proposée

Introduire un **Live Preview Layer** — couche Atelier/UI qui orchestre le feedback perçu sans remplacer les moteurs ADR-019.

```
Interaction utilisateur
  → Live Preview Layer
  → feedback visuel immédiat
  → Drawing Engine N1 en arrière-plan
  → Manufacturing N3 différé
  → swap final silencieux
```

Le Live Preview Layer se place **entre** les interactions utilisateur (panneau « Corriger le dessin », configurateur futur) et les appels API (`/contour`, `/generate`).

---

## Responsabilités

### Ce que le Live Preview Layer fait

| Responsabilité | Description |
|----------------|-------------|
| État local immédiat | Met à jour instantanément l'état des sliders et des réglages affichés |
| Contour optimiste | Affiche une version optimiste ou approximative du contour pendant l'interaction |
| Hero léger | Modifie une représentation légère du Hero (overlay, géométrie live N2, ou déformation visuelle) sans attendre le GLB |
| Conservation 3D | Conserve l'ancienne 3D valide tant que la nouvelle n'est pas prête |
| États serveur discrets | Affiche les confirmations serveur (badges « Mise à jour… », « Affinage 3D… ») sans bloquer l'interaction |
| Réconciliation | Fusionne le retour serveur avec l'état local ; ignore les réponses stale (latest-wins côté client) |
| Anti-blocage | Garantit que l'utilisateur ne voit jamais un Hero figé ou un panneau inutilisable pendant un drag |

### Ce que le Live Preview Layer ne fait pas

| ❌ Hors périmètre | ✅ Reste à |
|-------------------|-----------|
| Produire un STL | Manufacturing Engine (N3) |
| Produire un Preview Asset final (GLB) | Manufacturing Engine (N3) |
| Remplacer le Drawing Engine | N1 — source de vérité contour officiel |
| Remplacer le Manufacturing Engine | N3 — mesh fabrication + présentation finale |
| Interpréter le dessin sémantiquement | Drawing Interpretation Engine (ADR-021) |
| Décider des paramètres de fabrication | ToolDesign confirmé + Product Intelligence |
| Modifier le Hero Renderer | Gel Sprint 4C — lumières, matériaux, orbit, Hero Moment |

---

## Relation avec ADR-019

[ADR-019](./019-living-workshop-pipeline.md) définit les **trois niveaux moteur** :

| Niveau | Rôle |
|--------|------|
| N1 — Drawing Engine | Contour officiel, vectorisation, réglages dessin |
| N2 — Live Hero Geometry | Géométrie légère temps réel (à venir) |
| N3 — Manufacturing Engine | Preview Asset GLB, STL, pricing |

**ADR-022** décrit la **couche UX Atelier** qui permet à ces niveaux de ne pas bloquer l'interaction :

```
┌─────────────────────────────────────────────────┐
│  Live Preview Layer (ADR-022) — UI / Atelier    │
│  optimistic state · reconciliation · anti-block │
└────────────────────┬────────────────────────────┘
                     │ async, non bloquant
         ┌───────────┼───────────┐
         ▼           ▼           ▼
        N1          N2          N3
   (Drawing)   (Live Geo)  (Manufacturing)
```

ADR-019 fixe **qui calcule quoi**.

ADR-022 fixe **comment l'utilisateur perçoit le calcul**.

---

## Relation avec ADR-020

[ADR-020](./020-tool-design-entity.md) définit **`ToolDesign`** comme source de vérité produit confirmée.

Le Live Preview Layer manipule une **projection optimiste temporaire** :

| Concept | Rôle |
|---------|------|
| `ToolDesign` | Intention confirmée — ce que le serveur et la fabrication consomment |
| `ToolDesignDraft` | Intention locale optimiste — sliders, contour approximatif, états UI |
| Artefacts serveur | Sorties N1/N2/N3 — contour SVG, live geometry, GLB |
| Preview live locale | Rendu client immédiat — peut diverger temporairement |

Flux :

```
Utilisateur modifie un slider
  → ToolDesignDraft mis à jour immédiatement (local)
  → preview live locale réagit
  → debounce / commit → sync N1
  → serveur valide → ToolDesign confirmé + DrawingArtifact
  → pause → N3 → Preview Asset
  → réconciliation silencieuse ou transition douce
```

Le panneau gauche et le configurateur futur **écrivent d'abord dans `ToolDesignDraft`** ; le serveur **promouvoit** vers `ToolDesign` à la validation.

---

## Relation avec ADR-021

[ADR-021](./021-drawing-interpretation-engine.md) définit **comment le moteur comprend le dessin**.

Le Live Preview Layer **n'interprète pas** — il **affiche** pendant que le DIE recalcule.

Les DrawingInsights (ADR-021) peuvent être surfacés par la couche live sans bloquer l'interaction.

---

## Exemple concret — Sprint 5.2 « Lisser le contour »

### Aujourd'hui

```
Utilisateur glisse « Lisser le contour »
  → fetch POST /contour
  → attente (badge + latence perçue)
  → SVG contour change
  → (2,5 s plus tard) N3 + GLB
```

### Cible

```
Utilisateur glisse « Lisser le contour »
  → slider + contour local réagissent immédiatement
  → serveur recalcule le contour officiel (N1, arrière-plan)
  → si résultat proche : remplacement silencieux
  → si écart important : transition douce ou message discret
  → (pause) N3 différé — ancienne 3D conservée
  → swap GLB silencieux quand prêt
```

---

## Règle d'interaction slider

| Phase | Comportement |
|-------|--------------|
| **Pendant le drag** | Mise à jour optimiste locale uniquement — pas d'appel serveur |
| **Fin de drag ou debounce court** | Synchronisation N1 (`/contour`) — une intention, latest-wins |
| **Après pause (~2,5 s)** | N3 différé (`/generate`) — non bloquant |
| **Invariant** | La 3D finale ne bloque jamais le réglage en cours |

Cette règle remplace le modèle actuel où chaque micro-mouvement (après debounce 300 ms) déclenche N1 avant tout feedback local.

---

## Stratégie d'implémentation (migration documentée — pas de code dans cet ADR)

### Phase 1 — Slider commit model

- Ajouter **`onChange` local** / **`onCommit` serveur** aux `RangeField` et contrôles correction dessin.
- Pendant drag : update `ToolDesignDraft` + preview locale only.
- On commit (mouseup, debounce fin de drag) : appel N1.

**Impact :** séparation nette interaction / synchronisation.

### Phase 2 — Local contour approximation

- Pour les réglages simples (ex. `contourFidelity`, lissage léger), afficher une **approximation locale** du contour avant réponse serveur.
- Le serveur reste **source de vérité finale** pour le SVG officiel.

**Impact :** contour visuel instantané ; N1 confirme ou corrige.

### Phase 3 — Live Hero Geometry (N2)

- Brancher la couche N2 ADR-019 : géométrie légère ou overlay live sur le Hero.
- Hero « respire » immédiatement ; GLB N3 arrive ensuite.

**Impact :** ressenti 3D temps réel sans toucher au Hero Renderer gelé.

### Phase 4 — Reconciliation

- Comparer preview optimiste et artefact serveur (contour points, bbox, hash léger).
- **Proche** → swap silencieux, pas de flash.
- **Écart important** → transition douce ou badge discret « Contour affiné ».

**Impact :** cohérence perçue sans surprise visuelle.

---

## Points ouverts

| # | Question |
|---|----------|
| 1 | Quels réglages peuvent être **optimistes** (fidélité contour, lissage, denoise visuel) ? |
| 2 | Quels réglages **nécessitent le serveur immédiatement** (recadrage manuel, invert, auto-crop) ? |
| 3 | Faut-il un bouton **« Appliquer »** pour certains réglages lourds plutôt qu'un commit automatique ? |
| 4 | Quelle **tolérance d'écart** entre preview locale et contour serveur avant correction visible ? |
| 5 | Où stocker **`ToolDesignDraft`** — `WorkshopDraft` étendu, store dédié, ou sous-objet de session ? |
| 6 | Comment **éviter les incohérences** si N3 part sur un ToolDesignDraft non encore confirmé par N1 ? |
| 7 | Faut-il un **indicateur de divergence** (draft ≠ confirmé) ou rester totalement silencieux ? |

---

## Critères de validation

Une implémentation conforme à cet ADR devra permettre :

| Critère | Mesure |
|---------|--------|
| Slider réactif | Mouvement visuel < 16 ms (une frame) sans attendre le réseau |
| Pas de loader bloquant pendant drag | Panneau et Hero restent interactifs |
| Contour serveur en arrière-plan | N1 arrive après commit, latest-wins |
| Ancienne 3D conservée | Pas de placeholder vide entre deux GLB |
| N3 différé et non bloquant | Badge discret, pas de spinner plein écran |
| Hero Renderer inchangé | Aucune modification du renderer gelé Sprint 4C |

---

## Contraintes

| Zone | Contrainte |
|------|------------|
| Hero Renderer | **Gelé** — pas de modification lumières, matériaux, orbit, Hero Moment |
| DA / design system | Pas de refonte visuelle dans le cadre de cet ADR |
| ADR-019 | Le Live Preview Layer **orchestre** N1/N2/N3, ne les remplace pas |
| ADR-020 | `ToolDesign` confirmé reste la source de vérité fabrication |
| ADR-021 | Le DIE reste la couche sémantique ; le Live Preview ne l'émule pas |

---

## Documents liés

- [ADR-019 — Living Workshop Pipeline](./019-living-workshop-pipeline.md)
- [ADR-020 — ToolDesign Entity](./020-tool-design-entity.md)
- [ADR-021 — Drawing Interpretation Engine](./021-drawing-interpretation-engine.md)
- [SPRINT_5_2_LATEST_WINS_REPORT.md](../archive/sprint-reports/SPRINT_5_2_LATEST_WINS_REPORT.md) — debug pipeline N1/N3
- [AUDIT_PIPELINE_CLEAN_SPRINT_5_2.md](../archive/sprint-reports/AUDIT_PIPELINE_CLEAN_SPRINT_5_2.md) — audit monolithe initial

---

## Résumé

| Avant | Après (cible ADR-022) |
|-------|------------------------|
| Serveur = premier feedback | UI = premier feedback |
| Slider attend `/contour` | Slider + preview locale immédiats |
| Hero recharge ou attend | Hero stable + live layer + swap silencieux |
| Optimisation infra seule | Modèle UX + infra |

**ADR-022 pose la philosophie UX avant reprise du développement.** Aucune implémentation n'est prescrite dans ce document.
