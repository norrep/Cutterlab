# Sprint 4C — Hero Moment + Atelier Reveal

> Le Hero Renderer est **gelé**. La valeur perçue vient de la **mise en scène**.

## Découpage

| Jalon | Scope | Statut |
|-------|--------|--------|
| **4C.1** | Hero Moment — dessin → extrusion → chute → languette | **Implémenté** |
| **4C.2** | Atelier Reveal — grille + cotes + infos | Planifié |
| **4C.3** | Orbit utilisateur + polish | Planifié |

## 4C.1 — Hero Moment (~2 s)

| Étape | Timing | Détail |
|-------|--------|--------|
| Contour détecté (trait) | 0–500 ms | Cutterlab — pas le dessin brut |
| Pause | 500–650 ms | Respiration sur le contour |
| Extrusion depuis le contour | 650–1200 ms | Parois montent, trait reste lisible |
| Suspension | 1180–1520 ms | En l'air — inertie (~340 ms) |
| Chute | 1520–1860 ms | easeInCubic — poids (~340 ms) |
| Languette | 1940 ms | Jump cut |
| Fin | 2000 ms | Orbit |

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
