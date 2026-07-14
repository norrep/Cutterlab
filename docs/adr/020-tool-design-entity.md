# ADR-020 — ToolDesign Entity

**Statut :** Proposé  
**Date :** juillet 2026  
**Décideurs :** produit + architecture  
**Prérequis :** [ADR-019](./019-living-workshop-pipeline.md) (Living Workshop Pipeline) — direction validée  
**Complète :** [ADR-005](./README.md) (index — séparation WorkshopSession, Creation, ToolDesign)

---

## Contexte

Le Living Workshop (ADR-019) définit **comment** le moteur réagit : trois niveaux (Drawing Engine, Live Hero Geometry, Manufacturing Engine) plus Product Intelligence transversal.

Il manque encore **quoi** traverse ce pipeline — l’objet produit central que l’Atelier modifie, persiste et envoie au worker.

### Situation juillet 2026

| Zone Atelier | État | Problème |
|--------------|------|----------|
| Panneau gauche — correction dessin | partiel (Sprint 5.2) | sliders branchés sur monolithe `/clean` ; preview bloquante |
| Hero — présentation 3D | mature (gelé) | recharge complet à chaque regénération |
| Panneau droit — configurateur | **UI mock / partielle** | usage, taille, prix, type outil non branchés sur un modèle domaine |
| État client | `WorkshopDraft` + `localStorage` | mélange session, réglages dessin, preview cache, statuts pipeline |

Sans entité domaine explicite, chaque sprint ajoute des champs ad hoc (`cleaning`, `sizeCm`, `preview`, `pipelineStatus`…) dans un état React. Le panneau droit futur (tampon, options, prix live) aggraverait cette dette.

### Sprint 5.2 en cours (sans le reprendre ici)

Objectifs identifiés — **non implémentés dans cet ADR** :

- modification du dessin détecté (lissage, bruit, recadrage, fidélité contour) ;
- preview non bloquante ;
- orientation cohérente 2D / 3D.

Ces travaux devront **écrire dans `ToolDesign.drawingSettings`** et consommer le pipeline ADR-019 — pas appeler le moteur directement.

---

## Décision proposée

Introduire **`ToolDesign`** comme **source de vérité produit** de l’intention utilisateur dans l’Atelier :

> « Voici l’outil que l’utilisateur est en train de créer. »

`ToolDesign` est une **entité domaine** — pas un fichier, pas un mesh, pas un état UI.

Le panneau gauche (dessin), le panneau droit (configurateur) et le Hero **lisent et écrivent** `ToolDesign` (via versions). Le **pipeline ADR-019** produit des **artefacts dérivés** à partir de `ToolDesign` + source.

---

## Ce que ToolDesign n’est pas

| ❌ Ce n’est pas | ✅ C’est plutôt |
|----------------|-----------------|
| Un SVG | Référence vers `SourceDrawing` / `Creation` |
| Un GLB / STL | Entrée du Manufacturing Engine → `PreviewAsset` / `ManufacturableAsset` |
| Un `PreviewAsset` | Artefact de présentation (sortie N3) |
| Un état React (`WorkshopDraft`) | Projection UI + session ; `ToolDesign` vit dans le domaine |
| Une `WorkshopSession` | Contexte éphémère (TTL, autosave, navigation) |
| Un job worker | Opération async déclenchée **par** changement de `ToolDesign` |

---

## Relation avec les autres entités

### Diagramme des relations

