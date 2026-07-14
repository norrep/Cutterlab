# Journal d’optimisation — Sprint 5.4 (Living Workshop)

> **Statut : planifié** — composant du [Sprint 5 Living Workshop](./SPRINT_5_LIVING_WORKSHOP.md) · sous-sprint **5.4 Usage intelligent**.

**Parent :** [SPRINT_5_LIVING_WORKSHOP.md](./SPRINT_5_LIVING_WORKSHOP.md) — le Living Workshop est le cœur produit ; ce document décrit uniquement le **Journal d’optimisation**.

**Prérequis produit :** Sprint **4C clôturé** ; sous-sprints **5.1–5.3** en cours ou terminés.

**Prérequis technique :** l’usage choisi (céramique, pâtisserie, etc.) doit **modifier réellement** la géométrie ou les paramètres de génération — sinon le journal serait du marketing vide. **Ne pas implémenter le journal avant 5.4.**

---

## Problème que ce sprint résout

Aujourd’hui, l’utilisateur choisit un usage dans le panneau droit, mais la preview ne **raconte pas** le travail invisible de Cutterlab.

Un bloc « PLA mat · 10,5 cm · hauteur 10 mm » ferait **double emploi** avec l’UI existante et alourdirait le Hero Moment.

Ce sprint introduit un **Journal d’optimisation** (ou **Journal de transformation**) : une narration discrète des **adaptations automatiques** appliquées selon l’usage.

---

## Question centrale

| ❌ Ancien bloc infos (4C.4 — annulé) | ✅ Journal d’optimisation (Sprint 5) |
|-------------------------------------|--------------------------------------|
| *Quelles sont les caractéristiques de cet objet ?* | *Qu’est-ce que Cutterlab a fait pour moi ?* |
| Matière, échelle, nom, cotes techniques | Décisions métier, renforts, angles, démoulage… |
| Fiche produit redondante | Intelligence du générateur rendue visible |

---

## Exemples (contenu futur)

### Usage « Céramique »

**Optimisé pour la céramique**

- ✓ Coupe renforcée
- ✓ Hauteur adaptée au grès
- ✓ Renforts ajoutés
- ✓ Démoulage facilité

### Usage « Pâtisserie »

**Optimisé pour la pâtisserie**

- ✓ Tranchant affiné
- ✓ Angles adoucis
- ✓ Hauteur adaptée à la pâte
- ✓ Nettoyage facilité

Les libellés exacts et la liste des items viendront du **moteur** et du **catalogue usage** — pas du copywriter front.

---

## Intention produit

Montrer le **travail invisible** de Cutterlab :

- décisions automatiques ;
- adaptation métier ;
- optimisation selon l’usage ;
- intelligence du générateur.

Le journal ne décrit **pas l’objet** — il raconte ce qui a été **transformé** pour l’usage choisi.

---

## Où vit ce bloc (hypothèse UX — non figée)

- **Pas** dans la scène 3D Hero (ne pas surcharger le Hero Moment).
- Candidats : panneau droit (sous ou près du choix d’usage), ou zone dédiée post-animation **hors** viewport.
- Ton : discret, éditorial, checkmarks — pas tableau technique.

*Décision UX à trancher au kickoff Sprint 5.*

---

## Périmètre technique (orientation)

### Front (Atelier)

- Composant **Journal d’optimisation** alimenté par données structurées.
- Affichage **conditionnel** : uniquement si au moins une optimisation `applied: true`.
- Mise à jour quand l’usage change **et** qu’une regénération a eu lieu.

### Moteur / Preview Asset

- Exporter dans le **manifest Preview Asset** une section `usageOptimizations` (nom provisoire) — voir [PREVIEW_ASSET_SPEC.md](../PREVIEW_ASSET_SPEC.md) §1ter.
- Chaque entrée : clé stable, libellé utilisateur, `applied: boolean`, optional `detail`.
- Source de vérité : **Python / ToolEngine** au moment de `generate`, pas heuristique viewer.

### Hors scope Sprint 5

- Hero Renderer (matériau, lumière, caméra).
- Bloc infos produit 4C.4 (PLA, nom, échelle redondants).
- Promesses d’optimisation non implémentées dans le moteur.

---

## Critères de validation (draft)

1. Changer l’usage → regénération → le journal liste **uniquement** des adaptations réellement appliquées.
2. Aucun item affiché si le moteur n’a rien changé (pas de placebo).
3. Le Hero Moment et les dimensions 4C restent **inchangés** visuellement.
4. Copy validée produit : formulation « optimisé pour… », pas « caractéristiques ».

---

## Liens

| Document | Rôle |
|----------|------|
| [SPRINT_5_LIVING_WORKSHOP.md](./SPRINT_5_LIVING_WORKSHOP.md) | Sprint parent — 5.4 Usage intelligent |
| [SPRINT_4C_HERO_MOMENT_ATELIER.md](../archive/sprint-reports/SPRINT_4C_HERO_MOMENT_ATELIER.md) | Sprint preview clôturé ; 4C.4 annulé |
| [PREVIEW_ASSET_SPEC.md](../PREVIEW_ASSET_SPEC.md) §1quater | Schéma manifest `usageOptimizations` |
| [HERO_PRODUCT_RENDERER.md](../HERO_PRODUCT_RENDERER.md) | Renderer gelé — journal hors moteur de rendu |
| [VISION.md](../../VISION.md) | Promesse « Cutterlab s’occupe du reste » |

---

*Composant du [Living Workshop](./SPRINT_5_LIVING_WORKSHOP.md) — distinct de la Phase 1 ROADMAP Sprint 5 (Gallery, reporté).*
