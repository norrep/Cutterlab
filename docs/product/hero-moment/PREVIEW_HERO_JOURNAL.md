# Journal — Preview Hero & Hero Moment (Sprint 4C.1)

> Compte-rendu des itérations sur `/workshop` depuis le Preview Asset GLB jusqu’à la cinématique validée.  
> **Référence commit de sauvegarde** : voir le commit `feat(workshop): hero preview — cutting zone GLB, animation polish` sur `next-frontend-migration`.

## Contexte

Objectif : faire vivre le **Hero Moment** (« La ligne se dresse ») dans l’atelier web, avec un cutter 3D crédible — structure neutre, **partie issue du dessin mise en évidence** (région `cutting_zone`, couleur fonctionnelle `#c5ef00` en MVP), extrusion, envol, chute — **sans modifier le Hero Renderer global** (matériau, lumière, shaders, caméra figée).

Base de départ utile : commit `3ca133a` (`feat(workshop): ship Hero Moment cinematic reveal at /workshop`).

---

## Architecture finale

```
/workshop
└── PreviewViewport (heroMoment)
    ├── ProductViewer (GLB sample-cutter.glb)
    │   ├── cutting_edge  → mesh neutre (structure)
    │   ├── cutting_zone  → couche couleur fonctionnelle (~1 mm, #c5ef00 MVP)
    │   ├── handle, rib_* → accessoires animés
    │   └── ProductModelRoot ← liftY + rotation (HeroMomentRig)
    └── HeroMomentOverlay
        ├── HeroMomentContourLine (contour 2D détecté)
        └── HeroMomentRig (extrusion scaleY, poignée, renforts)
```

**Pipeline asset (Python → GLB)**

```
assemble_cutter → build_hero_presentation_regions()
  ├── build_wall_presentation_parts()  → cutting_edge + cutting_zone
  ├── build_handle + badge
  └── ribs (split mesh assemblé)
→ build_preview_asset_from_regions() → sample-cutter.glb + manifest
```

---

## Décisions majeures et pourquoi

### 1. Preview Asset multi-régions GLB

**Décision** : exporter `cutting_edge`, `cutting_zone`, `handle`, `rib_*`, `product` comme nœuds nommés dans un seul GLB.

**Pourquoi** : l’animation Hero Moment a besoin de séparer lame / poignée / renforts (extrusion, apparition décalée). Un mesh monolithique ne permet pas de piloter ces parties indépendamment.

**Fichiers** : `preview_asset.py`, `normalize-geometry.ts`, `ProductModel.tsx`, ADR-017/018.

---

### 2. Région `cutting_zone` (~1 mm) — géométrie GLB, pas split runtime

**Problème rencontré** : plusieurs tentatives de **découpe runtime** du mesh lame (`cutting-zone-geometry.ts`) — clip triangles, extrusion du cap plat, classification par hauteur Y. Résultats : maillage « éclaté », vert seulement sur la face de coupe, ou bandeau au **pied** de la pièce.

**Cause racine** :
- Le mesh source `build_wall()` est une extrusion continue ; le cap supérieur du GLB est **plat** (pas de parois de bandeau dans une seule région découpée naïvement).
- `flip_for_printing()` appliqué **séparément** sur body/zone déplace le bandeau 1 mm au mauvais bout (pivot calculé sur la hauteur totale cutter, pas sur chaque morceau).

**Décision retenue** :
1. Construire la paroi complète → `flip_for_printing` → `prepare_mesh_for_preview` (espace preview, tranchant en **z max**).
2. **Clipper les triangles** au plan `z = z_max − 1 mm` (`split_prepared_wall_at_cutting_zone` dans `cutter_engine.py`).
3. Exporter **`cutting_edge`** (corps) et **`cutting_zone`** (bandeau) comme deux régions GLB.
4. Côté viewer : si `cutting_zone` est présent → **deux meshes**, matériaux distincts ; **pas** de `splitCuttingZoneGeometries` sur le GLB hero.
5. Conserver `splitCuttingZoneGeometries` **uniquement** en fallback STL / GLB legacy mono-mesh.

**Pourquoi ce choix** : topologie correcte (parois verticales du bandeau), alignement lame/zone garanti, pas de heuristique fragile à chaque chargement.

---

### 3. Animation — montée unifiée, envol, chute lourde

**Décision** : une seule courbe `easeOutQuint` pour extrusion (`extrudeT`) et synchronisation accessoires ; envol vertical (`liftY`) démarre à 18 % de la montée ; poignée à 22 %, renforts à 52 % avec montée verticale depuis `minY` (`hero-moment-rib-grow.ts`).

**Chute** : accroche au sommet (`DROP_HANG_FRACTION = 0.14`) puis `easeInQuint` — impression de poids.

