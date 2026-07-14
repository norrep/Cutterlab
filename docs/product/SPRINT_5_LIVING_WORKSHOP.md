# Sprint 5 — Living Workshop

> **Statut : planifié** — documentation et architecture uniquement. Aucune implémentation démarrée.

**Décision produit — juillet 2026** : le Living Workshop devient le **cœur de Cutterlab**. Gallery, Shop et le bloc infos produit sont **volontairement repoussés**.

**Prérequis clôturés :**
- Sprint **4C** — Hero Moment, Atelier Reveal, orbit — [SPRINT_4C_HERO_MOMENT_ATELIER.md](../archive/sprint-reports/SPRINT_4C_HERO_MOMENT_ATELIER.md)
- **Hero Product Renderer** — considéré **suffisamment mature** ; gelé sauf demande explicite

---

## 1. Vision

Le Living Workshop n'est **pas** une nouvelle page.

C'est la **connexion enfin réelle** de toutes les briques existantes :

| Brique | État aujourd'hui |
|--------|------------------|
| Dessin utilisateur | Import partiel / mock |
| Moteur Python | Existe (cutter, stamp, vectorizer) |
| Hero Viewer | Mature, gelé |
| Configurateur (panneau droit) | UI en place, effets souvent silencieux |
| Calcul du prix | Affiché, peu lié aux changements visibles |
| Usages | Essentiellement visuels |
| Fabrication | Pipeline STL / ManufacturableAsset défini |

**Objectif :** faire fonctionner ces briques comme **un seul système**.

L'utilisateur ne remplit plus un formulaire. Il **fabrique réellement** son outil — et voit immédiatement chaque conséquence de ses choix.

---

## 2. Philosophie

### Aujourd'hui

Le panneau de droite pilote le Hero. La preview peut rester déconnectée du moteur (fixture, mock, changements invisibles).

### Demain

| Rôle | Comportement |
|------|--------------|
| **Hero** | Représentation **vivante** du moteur Cutterlab |
| **Panneau configurateur** | Modifie l'état ; ne « pilote » plus une animation isolée |
| **Moteur Python** | Source de vérité géométrique et fabrication |
| **Preview Asset** | Pont sérialisé entre moteur et Hero |

Le Hero devient le **centre du produit**. Toutes les interactions doivent être **visibles immédiatement**.

---

## 3. Principe fondamental

> **Aucune action du configurateur ne doit être silencieuse.**

Chaque interaction utilisateur produit une **conséquence visible** et **compréhensible**.

| Interaction | Conséquence visible attendue |
|-------------|------------------------------|
| Import dessin | Contour détecté affiché (pas le brut) |
| Nettoyage (crop, lissage…) | Contour, géométrie, dimensions |
| Slider taille | Mesh, cotes, prix |
| Changement d'usage | Hauteur, renforts, couleur Functional Region, détails |
| (Futur) optimisations usage | Géométrie + journal narratif |

L'utilisateur doit **toujours comprendre pourquoi** quelque chose change — sans lire une fiche technique.

---

## 4. Architecture cible

### Boucle Living Workshop

```
Utilisateur
    ↓
Configurateur (panneau droit — état ToolDesign)
    ↓
API / debounce autosave
    ↓
Worker — ToolEngine Registry
    ↓
Moteur Python (vectorisation, params, génération)
    ↓
Preview Asset (GLB) + métadonnées (dimensions, prix, régions)
    ↓
Hero Product Viewer
    ↓
Retour visuel immédiat
```

### Règles d'architecture

1. **Le Hero n'affiche jamais le fichier importé brut** — il affiche ce que Cutterlab **comprend** (contour détecté → Preview Asset).
2. **Une seule source de vérité géométrique** : le moteur Python, pas le canvas 2D côté client.
3. **Preview Asset** = contrat sérialisé moteur → web — voir [PREVIEW_ASSET_SPEC.md](../PREVIEW_ASSET_SPEC.md).
4. **Prix, matière, temps** = **conséquences** dérivées du même état ToolDesign — pas une valeur arbitraire recalculée à part.
5. **Cutter et tampon** = deux `ToolDefinition` — même Hero, même boucle (Sprint 5.6).

### Cartographie code (cible)

| Couche | Rôle Living Workshop |
|--------|---------------------|
| `apps/web` — `/workshop` | Configurateur + Hero ; consomme Preview Asset live |
| `apps/web` — `ProductViewer` | Affichage Hero ; pas de logique moteur |
| `apps/api` | PATCH ToolDesign, enqueue jobs, signed URLs |
| `apps/worker` | Vectorisation, analyse, génération GLB |
| `packages/engines` | cutter_engine, stamp_engine, image_vectorizer |
| `packages/domain` | ToolDesign, Creation, invariants pricing |

