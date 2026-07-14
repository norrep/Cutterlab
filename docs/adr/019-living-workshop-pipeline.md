# ADR-019 — Living Workshop Pipeline

**Statut :** Proposé — en attente de validation produit  
**Date :** juillet 2026  
**Décideurs :** produit + architecture  
**Remplace en intention :** l’architecture « deux niveaux » esquissée dans l’audit Sprint 5.2

---

## Philosophie

> **Le temps de réponse perçu est plus important que le temps de calcul réel.**

L’objectif du Living Workshop n’est pas de calculer vite.

L’objectif est que l’utilisateur ait **toujours la sensation que son outil est vivant**.

Aucune interaction utilisateur ne doit sembler bloquer l’atelier.

---

## Principes de rédaction de cet ADR

Cet ADR définit des **responsabilités**, des **contrats** et des **objectifs produit** — pas des choix d’implémentation.

| Ce document fixe | Ce document ne fixe pas |
|------------------|------------------------|
| Missions des trois niveaux | Framework UI, moteur 3D, langage worker |
| Latences perçues cibles | Bibliothèque de rendu ou format de mesh intermédiaire |
| Artefacts produits (DrawingArtifact, LiveGeometryArtifact, ManufacturingBundle) | Structure de fichiers ou nommage de modules |
| Invariants (Preview Asset = N3, Hero stable, pas de 4e niveau pipeline) | Stack technique du jour |

Les mentions d’implémentation actuelle (audit, migration) sont des **constats ou exemples**, jamais des contraintes permanentes.

---

## Contexte

Cutterlab construit un **Atelier** — pas un configurateur de paramètres techniques. Le Living Workshop est devenu le **cœur produit** : l’utilisateur importe un dessin, le corrige, voit son outil prendre forme, puis le commande.

Les fondations existantes :

| Brique | ADR / doc | Rôle aujourd’hui |
|--------|-----------|------------------|
| Preview Asset | ADR-017, ADR-018 | Contrat moteur → web (fabrication dérivée) |
| Hero (viewer + renderer) | gelé Sprint 4C | Présentation visuelle : lumière, matériaux, orbit, Hero Moment |
| ToolEngine Registry | ADR-008 (index) | Extension multi-outils (cutter, stamp, …) |
| Jobs async | ADR-013 (index) | Générations CPU longues |
| ManufacturableAsset | ADR-007 | Mesh fabrication immutable à la commande |

Le Sprint 5.1 a branché l’import réel. Le Sprint 5.2 a exposé une **faiblesse structurelle** : le chemin « correction dessin » réutilise le pipeline de **génération produit complet** comme s’il s’agissait d’un réglage temps réel.

---

## Problème actuel

### Expérience produit

```
réglage dessin
  ↓
attente (4–15 s)
  ↓
nouveau modèle de présentation complet
  ↓
Hero recharge intégralement
```

L’utilisateur a l’impression que **l’atelier se fige**. Le feedback « mise à jour en cours » reste affiché trop longtemps. Le Hero ne « respire » pas — il **recharge**.

### Expérience technique (symptômes)

Nous avons diagnostiqué des timeouts, des processus worker orphelins, des temporisations UI et des états de chargement — ce sont des **symptômes**, pas la cause racine.

La cause racine est **produit** :

> **Une interaction de dessin déclenche une fabrication complète.**

### Pipeline monolithique actuel (constat juillet 2026)

```
Panneau correction dessin
  → temporisation UI
  → appel API monolithique (/workshop/clean)
  → worker éphémère (démarrage à froid)
  → vectorisation + lissage          ~700 ms
  → génération mesh fabrication      ~1 s
  → artefacts inutiles en correction (STL, pricing, debug viz)
  → régions Hero + Preview Asset     ~2,7 s
  → remontage complet du Hero
```

**Durée mesurée (audit Sprint 5.2) : ~4,5 s à chaud, 10–20 s à froid.**  
**Répartition : ~60 % du temps = régénération Preview Asset / régions Hero**, pas la vectorisation.

