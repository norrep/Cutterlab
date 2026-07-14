# Spécification produit — Preview Asset & ProductViewer

> **Statut** : Validé — base V2.2 documentée dans [docs/product/PREVIEW-README.md](./product/PREVIEW-README.md)  
> **Contexte** : audit rendu 3D (juin 2026) + arbitrages produit (juin 2026)  
> **ADR** : [ADR-017](./adr/017-preview-asset-glb-web.md)  
> **Principe directeur** : STL = fabrication ; Preview Asset GLB = affichage web  
> **Hors scope** : implémentation, tuning shader, sprint thumbnail PNG

---

## 1. Vision produit

La preview est le **héros** de l’Atelier. L’utilisateur doit ressentir :

1. **Compréhension immédiate** — « voici mon outil »
2. **Reconnaissance du dessin** — pour un cutter : *« mon contour est devenu la zone fonctionnelle »* — mise en évidence via la **Couche couleur fonctionnelle** sur `cutting_zone` (§1bis) ; cadrage focal `cutting_edge` (Sprint 4.6)
3. **Confiance** — rendu premium, stable, sans jargon technique
4. **Plaisir tactile** — interaction fluide, moment de révélation à l’apparition
5. **Continuité** — chaque régénération met à jour l’aperçu sans rupture brutale

### 1bis. Couche couleur fonctionnelle (*Functional Color Layer*)

> **Décision DA actée — juillet 2026** · Charte : [VISION.md](../VISION.md) · Sprint Hero : [SPRINT_4C_HERO_MOMENT_ATELIER.md](./archive/sprint-reports/SPRINT_4C_HERO_MOMENT_ATELIER.md)

#### Règle fondamentale

**La couleur Cutterlab n’est pas un habillage. C’est une information produit.**

Elle ne doit **jamais** être décorative. Elle identifie la **partie fonctionnelle directement issue du dessin détecté** par Cutterlab (contour simplifié et optimisé) pour que l’utilisateur comprenne immédiatement : *« c’est mon dessin »*.

#### Formulation (obligatoire)

| ❌ Interdit en copy / DA | ✅ Formulation produit |
|-------------------------|------------------------|
| « La lame est verte » | « La partie issue du dessin utilisateur est mise en évidence » |
| Couleur comme style | Couleur comme **signal fonctionnel** |

#### Principe

**Tout ce qui provient directement du dessin importé reçoit la couleur métier. Le reste de l’outil reste neutre** (poignée, renforts, structure, accessoires).

La couleur sert à :

- reconnaître le dessin ;
- identifier la zone fonctionnelle ;
- différencier les usages ;
- donner de la personnalité à chaque outil ;
- créer une signature visuelle Cutterlab.

#### Couleur et usage

| Horizon | Comportement |
|---------|--------------|
| **MVP (Hero 4C.1)** | Teinte Cutterlab `#c5ef00` sur la région fonctionnelle cutter (`cutting_zone`) |
| **Cible** | Teinte liée à l’**usage** choisi : céramique, pâtisserie, pâte polymère, autre, futurs usages |

#### Régions par type d’outil

| toolType | Région fonctionnelle (couleur) | Origine géométrique |
|----------|-------------------------------|---------------------|
| `cutter` | **`cutting_zone`** | Contour de coupe issu du dessin détecté |
| `stamp` | **`imprint`** (cible) | Relief qui imprime |
| (futur) rouleau | motif de surface | Dessin appliqué sur la surface |
| fallback | zone fonctionnelle taguée moteur | Partie directement dérivée du dessin |

#### Preview Asset vs Manufacturable Asset

| Couche | Couche couleur fonctionnelle |
|--------|------------------------------|
| **Preview Asset (GLB)** | ✅ Région géométrique nommée (ex. `cutting_zone` dans le GLB hero) + matériau fonctionnel appliqué côté ProductViewer — **sans modifier le Hero Renderer global** |
| **Manufacturable Asset (STL MVP)** | ❌ Mesh unifié, **aucune** métadonnée couleur |
| **Fabrication cible** | **3MF multi-couleur / multi-matériau** (non implémenté) — produit en parallèle du STL, jamais confondu avec le Preview Asset ([ADR-017](./adr/017-preview-asset-glb-web.md)) |

