# Étape 4 — AgX + EffectComposer

> Protocole : [HERO_PRODUCT_RENDERER.md](../HERO_PRODUCT_RENDERER.md)

## Captures

| | Fichier |
|---|---------|
| **Avant** (ACES inline) | [step4-agx-composer-avant.png](./step4-agx-composer-avant.png) |
| **Après** (AgX composer) | [step4-agx-composer-apres.png](./step4-agx-composer-apres.png) |

## Gain visuel

Le rendu passe d'un contraste ACES légèrement cinématique à une finition AgX plus neutre et calme — blancs ivoire préservés, reflets HDRI moins teintés, ombre contact moins « lavée » par le tone mapping inline.

## Test 2 secondes

- [ ] Différence immédiate sans zoom — à valider utilisateur
- [ ] Comparaison côte à côte ACES vs AgX — attendu perceptible sur reflets et fond

## Technique

| Fichier | Rôle |
|---------|------|
| `composer/composer-config.ts` | `exposure: 1.14`, `enabled: true` |
| `composer/linear-render-pass.ts` | RenderPass linéaire (NoToneMapping pendant scène) |
| `composer/HeroComposer.tsx` | EffectComposer + OutputPass AgX, `useFrame` priority 1 |
| `HeroRenderer.tsx` | Intègre `HeroComposer` |
| `ProductViewerCanvas.tsx` | `NoToneMapping` sur Canvas quand composer actif |

**Pipeline :**

1. `LinearRenderPass` — scène HDR linéaire (HalfFloat RT)
2. `OutputPass` — AgX + conversion color space (lit `gl.toneMapping`)

**Non touché :** Environment, ombre, normales, matériau, caméra, orbit, layout, GLB.

## Décision

**En attente validation utilisateur** — étape 4 implémentée.