Voir [AUDIT_PIPELINE_CLEAN_SPRINT_5_2.md](../archive/sprint-reports/AUDIT_PIPELINE_CLEAN_SPRINT_5_2.md).

---

## Audit résumé (Sprint 5.2)

| Constat | Implication produit |
|---------|---------------------|
| Chaque réglage = mesh + STL + Preview Asset complet | Architecture batch, pas interactive |
| Double génération géométrique (fabrication + régions Hero) | Coût CPU inutile en correction |
| Timeout UI < durée worker | Abandon côté client ≠ annulation fabrication |
| Worker non annulé à l’abandon HTTP | Jobs fantômes, contention fichiers session |
| États UI corrigeant un monolithe | Correctifs sur mauvais modèle mental |
| Hero remonté à chaque nouvelle version | Perte de continuité visuelle (caméra, orbit) |

**Verdict audit :** l’architecture actuelle convient à une **commande** ou une **génération explicite**, pas à un **atelier vivant**.

---

## Décision proposée

Adopter un **pipeline en trois niveaux**, universel à tous les outils Cutterlab, orchestré par le **ToolEngine Registry** et consommé par le **Living Workshop**.

Les trois niveaux sont **sémantiques et produit** — pas trois routes HTTP obligatoirement distinctes dès le jour 1, mais **trois responsabilités séparées** dans le code, les contrats et les jobs.

Une **couche transversale Product Intelligence** enrichit les trois niveaux sans en former un quatrième (voir section dédiée).

---

## Architecture cible — trois niveaux

### Vue d’ensemble

```mermaid
flowchart TB
    subgraph PI["Product Intelligence (transversal)"]
        Explain["Explications · conseils · journal"]
    end

    subgraph UI["Atelier"]
        Panel["Configurateur / Correction"]
        DrawingView["Panneau dessin"]
        Hero["Hero — présentation 3D"]
    end

    subgraph L1["Niveau 1 — Drawing Engine"]
        Import["Import"]
        Vector["Vectorisation"]
        Clean["Nettoyage / lissage / crop"]
        Out1["DrawingArtifact"]
    end

    subgraph L2["Niveau 2 — Live Hero Geometry"]
        LiveGen["Représentation géométrique légère"]
        Out2["LiveGeometryArtifact"]
    end

    subgraph L3["Niveau 3 — Manufacturing Engine"]
        Fab["Fabrication complète"]
        Out3["ManufacturingBundle"]
    end

    Panel --> L1
    L1 --> Out1
    Out1 --> DrawingView
    Out1 --> L2
    L2 --> Out2
    Out2 --> Hero
    Out1 --> L3
    L3 --> Out3
    Out3 --> Hero

    L1 -.-> PI
    L2 -.-> PI
    L3 -.-> PI
    PI -.-> UI
```

### Flux produit cible

```mermaid
sequenceDiagram
    participant U as Utilisateur
    participant A as Atelier
    participant D as Drawing Engine
    participant L as Live Hero Geometry
    participant M as Manufacturing Engine
    participant I as Product Intelligence
    participant H as Hero

    U->>A: modifie réglage dessin
    A->>D: apply drawing settings
    D-->>A: DrawingArtifact (<500 ms)
    D-->>I: événement (ex. contour refermé)
    I-->>A: message compréhensible
    A->>H: contour 2D mis à jour
    A->>L: génération live
    L-->>H: LiveGeometryArtifact (<100 ms perçu)
    Note over H: Hero respire — pas de reload

    A->>M: enqueue fabrication (debounce trailing)
    M-->>A: ManufacturingBundle (2–5 s)
    M-->>I: événement (ex. renfort ajouté)
    I-->>A: message compréhensible
    A->>H: swap géométrie finale (sans remount Hero)
```

---

## Niveau 1 — Drawing Engine

### Mission

**Comprendre le dessin.** Transformer l’intention visuelle de l’utilisateur en géométrie 2D fiable, indépendamment de tout outil de fabrication.

### Responsabilités