**Implémenté (juillet 2026)** : nœud `cutting_zone` dans le GLB preview cutter (~1 mm au tranchant), manifest `geometryRegions.cutting_zone`, matériau `#c5ef00` côté viewer uniquement.

**Phase 2 Hero Runtime (juin 2026)** — pipeline `single_product_mesh_v2` (**dev-only**, validation visuelle pending) :

| Élément | Comportement |
|---------|--------------|
| GLB dev | **Un seul nœud** `product` = mesh fabrication (copie + translation preview) |
| Chemin public Atelier | **`legacy`** — rebuild Hero 4C (stable) |
| `cutting_zone` géométrique | Supprimé dans single_product — plus de `clip_cutting_edge_zone()` |
| Couleur fonctionnelle | Shader ProductViewer (`functionalBand` manifest + seuils Z paroi sémantique) — **non validé visuellement** |
| Animation Hero | Révélation verticale GPU (`revealT`) — **non validée** ; alternatives dans [REGRESSION-DIAGNOSIS.md](./product/single-mesh-source-validation/REGRESSION-DIAGNOSIS.md) |
| Modes internes | `legacy` (**défaut public**) · `single_source_regions` · `single_product_mesh` (dev) |
| Validation visuelle | `manualVisualValidation.status` = `pending` jusqu'à approbation humaine Atelier |

> Règle Phase 2 : **la géométrie de preview est toujours le mesh de fabrication** ; animations et distinctions visuelles = responsabilité du renderer.

Détail : [PHASE-2-HERO-RUNTIME.md](./product/single-mesh-source-validation/PHASE-2-HERO-RUNTIME.md)

---

### 1ter. Living Workshop — preview live (Sprint 5)

> **Décision produit — juillet 2026** · [SPRINT_5_LIVING_WORKSHOP.md](./product/SPRINT_5_LIVING_WORKSHOP.md)

En mode Atelier connecté, le Preview Asset n’est plus un fixture de démo : c’est la **sortie sérialisée du moteur** après chaque interaction significative (import, nettoyage, taille, usage).

| Règle | Comportement |
|-------|--------------|
| Source Hero | Contour **détecté** → GLB — jamais l’image importée brute |
| Regénération | Toute modification configurateur majeure → nouveau Preview Asset (ou état intermédiaire documenté) |
| Continuité | Même contrat GLB (régions, manifest) — le Hero Renderer reste gelé |
| Métadonnées | Dimensions, pricing, `usageOptimizations` (5.4+) voyagent avec le job, pas recalculées côté client |

---

### 1quater. Journal d’optimisation (*Usage Optimization Journal*) — Sprint 5.4

> **Décision produit — juillet 2026** · Composant [5.4 Usage intelligent](./product/SPRINT_5_LIVING_WORKSHOP.md) · détail : [SPRINT_5_USAGE_OPTIMIZATION_JOURNAL.md](./product/SPRINT_5_USAGE_OPTIMIZATION_JOURNAL.md)  
> **4C.4 bloc infos produit (PLA, nom, échelle) : annulé** — redondant avec le panneau Atelier.

#### Règle

Le futur bloc **ne décrit pas l’objet**. Il raconte ce que Cutterlab a **automatiquement adapté** pour l’usage choisi.

Question cible : *« Qu’est-ce que Cutterlab a fait pour moi ? »* — pas *« Quelles sont les caractéristiques de cet objet ? »*.

#### Affichage (hors Preview Asset GLB)

- **Hors scène 3D Hero** — ne pas surcharger le Hero Moment (4C clôturé).
- UI Atelier alimentée par le **manifest** ou réponse API `generate` — pas heuristique viewer.

#### Schéma manifest (provistoire — non implémenté)

```json
{
  "usageOptimizations": {
    "useCaseId": "ceramic",
    "title": "Optimisé pour la céramique",
    "items": [
      { "key": "reinforced_cut", "label": "Coupe renforcée", "applied": true },
      { "key": "height_for_clay", "label": "Hauteur adaptée au grès", "applied": true },
      { "key": "ribs_added", "label": "Renforts ajoutés", "applied": true },
      { "key": "demold_eased", "label": "Démoulage facilité", "applied": false }
    ]
  }
}
```