**Timings actuels (~3,26 s)** :

| Phase | ms | Effet |
|-------|-----|--------|
| Contour détecté | 0–550 | Trait Cutterlab seul |
| Pause | 550–780 | Respiration |
| Extrusion + envol + accessoires | 780–2200 | Montée unifiée |
| Suspension | 2200–2520 | Sommet |
| Chute | 2520–3120 | Retour sol |
| Contact / fin | 3120–3260 | Orbit libre |

**Paramètres clés** : `HERO_MOMENT_LIFT_Y = 0.16`.

---

### 4. Rotation — itérations → arc sinusoïdal unique

| Tentative | Problème |
|-----------|----------|
| Pitch + yaw simultanés, pitch négatif | Inclinaison vers le fond, pas vers l’utilisateur |
| Phases « tranche d’abord » (yaw puis pitch) | Saccades, manque de fluidité |
| Twist montée + respiration au sommet | Micro-accroche perceptible |
| **Arc lazy (final)** | **Une courbe `easeInOutSine` + `sin(u·π/2)` couplée pitch/yaw** |

**Décision finale** :
- Début rotation à **32 %** de la montée (après extrusion/envol visibles).
- Pitch **+11°**, yaw **+13°** — même paramètre d’arc → dérivée continue, pas de cassure entre axes.
- Sommet **stable** (pas de respiration).
- Chute : retour miroir sinusoïdal + piqué gravitaire léger (−5°).

**Pourquoi** : une seule courbe avec dérivée nulle aux extrémités = geste premium type After Effects, sans à-coups de phases découpées.

---

### 5. Contraintes respectées

- Hero Renderer global **non modifié** (preset hero, caméra, matériau produit).
- Toute la mise en scène passe par `HeroMomentRig` (root `liftY` / `rotation`) et les régions GLB.
- Sample régénéré via `python scripts/generate_preview_sample.py`.

---

### 6. Couche couleur fonctionnelle (*Functional Color Layer*) — décision DA majeure

> **Actée juillet 2026** — charte produit : [`VISION.md`](../../VISION.md) · spec : [`PREVIEW_ASSET_SPEC.md`](../../PREVIEW_ASSET_SPEC.md) §1bis · sprint : [`SPRINT_4C_HERO_MOMENT_ATELIER.md`](../../archive/sprint-reports/SPRINT_4C_HERO_MOMENT_ATELIER.md).

**Décision** : la couleur Cutterlab **n’est pas décorative**. Elle identifie la **partie fonctionnelle issue du dessin détecté** — contour simplifié et optimisé par le moteur — pour que l’utilisateur reconnaisse immédiatement *« c’est mon dessin »*.

**Formulation** :

- ❌ « La lame est verte »
- ✅ « La partie issue du dessin utilisateur est mise en évidence »

**Principe produit** : tout ce qui provient **directement** du dessin importé reçoit la couleur métier ; le reste (poignée, renforts, structure) reste **neutre**.

**Cutter MVP** : la couleur s’applique à la région GLB **`cutting_zone`** (~1 mm au tranchant), correspondant au contour de coupe issu du dessin. Le nœud existe déjà dans `sample-cutter.glb` ; le matériau fonctionnel est appliqué côté ProductViewer (`createCuttingZoneMaterial`), pas embarqué dans le GLB.

**Évolution couleur** : `#c5ef00` est la teinte **MVP** ; à terme elle sera liée à l’**usage** choisi (céramique, pâtisserie, pâte polymère, autre, futurs usages).

**Autres outils (cible)** :

| Outil | Zone fonctionnelle colorée |
|-------|----------------------------|
| Cutter | `cutting_zone` — contour de coupe |
| Tampon | relief qui imprime |
| Rouleau | motif de surface |
| Autres | zone fonctionnelle issue du dessin |

**Preview vs fabrication** : la couche couleur fonctionnelle est portée par le **Preview Asset** (séparation géométrique + rendu web). Le **Manufacturable Asset** (STL MVP) ne contient pas encore cette information — voir section suivante ; cible fabrication probable : **3MF multi-couleur / multi-matériau**.

---

## Fichiers clés

| Zone | Fichiers |
|------|----------|
| Config animation | `apps/web/features/workshop/hero-moment/hero-moment-config.ts` |
| État dérivé | `compute-hero-moment-state.ts` |
| Rig Three.js | `HeroMomentRig.tsx`, `hero-moment-rib-grow.ts` |
| Viewer GLB | `ProductModel.tsx`, `normalize-geometry.ts` |
| Zone verte fallback STL | `cutting-zone-geometry.ts`, `create-cutting-zone-material.ts` |
| Export Python | `cutter_engine.py` (`build_wall_presentation_parts`), `preview_asset.py` |
| Asset | `apps/web/public/preview/sample-cutter.glb` |
| Tests | `tests/test_preview_asset_validation.py` |