| Domaine | Opérations |
|---------|------------|
| Import | upload, validation format, persistance source session |
| Vectorisation | raster → polygones, SVG → polygones |
| Nettoyage | recadrage auto/manuel, bruit, lissage, inversion |
| Fidélité contour | inside / center / outside (**offset 2D**, pas mesh 3D) |
| Normalisation | orientation, échelle de travail, métadonnées contour |

### Sorties (DrawingArtifact)

| Artefact | Nature | Consommateur |
|----------|--------|--------------|
| Contour détecté | représentation 2D (ex. SVG) | Panneau « Votre dessin » |
| Polygones | géométrie 2D sérialisée | Niveau 2, Niveau 3 |
| Points contour Hero | séquence 2D normalisée | animation Hero Moment |
| Métadonnées | bbox 2D, aire, complexité | UI, dimensions approximatives, Product Intelligence |

### Ce que ce niveau **ne fait pas**

- Pas de génération mesh 3D de fabrication
- Pas de renforts, poignées, ribs
- Pas de ManufacturableAsset ni Preview Asset
- Pas de prix
- Pas de logique outil-spécifique au-delà du profil vectorisation

### Objectif performance

| Métrique | Cible produit |
|----------|---------------|
| Latence serveur p95 | **< 500 ms** |
| Latence perçue contour 2D | **< 200 ms** après fin de geste |
| Fréquence | **à chaque changement** de réglage dessin |

### Emplacement indicatif (non normatif)

Module dédié côté worker, réutilisant les capacités vectorisation existantes — **sans** invoquer la génération fabrication.

---

## Niveau 2 — Live Hero Geometry

### Mission

**Faire vivre le Hero** avant que la fabrication ne soit prête.

Ce n’est **pas** le vrai produit. C’est une **représentation géométrique légère, honnête et instantanée** des conséquences visuelles des actions utilisateur.

### Responsabilité (invariant)

> Le Live Hero produit une **représentation géométrique légère**, indépendante du moteur de fabrication, permettant au Hero de **réagir immédiatement** aux changements du Drawing Engine.

Son **implémentation** — extrusion côté client, générateur serveur léger, géométrie procédurale, cache de silhouettes, ou toute autre stratégie — est un **choix technique évolutif** qui ne remet pas en cause l’architecture.

### Stratégies d’implémentation possibles (exemples, non exhaustif)

| Stratégie | Idée | Latence typique visée |
|---------|------|------------------------|
| Génération locale | À partir des polygones N1, construire une géométrie 3D simplifiée dans l’environnement de rendu | quasi instantané |
| Worker léger | Mesh grossier sans détails fabrication | < 300 ms |
| Silhouette / volumes stubs | Régions logiques approximatives (lame, poignée…) | < 1 s |
| Hybride | Local par défaut, worker en fallback | selon contexte |

Le choix par outil (`ToolDefinition`) et par plateforme relève du **ToolPipeline**, pas de cet ADR.

### Sorties (LiveGeometryArtifact)

| Champ | Usage |
|-------|-------|
| `geometriesByRegion` | géométrie 3D par région logique (lame, poignée stub…) — format laissé à l’implémentation |
| `bounds` | cadrage live, labels Atelier Reveal |
| `approxDimensionsMm` | fourchette largeur/hauteur |
| `liveRevision` | version légère, indépendante de `manufacturingRevision` |

### Principes produit

1. **Le Hero ne doit jamais attendre le Niveau 3** pour réagir à un réglage dessin.
2. **La live geometry peut être approximative** — l’utilisateur comprend qu’il voit une « respiration », pas la pièce finale.
3. **Pas de séquence Hero Moment complète** sur chaque mise à jour live — réservée à l’import / transitions majeures.
4. **Même sémantique de régions** que le Preview Asset final — pour permettre un **swap** de géométrie sans remontage du Hero.

### Objectif performance

| Métrique | Cible |
|----------|-------|
| Perçu après Niveau 1 | **< 100 ms** |
| Génération live (stratégie la plus rapide disponible) | **≤ 1 frame perceptible** |
| Fallback worker léger | **< 300 ms** |