```mermaid
erDiagram
    User ||--o{ WorkshopSession : "ouvre"
    WorkshopSession ||--|| ToolDesign : "édite (pointeur actif)"
    Creation ||--o{ ToolDesign : "peut alimenter"
    ToolDesign ||--|| SourceDrawingRef : "référence"
    SourceDrawingRef ||--|| Creation : "identifie"

    ToolDesign ||--o{ ToolDesignVersion : "versionné"
    ToolDesignVersion ||--o| DrawingArtifact : "N1 produit"
    ToolDesignVersion ||--o| LiveGeometryArtifact : "N2 produit"
    ToolDesignVersion ||--o| ManufacturingBundle : "N3 produit"

    ManufacturingBundle ||--|| PreviewAsset : "contient"
    ManufacturingBundle ||--|| ManufacturableAsset : "contient"
    ToolDesignVersion ||--o{ ProductIntelligenceEvent : "explique"

    Order ||--|| ManufacturableAsset : "fige (immutable)"

    WorkshopSession {
        string id
        string userId
        string activeToolDesignId
        datetime expiresAt
    }

    ToolDesign {
        string id
        string toolType
        string creationId
        string currentVersionId
    }

    ToolDesignVersion {
        string id
        json drawingSettings
        json geometrySettings
        json useCase
        json functionalRegion
        json presentationSettings
        json manufacturingSettings
        json pricingInputs
    }

    DrawingArtifact {
        string id
        string contourSvgUrl
        json polygons
    }

    LiveGeometryArtifact {
        string id
        int liveRevision
    }

    PreviewAsset {
        string modelUrl
        json manifest
    }

    ManufacturableAsset {
        string stlUrl
        string checksum
    }
```

### Table de clarification

| Entité | Rôle | Durée de vie | Mutable en Atelier ? |
|--------|------|--------------|----------------------|
| **WorkshopSession** | Contexte UX : onglet, autosave, brouillon local | Éphémère (TTL) | Oui — pointeur vers ToolDesign actif |
| **Creation** | Le dessin importé — identité « mon motif » | Permanent | Source remplaçable (re-import) |
| **ToolDesign** | Intention complète de fabrication d’un outil | Permanent | Oui — cœur éditable |
| **ToolDesignVersion** | Snapshot immuable des paramètres à un instant T | Immutable | Non — append-only |
| **DrawingArtifact** | Résultat N1 — contour compris | Par version | Non — regénéré |
| **LiveGeometryArtifact** | Résultat N2 — preview légère | Par version / liveRevision | Non — regénéré |
| **PreviewAsset** | Présentation web finale (ADR-017/018) | Par version N3 | Non — regénéré |
| **ManufacturableAsset** | Fabrication STL | Par version N3 ; **figé à la commande** | Non — immutable après order |
| **ProductIntelligenceEvent** | Explication d’une décision | Append-only | Non |

**Règle ADR-005 préservée :** une `Creation` peut alimenter **plusieurs** `ToolDesign` (ex. même dessin → cutter + tampon).

**Règle commande (ADR-007) :** `Order` → `ManufacturableAsset` figé — jamais un `ToolDesign` mutable.

---

## Structure de ToolDesign

`ToolDesign` = identité stable + **version courante** (`ToolDesignVersion`).

Chaque PATCH utilisateur crée une nouvelle version (ou incrémente un brouillon selon stratégie autosave — voir décisions ouvertes).

### Blocs de données

#### 1. `toolType`

Type d’outil Cutterlab — dispatch via ToolEngine Registry (ADR-008, ADR-016).

| Valeur | Description |
|--------|-------------|
| `cutter` | Emporte-pièce |
| `stamp` | Tampon |
| *(futur)* `roller`, `rib`, … | Extension registry |

#### 2. `sourceDrawing`

Référence vers le dessin source — **pas** le fichier inline.

| Champ | Description |
|-------|-------------|
| `creationId` | Lien `Creation` domaine |
| `sourceAssetId` | Fichier importé original (blob) |
| `sourceKind` | `svg` · `image` · `photo` |
| `sessionSourcePath` | *(transitoire MVP local)* chemin session Atelier |
| `fileName` | Nom affiché |

Le Drawing Engine lit la source via cette référence + `drawingSettings`.

#### 3. `drawingSettings`

Paramètres **Niveau 1** — correction du dessin détecté (Sprint 5.2).

| Champ | Description |
|-------|-------------|
| `autoCrop` | Recadrage automatique |
| `manualCrop` | Rectangle normalisé 0–1 |
| `useManualCrop` | Priorité recadrage manuel |
| `smooth` | Lissage contour (0–8) |
| `denoise` | Suppression bruit (0–8) |
| `invert` | Inversion clair/foncé |
| `contourFidelity` | `inside` · `center` · `outside` |
| `orientationCorrection` | *(futur)* flags normalisation 2D |

