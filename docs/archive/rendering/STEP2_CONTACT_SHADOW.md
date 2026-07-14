# Étape 2 — ContactShadows (mix studio)

> Protocole : [HERO_PRODUCT_RENDERER.md](../HERO_PRODUCT_RENDERER.md)

## Captures

| | Fichier |
|---|---------|
| **Avant** (contact trop fort, direction faible) | [step2-contact-shadow-avant.png](./step2-contact-shadow-avant.png) |
| **Après** (mix hiérarchisé) | [step2-contact-shadow-apres.png](./step2-contact-shadow-apres.png) |

## Gain visuel

**Contact réduit** : opacity **0.018**, `far` **0.09**, scale **1.32**, plan **centré** (sans décalage) — signifie le toucher au sol sans halo gris.

**Direction renforcée** : opacity **0.28**, PCF radius **12**, key light `[-8.2, 12.5, -1.2]` + catcher décalé bas-droit — ombre soft directionnelle, jamais noire.

Le mix donne un objet posé et calme : ancrage discret + intention lumineuse studio, fond propre.

## Hiérarchie

| Couche | Rôle | Réglage clé |
|--------|------|-------------|
| `ContactShadowLayer` | Toucher sol | opacity ↓, far ↓, scale ↓, offset centré |
| `DirectionalSoftShadow` | Direction premium | opacity ↑, radius ↑, key light réorientée |

## Test 2 secondes

- [x] Contact discret + direction perceptible — **validé utilisateur**
- [x] Suffisant pour continuer ; polish shadow reporté post AgX + N8AO

## Décision

**Validé** — étape 2 production. Ajustements fins de shadow lors du polish final (après étapes 4 AgX et 5 N8AO).