### Frontière avec le moteur de rendu Hero (gelé)

Le Niveau 2 **alimente la géométrie affichée** ; il ne modifie **ni** l’éclairage, **ni** les matériaux, **ni** la composition visuelle, **ni** les contrôles de navigation.  
Conforme à la contrainte « Hero Renderer gelé » : seules les **données géométriques exposées au Hero** changent.

---

## Niveau 3 — Manufacturing Engine

### Mission

**Construire le vrai produit** — source de vérité fabrication et commerce.

### Responsabilités

| Domaine | Opérations |
|---------|------------|
| Génération outil | via ToolEngine Registry (cutter, stamp, futurs…) |
| Géométrie complète | parois, poignées, renforts, ilots, badge |
| Assets fabrication | ManufacturableAsset |
| Preview Asset final | payload de présentation + manifest (ADR-017, ADR-018) |
| Métier | prix, temps impression, watertight, validations |
| Optimisations usage | céramique, pâtisserie, polymère… |

### Sorties (ManufacturingBundle)

| Artefact | ADR | Immuable commande |
|----------|-----|-------------------|
| ManufacturableAsset | ADR-007 | ✅ à la commande |
| Preview Asset | ADR-017/018 | non — évolue avec ToolDesign |
| Métadonnées | dimensions exactes, prix, régions | — |
| Événements Product Intelligence | décisions automatiques documentées | — |

### Objectif performance

| Métrique | Cible |
|----------|-------|
| Latence p95 | **2–8 s** selon complexité |
| Concurrence | **1 job actif / session / outil** |
| UX | **non bloquant** — feedback discret, pas blocage global |

### Ce niveau **peut** être lent

Ce n’est **pas un bug**. Le Hero a déjà répondu via Niveau 2.

---

## Product Intelligence (cross-cutting concern)

### Mission

**Expliquer les décisions prises par Cutterlab** — rendre l’atelier compréhensible, pas seulement réactif.

Product Intelligence n’est **pas un quatrième niveau** du pipeline. C’est une **couche transversale de connaissance** qui observe, interprète et communique les actions des trois niveaux.

### Ce qu’elle produit

| Sortie | Nature |
|--------|--------|
| Messages utilisateur | explications courtes, contextualisées |
| Journal d’optimisation (futur) | trace narrative des décisions |
| Conseils | suggestions proactives |
| Corrections documentées | « nous avons fait X parce que Y » |
| Signaux métier | adaptation usage (céramique, pâtisserie…) |

### Ce qu’elle **ne produit pas**

- Pas de géométrie
- Pas de fichiers fabrication
- Pas de remplacement du Drawing Engine, Live Hero ou Manufacturing Engine

**Elle produit de la compréhension.**

### Relation avec les trois niveaux

Product Intelligence **enrichit** chaque niveau — elle ne s’intercale pas comme étape bloquante du flux principal.

```mermaid
flowchart LR
    D["Drawing Engine"] -->|événement| PI["Product Intelligence"]
    L["Live Hero"] -->|contexte| PI
    M["Manufacturing Engine"] -->|événement| PI
    PI -->|message| UI["Atelier / Assistant"]
```

**Exemples :**

| Origine | Événement | Product Intelligence → utilisateur |
|---------|-----------|-----------------------------------|
| N1 | contour ouvert détecté | « Nous avons refermé automatiquement votre dessin. » |
| N1 | bruit excessif | « Beaucoup de petits détails — nous pouvons les simplifier. » |
| N3 | renfort ajouté (céramique) | « Nous avons renforcé votre outil pour une utilisation en céramique. » |
| N3 | ilot converti en poinçon | « Cette forme est trop petite pour une paroi — poinçon plein appliqué. » |
| N3 | prix recalculé | « La taille choisie augmente le temps d’impression. » |

### Principes

