# Sprint DA — 13 prototypes (exploration radicale)

> **Pause technique Hero Renderer.**  
> Objectif : challenger le concept, pas l'améliorer de 5 %.

## Livrable

| Fichier | Description |
|---------|-------------|
| [`planche-13-concepts.html`](planche-13-concepts.html) | Planche interactive — ouvrir dans un navigateur |
| [`base-test-star.png`](base-test-star.png) | Photo 3D de référence (étoile, rendu actuel) |
| [`../fixtures/test-star.svg`](../../fixtures/test-star.svg) | SVG source des tests |
| [`planche-13-concepts.png`](planche-13-concepts.png) | Export PNG de la planche complète |

## Ouvrir la planche

Double-clic sur `planche-13-concepts.html`  
ou depuis la racine du repo :

```bash
start docs/rendering/da-exploration/planche-13-concepts.html
```

## Critère de choix

**« Laquelle donne le plus envie de transformer son dessin en outil ? »**

Pas : « laquelle est la plus réaliste ? »

## Les 13 langages

| | Nom | Intention |
|---|-----|-----------|
| A | Photo produit | Benchmark actuel |
| B | Contour héros | Ligne de coupe star, corps effacé |
| C | Ghost | Volume transparent, lame opaque |
| D | Wireframe | Filaire discret, lame pleine |
| E | Clay | Blanc mat, lumière seule |
| F | Dual Material | Corps neutre, lame teintée métier |
| G | Edge Highlight | Liseré fin sur la tranche |
| H | Technical CAD | Gris + arêtes CAO |
| I | Blueprint | Contour bleu graphique |
| J | Floating Line | Contour flottant |
| K | Progressive Reveal | Contour → volume par dégradé |
| L | Apple | 90 % vide, premium |
| M | Cutterlab Signature | Identité propriétaire inventée |

## Méthode

- Mockups **2D** (HTML/CSS/SVG) — pas de Three.js
- Même cutter, même fond, même angle global
- 13 **langages visuels**, pas 13 réglages lumière

## Prochaine étape (après choix)

1. Discussion direction artistique (1–3 lettres)
2. Prototype renderer OU pipeline 2D hybride selon la vision
3. Reprise technique Hero Renderer **uniquement** si la direction le demande

## Regénérer le PNG

```bash
cd apps/web
npx playwright install chromium   # une fois
node scripts/capture-da-exploration.mjs
```