**Ne pas confondre** avec la géométrie 3D de fabrication — ici uniquement « comprendre le dessin ».

#### 4. `geometrySettings`

Paramètres **Niveau 2 / 3** — forme de l’outil (panneau droit).

| Champ | Description |
|-------|-------------|
| `sizeMm` / `sizeCm` | Largeur cible de decoupe / empreinte |
| `bladeHeight` | Profondeur lame (cutter) |
| `wallThickness` | Épaisseur paroi |
| `detailLevel` | Finesse / samples |
| `strength` | Solidité — preset ribs / parois |
| `ribOptions` | Renforts : auto, count, style |
| `handleOptions` | Poignée : présence, style |
| *(stamp)* `reliefDepth`, `imprintMode` | Extension tampon |

Résolution finale via `ToolDefinition` + `ToolEngine.resolve_params()` — `geometrySettings` = **intention utilisateur**, pas paramètres moteur bruts.

#### 5. `useCase`

Usage métier — pilote presets et Product Intelligence.

| Valeur | Effet typique |
|--------|---------------|
| `ceramic` | Hauteur, renforts, matière |
| `pastry` | Relief, souplesse, finition alimentaire |
| `polymer` | Finesse, démoulage |
| `other` | Neutre |

Aligné sur `UseCaseId` Atelier actuel — migrera dans le domaine.

#### 6. `functionalRegion`

Sémantique métier de la zone fonctionnelle — **partie issue du dessin utilisateur**.

| Champ | Description |
|-------|-------------|
| `regionType` | `cutting_zone` (cutter) · `imprint_zone` (stamp) · futur |
| `derivedFromDrawing` | Toujours `true` — la forme vient du motif |
| `displayColor` | Couleur métier preview (Atelier Reveal) |
| `label` | Libellé UI (« Zone de coupe ») |

La géométrie exacte vient des artefacts — `functionalRegion` est la **signification**, pas le mesh.

#### 7. `presentationSettings`

Paramètres **affichage Hero** — sans toucher au renderer gelé.

| Champ | Description |
|-------|-------------|
| `previewTint` | Teinte optionnelle preview |
| `heroMomentPolicy` | `onFirstImport` · `never` · `onMajorChange` |
| `revealMode` | `first` · `update` · `none` (ADR-017) |
| `cameraHintsOverride` | *(rare)* override manifest |

#### 8. `manufacturingSettings`

Paramètres **production** — N3 et commande.

| Champ | Description |
|-------|-------------|
| `productionProfile` | Standard · fine · robuste |
| `material` | PLA · PETG · … |
| `printConstraints` | Bambu, épaisseur min, … |
| `exportFormats` | `stl` · futur `3mf` |

#### 9. `pricingInputs`

Entrées **pricing** — sortie calculée, pas stockée comme vérité absolue (ADR-014).

| Champ | Description |
|-------|-------------|
| `sizeMm` | Dérivé geometrySettings |
| `volumeMm3` | Depuis ManufacturingBundle |
| `complexityScore` | Polygones, ilots, hauteur |
| `material` | Depuis manufacturingSettings |
| `estimatedPrintMinutes` | Worker |

`pricingOutputs` (prix EUR, temps) = **résultat** attaché à la version, recalculé quand N3 termine.

---

## Relation avec ADR-019 — ce qui circule dans le pipeline

```mermaid
flowchart LR
    TD["ToolDesign (version courante)"]
    SD["SourceDrawing"]

    TD --> N1
    SD --> N1
    N1["Drawing Engine"] --> DA["DrawingArtifact"]

    TD --> N2
    DA --> N2
    N2["Live Hero Geometry"] --> LG["LiveGeometryArtifact"]

    TD --> N3
    DA --> N3
    N3["Manufacturing Engine"] --> MB["ManufacturingBundle"]
    MB --> PA["PreviewAsset"]
    MB --> MA["ManufacturableAsset"]

    TD --> PR["Pricing Engine"]
    MB --> PR
    PR --> PO["PricingOutputs"]

    N1 & N3 --> PI["Product Intelligence"]
    PI --> JO["Journal d'optimisation"]
```

