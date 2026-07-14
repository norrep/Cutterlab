# Cutterlab — Modèle éditeur

**Type :** réflexion produit  
**Date :** juillet 2026  
**Public :** design produit, développement futur, décideurs  
**Contexte :** suite ADR-019 (niveaux moteur), ADR-020 (ToolDesign), ADR-021 (Drawing Interpretation Engine), ADR-022 (Live Preview Layer)

---

## Préambule — Le changement de regard

Pendant plusieurs semaines, nous avons raisonné ainsi :

```
Photo ou dessin
    ↓
Pipeline de transformation
    ↓
Objet fabriqué
```

Ce modèle décrit une **usine**. Il est utile pour comprendre le moteur. Il est **mauvais** pour comprendre l'expérience.

Cutterlab n'est pas une chaîne de production que l'utilisateur observe.

Cutterlab est un **éditeur graphique spécialisé** — un logiciel de création où l'on compose un objet réel à partir d'une intention visuelle.

Analogies utiles :

| Logiciel | Ce que l'utilisateur édite | Ce qu'il obtient à la fin |
|----------|---------------------------|---------------------------|
| **Figma** | Un fichier de design (frames, composants, contraintes) | Export PNG, specs dev, prototype |
| **Illustrator** | Un document vectoriel (paths, calques, styles) | PDF, SVG, impression |
| **Canva** | Une mise en page (éléments, texte, brand) | Affiche, réseaux sociaux, print |
| **Cutterlab** | Un **design d'outil** (dessin, forme, usage, dimensions) | Un cutter, tampon, rouleau… prêt à commander |

La finition visuelle vise une **simplicité Apple** : l'utilisateur ne voit pas la complexité, il voit son outil prendre vie.

Ce document décrit **comment Cutterlab pense** — sans parler d'implémentation.

---

## 1 — Quel est le document ?

### Analogie éditeur

Dans Figma, le document est le **fichier Figma** — pas une capture d'écran, pas un export.

Dans Illustrator, le document est le **fichier AI** — pas le PDF généré.