| Règle | Détail |
|-------|--------|
| Source de vérité | Moteur Python / ToolEngine au `generate` — clés stables, libellés i18n-ready |
| Affichage | Uniquement les items `applied: true` |
| Gate | Pas de journal si aucune adaptation réelle — **interdit le placebo marketing** |
| Lien usage → couleur | §1bis teinte par usage et journal partagent le même `useCaseId` |

#### Non objectifs

- Bloc infos produit 4C.4 (matière, échelle, nom du dessin).
- Overlay 3D dans le Hero Renderer.
- Liste d’optimisations non reflétée dans la géométrie ou les paramètres de génération.

---

### Nomenclature — Preview Asset (ex « Preview Mesh »)

Le terme **Preview Asset** remplace **Preview Mesh** :

| Critère | Preview Mesh | Preview Asset |
|---------|--------------|---------------|
| Périmètre | Sous-entend un maillage 3D | Couvre GLB, futures miniatures, métadonnées, formats de présentation |
| Alignement domaine | Vocabulaire technique | Aligné ADR-007 (entité Asset) |
| Évolutivité | Limite le discours au géométrie | Accueille thumbnail PNG, poster frame, bounds, camera hints |

**En MVP**, le Preview Asset principal est le fichier **`preview.glb`**. Les extensions (PNG, métadonnées JSON) arrivent post-MVP sans renommer le concept.

Le Preview Asset et le ProductViewer sont deux entités distinctes mais couplées :

| Entité | Rôle |
|--------|------|
| **Preview Asset** | Asset de présentation produit par le worker, optimisé pour l’affichage web |
| **ProductViewer** | Composant web autonome qui affiche un Preview Asset avec rendu, cadrage, interactions et révélation |

---

## 2. Preview Asset — spécification

### 2.1 Définition

Le **Preview Asset** est un asset dérivé du mesh de fabrication, **non utilisable pour l’impression**. En MVP, c’est un GLB. Il existe pour :

- un rendu web fluide et premium ;
- un chargement rapide ;
- une cohérence visuelle avec l’objet réel sans exposer la complexité fabrication.

### 2.2 Relation avec le mesh fabrication

```
Mesh fabrication (source de vérité)
├── ManufacturableAsset  →  STL binaire  →  commande / impression
└── Preview Asset        →  GLB (.glb)  →  ProductViewer web
```

**Règles non négociables**

- Le STL (ou futur 3MF) reste le **seul** format de production.
- Preview Asset et STL sont produits **dans le même job de génération**, même version logique.
- Le Preview Asset **ne remplace jamais** le ManufacturableAsset en commande.
- Aucune géométrie n’est recalculée côté web.

### 2.3 Pipeline de préparation (worker Python)

À partir du mesh complet, appliquer **dans cet ordre** :

1. **Copie** — ne jamais modifier le mesh fabrication.
2. **Recentrage preview** — origine au cadre de coupe (cutter) ou empreinte (stamp), via `prepare_mesh_for_preview(simplify=False)` en MVP.
3. **Export GLB** — mesh unique ; matériau PLA appliqué côté viewer (pas embarqué en MVP).

**Simplification (post-MVP ou opt-in)**

- Decimation quadric (`simplify_mesh_for_preview()`, cible ~8000 faces) **désactivée par défaut** en MVP (juillet 2026).
- **Raison validée** : la decimation dégrade les parois fines (triangles aberrants, silhouette « explosée ») sur les emporte-pièces à nervures.
- **Préférence produit MVP** : GLB plus lourd mais topologiquement propre plutôt qu’un GLB optimisé mais cassé.
- Réactivation possible via `build_preview_asset(..., simplify=True)` quand un algorithme respecte les parois fines.

**Hors MVP** (Preview Asset étendu) :

- Thumbnail PNG — sprint dédié (galerie, historique, partage, emails).
- Compression Draco / meshopt — sprint perf post-MVP.
- Métadonnées optionnelles (bounds, version, productType) — format à définir au sprint thumbnail.

**Non-goals Preview Asset MVP**

- Watertight strict post-traitement (le mesh preview hérite du mesh moteur).
- Micro-détails d’impression (< 0.2 mm visibles).
- Textures PBR embarquées.

### 2.4 Propriétés techniques cibles (GLB MVP)