| Entrée pipeline | Sortie | Déclencheur typique |
|-----------------|--------|---------------------|
| `ToolDesign` + `SourceDrawing` | `DrawingArtifact` | `drawingSettings.*` |
| `ToolDesign` + `DrawingArtifact` | `LiveGeometryArtifact` | tout changement N1 ou `geometrySettings` léger |
| `ToolDesign` + `DrawingArtifact` | `ManufacturingBundle` | `geometrySettings.*`, `useCase`, fin debounce |
| `ToolDesign` + `ManufacturingBundle` | `PricingOutputs` | fin N3 |
| événements N1/N3 | `ProductIntelligenceEvent[]` | async |

**Invariant :** le worker ne reçoit jamais un état React — uniquement `ToolDesignVersion` sérialisé + références assets.

---

## UX Atelier — panneaux et ToolDesign

### Principe

> **Le configurateur modifie `ToolDesign`. Le pipeline réagit. Le Hero affiche.**

Aucun panneau n’appelle directement `generate_cutter`, `/workshop/clean`, ou le moteur de rendu.

```mermaid
flowchart TB
    subgraph Left["Panneau gauche — Dessin"]
        L1["Import · correction"]
    end

    subgraph Right["Panneau droit — Configurateur"]
        R1["Usage · type · taille · options · prix"]
    end

    subgraph Center["Hero"]
        H["Présentation 3D + contour 2D"]
    end

    TD["ToolDesign"]
    PL["Pipeline ADR-019"]

    L1 -->|"drawingSettings"| TD
    R1 -->|"geometrySettings · useCase · …"| TD
    TD --> PL
    PL --> H
```

### Exemples de flux produit

**Correction dessin (Sprint 5.2 — cible)**

```
Utilisateur → lissage +1
  → ToolDesign.drawingSettings.smooth
  → Drawing Engine → DrawingArtifact
  → Live Hero → LiveGeometryArtifact
  → (debounce) Manufacturing Engine → PreviewAsset
  → Hero swap final silencieux
```

**Changement taille (panneau droit — futur)**

```
Utilisateur → taille 8 cm → 10 cm
  → ToolDesign.geometrySettings.sizeCm
  → Live Hero met à jour dimensions approximatives
  → Manufacturing Engine (async) → ManufacturingBundle
  → pricingInputs recalculés → prix affiché
```

**Changement usage (panneau droit — futur)**

```
Utilisateur → céramique → pâtisserie
  → ToolDesign.useCase
  → functionalRegion.displayColor
  → geometrySettings presets (via ToolDefinition)
  → Product Intelligence : « Adapté pour pâtisserie alimentaire »
  → Manufacturing Engine async
```

**Changement type outil — cutter → tampon (futur)**

```
Utilisateur → tampon
  → ToolDesign.toolType (+ nouvelle ToolDesign ou branche — voir ouvert)
  → functionalRegion.regionType = imprint_zone
  → pipeline stamp via Registry
```

### État transitoire `WorkshopDraft`

Le type `WorkshopDraft` (juillet 2026) est une **projection partielle** :

| WorkshopDraft aujourd’hui | Devient dans ToolDesign |
|---------------------------|-------------------------|
| `toolType` | `toolType` |
| `sizeCm` | `geometrySettings.sizeCm` |
| `useCase` | `useCase` |
| `cleaning` | `drawingSettings` |
| `preview`, `lastValidPreview` | cache UI des artefacts — **pas** ToolDesign |
| `pipelineStatus` | état orchestration — **pas** ToolDesign |
| `importSessionId` | `WorkshopSession` + `sourceDrawing.sessionSourcePath` |

