# Étape 3 — Normales / crease angle

> Protocole : [HERO_PRODUCT_RENDERER.md](../HERO_PRODUCT_RENDERER.md)

## Captures

| | Fichier |
|---|---------|
| **Avant** (facettes visibles) | [step3-normals-avant.png](./step3-normals-avant.png) |
| **Après** (lissage crease 42°) | [step3-normals-apres.png](./step3-normals-apres.png) |
| **Après zoom orbit** | [step3-normals-apres-zoom.png](./step3-normals-apres-zoom.png) |

## Gain visuel

Les facettes triangulaires disparaissent sur les surfaces courbes — le PLA paraît plus continu et moins « low-poly », surtout visible au zoom orbit. Les arêtes vives (bords emporte-pièce, parois) restent nettes grâce au crease angle.

## Test 2 secondes

- [ ] Différence immédiate sans zoom — **non attendu** (protocole §5 étape 3)
- [ ] Visible au zoom orbit rapproché — à valider utilisateur

## Technique

| Fichier | Rôle |
|---------|------|
| `mesh/normal-config.ts` | `creaseAngleDeg: 42`, weld precision |
| `mesh/compute-crease-normals.ts` | Lissage par soudure position + crease (sans mergeVertices) |
| `mesh/HeroMeshNormals.tsx` | Applique sur `ProductModelMesh` après chargement |
| `HeroRenderer.tsx` | Intègre `HeroMeshNormals` |

**Non touché :** GLB / `normalize-geometry.ts`, Environment, ombre, matériau, caméra, orbit, layout, UI.

## Décision

**Validé** — étape 3 production.

## Audit technique (intérieur vs extérieur)

Script : `apps/web/scripts/audit-crease-normals.mjs` sur `sample-cutter.glb`.

| Contrôle | Résultat |
|----------|----------|
| Normales sur tout le mesh | **Oui** — 50 028 / 50 028 sommets, 16 676 / 16 676 faces, 0 NaN |
| Groupes / exclusions faces internes | **Aucun** — même boucle, même crease angle (42°) |
| Faces internes traitées | **Oui** — 3 515 faces « inner », même algo |
| Duplication vertices | **Attendu** (GLB non-indexé : 8 352 positions uniques, 41 676 entrées dupliquées) — soudure position dans `computeCreaseNormals` compense pour le lissage |

**Lissage mesuré (delta normale > 0,02 rad) :**

| Zone | Faces | Lissées | Ratio |
|------|-------|---------|-------|
| Parois extérieures | 4 201 | 973 | ~23 % |
| Parois intérieures | 3 515 | 805 | ~23 % |

→ Traitement **uniforme**. Différence visuelle intérieur/extérieur = **éclairage** (faces internes moins exposées à l'IBL), pas un bug normales. Pas de sur-correction — étapes 4 (AgX) + 5 (N8AO) attendues pour révéler l'intérieur.