| Propriété | Cible MVP | Notes |
|-----------|-----------|-------|
| Format | `.glb` (glTF 2.0 binaire) | Pas de STL dans le viewer web |
| Faces | ≤ 25 000 (hard limit worker) | **Sans decimation** par défaut ; sample cutter ~17k faces |
| Échelle | Normalisée côté viewer | mm moteur → normalisation ProductViewer |
| Matériau embarqué | Aucun requis | Identité PLA = viewer |
| Compression Draco / meshopt | Post-MVP | |
| Taille fichier | < 500 Ko typique (sans decimation) ; alert si > 1 Mo | Sample cutter ~300 Ko |

### 2.5 Entité Asset (alignement architecture)

Chaque génération produit au minimum :

| Asset | Type | Usage | MVP |
|-------|------|-------|-----|
| `manufacturable.stl` | ManufacturableAsset | Commande, admin, fab | ✅ |
| `preview.glb` | Preview Asset | ProductViewer interactif | ✅ |
| `thumbnail.png` | Asset thumbnail | Galerie, partage, email | ❌ sprint dédié |

**Versionning** : assets partagent le même `ToolDesignVersion` / job id. La commande fige le STL ; le Preview Asset peut être regénéré si l’utilisateur modifie le design.

### 2.6 Parité visuelle preview ↔ fabrication

Écarts acceptables (post-MVP, si simplification réactivée) : micro-arêtes lissées par decimation.

Écarts **non** acceptables : changement de silhouette, pièce absente/déformée, proportions différentes, parois fines « explosées ».

**Critère d’acceptation** : silhouette ≥ 95 % perçue identique sur 3 formes de référence (simple, moyenne, complexe).

### 2.7 États côté API / Atelier

| État | Comportement attendu |
|------|---------------------|
| `idle` | Placeholder (« Votre outil en 3D ») |
| `generating` | Loading ; preview précédente conservée si existante |
| `ready` | Preview Asset disponible → ProductViewer |
| `stale` | Régénération en cours — preview actuelle visible jusqu’au swap |
| `error` | Message calme ; preview précédente conservée si existante |

---

## 3. ProductViewer — spécification

### 3.1 Rôle

Composant **autonome et réutilisable** :

- rendu premium PLA ;
- cadrage produit mémorisé + **recadrage intelligent** (§3.8) ;
- interactions orbit / zoom / pivot / reset ;
- toolbar hors canvas ;
- **orchestration complète de la révélation** (§4).

**Indépendance** : ne connaît pas le moteur Python ni les jobs. Reçoit URL + props de présentation.

### 3.2 API publique (contrat)

```ts
interface ProductViewerProps {
  /** URL signée ou statique du Preview Asset (.glb) */
  modelUrl: string;

  /** Identifiant stable de la version — déclenche chargement / révélation si changé */
  modelVersionId?: string;

  /** Intention de présentation — le viewer orchestre l'animation (§4.5) */
  revealMode?: "first" | "update" | "none";

  /** Type d'outil — utilisé pour recadrage intelligent si changement (§3.8) */
  productType?: "cutter" | "stamp";

  /** Callback quand le modèle est cadré et prêt */
  onReady?: () => void;

  className?: string;
}
```

**Évolution Phase 1 → MVP** : `modelUrl` passe de `.stl` à `.glb`. L’API reste orientée URL.

### 3.3 Répartition des responsabilités

| Responsabilité | Atelier | ProductViewer |
|----------------|---------|---------------|
| Job generate, signed URL | ✅ | |
| Choisir `revealMode` selon contexte | ✅ | |
| Fournir `modelVersionId`, `productType` | ✅ | |
| Charger GLB, rendu, lumières, SSAO | | ✅ |
| Cadrage initial + recadrage intelligent | | ✅ |
| Orchestration animation révélation | | ✅ |
| Skip animation, reduced motion | | ✅ |
| `prefers-reduced-motion` | | ✅ |
| aria-live « Votre outil est prêt » | | ✅ |

> **Décision validée** : l’Atelier **ne fait que demander un mode** (`first` | `update` | `none`). Toute la logique d’animation (timing, easing, interruption, crossfade) appartient au ProductViewer.

### 3.4 Responsabilités verrouillées

| Domaine | Statut |
|---------|--------|
| Composition (75 % largeur, vue 3/4 plongeante) | **Verrouillé** |
| OrbitControls (type Sketchfab) | **Verrouillé** |
| Toolbar hors canvas | **Verrouillé** |
| Pivot modèle +45° | **Verrouillé** |

