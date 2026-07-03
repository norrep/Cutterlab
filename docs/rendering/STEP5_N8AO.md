# Étape 5 — N8AO (desktop)

> Protocole : [HERO_PRODUCT_RENDERER.md](../HERO_PRODUCT_RENDERER.md)

## Captures

| | Fichier | URL capture |
|---|---------|-------------|
| **Avant** (AgX sans N8AO) | [step5-n8ao-avant.png](./step5-n8ao-avant.png) | `/workshop?heroAo=0` |
| **Après** (N8AO half-res) | [step5-n8ao-apres.png](./step5-n8ao-apres.png) | `/workshop` |
| **Après zoom orbit** | [step5-n8ao-apres-zoom.png](./step5-n8ao-apres-zoom.png) | orbit rapproché parois |

## Gain visuel

Les creux, nervures et parois intérieures gagnent en profondeur — le volume se lit mieux sans assombrir les faces ouvertes ni salir le fond. L’objet paraît plus dense, moins « mesh plat », tout en restant calme et premium.

## Test 2 secondes

- [ ] Différence immédiate sans zoom — à valider utilisateur
- [ ] Creux / renforts plus lisibles au zoom orbit — attendu

## Technique

| Fichier | Rôle |
|---------|------|
| `ao/ao-config.ts` | `HERO_AO_CONFIG` — radius 0.27, intensity 2.05, half-res Medium |
| `ao/hero-n8ao-pass.ts` | N8AOPass + rendu linéaire (NoToneMapping) |
| `ao/apply-hero-ao-config.ts` | Applique preset ; `gammaCorrection: false` (AgX OutputPass) |
| `quality/use-hero-quality-tier.ts` | Desktop = AO on ; mobile = **off** |
| `composer/HeroComposer.tsx` | N8AO → OutputPass ; fallback `?heroAo=0` pour capture avant |
| `HeroRenderer.tsx` | Orchestrateur — prop `ao` centralisée |

**Pipeline composer desktop :**

1. `HeroN8AOPass` — beauty + AO (half-res, Medium)
2. `OutputPass` — AgX

**Dépendance :** `n8ao@^1.10`

**Non touché :** matériau PLA, Environment, ContactShadows (config), caméra, orbit, layout, GLB, Preview Asset, focal cutting_edge.

**Capture A/B :** `http://localhost:3000/workshop?heroAo=0` désactive N8AO sans toucher au code.

## Performance (budget indicatif)

| Tier | N8AO | Orbit |
|------|------|-------|
| Desktop | ~3–6 ms half-res Medium | Cible ≥ 55 fps |
| Mobile | **off** (`autoTier`) | Cible ≥ 30 fps |

Mesure dev : Chrome Performance / `n8aopass.enableDebugMode()` si besoin (non activé en prod).

## Décision

**En attente validation utilisateur** — étape 5 implémentée.