Voir aussi [ARCHITECTURE.md](../ARCHITECTURE.md) § Living Workshop.

---

## 5. Découpage — sous-sprints

Chaque sous-sprint est **autonome**, **documenté** et **validable** indépendamment.

---

### Sprint 5.1 — Import intelligent

**Statut : terminé** (validé juillet 2026)

**Objectif :** créer un **véritable pipeline d'import**.

**Entrées supportées :** photo, dessin, SVG, PNG, JPG.

**Règle produit clé :**

> Le Hero utilise le **dessin détecté par Cutterlab**, jamais directement le fichier importé.  
> Le **contour détecté** devient la source de vérité.

**Fonctionnalités :**
- Upload → Asset source → Job `analyze`
- Vectorisation (raster) ou parse (SVG)
- Affichage immédiat du résultat Cutterlab dans le Hero
- États UX : uploading, analyzing, ready, error
- Remplacement du fixture / star GLB actuel en Atelier

**Dépendances :**
- Phase 2 : Sprint 7 (Upload & Assets), Sprint 8 (Jobs)
- Phase 3 : Sprint 10 (Vectorisation & analyse) — ou équivalent minimal pour 5.1

**Critères de validation :**
- [ ] Importer PNG/JPG/SVG → Hero montre le contour **détecté**, pas l'image brute
- [ ] Échec vectorisation → message clair, pas de Hero trompeur
- [ ] Re-import remplace proprement la Creation active
- [ ] Parcours 4C (Hero Moment) déclenché sur le **Preview Asset réel**

**Livrables :** pipeline import bout-en-bout documenté + Atelier branché sur vraie analyse.

---

### Sprint 5.2 — Nettoyage intelligent

**Statut : livré** (juillet 2026 — bug loading infini corrigé, recadrage manuel)

**Objectif :** pipeline de **préparation du dessin** — le Hero devient l'outil de **compréhension** du nettoyage.

**Opérations (exemples) :**
- recadrage auto + **recadrage manuel** (rectangle)
- suppression du bruit
- fermeture des contours
- simplification / lissage
- inversion si nécessaire

**Règle :** chaque réglage met à jour **Hero + contour SVG** en boucle (dimensions Atelier Reveal : Sprint 5.3).

**Dépendances :** 5.1 (contour source de vérité)

**Critères de validation :**
- [x] Chaque contrôle de nettoyage produit un changement **visible** sur le contour / mesh
- [ ] Dimensions recalculées cohérentes avec le nouveau contour *(approximation `sizeCm` — 5.3)*
- [x] Debounce / job async sans rupture UX (overlay discret, dernière preview conservée)
- [x] États pipeline : `idle` · `cleaning` · `generatingPreview` · `ready` · `error` + retry / revert
- [ ] Paramètres de nettoyage persistés dans ToolDesign / CreationVersion *(localStorage draft seulement)*

**Implémentation :**
- API `POST /api/workshop/clean` + `scripts/workshop_clean_cli.py`
- Preview Atelier : `fine_details=True` (1200 samples vs 150), contour sans resampling à lissage 0
- Contour SVG flip Y aligné sur la preview 3D (`flip_for_printing`)
- Lissage appliqué uniquement dans `prepare_polygons_for_product`, pas à l'extraction
- `strict_denoise` à bruit 0 — pas de morpho auto
- Mode édition : layout 2 colonnes (contrôles correction | grande vue 2D contour), assistant masqué
- **Sprint 5.3 UX :** fidélité contour dans « Réglages de l'outil » ; correction = parenthèse (Hero décor + overlay contour), pas un layout séparé
- Recadrage manuel affiché directement quand auto-crop OFF

**Limite connue :** sessions importées **avant** la persistance `source/original.*` (5.2) nécessitent un **réimport** pour le nettoyage.

**Livrables :** panneau correction + pipeline worker associé.

---

### Sprint 5.3 — Dimensionnement vivant

**Objectif :** relier complètement la chaîne :

```
slider taille → moteur Python → Hero → dimensions affichées → prix
```

**Règle produit :**

> Plus grand → plus de matière → plus cher.  
> Le prix ne doit **jamais** sembler arbitraire.