1. **Non bloquant** — jamais de latence ajoutée au chemin critique N1/N2.
2. **Asynchrone au flux principal** — messages après coup ou en parallèle.
3. **Source de vérité = événements des niveaux** — pas de décision géométrique propre.
4. **Prépare le Journal d’optimisation** — même modèle d’événements, granularité future.
5. **Compatible IA future** — couche d’interprétation et de formulation, pas de remplacement moteur.

### Contrat conceptuel (évolutif)

```typescript
interface ProductIntelligenceEvent {
  source: "drawing" | "live" | "manufacturing";
  type: string;
  severity: "info" | "suggestion" | "warning";
  payload: Record<string, unknown>;
  userMessage?: string;
}
```

---

## Contrat universel — ToolPipeline (tous outils)

Pour éviter une architecture mono-outil, chaque `ToolDefinition` du Registry expose :

```typescript
interface ToolPipeline {
  /** Niveau 1 — optionnel si outil sans dessin (futur) */
  drawingProfile?: DrawingProfile;

  /** Niveau 2 — stratégie de représentation live (implémentation interchangeable) */
  liveGeometry: LiveGeometryStrategy;

  /** Niveau 3 — fabrication */
  manufacture: ManufactureStrategy;
}
```

| Outil | Niveau 1 | Niveau 2 (exemple stratégie) | Niveau 3 |
|-------|----------|------------------------------|----------|
| Cutter | vectorisation + clean | silhouette lame + stub poignée | moteur cutter complet |
| Stamp | idem | empreinte simplifiée | moteur stamp complet |
| Rouleau (futur) | profil 2D + repeat | balayage léger | moteur rouleau |
| Ribs addon (futur) | — | preview ribs | merge fabrication |

Le Living Workshop invoque **ToolPipeline**, pas un moteur de fabrication directement.

Product Intelligence s’abonne aux **événements** émis par chaque stratégie — hors interface ToolPipeline obligatoire au MVP.

---

## Impact sur le Hero (viewer + renderer)

### État actuel (audit — implémentation juillet 2026)

| Comportement | Problème produit |
|--------------|------------------|
| Remontage complet du modèle à chaque nouvelle version | Hero « clignote », continuité perdue |
| Remontage possible du contexte de rendu | Réinitialisation coûteuse |
| Chargement par URL à chaque Preview Asset | Couplage fort N3 → Hero |
| Cycle load/unload couplé au Hero Moment | Animation perturbée par corrections |

**Aujourd’hui, chaque correction = nouveau Preview Asset = reload Hero.**

### Cible ADR-019

```mermaid
flowchart LR
    subgraph Conserver["Conserver entre mises à jour"]
        Cam["Caméra · navigation"]
        Light["Éclairage"]
        Mat["Matériaux · apparence"]
        State["État de session viewer"]
        Frame["Cadrage stable"]
    end

    subgraph Remplacer["Remplacer in-place"]
        Geo["Géométrie par région"]
        BBox["Bounds · hints si Δ > 10%"]
    end
```

| Règle | Détail |
|-------|--------|
| **Pas de remontage du contexte de rendu** | sauf changement d’outil ou de session |
| **Pas de remontage du modèle** | swap live puis swap final |
| **Recadrage caméra** | uniquement si bbox Δ > ~10 % (ADR-017) |
| **Hero Moment** | import / fabrication majeure — pas chaque réglage live |
| **Deux revisions** | `liveRevision` (N2) et `manufacturingRevision` (N3) |

### Contrôleur conceptuel

```typescript
interface HeroGeometryController {
  setLiveGeometry(artifact: LiveGeometryArtifact): void;
  setFinalGeometry(preview: PreviewAssetView): void;
  /** swap atomique — libère ressources précédentes */
}
```

Le Hero **consomme** ; il n’**orchestre** pas les jobs.

---

## Cohérence avec ADR-017 et ADR-018

Cet ADR **étend** ADR-017/018 sans les contredire.