Migration : Atelier → `ToolDesign` domaine + `WorkshopSession` wrapper.

---

## Modèle conceptuel TypeScript

```typescript
/** Identité stable — une intention de création d'outil */
interface ToolDesign {
  id: string;
  creationId: string;
  toolType: ToolTypeId;
  /** Version courante éditable (autosave cible) */
  currentVersionId: string;
  createdAt: string;
  updatedAt: string;
}

/** Snapshot immuable des paramètres à un instant T */
interface ToolDesignVersion {
  id: string;
  toolDesignId: string;
  revision: number;

  sourceDrawing: SourceDrawingRef;
  drawingSettings: DrawingSettings;
  geometrySettings: GeometrySettings;
  useCase: UseCaseId;
  functionalRegion: FunctionalRegionSettings;
  presentationSettings: PresentationSettings;
  manufacturingSettings: ManufacturingSettings;

  /** Entrées pricing — sorties dans pricingOutputs après N3 */
  pricingInputs: PricingInputs;
  pricingOutputs?: PricingOutputs;

  /** Références artefacts produits (pas inline) */
  artifacts?: {
    drawing?: DrawingArtifactRef;
    live?: LiveGeometryArtifactRef;
    manufacturing?: ManufacturingBundleRef;
  };

  createdAt: string;
}

type ToolTypeId = "cutter" | "stamp" | string;
type UseCaseId = "ceramic" | "pastry" | "polymer" | "other";
type ContourFidelity = "inside" | "center" | "outside";

interface SourceDrawingRef {
  creationId: string;
  sourceAssetId?: string;
  sourceKind: "svg" | "image";
  fileName: string;
  /** Transitoire MVP local — remplacé par sourceAssetId */
  sessionSourcePath?: string;
}

interface DrawingSettings {
  autoCrop: boolean;
  useManualCrop: boolean;
  manualCrop: { x: number; y: number; width: number; height: number } | null;
  smooth: number;
  denoise: number;
  invert: boolean;
  contourFidelity: ContourFidelity;
  orientationCorrection?: { flipY?: boolean; rotateDeg?: number };
}

interface GeometrySettings {
  sizeCm: number;
  sizeMm: number;
  bladeHeightMm?: number;
  wallThicknessMm?: number;
  detailLevel?: "standard" | "fine";
  strength?: "fine" | "standard" | "robust";
  ribOptions?: { enabled: boolean; style?: string };
  handleOptions?: { enabled: boolean; style?: string };
  /** Stamp-specific */
  reliefDepthMm?: number;
  imprintMode?: string;
}

interface FunctionalRegionSettings {
  regionType: "cutting_zone" | "imprint_zone" | string;
  derivedFromDrawing: true;
  displayColor: string;
  label: string;
}

interface PresentationSettings {
  previewTint?: string;
  heroMomentPolicy: "onFirstImport" | "never" | "onMajorChange";
  revealMode: "first" | "update" | "none";
  cameraHintsOverride?: Record<string, unknown>;
}

interface ManufacturingSettings {
  productionProfile: string;
  material: string;
  printConstraints?: Record<string, unknown>;
  exportFormats: ("stl" | "3mf")[];
}

interface PricingInputs {
  sizeMm: number;
  volumeMm3?: number;
  complexityScore?: number;
  material: string;
  estimatedPrintMinutes?: number;
}

interface PricingOutputs {
  priceEur: number;
  printMinutes: number;
  computedAt: string;
}

/** Références légères — blobs séparés (ADR-007) */
interface DrawingArtifactRef {
  id: string;
  revision: number;
  contourSvgUrl: string;
}

interface LiveGeometryArtifactRef {
  id: string;
  liveRevision: number;
}

interface ManufacturingBundleRef {
  id: string;
  manufacturingRevision: number;
  previewAssetId: string;
  manufacturableAssetId: string;
}
```

### Exemple JSON minimal (cutter, correction dessin)