**Fonctionnalités :**
- `sizeCm` (ou équivalent) → regénération Preview Asset
- Cotes éditoriales Atelier Reveal synchronisées
- Prix recalculé à chaque changement de taille significatif

**Dépendances :** 5.1 (géométrie réelle), 5.2 recommandé (contour stable)

**Critères de validation :**
- [ ] Bouger le slider → Hero change de taille visiblement
- [ ] Dimensions affichées = dimensions moteur (tolérance documentée)
- [ ] Prix évolue de façon monotone et explicable (pas de saut sans cause)
- [ ] Pas de décalage entre panneau droit et scène 3D

**Livrables :** dimensionnement live cutter (tampon en 5.6).

---

### Sprint 5.4 — Usage intelligent

**Objectif :** le choix d'usage **modifie réellement le moteur** — pas seulement la couleur ou un label.

**Chaque usage peut modifier (selon ToolDefinition) :**
- hauteur
- largeur de coupe
- renforts
- solidité
- relief
- poignées
- détails
- matériau conseillé
- couleur de la Functional Region

**Règle :** le Hero montre **tous** ces changements. Aucune modification invisible.

**Journal d'optimisation :**

Une fois les usages **géométriques**, introduire le [Journal d'optimisation](./SPRINT_5_USAGE_OPTIMIZATION_JOURNAL.md) — narration des adaptations automatiques (*« Qu'est-ce que Cutterlab a fait pour adapter votre outil ? »*).

Le journal n'est **pas** une fiche technique. Il ne remplace pas le panneau droit.

**Dépendances :** 5.3 (chaîne taille/prix), presets usage côté moteur (Phase 3 Sprint 9+)

**Critères de validation :**
- [ ] Changer d'usage → différences **visibles** sur le mesh (pas seulement la teinte)
- [ ] Functional Region colorée selon usage (cible PREVIEW_ASSET_SPEC §1bis)
- [ ] Paramètres moteur tracés (logs / métadonnées Preview Asset)
- [ ] Journal affiche au moins 2 adaptations réelles par usage testé

**Livrables :** usage → moteur → Hero ; journal narratif (UI légère).

---

### Sprint 5.5 — Prix vivant

**Objectif :** le prix n'est plus une valeur affichée — c'est une **conséquence**.

**Toute modification importante met à jour :**
- prix
- temps de fabrication (estimation)
- matière
- poids

**Sans** que l'utilisateur comprenne la formule — il comprend la **logique** (taille, usage, complexité).

**Dépendances :** 5.3, 5.4 (inputs pricing réels)

**Critères de validation :**
- [ ] Prix, matière, poids, temps évoluent ensemble sur scénario de test documenté
- [ ] Aucun changement silencieux (prix stale après regénération)
- [ ] OrderSummary reflète les mêmes valeurs que l'Atelier

**Livrables :** pricing live branché sur ToolDesign résolu + affichage Atelier unifié.

---

### Sprint 5.6 — Architecture Tampons

**Objectif :** **même système**, deux `ToolDefinition` — cutter et tampon indistinguables au niveau configurateur / Hero.

**Règles :**
- Même boucle Living Workshop
- Même ProductViewer / Hero Renderer
- Régions fonctionnelles différentes (`cutting_zone` vs `imprint`) — voir PREVIEW_ASSET_SPEC
- Pas de fork UI « mode tampon »

**Dépendances :** 5.1–5.5 validés sur **cutter**

**Critères de validation :**
- [ ] Parcours tampon complet : import → nettoyage → taille → usage → prix → commande
- [ ] Hero identique (même composants, même handoff 4C)
- [ ] ToolEngine Registry dispatch sans code spécial Atelier

**Livrables :** tampon dans le Living Workshop ; documentation ToolDefinition stamp alignée.

---

## 6. Ordre recommandé

```
5.1 Import intelligent
  ↓
5.2 Nettoyage intelligent
  ↓
5.3 Dimensionnement vivant
  ↓
5.4 Usage intelligent (+ Journal d'optimisation)
  ↓
5.5 Prix vivant
  ↓
5.6 Architecture Tampons
```

**Parallélisation possible (avec prudence) :**
- 5.5 peut démarrer en parallèle de la fin de 5.4 si le contrat pricing est figé
- 5.6 ne démarre qu'après validation cutter sur 5.1–5.5

**Hero Moment (4C) :** conservé tel quel — il se déclenche sur le **premier Preview Asset réel** (5.1), pas sur fixture.

---

## 7. Dépendances transverses