| Principe ADR-017/018 | Position ADR-019 |
|----------------------|------------------|
| Dual asset : fabrication vs preview web | ✅ ManufacturableAsset (N3) + Preview Asset (N3) inchangés |
| Preview Asset = GLB + manifest | ✅ Reste la **sortie présentation finale** (N3) |
| Preview Asset ≠ vérité commande | ✅ LiveGeometryArtifact (N2) n’est **jamais** commandable |
| cameraHints = intention moteur, caméra = viewer | ✅ Inchangé ; N2 peut utiliser bounds approximatifs, N3 affine |
| PreviewAsset = entité domaine | ✅ DrawingArtifact et LiveGeometryArtifact sont des entités **distinctes** |
| revealMode / révélation viewer | ✅ Réservée aux transitions majeures, pas au live |

### Extensions envisagées (documentaires — ne pas modifier ADR-017/018 sans ADR dédié)

| Extension | Niveau | Note |
|-----------|--------|------|
| `drawingRevision` dans manifest | N3 | Lien manifest ↔ DrawingArtifact |
| `liveRevision` / `manufacturingRevision` | N2/N3 | Versionnement indépendant |
| `liveGeometryHints` dans manifest | N3 | Paramètres indicatifs, non normatifs |
| Événements `productIntelligence[]` | transversal | Futur champ manifest ou sidecar |

**Impact sur ADR-017 :** aucune modification requise. ADR-019 précise que le GLB n’est plus déclenché par les réglages dessin — renforçant la séparation fabrication / présentation.

**Impact sur ADR-018 :** aucune modification requise. Les `cameraHints` restent produits par N3 ; N2 peut consommer des bounds provisoires sans produire de hints canoniques.

---

## Impact sur Preview Asset

| Aspect | Avant | Après ADR-019 |
|--------|-------|---------------|
| Rôle | seul pont moteur → Hero | **sortie Niveau 3 uniquement** |
| Fréquence | chaque réglage | fin de geste / changement config lourde |
| Live preview | inexistant | **Niveau 2** — artefact séparé |
| manifest | recalculé souvent | recalculé quand fabrication termine |

**Preview Asset reste le contrat de présentation finale** (ADR-017/018). Il n’est plus le véhicule de feedback temps réel.

---

## Impact sur le moteur de rendu Hero (gelé)

| Composant | Impact |
|-----------|--------|
| Éclairage | **Aucun** |
| Matériaux / apparence | **Réappliqués** sur nouvelle géométrie |
| Composition / ton mapping | **Aucun** |
| Hero Moment | **Réduit** — plus sur chaque update live |
| Labels Atelier Reveal | Bounds N2 approximatifs, affinés N3 |
| Normalisation géométrie | Au swap, pas au remontage |

Le moteur de rendu Hero reste **stable** ; le Living Workshop devient **producteur de géométrie**.

---

## Impact sur le worker (Python aujourd’hui)

### Découpage indicatif

```
engines/
├── drawing/           # Niveau 1
├── live_geometry/     # Niveau 2 serveur (optionnel)
└── manufacturing/     # Niveau 3 — moteurs existants

orchestration/
└── workshop_pipeline  # coordonne N1 → N2? → N3

intelligence/          # Product Intelligence (transversal)
└── events · messages · journal
```

### Règles

| Règle | Raison |
|-------|--------|
| N1 **sans** mesh lourd | latence |
| N3 **sans** double build régions Hero | audit : 60 % temps perdu |
| Worker **persistant** ou pool | fin démarrage à froid par réglage |
| 1 job fabrication / session | éviter contention fichiers |
| STL / pricing **uniquement** N3 | audit : travail inutile en correction |

### API interne conceptuelle

```python
def run_drawing_pipeline(source, settings) -> DrawingArtifact: ...
def run_live_geometry(artifact, tool_type) -> LiveGeometryPayload: ...  # optionnel
def run_manufacturing(artifact, tool_design) -> ManufacturingBundle: ...
def emit_intelligence_event(event: ProductIntelligenceEvent) -> None: ...
```

---

## Impact sur API

### Routes cibles (conceptuelles)

