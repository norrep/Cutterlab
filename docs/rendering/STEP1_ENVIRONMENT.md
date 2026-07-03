# Étape 1 — HDRI / Environment

> Protocole : [HERO_PRODUCT_RENDERER.md](../HERO_PRODUCT_RENDERER.md)

## Captures

| | Fichier |
|---|---------|
| **Avant** | [step1-environment-avant.png](./step1-environment-avant.png) |
| **Après** | [step1-environment-apres.png](./step1-environment-apres.png) |

## Gain visuel

L'objet passe d'un éclairage directionnel plat (aspect mesh / prototype) à un rendu IBL studio neutre (`apartment`) : reflets environnementaux sur les parois, volumes plus lisibles, sensation plus « produit posé en studio » — sans teinte dorée, fond CSS inchangé.

## Test 2 secondes

- [x] Validé par utilisateur
- [ ] Raté

## Fichiers modifiés / ajoutés

| Fichier | Rôle |
|---------|------|
| `apps/web/features/rendering/hero-renderer/HeroRenderer.tsx` | Orchestrateur — Environment ou fallback LightingRig |
| `apps/web/features/rendering/hero-renderer/index.ts` | Exports publics |
| `apps/web/features/rendering/hero-renderer/environment/environment-config.ts` | Config IBL + appoint |
| `apps/web/features/rendering/hero-renderer/environment/HeroEnvironment.tsx` | `<Environment>` drei |
| `apps/web/features/rendering/hero-renderer/environment/EnvironmentSupplementalLighting.tsx` | Key + rim minimal |
| `apps/web/features/product-viewer/ProductViewerCanvas.tsx` | `HeroRenderer` remplace `LightingRig` direct |

**Non touché :** matériau, ombre (`ShadowRig`), normales, composer, caméra, orbit, layout, GLB.

## Perf orbit

- Chargement HDRI PMREM : ~100–300 ms au premier affichage (réseau drei CDN).
- Orbit ensuite fluide — pas de post-processing ajouté ; coût IBL runtime négligeable vs avant.
- À confirmer sur votre machine (MacBook Air / PC portable).

## Décision

**Validé** — étape 1 production. En attente « go étape 2 » pour ContactShadows.