| Dépendance | Sprints produit | Sprints infra ROADMAP |
|------------|-----------------|------------------------|
| Upload & Assets | 5.1 | Phase 2 Sprint 7 |
| Jobs async | 5.1, 5.2 | Phase 2 Sprint 8 |
| ToolDefinition & Registry | 5.4, 5.6 | Phase 3 Sprint 9 |
| Vectorisation | 5.1, 5.2 | Phase 3 Sprint 10 |
| Génération GLB réelle | 5.1–5.3 | Phase 3 Sprint 11 |
| Commande | 5.5 | Phase 3 Sprint 12 |

Le Living Workshop **chevauche** les Phases 2 et 3. La roadmap infra reste valide ; la **priorité produit** est désormais la boucle Atelier live, pas Gallery.

---

## 8. Critères de validation globaux (clôture Sprint 5)

- [ ] Parcours utilisateur complet **sans mock géométrie** : import → config → preview live → commande
- [ ] Aucune action configurateur majeure sans feedback Hero visible
- [ ] Contour détecté = source de vérité (jamais image brute dans Hero)
- [ ] Cutter **et** tampon sur même architecture
- [ ] Hero Renderer **non modifié** sauf intégration Preview Asset (pas de refonte rendu)
- [ ] Documentation à jour : ARCHITECTURE, PREVIEW_ASSET_SPEC, ROADMAP, PROJECT_STATUS

---

## 9. Risques

| Risque | Impact | Mitigation |
|--------|--------|------------|
| Latence regénération (jobs CPU) | UX « cassée », slider saccadé | Debounce, preview intermédiaire contour 2D, états loading soignés |
| Fixture habituelle en dev | Faux sentiment de done | Supprimer star GLB dès 5.1 ; CI smoke test import |
| Usage encore cosmétique | Journal vide, perte confiance | 5.4 bloqué tant que moteur ne change pas la géométrie |
| Divergence prix / mesh | Abandon commande | Single source ToolDesignVersion ; tests contractuels pricing |
| Scope 5.2 (nettoyage) trop large | Sprint infini | Livrer par opération (crop d'abord, puis lissage…) |
| Modification Hero Renderer par inadvertance | Régression 4C | Gel explicite ; changements viewer = consommation GLB uniquement |

---

## 10. Volontairement reporté

| Élément | Raison |
|---------|--------|
| **Gallery** publique | Valeur après Living Workshop |
| **Shop** / boutique | Idem |
| **Bloc infos produit** (4C.4) | Double emploi panneau droit — annulé |
| **Sprint 4.6** focal `cutting_edge` | Renderer gelé ; raffinement non bloquant |
| **Thumbnail PNG** | Post-MVP galerie |
| **Journal seul sans usage géométrique** | Reporté dans 5.4 — pas de marketing vide |

---

## 11. État actuel (juillet 2026)

| Zone | État |
|------|------|
| Hero Moment 4C | ✅ Clôturé |
| Hero Renderer | ✅ Gelé — mature |
| Atelier layout + panneau | ✅ En place |
| Preview Atelier | ⚠️ Fixture (`WORKSHOP_SAMPLE_PREVIEW`) — **à remplacer en 5.1** |
| Moteur Python | ✅ Existe — **non branché live Atelier** |
| Pricing live | ⚠️ Partiel / mock |
| Usage → géométrie | ❌ Non |

**Prochaine étape documentée :** Sprint **5.1 — Import intelligent** (après validation de cette architecture).

---

## 12. Documents liés

| Document | Lien |
|----------|------|
| Roadmap | [ROADMAP.md](../../ROADMAP.md) |
| Statut projet | [PROJECT_STATUS.md](../../PROJECT_STATUS.md) |
| Architecture | [ARCHITECTURE.md](../ARCHITECTURE.md) |
| Preview Asset | [PREVIEW_ASSET_SPEC.md](../PREVIEW_ASSET_SPEC.md) |
| Hero Renderer | [HERO_PRODUCT_RENDERER.md](../HERO_PRODUCT_RENDERER.md) |
| Sprint 4C (clôturé) | [SPRINT_4C_HERO_MOMENT_ATELIER.md](../archive/sprint-reports/SPRINT_4C_HERO_MOMENT_ATELIER.md) |
| Journal d'optimisation (5.4) | [SPRINT_5_USAGE_OPTIMIZATION_JOURNAL.md](./SPRINT_5_USAGE_OPTIMIZATION_JOURNAL.md) |

---

*Ne pas coder le Living Workshop avant validation explicite de cette architecture par l'équipe.*