| Route | Niveau | Déclencheur | Réponse |
|-------|--------|-------------|---------|
| `POST /workshop/drawing` | 1 | réglage dessin | DrawingArtifact |
| (local ou API) | 2 | polygones N1 | LiveGeometryArtifact |
| `POST /workshop/manufacture` | 3 | debounce trailing / config lourde | job → Preview Asset |
| (async / SSE) | PI | événements niveaux | messages Product Intelligence |

La route monolithique actuelle **fusionne les trois niveaux** — dépréciée après migration.

### Jobs (alignement ADR-013)

| Niveau | Sync / Async |
|--------|--------------|
| 1 | **sync** (< 500 ms) ou worker chaud |
| 2 | **priorité latence perçue** ; local ou worker selon stratégie |
| 3 | **async job** |
| PI | **async**, jamais bloquant |

L’Atelier **ne bloque jamais** sur N3.

---

## États UX Atelier

Abandonner des états globaux bloquants type « nettoyage en cours / génération preview ».

| État | Signification | UI |
|------|---------------|-----|
| `drawingSync` | N1 en cours | spinner discret sur contour 2D |
| `heroLive` | N2 affiché | Hero réactif — **jamais bloqué** |
| `manufacturingPending` | N3 en queue | badge discret « Affinage 3D… » |
| `manufacturingReady` | N3 terminé | swap final silencieux |
| `error` | N1 ou N3 échoué | message + dernière géométrie valide |
| messages PI | explication | fil assistant / toast non modal |

**Règle :** `heroLive` est l’état nominal pendant l’édition. L’utilisateur ne voit jamais un Hero vide.

---

## Avantages

| # | Avantage |
|---|----------|
| 1 | **UX vivante** — réglage → réaction immédiate |
| 2 | **Séparation des préoccupations** — dessin ≠ fabrication ≠ explication |
| 3 | **Universalité** — même pipeline cutters, tampons, rouleaux |
| 4 | **Respect ADR-017/018** — Preview Asset final inchangé dans son rôle |
| 5 | **Hero renderer gelé** — seule la géométrie change |
| 6 | **Charge serveur** — N3 moins fréquent, N1 cacheable |
| 7 | **Fin des blocages perçus** — N1/N2 ne peuvent pas immobiliser l’atelier 15 s |
| 8 | **Évolutivité** — stratégies N2 interchangeables ; PI prête pour journal et IA |
| 9 | **Intemporalité** — responsabilités stables, technologies substituables |

---

## Inconvénients assumés

| # | Inconvénient | Atténuation |
|---|--------------|-------------|
| 1 | **Double vérité visuelle** temporaire (live vs final) | morphologie proche ; swap final ; label discret |
| 2 | **Complexité orchestration** | 3 contrats + PI transversal |
| 3 | **Live ≠ fabrication** | écart acceptable pour réglages dessin ; config lourde → N3 |
| 4 | **Refactor worker** | migration progressive |
| 5 | **Refactor swap Hero** | hors renderer gelé |
| 6 | **Deux chemins de test** | N1 unitaire ; N3 e2e ; PI événements |

---

## Alternatives envisagées

| Alternative | Verdict |
|-------------|---------|
| Continuer monolithe + optimiser timeouts | ❌ Symptômes, pas cause |
| Architecture 2 niveaux (contour / generate) | ⚠️ Insuffisant — pas de Hero live |
| Tout calculer côté client (moteur complet) | ❌ Duplique fabrication |
| Preview Asset simplifié à chaque réglage (N2 = N3 allégé) | ⚠️ Trop lent pour « respiration » |
| Quatrième niveau Product Intelligence | ❌ Rejeté — transversal, pas pipeline |
| Attendre worker ADR-013 avant Living Workshop | ❌ Bloque le cœur produit |

---

## Stratégie de migration progressive

**Principe :** chaque phase est **livrable**, **testable**, et **rollback-safe**.

```mermaid
gantt
    title Migration Living Workshop Pipeline
    dateFormat YYYY-MM
    section Phase 1
    Drawing Engine           :p1, 2026-07, 3w
    section Phase 2
    Live Hero Geometry       :p2, after p1, 3w
    section Phase 3
    Hero geometry swap       :p3, after p2, 2w
    section Phase 4
    Manufacturing async      :p4, after p3, 4w
    section Phase 5
    Déprécier monolithe      :p5, after p4, 1w
```