### 3.5 Responsabilités à faire évoluer (MVP)

| Domaine | Direction |
|---------|-----------|
| Loader | `STLLoader` → `useGLTF` |
| Matériau | Simplifier shader ; mesh lissé + Environment HDR |
| SSAO | Desktop si coût faible ; **off mobile** (§3.9) |
| Révélation | Rig / hook interne — §4 |
| Recadrage intelligent | §3.8 |

### 3.6 Stack rendu cible

```
Preview Asset (.glb)
  → normalisation géométrie
  → matériau PLA (MeshStandardMaterial)
  → Environment HDR studio (drei)
  → ombre contact (ShadowRig / ContactShadows)
  → SSAO (desktop uniquement, si coût faible)
  → révélation sur modelGroup
```

### 3.7 États internes du viewer

| Phase | Visible | Technique |
|-------|---------|-----------|
| `loading` | « Préparation de l’aperçu… » | Fetch + parse GLB |
| `framing` | Canvas transparent | Cadrage / recadrage intelligent |
| `revealing` | Animation révélation | §4 — orchestration viewer |
| `interactive` | Modèle + toolbar | Orbit, zoom, pivot |

### 3.8 Recadrage intelligent — décision validée

La caméra **ne se recadre pas** sur les ajustements mineurs (ex. légère variation de solidité sans impact silhouette perçue).

**Recadrage silencieux autorisé uniquement si** :

1. **Changement de bbox ≥ ~10 %** (volume ou dimension dominante), **ou**
2. **Changement de silhouette significatif** (dérivé de la bbox / ratio hauteur-largeur), **ou**
3. **Changement de type d’outil** (`cutter` ↔ `stamp` via `productType`).

Sinon : conserver `homeFrame` mémorisé — l’utilisateur ne doit pas sentir la caméra « sauter » lors d’un tweak de paramètre.

**Responsabilité** : ProductViewer compare bbox / `productType` entre versions ; l’Atelier transmet `productType` mais ne décide pas du recadrage.

### 3.9 SSAO — décision validée

| Plateforme | SSAO |
|------------|------|
| Desktop (pointer fine, GPU suffisant) | Activé si coût perf faible (< 5 ms/frame mesuré) |
| Mobile / tablette | **Désactivé par défaut** |
| Reduced motion | N/A (pas d’impact) |

Pas de parité visuelle stricte mobile/desktop — priorité fluidité orbit.

### 3.10 Performance

| Contrainte | Cible |
|------------|-------|
| First meaningful frame | < 1,5 s desktop (hors réseau) |
| Parse GLB ~17k faces | < 300 ms |
| FPS orbit | ≥ 55 fps desktop ; ≥ 30 fps mobile |
| Révélation `first` | ≤ 650 ms, interruptible |
| Révélation `update` | ≤ 280 ms |

---

## 4. Animation de révélation — spécification UX

### 4.1 Intention

Présentation de l’outil — moment « offrande », calme et premium. Pas gadget, pas long.

### 4.2 Séquence `revealMode: "first"`

```
opacity 0→1     (320 ms)
scale 0.94→1    (480 ms, ease-out)
rotateY +5°→0°  (520 ms, ease-out)
ombre contact   (400 ms, overlap)
Durée totale max : 650 ms
```

Toolbar : fade pendant les 200 dernières ms — jamais avant le modèle.

### 4.3 Séquence `revealMode: "update"`

```
opacity 0.85→1  (280 ms)
scale 0.98→1    (280 ms)
rotation        : aucune notable
Pas de recadrage sauf §3.8
```

### 4.4 Interruption & utilisateur avancé

1. Clic / touch / orbit / zoom pendant révélation → **skip immédiat** vers état final.
2. Input non bloqué après **300 ms** de révélation.
3. Pas de re-révélation si `modelVersionId` inchangé (remount React).
4. **(Post-MVP)** Préférence « animations réduites » si skip répété.

### 4.5 Matrice `revealMode` — qui demande quoi