```json
{
  "id": "td_8f3a2c",
  "creationId": "cr_91ab44",
  "toolType": "cutter",
  "currentVersionId": "tdv_0003",
  "currentVersion": {
    "id": "tdv_0003",
    "revision": 3,
    "sourceDrawing": {
      "creationId": "cr_91ab44",
      "sourceKind": "image",
      "fileName": "mon-chat.png"
    },
    "drawingSettings": {
      "autoCrop": true,
      "useManualCrop": false,
      "manualCrop": null,
      "smooth": 2,
      "denoise": 1,
      "invert": false,
      "contourFidelity": "inside"
    },
    "geometrySettings": {
      "sizeCm": 8,
      "sizeMm": 80,
      "bladeHeightMm": 9,
      "wallThicknessMm": 1,
      "detailLevel": "fine",
      "strength": "standard"
    },
    "useCase": "ceramic",
    "functionalRegion": {
      "regionType": "cutting_zone",
      "derivedFromDrawing": true,
      "displayColor": "#4ADE80",
      "label": "Zone de coupe"
    },
    "presentationSettings": {
      "heroMomentPolicy": "onFirstImport",
      "revealMode": "first"
    },
    "manufacturingSettings": {
      "productionProfile": "standard",
      "material": "pla",
      "exportFormats": ["stl"]
    },
    "pricingInputs": {
      "sizeMm": 80,
      "material": "pla"
    }
  }
}
```

---

## WorkshopSession — rôle précis

```typescript
interface WorkshopSession {
  id: string;
  userId?: string;
  activeToolDesignId: string;
  /** Brouillon non persisté domaine — optionnel */
  draftToolDesignVersion?: Partial<ToolDesignVersion>;
  expiresAt: string;
  /** UI-only : panneaux ouverts, scroll, etc. */
  uiState?: Record<string, unknown>;
}
```

`WorkshopSession` **ne remplace pas** `ToolDesign`. Elle pointe vers le design actif et porte l’éphémère UX.

---

## Cohérence avec ADR-017 / ADR-018

| ADR | Relation ToolDesign |
|-----|---------------------|
| ADR-017 | `PreviewAsset` = sortie référencée par `ToolDesignVersion.artifacts.manufacturing` — pas embarqué dans ToolDesign |
| ADR-018 | `cameraHints` dans manifest Preview Asset ; `presentationSettings.cameraHintsOverride` exception rare |
| ADR-007 | `ManufacturableAsset` référencé par version — figé à la commande |

---

## Décisions ouvertes

| # | Question | Options | Recommandation provisoire |
|---|----------|---------|---------------------------|
| 1 | **Granularité versioning** | Chaque slider = nouvelle version vs debounce batch | Debounce 500 ms → une version ; historique complet |
| 2 | **Changement `toolType`** | Nouveau ToolDesign vs mutation | Nouveau ToolDesign sur même Creation |
| 3 | **Creation vs sourceDrawing** | ToolDesign embarque-t-il Creation ou référence seule ? | Référence `creationId` (ADR-005) |
| 4 | **contourFidelity** | drawingSettings vs geometrySettings | **drawingSettings** — offset 2D avant fabrication |
| 5 | **Prix affiché** | Stocker dans ToolDesign ou dériver à l’affichage | `pricingOutputs` sur version après N3 ; jamais éditable |
| 6 | **MVP local sans PostgreSQL** | ToolDesign en JSON session vs domain package | `packages/domain` types + persistance session fichier transitoire |
| 7 | **Alignement WorkshopDraft** | Migration big-bang vs progressive | Progressive : `drawingSettings` d’abord (Sprint 5.2 fix) |
| 8 | **functionalRegion.displayColor** | Par useCase vs par toolType | Matrice ToolDefinition × useCase |
| 9 | **Stamp geometrySettings** | Même interface ou sous-type | `GeometrySettings` union par `toolType` |
| 10 | **PI events** | Dans ToolDesignVersion ou sidecar | Sidecar append-only lié à `versionId` |

---

## Impact sur les prochains sprints

