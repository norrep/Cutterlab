# Sprint 4C — Hero Moment + Atelier Reveal

> Le Hero Renderer est **gelé**. La valeur perçue vient de la **mise en scène**.

**Statut : clôturé** (juillet 2026) — parcours preview Atelier complet sans bloc infos produit.

## Découpage

| Jalon | Scope | Statut |
|-------|--------|--------|
| **4C.1** | Hero Moment — dessin → extrusion → chute | **Terminé** |
| **4C.2** | Atelier Reveal — grille + dimensions éditoriales | **Terminé** |
| **4C.3** | Orbit utilisateur + polish handoff | **Terminé** |
| **4C.4** | Bloc infos produit (PLA, hauteur, nom, échelle) | **Annulé** — voir [Living Workshop 5.4](./SPRINT_5_LIVING_WORKSHOP.md) |

## Parcours utilisateur validé

```
Import
  → Hero Moment        (« c’est mon dessin »)
  → Dimensions         (grille + 2 cotes éditoriales)
  → Manipulation libre (orbit, zoom, toolbar)
  → Commande           (panneau droit — déjà en place)
```

Ce parcours est **suffisant** pour la preview MVP. Aucun bloc technique supplémentaire dans la scène 3D.

---

## Décision produit — 4C.4 annulé (juillet 2026)

### Contexte

Un **bloc infos produit** était envisagé après les dimensions : matière (PLA mat), hauteur de coupe, nom, échelle.

### Pourquoi ce n’est pas implémenté

- **Double emploi** avec le panneau de droite (taille, usage, prix, CTA).
- **Surcharge** du Hero Moment — la scène doit rester une photo produit, pas une fiche technique.
- **Faible valeur** ajoutée par rapport au coût visuel et à la redondance.

### Décision

**Ne pas implémenter** le bloc infos produit dans le sprint 4C.

L’idée forte suivante n’est pas une fiche caractéristiques, mais un **Journal d’optimisation** (Sprint 5) : expliquer ce que Cutterlab a **automatiquement adapté** selon l’usage choisi — uniquement quand le moteur applique réellement ces changements.

---

## 4C.1 — Hero Moment (~3,2 s)

| Étape | Timing (ms) | Détail |
|-------|-------------|--------|
| Contour détecté (trait) | 0–550 | Cutterlab — pas le dessin brut |
| Pause | 550–780 | Respiration sur le contour |
| Extrusion + envol + accessoires | 780–2200 | Montée unifiée (`easeOutQuint`) |
| Suspension | 2200–2520 | Sommet — rotation stable |
| Chute | 2520–3120 | Accroche + `easeInQuint` |
| Fin / orbit | 3260 | Interaction libre |

**Journal détaillé** : [`hero-moment/PREVIEW_HERO_JOURNAL.md`](hero-moment/PREVIEW_HERO_JOURNAL.md)

### Code

```
apps/web/features/workshop/hero-moment/
```

Activé : `PreviewViewport` → `ProductViewer heroMoment`.

### Non touché (contrainte sprint)

- Hero Renderer, matériau, éclairage, caméra Hero, shaders

---

## 4C.2 — Atelier Reveal

Direction : **photographie éditoriale**, pas cotation CAO.

- Plateau table — grille 3D discrète
- Deux indications — hairline + label (`primaryMm mm` · `secondaryMm mm`)
- Typo légère, ancrée en 3D

### Code

```
apps/web/features/workshop/atelier-reveal/
```

---

## 4C.3 — Contrôle utilisateur

- Orbit / zoom après `HERO_MOMENT_TIMING.endPause`
- Toolbar — fondu post-animation
- `HeroInteractionHandoff` — reset refs rotation, cadrage Hero inchangé

---

## Suite — Sprint 5 Living Workshop (hors scope 4C)

→ [`SPRINT_5_LIVING_WORKSHOP.md`](./SPRINT_5_LIVING_WORKSHOP.md)

Le Hero devient la **représentation vivante du moteur** — import, nettoyage, dimensionnement, usage et prix connectés en boucle.

Journal d’optimisation (5.4) : [`SPRINT_5_USAGE_OPTIMIZATION_JOURNAL.md`](./SPRINT_5_USAGE_OPTIMIZATION_JOURNAL.md)

---

## Philosophie

```
Mon dessin → devient → un véritable objet → dont je connais les dimensions
```

Signature Cutterlab = **La ligne se dresse** + révélation progressive de la confiance.

---

## Couche couleur fonctionnelle

Voir [`PREVIEW_HERO_JOURNAL.md`](hero-moment/PREVIEW_HERO_JOURNAL.md) · [`PREVIEW_ASSET_SPEC.md`](../PREVIEW_ASSET_SPEC.md) §1bis · [`VISION.md`](../../VISION.md).

**MVP 4C** : vert `#c5ef00` sur `cutting_zone`. **Living Workshop 5.4** : teinte liée à l’usage.