Dans Cutterlab, le document est le **Tool Design** (*design d'outil*).

### Définition produit

> **Le Tool Design est le document central de l'Atelier.**

C'est l'objet que l'utilisateur crée, modifie, sauvegarde, duplique et finit par commander.

Il contient :

- **Ce que l'utilisateur veut fabriquer** — type d'outil, usage, dimensions
- **Comment il veut que ça se comporte** — régions fonctionnelles, contraintes d'usage
- **Comment il veut que ça se présente** — matière perçue, orientation, finition visuelle
- **D'où vient la forme** — référence vers le dessin source importé
- **Comment il veut corriger la forme** — lissage, bruit, recadrage (compréhension du motif)
- **Comment le contour devient un outil** — fidélité du contour, dimensions, usage (transformation en objet fabriqué)
- **Contours intérieurs** — détectés, conservés, intention différée (`ignore` / `cut` / `mark`) — voir [INNER_CONTOUR_POLICY.md](./INNER_CONTOUR_POLICY.md)

### Contours intérieurs (cutter MVP)

Le Tool Design distingue conceptuellement :

- **contour extérieur actif** — seule source de la lame de découpe par défaut ;
- **contours intérieurs stockés** — visibles dans la source, **inactifs** tant qu'aucune intention explicite n'est choisie (section avancée future « Détails intérieurs »).

Cette séparation évite qu'un détail graphique (yeux, plis) devienne automatiquement un poinçon ou un pont de fabrication. Décision : [ADR-025](../adr/025-inner-contour-default-policy.md).

### Ce que le document n'est pas

| Ce n'est pas le document | Pourquoi |
|--------------------------|----------|
| Le fichier PNG/SVG importé | C'est la **matière première** — comme une image placée dans Illustrator |
| Le contour affiché | C'est une **vue dérivée** du dessin + réglages |
| La preview 3D (Hero) | C'est une **présentation** — comme l'aperçu 3D dans un logiciel CAO |
| Le STL / le mesh de fabrication | C'est un **artefact de sortie** — comme un export PDF |
| L'état de la session Atelier | C'est le **contexte d'édition** — fenêtre ouverte, onglet actif, brouillon local |

### Session vs document

Comme Figma distingue **le fichier** et **l'onglet ouvert**, Cutterlab distingue :

- **Tool Design** — le document (persistant, versionné, commandable)
- **Session Atelier** — le contexte d'édition (navigation, autosave, TTL, brouillon en cours)

L'utilisateur édite un Tool Design *dans* une session. Il ne « lance » jamais une session pour « obtenir un objet » — il **ouvre un document**.

### Prospective — Le Drawing Document

*Section prospective — direction produit, pas d'évolution immédiate. Compatible avec ADR-020 (`SourceDrawingRef`) et ADR-022. Aucune modification du Tool Design aujourd'hui.*

Aujourd'hui, le dessin importé est décrit comme une **matière première** : un fichier PNG ou SVG référencé par le Tool Design. C'est exact pour l'Atelier actuel.

À terme, le dessin deviendra probablement bien plus qu'une source passive. Cutterlab pourrait permettre :

- importer une photo ou un SVG ;
- **dessiner directement** dans l'Atelier ;
- **fusionner** plusieurs dessins ;
- **générer** un dessin avec l'IA ;
- conserver **plusieurs variantes** d'un même dessin ;
- **réutiliser** un dessin dans plusieurs Tool Designs.

Le dessin mérite alors d'être pensé comme un **objet métier à part entière** — pas seulement un fichier attaché.

**Aujourd'hui :**

```
SourceDrawing (fichier importé)
        ↓
   Tool Design
```

**Demain (direction produit) :**

```
SourceDrawing (origine brute — photo, SVG, IA, fusion…)
        ↓
Drawing Document (interprétation éditable du dessin)
        ↓
   Tool Design (design d'outil fabriqué)
```

| Concept | Rôle |
|---------|------|
| **SourceDrawing** | Origine brute — ce que l'utilisateur a apporté ou généré |
| **Drawing Document** | Interprétation éditable du dessin — calques, variantes, corrections persistées, indépendante de l'outil |
| **Tool Design** | Document principal de l'Atelier — comment cette forme devient un cutter, tampon, rouleau… |

Le **Drawing Document** préparerait les futurs outils de dessin (canvas, calques, bibliothèque de formes) sans remplacer le Tool Design comme document central.

Analogie éditeur : dans Illustrator, l'**image placée** n'est pas le document — le **calque vectoriel interprété** l'est. Le Drawing Document serait ce calque éditable, réutilisable entre plusieurs exports (plusieurs Tool Designs).

> **Aujourd'hui :** les réglages de correction (`drawingSettings`) vivent dans le Tool Design.  
> **Demain :** ils migreraient naturellement vers le Drawing Document ; le Tool Design ne conserverait qu'une **référence** vers le dessin choisi.

Cette évolution ne crée aucune responsabilité nouvelle immédiate. Elle montre seulement que le modèle éditeur actuel **accueille** un éditeur de dessin sans rupture.

---

## 2 — Que modifie l'utilisateur ?

L'utilisateur ne modifie **jamais** directement un mesh, un STL, un GLB ou une preview 3D.

Il modifie des **propriétés du Tool Design** — des champs sémantiques que le produit comprend.

### Objets métier éditables

| Objet métier | Ce que l'utilisateur perçoit | Exemple de modification |
|--------------|------------------------------|-------------------------|
| **Source du dessin** | « Mon image / mon SVG » | Importer, remplacer |
| **Réglages de dessin** | « Corriger le dessin » | Lisser, débruiter, recadrer, inverser |
| **Réglages de l'outil** | Panneau droit — « Réglages de l'outil » | Fidélité contour (intérieur / centré / extérieur), taille, usage… |
| **Géométrie d'outil** | « La forme de mon outil » | Taille, épaisseur, profil (selon type) |
| **Usage** | « À quoi sert mon outil » | Cookie, pâte, argile, emporte-pièce… |
| **Type d'outil** | « Quel kind of tool » | Cutter, tampon, rouleau, rib… |
| **Présentation** | « Comment je le vois » | Orientation, matière perçue (via usage) |
| **Régions fonctionnelles** | « Où ça coupe, où ça tamponne » | Dérivé automatiquement + ajustements futurs |
| **Paramètres de commande** | « Je suis prêt à fabriquer » | Quantité, options (futur) — pas la fabrication elle-même |

### Principe fondamental

> **Toute interaction utilisateur = une modification du document.**

Pas une « requête de calcul ». Pas un « appel moteur ». Une **commande éditoriale** sur le Tool Design.

Les meshes, contours SVG et previews 3D sont des **rendus** produits *à partir* du document — comme un PDF est produit à partir d'un fichier InDesign.

### Distinction produit — Correction vs réglages outil (Sprint 5.3+)

| Mode | Question utilisateur | UI | Effet |
|------|---------------------|-----|-------|
| **Correction du dessin** | « Cutterlab a-t-il bien compris mon dessin ? » | **Parenthèse** dans l'atelier : Hero en décor (~25 %), contour 2D au premier plan, assistant estompé | N1 — contour détecté |
| **Création / réglages outil** | « Comment ce contour devient-il un cutter ? » | Hero 3D central + panneau « Réglages de l'outil » actif | N3 — géométrie fabriquée |

La correction **ne quitte jamais** le parcours de création — c'est une parenthèse élégante, pas un mode séparé. À la fermeture : overlay contour disparaît, Hero revient au premier plan, animation « La ligne se dresse » rejoue avec le nouveau contour.

La **fidélité du contour** appartient aux **réglages outil**, pas à la correction du dessin.

---

## 3 — Quelles sont les commandes ?

Une **commande** est une action atomique, réversible, qui modifie le Tool Design.

Elle ne lance **jamais** directement une fabrication.

Elle ne bloque **jamais** l'interface en attendant un calcul lourd.

### Commandes — Dessin & correction

| Commande | Effet sur le document |
|----------|----------------------|
| **Importer un dessin** | Attache une source au Tool Design ; initialise les réglages par défaut |
| **Remplacer le dessin** | Change la source ; conserve ou réinitialise les réglages (à définir produit) |
| **Régler le lissage** | Modifie `drawingSettings.smooth` |
| **Régler le débruitage** | Modifie `drawingSettings.denoise` |
| **Inverser le dessin** | Modifie `drawingSettings.invert` |
| **Activer / désactiver l'auto-recadrage** | Modifie `drawingSettings.autoCrop` |
| **Appliquer un recadrage manuel** | Modifie `drawingSettings.manualCrop` |
| **Annuler la dernière correction** | Restaure la version précédente des réglages de dessin |
| **Réinitialiser les corrections** | Revient aux réglages par défaut post-import |

### Commandes — Réglages de l'outil

| Commande | Effet sur le document |
|----------|----------------------|
| **Changer la fidélité du contour** | Modifie `drawingSettings.contourFidelity` (intérieur / centré / extérieur) — transforme le contour en lame fabriquée |

### Commandes — Configurateur

| Commande | Effet sur le document |
|----------|----------------------|
| **Changer la taille** | Modifie `geometrySettings.width` (ou équivalent selon type) |
| **Changer l'usage** | Modifie `useCase` — influence matière perçue, contraintes, pricing |
| **Changer le type d'outil** | Modifie `toolType` — cutter, tampon, rouleau, rib… |
| **Renommer le projet** | Modifie métadonnées du Tool Design |
| **Dupliquer le design** | Crée un nouveau Tool Design à partir de l'actuel |

### Commandes — Navigation & session

| Commande | Effet |
|----------|-------|
| **Ouvrir l'Atelier** | Ouvre une session sur un Tool Design (nouveau ou existant) |
| **Fermer / quitter** | Persiste le brouillon ; ferme la session |
| **Revenir à l'accueil** | Quitte l'édition sans perdre le document si sauvegardé |

### Commandes — Fabrication (explicitement séparées)

| Commande | Nature |
|----------|--------|
| **Demander une preview** | *Événement* déclenché par stabilisation du document — pas une commande utilisateur directe |
| **Valider pour commande** | L'utilisateur déclare le Tool Design prêt — fige une version |
| **Commander** | Crée une commande commerciale à partir d'une version figée |

> **Règle d'or :** glisser un slider = `SetSmoothness(3)`. Ce n'est pas « recalculer le contour ». Le recalcul est une **conséquence** écoutée par d'autres systèmes.

---

## 4 — Quels sont les événements ?

Les **événements** sont des faits qui se produisent *après* une commande (ou à la fin d'un traitement).

Ils ne modifient pas le document directement — ils **informent** les listeners.

### Événements — Document

| Événement | Déclenché quand |
|-----------|----------------|
| `DocumentOpened` | Session Atelier ouverte sur un Tool Design |
| `DocumentChanged` | Toute commande a modifié le document |
| `DocumentSaved` | Autosave ou save explicite réussi |
| `DocumentVersionCreated` | Nouvelle version persistée du Tool Design |
| `DocumentValidated` | L'utilisateur (ou le système) valide une version pour commande |

### Événements — Dessin

| Événement | Déclenché quand |
|-----------|----------------|
| `DrawingImported` | Source attachée au document |
| `DrawingReplaced` | Source changée |
| `DrawingSettingsChanged` | Réglages correction modifiés (lissage, fidélité, etc.) |
| `CropApplied` | Recadrage manuel validé |

### Événements — Configurateur

| Événement | Déclenché quand |
|-----------|----------------|
| `SizeChanged` | Dimension modifiée |
| `UseCaseChanged` | Usage modifié |
| `ToolTypeChanged` | Type d'outil modifié |

### Événements — Rendu & validation

| Événement | Déclenché quand |
|-----------|----------------|
| `ContourValidated` | Le moteur de dessin a produit un contour officiel conforme au document |
| `ContourValidationFailed` | Le contour n'a pas pu être produit — message utilisateur |
| `LivePreviewUpdated` | La couche preview locale a réagi (immédiat, sans validation) |
| `PreviewReady` | Preview 3D de présentation disponible |
| `PreviewStale` | Le document a changé ; la preview affichée est obsolète |
| `ManufacturingCompleted` | Bundle fabrication (mesh + pricing + assets) prêt |
| `ManufacturingFailed` | Échec fabrication — document inchangé |

### Événements — Intelligence produit

| Événement | Déclenché quand |
|-----------|----------------|
| `GeometryInterpreted` | Product Intelligence a interprété la forme |
| `PricingUpdated` | Prix recalculé |
| `ManufacturabilityChecked` | Faisabilité évaluée (avertissements, blocages) |

### Événements — Historique

| Événement | Déclenché quand |
|-----------|----------------|
| `CommandExecuted` | Une commande entre dans l'historique (undo stack) |
| `CommandUndone` | Undo |
| `CommandRedone` | Redo |

---

## 5 — Qui écoute ces événements ?

L'objectif est un **découplage total** : la commande modifie le document ; les systèmes réagissent.

```
                    ┌─────────────────┐
                    │   Commande      │
                    │  (utilisateur)  │
                    └────────┬────────┘
                             │
                             ▼
                    ┌─────────────────┐
                    │  Tool Design    │
                    │   (document)    │
                    └────────┬────────┘
                             │
                             │  DocumentChanged, DrawingSettingsChanged, …
                             │
         ┌───────────────────┼───────────────────┐
         │                   │                   │
         ▼                   ▼                   ▼
┌─────────────────┐ ┌─────────────────┐ ┌─────────────────┐
│  Live Preview   │ │ Drawing Engine  │ │ Product         │
│  (immédiat)     │ │ (contour officiel)│ │ Intelligence   │
└────────┬────────┘ └────────┬────────┘ └────────┬────────┘
         │                   │                   │
         │                   │ ContourValidated  │ GeometryInterpreted
         │                   ▼                   │
         │          ┌─────────────────┐          │
         │          │ Live Hero Geo   │          │
         │          │ (forme légère)  │          │
         │          └────────┬────────┘          │
         │                   │                   │
         │                   │ PreviewRequested  │
         │                   ▼                   ▼
         │          ┌─────────────────┐ ┌─────────────────┐
         └─────────►│ Hero (vue 3D)   │ │ Pricing         │
                    │ présentation    │ │                 │
                    └────────┬────────┘ └─────────────────┘
                             │
                             │ ManufacturingRequested
                             ▼
                    ┌─────────────────┐
                    │ Manufacturing   │
                    │ (preview + STL)   │
                    └─────────────────┘
```

### Listeners — tableau de correspondance

| Listener | Écoute | Agit |
|----------|--------|------|
| **Live Preview** | `DrawingSettingsChanged`, `SizeChanged`, `UseCaseChanged` | Met à jour immédiatement la vue locale (contour approximatif, slider, overlay Hero) |
| **Drawing Engine** | `DrawingSettingsChanged`, `DrawingImported`, `CropApplied` | Produit le contour officiel → émet `ContourValidated` ou `ContourValidationFailed` |
| **Live Hero Geometry** | `ContourValidated`, `SizeChanged`, `ToolTypeChanged` | Met à jour une géométrie légère temps réel |
| **Hero (présentation)** | `LivePreviewUpdated`, `PreviewReady` | Affiche — ne calcule pas. Conserve la dernière 3D valide |
| **Manufacturing** | `DocumentChanged` (debounced), `DocumentValidated` | Produit Preview Asset + Manufacturable Asset → `ManufacturingCompleted` |
| **Pricing** | `GeometryInterpreted`, `UseCaseChanged`, `SizeChanged` | Met à jour le prix affiché |
| **Product Intelligence** | `ContourValidated`, `ToolTypeChanged` | Interprète, conseille, avertit |
| **Historique (Undo/Redo)** | `CommandExecuted` | Empile / dépile |
| **Persistance** | `DocumentChanged` (debounced) | Autosave |
| **Notifications discrètes** | `PreviewStale`, `ManufacturingCompleted`, `ContourValidationFailed` | Badges, toasts légers — jamais bloquants |

### Règle de découplage

> Aucun panneau UI n'appelle directement un moteur.

Le panneau **émet une commande** sur le document.

Les moteurs **écoutent** les événements.

C'est la différence entre un configurateur (« bouton → calcul ») et un éditeur (« action → document → conséquences »).

---

## 6 — Historique — Undo / Redo

### Modèle éditeur

Comme Figma ou Illustrator :

```
Document initial
  → Commande A
  → Commande B
  → Commande C
  → Undo (revient à après B)
  → Commande D (efface le futur possible après B)
```

### Ce qui entre dans l'historique

| Inclus | Exclu |
|--------|-------|
| Toutes les commandes utilisateur sur le Tool Design | Événements système (`ContourValidated`, `PreviewReady`) |
| Import, remplacement dessin | Autosave |
| Chaque réglage correction (commit, pas chaque pixel de drag) | Mises à jour Live Preview optimistes |
| Taille, usage, type | Calculs manufacturing |

### Granularité

- **Pendant un drag de slider** : pas d'entrée historique — preview locale seulement.
- **Au relâchement (commit)** : une entrée `SetSmoothness(n)`.
- **Import dessin** : une entrée — grosse, mais atomique.

### Undo ne signifie pas « annuler le serveur »

Undo restaure le **document** à un état antérieur.

Les listeners réagissent à `DocumentChanged` comme pour toute modification :

- Live Preview → mise à jour immédiate
- Drawing Engine → recalcule si nécessaire
- Manufacturing → invalide la preview stale, replanifie

L'utilisateur ne voit jamais « annulation de requête » — il voit **son outil revenir en arrière**, instantanément à l'échelle perceptible.

---

## 7 — Synchronisation serveur — Le serveur valide, il ne pilote pas

### Ancien modèle (pipeline)

```
Utilisateur agit
  → attend le serveur
  → l'écran se met à jour
```

Le serveur **pilote** l'interface. L'utilisateur subit la latence.

### Nouveau modèle (éditeur)

```
Utilisateur agit
  → le document local change immédiatement
  → l'interface réagit (Live Preview)
  → le serveur reçoit une copie du document (ou du delta)
  → le serveur valide, corrige, produit des artefacts
  → si conforme : remplacement silencieux
  → si divergence : correction douce ou message discret
```

Le serveur **valide** — il ne dirige pas le ressenti.

### Métaphore notaire

| Rôle | Analogie |
|------|----------|
| **Utilisateur + Live Preview** | L'auteur rédige — le texte s'affiche au fil de la frappe |
| **Serveur / moteurs** | Le notaire vérifie, enregistre, produit les copies certifiées |
| **Tool Design confirmé** | Acte enregistré — version officielle |
| **Tool Design brouillon** | Brouillon sur le bureau — valide pour travailler, pas pour commander |

### Règles de synchronisation

1. **Le brouillon local est souverain pendant l'édition** — l'UI ne attend pas.
2. **Le serveur est souverain pour la fabrication** — on ne commande qu'une version validée.
3. **Les réponses tardives ou stale sont ignorées** — latest-wins côté intention utilisateur.
4. **La divergence est normale temporairement** — preview locale ≠ contour officiel pendant quelques instants, c'est acceptable si imperceptible.

---

## 8 — États temporaires

Quatre niveaux distincts — ne jamais les confondre :

```
┌─────────────────────────────────────────────────────────────┐
│  Niveau 1 — Document confirmé (Tool Design versionné)      │
│  Source de vérité. Persisté. Commandable.                 │
└──────────────────────────────┬──────────────────────────────┘
                               │ promotion après validation
┌──────────────────────────────▼──────────────────────────────┐
│  Niveau 2 — Document en cours d'édition (brouillon)         │
│  Intention locale. Sliders, preview optimiste. Undo/redo.   │
└──────────────────────────────┬──────────────────────────────┘
                               │ rendu immédiat
┌──────────────────────────────▼──────────────────────────────┐
│  Niveau 3 — Preview (présentation)                          │
│  Hero 3D, contour affiché. Peut être stale ou optimiste.    │
│  Jamais source de vérité.                                   │
└──────────────────────────────┬──────────────────────────────┘
                               │ dérivé après stabilisation
┌──────────────────────────────▼──────────────────────────────┐
│  Niveau 4 — Fabrication (artefacts de sortie)               │
│  Mesh, STL, pricing, bundle manufacturing. Immutable à      │
│  la commande.                                               │
└─────────────────────────────────────────────────────────────┘
```

### Ce que voit l'utilisateur à chaque niveau

| Niveau | L'utilisateur voit | L'utilisateur ne voit pas |
|--------|-------------------|---------------------------|
| Brouillon | Sliders qui bougent, contour qui réagit | La synchronisation |
| Preview | Son outil en 3D, badge discret « Affinage… » | STL, jobs, échecs internes |
| Confirmé | « Prêt à commander » | Versions, IDs |
| Fabrication | Prix final, bouton Commander | Mesh manufacturing |

### Transitions

```
Édition active     →  Preview stale (badge discret)  →  Preview à jour
Édition stabilisée →  Validation contour             →  Preview raffinée
Validation OK      →  Manufacturing (fond)           →  Preview 3D swap silencieux
Validation commande → Fabrication figée              →  Commande
```

---

## 9 — Vision long terme — Multi-outils

Le modèle éditeur est **agnostique du type d'outil**.

### Tool Design = document générique

Chaque type d'outil (cutter, tampon, rouleau, rib, futur…) est un **même genre de document** avec des **blocs activés** :

| Bloc | Cutter | Tampon | Rouleau | Rib |
|------|--------|--------|---------|-----|
| Source dessin | ✓ | ✓ | ✓ | ✓ |
| Réglages dessin | ✓ | ✓ | ✓ | ✓ |
| Profil / géométrie | lame | face | cylindre | nervure |
| Usage | ✓ | ✓ | ✓ | ✓ |
| Régions fonctionnelles | bord de coupe | face d'impression | surface rouleau | ligne de pliage |
| Présentation Hero | ✓ | ✓ | ✓ | ✓ |

### Commandes extensibles

Nouvel outil = nouvelles commandes **sur le même document** :

- `SetRollerDiameter(40)` — pas un nouveau pipeline
- `SetStampDepth(2)` — pas une nouvelle page

Le **Tool Engine Registry** (concept produit) déclare quelles commandes et blocs existent par type — l'Atelier reste un éditeur unique.

### Listeners identiques

Drawing Engine, Live Preview, Manufacturing, Pricing écoutent les **mêmes événements** — seule l'interprétation change selon `toolType`.

---

## 10 — Vision long terme — Le Projet

*Section prospective — direction produit, pas d'évolution immédiate. Compatible avec ADR-005 (séparation Session / Creation / ToolDesign) et ADR-020. Le Tool Design reste le document de référence aujourd'hui.*

Aujourd'hui, nous parlons d'un **Tool Design** — un document qu'un utilisateur ouvre dans l'Atelier, modifie et commande.

À long terme, un utilisateur ne créera probablement pas **un outil isolé** : il créera un **projet** — un conteneur éditorial qui regroupe tout son travail créatif autour d'une intention.

### Définition prospective

> **Le Projet est l'espace de travail persistant qui contient les documents, versions et livrables d'une création Cutterlab.**

Comme un **dossier Figma** ou un **projet Illustrator** peut contenir plusieurs artboards et exports, un Projet Cutterlab pourrait contenir :

```
Project
├── Drawing Document(s)     ← formes éditables, variantes, bibliothèque
├── Tool Design(s)          ← un ou plusieurs outils dérivés des dessins
├── Versions                ← historique des itérations
├── Assets                  ← exports, previews, fichiers dérivés
└── Orders                  ← commandes passées à partir de versions figées
```

### Ce que cela change — et ce que cela ne change pas

| Aujourd'hui | Demain (direction produit) |
|-------------|---------------------------|
| Tool Design = document central | Tool Design = document central **dans l'Atelier** |
| Session Atelier = contexte d'édition | Projet = conteneur persistant ; Session = onglet ouvert sur un Tool Design |
| Un dessin par Tool Design | Plusieurs dessins partagés ; plusieurs Tool Designs par projet |
| « Renommer le projet » = métadonnée Tool Design | « Renommer le projet » = métadonnée Projet |

**Le Tool Design ne disparaît pas.** Il devient un membre d'un ensemble plus large — comme un artboard Figma reste un document éditable au sein d'un fichier plus vaste.

### Compatibilité avec le modèle actuel

Le modèle éditeur décrit dans ce document reste **intact** :

- Les **commandes** modifient toujours un Tool Design (ou, demain, un Drawing Document).
- Les **événements** et **listeners** restent découplés.
- Le **Live Preview Layer** (ADR-022) réagit toujours à l'intention utilisateur — qu'elle vive dans un Tool Design ou, plus tard, dans un Drawing Document.
- Les **niveaux moteur** ADR-019 consomment toujours des documents confirmés — le Projet n'est qu'un **organisateur**, pas un moteur.

### Analogie

| Logiciel | Conteneur | Document éditable |
|----------|-----------|-------------------|
| Figma | Fichier / Team project | Frame, composant |
| Illustrator | Projet / document | Artboard |
| Cutterlab (aujourd'hui) | Session Atelier | Tool Design |
| Cutterlab (demain) | **Projet** | Drawing Document + Tool Design |

> **Phrase produit prospective :**  
> *L'utilisateur ouvre un projet, y travaille ses dessins, en dérive des outils, en commande certains — tout reste dans le même espace créatif.*

Aucune responsabilité nouvelle aujourd'hui. Cette section montre seulement que l'architecture éditeur actuelle **scale** vers un produit plus riche sans remise en cause des ADR existants.

---

## Synthèse — Cutterlab pense comme un éditeur

| Configurateur (ancien regard) | Éditeur (nouveau regard) |
|------------------------------|--------------------------|
| Photo → pipeline → objet | Document → commandes → rendus |
| Slider → calcul | Slider → propriété du document |
| Attendre la preview | Preview réactive + validation en fond |
| État UI monolithique | Document + brouillon + vues dérivées |
| Moteur au centre | Intention utilisateur au centre |
| Un flux par feature | Événements + listeners découplés |

### Phrase produit

> **Cutterlab est l'éditeur où l'on compose un outil réel.  
> Le dessin est la matière. Le Tool Design est le document.  
> La 3D est la vue. La fabrication est l'export.**

---

## Conséquences pour la suite (sans prescrire d'implémentation)

Cette réflexion **confirme** la direction ADR-020 (Tool Design = document), ADR-021 (Drawing Interpretation Engine) et ADR-022 (Live Preview = réactivité éditeur).

Les sections prospectives **Drawing Document** (§1) et **Projet** (§10) préparent des évolutions naturelles — éditeur de dessin, multi-outils par projet — **sans modifier** ADR-019, ADR-020, ADR-021 ni ADR-022, et sans nouvelle responsabilité immédiate.

Ce document **traduit** les ADR existants en langage produit.

Une **ADR-023** (ou ultérieure) pourrait devenir pertinente si nous formalisons :

- le **bus de commandes / événements** Atelier (pattern CQRS éditorial) ;
- le contrat **Undo/Redo** sur Tool Design ;
- la **promotion brouillon → version confirmée**.

Pour l'instant : **reprendre le développement** en posant chaque feature sous la question :

> *« Est-ce une commande sur le document, ou un listener qui réagit ? »*

---

## Documents liés

- [ADR-019 — Living Workshop Pipeline](../adr/019-living-workshop-pipeline.md) — niveaux moteur
- [ADR-020 — ToolDesign Entity](../adr/020-tool-design-entity.md) — document domaine
- [ADR-021 — Drawing Interpretation Engine](../adr/021-drawing-interpretation-engine.md) — compréhension du dessin
- [ADR-022 — Live Preview Layer](../adr/022-live-preview-layer.md) — réactivité éditeur
- [SPRINT_5_LIVING_WORKSHOP.md](./SPRINT_5_LIVING_WORKSHOP.md) — vision Atelier