| Contexte | Atelier passe | ProductViewer exécute |
|----------|---------------|------------------------|
| 1ère génération après import | `first` | Révélation complète §4.2 |
| Régénération paramètre | `update` | Discrète §4.3 |
| Remount même version | `none` | Apparition instantanée |
| Admin / debug | `none` | Pas d’animation |
| `prefers-reduced-motion` | (any) | Fade minimal §4.6 — viewer override |

### 4.6 Accessibilité

| `prefers-reduced-motion: reduce` | Comportement (viewer) |
|----------------------------------|----------------------|
| `first` | Fade 150 ms, scale 1, rotation 0 |
| `update` | Swap instantané ou fade 100 ms |
| Screen reader | `aria-live="polite"` : « Votre outil est prêt » — 1× par version |

### 4.7 Anti-patterns

Confetti, bounce > 1.02, rotation > 10°, durée > 800 ms, blocage input total, re-révélation au hot reload.

---

## 5. Intégration Atelier

### 5.1 Flux

```
Import → generate (job) → signed URL preview.glb
  → ProductViewer({ modelUrl, modelVersionId, revealMode: "first", productType })
  → [viewer: framing → revealing → interactive]

Param change → generate
  → ProductViewer({ ..., revealMode: "update" })
  → [viewer: crossfade discret, recadrage si §3.8]
```

### 5.2 Conservation preview pendant régénération

- **1ère génération** : placeholder + loading.
- **Régénération** : preview actuelle visible + overlay discret jusqu’au swap.

### 5.3 Langage UI

✅ « Votre outil est prêt », « Préparation de l’aperçu… »  
❌ STL, mesh, GLB, vertices (ADR-009)

---

## 6. Critères d’acceptation MVP

### Preview Asset (worker)

- [ ] GLB produit par job generate réussi (ou script local MVP)
- [ ] STL fabrication séparé, inchangé
- [ ] ≤ 25 000 faces, mesh preview **non simplifié** par défaut
- [ ] Silhouette identique au mesh preview recentré (pas de decimation MVP)
- [ ] Signed URL servie à l’Atelier (prod) / fixture locale (dev)

### ProductViewer

- [ ] Charge `.glb` (plus de STL en prod)
- [ ] Environment + mesh lissé → qualité > STL brut
- [ ] Révélation orchestrée en interne ; `first` / `update` / `none`
- [ ] Recadrage uniquement si §3.8
- [ ] SSAO desktop ; off mobile
- [ ] `prefers-reduced-motion` + skip interaction
- [ ] Cadrage / orbit / toolbar inchangés fonctionnellement

### Atelier

- [ ] Passe `revealMode`, `modelVersionId`, `productType` — sans logique animation
- [ ] Preview conservée pendant régénération
- [ ] Pas de vocabulaire technique

### Hors MVP (explicitement exclu)

- [ ] Thumbnail PNG
- [ ] Draco / meshopt compression
- [ ] Préférence « skip animations » persistée

---

## 7. Roadmap

| Élément | MVP | Sprint dédié / post-MVP |
|---------|-----|-------------------------|
| Preview Asset GLB | ✅ | |
| Thumbnail PNG | | ✅ galerie, historique, partage, emails |
| Draco / meshopt | | ✅ |
| Decimation preview (opt-in) | ❌ off par défaut | ✅ quand algo parois fines OK |
| Préférence skip animations | | ✅ |
| Matériaux multi-zones | | ✅ V2 produit |
| Plotly admin | legacy only | |

---

## 8. Décisions validées (juin 2026)

| # | Sujet | Décision |
|---|-------|----------|
| 1 | Recadrage intelligent | Uniquement si bbox/silhouette ~≥ 10 % ou changement `productType`. Ajustements mineurs : caméra fixe. |
| 2 | Thumbnail PNG | **Hors MVP** — sprint dédié. |
| 3 | SSAO | Desktop si coût faible ; **désactivé par défaut mobile**. |
| 4 | ADR-017 | [Rédigé](./adr/017-preview-asset-glb-web.md) — prérequis implémentation. |
| 5 | Révélation | **Orchestration = ProductViewer**. Atelier passe `revealMode` uniquement. |
| 6 | Nomenclature | **Preview Asset** remplace Preview Mesh. |
| 7 | cameraHints | **Output moteur** (`presentation_profiles.py`), **input optionnel viewer**. Caméra finale toujours côté ProductViewer. Voir [ADR-018](./adr/018-preview-asset-entity-camerahints.md). |
| 8 | Géométrie GLB MVP | **Mesh preview complet, non simplifié** ; `simplify=False` par défaut ; hard limit 25k faces ; Draco/meshopt post-MVP. Voir §2.3–2.4. |
| 9 | Focal produit | **Décision DA validée** — cutter : `focusFeature: "cutting_edge"` ; stamp : `"imprint"`. Sprint **4.6** après briques renderer 1–5. MVP sans multi-régions GLB. Cible : `geometryRegions`. Voir §8ter. |

