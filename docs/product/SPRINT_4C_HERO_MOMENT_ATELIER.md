# Sprint 4C — Hero Moment + Atelier Reveal

> Le Hero Renderer est **gelé**. La valeur perçue vient de la **mise en scène**.

## Découpage

| Jalon | Scope | Statut |
|-------|--------|--------|
| **4C.1** | Hero Moment — dessin → extrusion → chute → languette | **Implémenté** |
| **4C.2** | Atelier Reveal — grille + cotes + infos | Planifié |
| **4C.3** | Orbit utilisateur + polish | Planifié |

## 4C.1 — Hero Moment (~3,2 s) — **validé preview**

| Étape | Timing (ms) | Détail |
|-------|-------------|--------|
| Contour détecté (trait) | 0–550 | Cutterlab — pas le dessin brut |
| Pause | 550–780 | Respiration sur le contour |
| Extrusion + envol + accessoires | 780–2200 | Montée unifiée (`easeOutQuint`) |
| Suspension | 2200–2520 | Sommet — rotation stable |
| Chute | 2520–3120 | Accroche + `easeInQuint` |
| Fin / orbit | 3260 | Interaction libre |

**Journal détaillé (décisions, bandeau vert, rotation)** : [`hero-moment/PREVIEW_HERO_JOURNAL.md`](hero-moment/PREVIEW_HERO_JOURNAL.md)

### Code

```
apps/web/features/workshop/hero-moment/
  hero-moment-config.ts
  compute-hero-moment-state.ts
  HeroMomentContext.tsx
  HeroMomentOverlay.tsx
  HeroMomentRig.tsx
```

Activé dans l'atelier : `PreviewViewport` → `ProductViewer heroMoment`.

### Non touché (contrainte sprint)

- Hero Renderer, matériau, éclairage, ombres config, caméra Hero, shaders

## 4C.2 — Atelier Reveal (à venir)

- Grille CAO 5–8 % opacité
- Cotes 84 × 72 mm
- Infos : PLA Mat, hauteur coupe, échelle, nom
- Fondus progressifs calmes

## 4C.3 — Contrôle utilisateur (à venir)

- Orbit activé après `HERO_MOMENT_TIMING.endPause`
- Toolbar visible après fin du moment
- Caméra Hero inchangée

## Philosophie

```
Mon dessin → devient → un véritable objet → dont je connais les dimensions
```

Signature Cutterlab = **La ligne se dresse** + révélation progressive de la confiance.