---

## Régénérer l’asset

```bash
python scripts/generate_preview_sample.py
pytest tests/test_preview_asset_validation.py -q
```

Manifest attendu : `geometryRegions.cutting_zone` présent, ~1312 faces par moitié de lame (corps + bandeau).

---

## Code conservé volontairement

- **`splitCuttingZoneGeometries`** (TS) : fallback STL / GLB sans région `cutting_zone`.
- **`build_wall()`** intact pour la fabrication ; la présentation hero utilise le clip preview, pas une seconde géométrie de fabrication.

## Code retiré lors du nettoyage final

- `apps/web/scripts/debug-cutting-zone.mjs` — script de diagnostic one-shot.
- `build_wall_body`, `build_cutting_zone`, `split_wall_cutting_zone` (Python) — approches intermédiaires abandonnées.
- Constantes `@deprecated` de rotation par phases dans `hero-moment-config.ts`.

---

## Preview vs Manufacturable — couche couleur fonctionnelle

**Réponse courte** : la **Couche couleur fonctionnelle** est implémentée en **Preview Asset** (région `cutting_zone` + matériau viewer). Le fichier d’impression (STL) ne porte **aucune** instruction couleur ou multi-matériau — traitement fabrication **séparé**, décision future probablement via 3MF.

| Critère | Preview Asset (`preview.glb`) | Manufacturable Asset (`*.stl`) |
|--------|-------------------------------|--------------------------------|
| Rôle | Rendu web / Hero Moment | Commande, admin, fab |
| Format | GLB multi-régions | STL binaire monolithique |
| `cutting_edge` / `cutting_zone` | ✅ deux nœuds nommés (~1 mm bandeau) | ❌ mesh unifié (`assemble_cutter`) |
| Couleur `#c5ef00` | ✅ côté viewer (`createCuttingZoneMaterial`) | ❌ STL sans métadonnée couleur |
| Matériau embarqué GLB | Non requis (MVP) — pas de PBR vert dans le fichier | N/A |
| 3MF multi-couleur | Non implémenté | **Non implémenté** (cible future) |

**Vérification sample (`sample-cutter.glb` / `sample-cutter.stl`)** :

- GLB : nœuds `cutting_edge`, `cutting_zone`, `handle`, `rib_*`, `product` ; épaisseur `cutting_zone` = **1,0 mm** (z max − 1 mm).
- STL fab : **2 092 faces**, watertight, **une seule** géométrie — pas de régions, pas de couleurs.

**Pipeline** (ne pas confondre) :

```
generate_cutter → assemble_cutter → summary.stl_bytes     → ManufacturableAsset
                 └→ build_hero_presentation_regions()     → Preview Asset GLB
```

La couche couleur fonctionnelle exprime une **intention produit** en preview (reconnaissance du dessin + zone fonctionnelle). En fabrication MVP, le STL reste monolithique ; pour une impression bicolore automatisée alignée sur cette intention, le format cible serait un **3MF multi-material / multi-color** (deux volumes ou deux objets + mapping filament), produit **en parallèle** du STL — **hors scope actuel**.

Voir aussi : `PREVIEW_ASSET_SPEC.md` §2.1–2.5, ADR-017.

---

## Suite — après 4C (clôturé juillet 2026)

| Piste | Statut |
|-------|--------|
| **4C.4 bloc infos produit** | **Annulé** — double emploi panneau droit ; voir [SPRINT_4C](../../archive/sprint-reports/SPRINT_4C_HERO_MOMENT_ATELIER.md) |
| **Living Workshop 5.4 — Journal d’optimisation** | **Planifié** — [SPRINT_5_LIVING_WORKSHOP.md](../SPRINT_5_LIVING_WORKSHOP.md) · [SPRINT_5_USAGE_OPTIMIZATION_JOURNAL.md](../SPRINT_5_USAGE_OPTIMIZATION_JOURNAL.md) |
| Orbit utilisateur post-`endPause` | **Implémenté** (4C.3) |
| Variante rotation « vitrine 3/4 » | Option A/B test |

### 4C.2 — Atelier Reveal (dimensions éditoriales)

**Implémenté** — photo Apple annotée, pas CAO.

- Plateau table 3D (~2,8 % opacité max), présent avant les labels
- 2 hairlines + 2 labels (`primaryMm mm` / `secondaryMm mm`)
- Hiérarchie : vert → volume → grille → texte

---

*Storyboard narratif* : [`storyboard-12-frames.html`](storyboard-12-frames.html) · Spec sprint : [`SPRINT_4C_HERO_MOMENT_ATELIER.md`](../../archive/sprint-reports/SPRINT_4C_HERO_MOMENT_ATELIER.md)
