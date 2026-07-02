# Spécification produit — Preview Asset & ProductViewer

> **Statut** : Validé — prêt pour implémentation  
> **Contexte** : audit rendu 3D (juin 2026) + arbitrages produit (juin 2026)  
> **ADR** : [ADR-017](./adr/017-preview-asset-glb-web.md)  
> **Principe directeur** : STL = fabrication ; Preview Asset GLB = affichage web  
> **Hors scope** : implémentation, tuning shader, sprint thumbnail PNG

---

## 1. Vision produit

La preview est le **héros** de l’Atelier. L’utilisateur doit ressentir :

1. **Compréhension immédiate** — « voici mon outil »
2. **Confiance** — rendu premium, stable, sans jargon technique
3. **Plaisir tactile** — interaction fluide, moment de révélation à l’apparition
4. **Continuité** — chaque régénération met à jour l’aperçu sans rupture brutale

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
2. **Simplification** — decimation quadric, cible ~8000 faces (ajustable par produit si besoin).
3. **Recentrage preview** — origine au cadre de coupe (cutter) ou empreinte (stamp), via `prepare_mesh_for_preview()`.
4. **Lissage des normales** — fusion de sommets + normales lissées avec angle de crease explicite.
5. **Export GLB** — mesh unique ; matériau PLA appliqué côté viewer (pas embarqué en MVP).

**Hors MVP** (Preview Asset étendu) :

- Thumbnail PNG — sprint dédié (galerie, historique, partage, emails).
- Métadonnées optionnelles (bounds, version, productType) — format à définir au sprint thumbnail.

**Non-goals Preview Asset MVP**

- Watertight strict post-simplification.
- Micro-détails d’impression (< 0.2 mm visibles).
- Textures PBR embarquées.

### 2.4 Propriétés techniques cibles (GLB MVP)

| Propriété | Cible MVP | Notes |
|-----------|-----------|-------|
| Format | `.glb` (glTF 2.0 binaire) | Pas de STL dans le viewer web |
| Faces | ≤ 8000 | Aligné sur `simplify_mesh_for_preview()` |
| Échelle | Normalisée côté viewer | mm moteur → normalisation ProductViewer |
| Matériau embarqué | Aucun requis | Identité PLA = viewer |
| Compression Draco | Post-MVP | |
| Taille fichier | < 500 Ko typique | Alert si > 1 Mo |

### 2.5 Entité Asset (alignement architecture)

Chaque génération produit au minimum :

| Asset | Type | Usage | MVP |
|-------|------|-------|-----|
| `manufacturable.stl` | ManufacturableAsset | Commande, admin, fab | ✅ |
| `preview.glb` | Preview Asset | ProductViewer interactif | ✅ |
| `thumbnail.png` | Asset thumbnail | Galerie, partage, email | ❌ sprint dédié |

**Versionning** : assets partagent le même `ToolDesignVersion` / job id. La commande fige le STL ; le Preview Asset peut être regénéré si l’utilisateur modifie le design.

### 2.6 Parité visuelle preview ↔ fabrication

Écarts acceptables : simplification micro-arêtes, lissage facettes fines.

Écarts **non** acceptables : changement de silhouette, pièce absente/déformée, proportions différentes.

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
| Parse GLB 8k faces | < 200 ms |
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

- [ ] GLB produit par job generate réussi
- [ ] STL fabrication séparé, inchangé
- [ ] ≤ 8000 faces, < 500 Ko typique
- [ ] Silhouette ≥ 95 % vs STL (3 refs)
- [ ] Signed URL servie à l’Atelier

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
- [ ] Draco compression
- [ ] Préférence « skip animations » persistée

---

## 7. Roadmap

| Élément | MVP | Sprint dédié / post-MVP |
|---------|-----|-------------------------|
| Preview Asset GLB | ✅ | |
| Thumbnail PNG | | ✅ galerie, historique, partage, emails |
| Draco | | ✅ |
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

---

## 8bis. cameraHints — contrat (ADR-018)

> **cameraHints = output sémantique du moteur, input optionnel du ProductViewer.  
> La position caméra finale reste toujours calculée côté viewer.**

- Defaults cutter / stamp : `presentation_profiles.py` (pas viewer-config seul).
- Viewer : `resolveCameraHints()` → fallback `viewer-config.ts` si absents.
- Champs MVP : `azimuthDeg`, `elevationDeg`, `opticalCenterNdcY`, `widthFill`, `heightFill`, `targetAnchor`, `priority`.

---

## 9. Risques & mitigations

| Risque | Mitigation |
|--------|------------|
| GLB simplifié ≠ forme | Tests silhouette ; seuil decimation |
| Caméra saute | Seuil 10 % + productType |
| Animation fatigue | `update` discret + skip |
| Double asset désync | Même job, version id atomique |
| SSAO mobile | Désactivé par défaut |

---

## 10. Documents liés

| Document | Lien |
|----------|------|
| ADR-017 | [017-preview-asset-glb-web.md](./adr/017-preview-asset-glb-web.md) |
| Architecture | [ARCHITECTURE.md](./ARCHITECTURE.md) |
| Design | [DESIGN.md](./DESIGN.md) |
| Viewer code | `apps/web/features/product-viewer/` |
| Worker prep | `cutter_engine.py` — `prepare_mesh_for_preview()` |