| Sprint / thème | Impact ToolDesign |
|----------------|-------------------|
| **Reprise bug Sprint 5.2** | Brancher correction sur `drawingSettings` ; pipeline N1/N2/N3 via ADR-019 ; retirer monolithe `/clean` ; `pipelineStatus` → orchestration hors ToolDesign |
| **Panneau droit Atelier** | UI écrit `geometrySettings`, `useCase`, `manufacturingSettings` ; prix lit `pricingOutputs` ; mock → domaine |
| **Drawing Engine (ADR-019 Ph.1)** | Entrée : `ToolDesignVersion` ; sortie : `DrawingArtifact` référencé dans version |
| **Live Hero (ADR-019 Ph.2–3)** | Entrée : version + DrawingArtifact ; sortie : LiveGeometryArtifact ; Hero swap sans remount |
| **Manufacturing async (ADR-019 Ph.4)** | Job `manufacture(toolDesignVersionId)` ; sortie ManufacturingBundle |
| **Stamp Engine** | `toolType: stamp` + `GeometrySettings` stamp + `functionalRegion.imprint_zone` ; même ToolDesign, autre ToolDefinition |
| **Pricing live (Sprint 5.x)** | `pricingInputs` → worker → `pricingOutputs` sur version |
| **Persistance PostgreSQL** | ToolDesign + ToolDesignVersion tables ; WorkshopSession TTL |
| **Journal optimisation** | ProductIntelligenceEvent lié à version — hors ToolDesign inline |

### Ordre de migration suggéré

1. Formaliser types `packages/domain` (cet ADR)  
2. Sprint 5.2 fix : `drawingSettings` + Drawing Engine  
3. Panneau droit : `geometrySettings` + `useCase`  
4. Live Hero + swap  
5. Manufacturing async + pricing  
6. Stamp  

---

## Alternatives envisagées

| Alternative | Verdict |
|-------------|---------|
| Tout dans `WorkshopDraft` React | ❌ Dette — panneau droit impossible proprement |
| ToolDesign = PreviewAsset | ❌ Confond intention et artefact |
| Pas de versioning (mutable object) | ❌ Commande / rollback / journal impossibles |
| Creation = ToolDesign fusionnés | ❌ Contredit ADR-005 — même dessin, plusieurs outils |
| Paramètres moteur bruts dans ToolDesign | ❌ Viole ADR-009 — utilisateur parle usage/taille, pas « blade_thickness » |

---

## Conséquences positives

- Single source of truth pour Atelier, worker, pricing, PI  
- Panneau gauche et droit unifiés sous un modèle  
- Pipeline ADR-019 reçoit un contrat d’entrée clair  
- Prépare cutter, stamp, rouleaux sans refonte  
- Séparation nette session / intention / artefacts  

## Inconvénients assumés

- Migration depuis `WorkshopDraft`  
- Versioning + stockage à concevoir  
- Courbe d’apprentissage équipe — domaine vs UI  

---

## Peut-on revenir dessus plus tard ?

**Oui** pour champs et granularité versioning.  
**Non** pour le principe : **ToolDesign = intention produit**, artefacts dérivés séparés.

---

## Documents liés

| Document | Lien |
|----------|------|
| [ADR-019](./019-living-workshop-pipeline.md) | Pipeline 3 niveaux |
| [ADR-017](./017-preview-asset-glb-web.md) | Preview Asset |
| [ADR-018](./018-preview-asset-entity-camerahints.md) | PreviewAsset entité |
| [ARCHITECTURE.md](../ARCHITECTURE.md) | Modèle données § ToolDesign |
| [SPRINT_5_LIVING_WORKSHOP.md](../product/SPRINT_5_LIVING_WORKSHOP.md) | Vision Atelier |
| [AUDIT_PIPELINE_CLEAN_SPRINT_5_2.md](../archive/sprint-reports/AUDIT_PIPELINE_CLEAN_SPRINT_5_2.md) | Contexte bug preview |

---

## Prochaine étape (hors scope ADR)

Validation produit → types `packages/domain` → reprise Sprint 5.2 alignée sur `drawingSettings` + Drawing Engine.