---

## 8bis. cameraHints — contrat (ADR-018)

> **cameraHints = output sémantique du moteur, input optionnel du ProductViewer.  
> La position caméra finale reste toujours calculée côté viewer.**

- Defaults cutter / stamp : `presentation_profiles.py` (pas viewer-config seul).
- Viewer : `resolveCameraHints()` → fallback `viewer-config.ts` si absents.
- Champs MVP actuels : `azimuthDeg`, `elevationDeg`, `opticalCenterNdcY`, `widthFill`, `heightFill`, `targetAnchor`, `priority`.
- Champs **Sprint 4.6** (planifiés, non implémentés) : `focusFeature`, `focusHeightBand` — voir §8ter.

---

## 8ter. Focal produit — `focusFeature` & `geometryRegions`

> **Décision actée (juillet 2026)** — documentée en parallèle dans [HERO_PRODUCT_RENDERER.md §5bis](./HERO_PRODUCT_RENDERER.md).  
> **Non implémenté** tant que les briques renderer gated (étapes 1–5) ne sont pas validées.

### Intention

Le Preview Asset ne sert pas seulement à afficher un mesh : il porte une **intention de présentation** — quelle partie de l’outil doit capter l’attention en premier.

| toolType | `focusFeature` | Message visuel |
|----------|----------------|----------------|
| `cutter` | **`cutting_edge`** | Le dessin utilisateur = contour tranchant extérieur |
| `stamp` | **`imprint`** | L’empreinte / face de contact |
| (futur) | `handle` | Poignée |
| (futur) | `surface_pattern` / `cylinder_axis` | Rouleau, motifs cylindriques |
| fallback | `full_object` | Objet entier (rétrocompat, comportement actuel) |

### Contrat manifest — champs planifiés

**MVP Sprint 4.6** (GLB mesh unique inchangé) :

```json
{
  "cameraHints": {
    "azimuthDeg": 40,
    "elevationDeg": 50,
    "focusFeature": "cutting_edge",
    "focusHeightBand": { "min": 0.55, "max": 0.95 },
    "targetAnchor": "silhouette",
    "priority": "width"
  }
}
```

```json
{
  "cameraHints": {
    "focusFeature": "imprint",
    "focusHeightBand": { "min": 0.0, "max": 0.35 },
    "targetAnchor": "imprint_face"
  }
}
```

- **`focusFeature`** : output sémantique moteur (`presentation_profiles.py`), consommé par Hero Renderer + `frame-camera.ts`.
- **`focusHeightBand`** : bande verticale normalisée du bbox (0 = sol, 1 = haut) — aide le cadrage sans tag géométrique.
- **Séparation ADR-018** : le moteur exprime l’intention ; le viewer résout viewport, distance, orbit.

**Cible (post MVP-DA-1, `schemaVersion` 2)** :

```json
{
  "presentationIntent": {
    "focusFeature": "cutting_edge",
    "primaryRegion": "cutting_edge",
    "secondaryRegions": ["handle", "ribs"]
  },
  "geometryRegions": {
    "cutting_edge": { "nodeName": "cutting_edge", "faceCount": 4201 },
    "handle": { "nodeName": "handle", "faceCount": 0 },
    "ribs": { "nodeName": "ribs", "faceCount": 0 }
  }
}
```

### Solution MVP — sans GLB multi-régions

| Couche | Responsable | Action |
|--------|-------------|--------|
| Manifest | Python | `focusFeature` + hints par `toolType` |
| Caméra | ProductViewer | Target / bande verticale selon `focusFeature` |
| Lumière | Hero Renderer | Profil focal (key, rim, fill) — **matériau inchangé** |
| GLB | Worker | **Aucun changement** — mesh unique exporté |

### Solution cible — `geometryRegions`