### Phase 1 — Drawing Engine (N1)

- Extraire vectorisation + clean du monolithe
- Route dédiée
- Contour 2D instantané ; Hero inchangé temporairement
- **Critère :** réglage dessin → SVG < 500 ms p95, zero Preview Asset

### Phase 2 — Live Hero Geometry (N2)

- Implémenter **une** stratégie live (choix technique du sprint)
- Contrôleur de swap géométrie — parallèle au chargement initial N3
- **Critère :** réglage → Hero réactif < 100 ms perçu ; navigation stable

### Phase 3 — Hero swap

- Fin remontage systématique à chaque version
- Recadrage si Δ bbox > 10 % seulement
- **Critère :** 20 réglages consécutifs — caméra / navigation / éclairage identiques

### Phase 4 — Manufacturing async (N3)

- Route manufacture → job queue
- Retirer travail inutile du chemin correction
- Worker persistant
- **Critère :** fabrication 2–8 s non bloquante ; swap final silencieux

### Phase 5 — Décommissionnement

- Supprimer route monolithique
- Migrer états UI
- Documenter ToolPipeline + hooks Product Intelligence

### Product Intelligence

- **Phase 1–2 :** événements N1 simples (messages statiques)
- **Phase 4+ :** événements N3 (renforts, optimisations usage)
- **Futur :** Journal d’optimisation, IA — même couche transversale

### Ce que nous **ne** faisons **pas** en Phase 0

Stabiliser le monolithe (timeouts, kill worker) **reporté** tant qu’il reste le chemin principal — perpétue le mauvais modèle mental.

Exception : garde-fou temporaire 1 job/session si monolithe encore en prod.

---

## Critères de validation architecture

| # | Critère |
|---|---------|
| 1 | Réglage dessin → contour 2D + Hero live **< 100 ms perçu** |
| 2 | Fabrication complète **non bloquante** |
| 3 | Hero **ne remount pas** sur correction dessin |
| 4 | Preview Asset = **sortie N3 uniquement** (ADR-017/018) |
| 5 | Même pipeline pour **cutter et stamp** |
| 6 | Commande = **ManufacturableAsset N3** — jamais live geometry |
| 7 | Moteur rendu Hero **inchangé** |
| 8 | Product Intelligence **non bloquante**, événements documentés |

---

## Peut-on revenir dessus plus tard ?

**Oui**, partiellement :

- Stratégie d’implémentation N2 — interchangeable
- Format DrawingArtifact — évolutif
- Routes API — renommables
- Richesse Product Intelligence — progressive

**Non**, pour les principes :

- Trois niveaux de responsabilité séparés
- Product Intelligence transversal, pas quatrième niveau
- Le Hero ne attend pas la fabrication pour respirer
- Preview Asset = présentation finale, pas feedback live

---

## Documents liés

| Document | Lien |
|----------|------|
| [AUDIT_PIPELINE_CLEAN_SPRINT_5_2.md](../archive/sprint-reports/AUDIT_PIPELINE_CLEAN_SPRINT_5_2.md) | Mesures, symptômes |
| [SPRINT_5_LIVING_WORKSHOP.md](../product/SPRINT_5_LIVING_WORKSHOP.md) | Vision produit |
| [PREVIEW_ASSET_SPEC.md](../PREVIEW_ASSET_SPEC.md) | Contrat Preview Asset (N3) |
| [ADR-017](./017-preview-asset-glb-web.md) | Dual asset fabrication / preview |
| [ADR-018](./018-preview-asset-entity-camerahints.md) | PreviewAsset entité · cameraHints |
| [ARCHITECTURE.md](../ARCHITECTURE.md) | Vue d’ensemble plateforme |

---

## Prochaine étape (hors scope ADR)

Validation produit → passage statut **Accepté** → planification Phase 1 (Drawing Engine).