| Élément | Description |
|---------|-------------|
| Export GLB | Scene avec nœuds nommés (`cutting_edge`, `handle`, `ribs`, …) depuis `build_cutter_parts` |
| Manifest | `geometryRegions` + `presentationIntent.primaryRegion` |
| Viewer | Fit hybride, éventuel AO baked sur parois internes (Python), même matériau PLA partout |
| Fabrication | STL inchangé — dual asset préservé ([ADR-017](./adr/017-preview-asset-glb-web.md)) |

### Interdits (DA)

- Couleur **décorative** ou esthétique sans lien avec le dessin / la zone fonctionnelle
- Outline, glow ou surlignage **hors** région fonctionnelle taguée moteur
- Copy du type « la lame est verte » — voir formulation §1bis
- Heuristique viewer « faces radiales » sans tag moteur (fragile — **hors MVP**)
- Confondre Preview Asset et Manufacturable Asset pour la couleur (§1bis, ADR-017)

**Autorisé (décision juillet 2026)** : matériau fonctionnel distinct sur la région **`cutting_zone`** (et futures régions `imprint`, etc.) — couche couleur fonctionnelle, pas habillage.

### État d’implémentation `geometryRegions`

| Jalon | Statut |
|-------|--------|
| Hero 4C.1 — GLB `cutting_zone` + viewer | **Implémenté** |
| Hero 4C.2–4C.3 — Atelier Reveal + orbit | **Implémenté** |
| Sprint 5 — `usageOptimizations` manifest + journal UI | **Planifié** |
| Sprint 4.6 — manifest focal + caméra | Planifié |
| 3MF multi-couleur fabrication | Non implémenté (cible) |

### Priorisation

1. **Maintenant** : finir briques renderer Hero (étapes 1–5, voir [HERO_PRODUCT_RENDERER.md](./HERO_PRODUCT_RENDERER.md)).  
2. **Ensuite** : Sprint **4.6 — MVP-DA-1** (manifest + caméra + lumière focal).  
3. **En cours / partiel** : GLB multi-régions cutter (`cutting_zone`, Hero 4C.1) ; généralisation stamp / rouleau et palette par usage — post-MVP.

---

## 9. Risques & mitigations

| Risque | Mitigation |
|--------|------------|
| GLB decimation dégrade parois | **Decimation off MVP** ; tests silhouette avant réactivation ; hard limit 25k |
| Caméra saute | Seuil 10 % + productType |
| Animation fatigue | `update` discret + skip |
| Double asset désync | Même job, version id atomique |
| SSAO mobile | Désactivé par défaut |
| Focal trop serré (Sprint 4.6) | Fit bbox global + target bande ; gate test 2 s |
| GLB multi-régions prématuré | Sprint 4.6 MVP sans changement GLB ; cible après validation MVP-DA-1 |

---

## 10. Documents liés

| Document | Lien |
|----------|------|
| Couche couleur fonctionnelle (DA) | §1bis · [VISION.md](../VISION.md) · [SPRINT_4C](./archive/sprint-reports/SPRINT_4C_HERO_MOMENT_ATELIER.md) · [PREVIEW_HERO_JOURNAL](./product/hero-moment/PREVIEW_HERO_JOURNAL.md) |
| Living Workshop (Sprint 5) | §1ter · [SPRINT_5_LIVING_WORKSHOP.md](./product/SPRINT_5_LIVING_WORKSHOP.md) |
| Journal d’optimisation (5.4) | §1quater · [SPRINT_5_USAGE_OPTIMIZATION_JOURNAL.md](./product/SPRINT_5_USAGE_OPTIMIZATION_JOURNAL.md) |
| ADR-017 | [017-preview-asset-glb-web.md](./adr/017-preview-asset-glb-web.md) |
| ADR-018 | [018-preview-asset-entity-camerahints.md](./adr/018-preview-asset-entity-camerahints.md) |
| Hero Product Renderer / focal | [HERO_PRODUCT_RENDERER.md §5bis](./HERO_PRODUCT_RENDERER.md) |
| Architecture | [ARCHITECTURE.md](./ARCHITECTURE.md) |
| Design | [DESIGN.md](./DESIGN.md) |
| Viewer code | `apps/web/features/product-viewer/` |
| Worker prep | `cutter_engine.py` — `prepare_mesh_for_preview()` |
