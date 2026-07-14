# Cutterlab — Philosophie UX

**Type :** référence produit  
**Date :** juillet 2026  
**Statut :** document de référence — toute décision UX future doit s'y conformer  
**Public :** produit, design, développement Atelier, Companion  
**Contexte :** ADR-019 (Living Workshop), ADR-023 (Material Intelligence), [WORKSHOP_EDITOR_MODEL.md](./WORKSHOP_EDITOR_MODEL.md)

---

## Introduction

Cutterlab n'est **pas** un configurateur de paramètres.

Cutterlab est un **atelier numérique**.

L'utilisateur ne construit pas son outil pièce par pièce. Il **décrit son besoin**. Le moteur prend les décisions techniques — lame, renforts, recette d'impression, orientation — en coulisse.

Notre objectif est de **supprimer progressivement les réglages inutiles**.

Chaque nouvelle intelligence doit permettre de **retirer des questions**, jamais d'en ajouter.

> Ce document est la **référence UX** du projet. Avant d'ajouter une question, un écran ou un réglage dans l'Atelier, vérifier qu'il respecte les principes ci-dessous.

---

## Principe 1 — L'utilisateur décrit un besoin, jamais une solution

L'utilisateur parle en **intention**, pas en spécification technique.

| ✓ Besoin (correct) | ✗ Solution (incorrect) |
|--------------------|------------------------|
| Je veux découper de l'argile. | Je veux une lame de 0,8 mm. |
| Je veux un emporte-pièce pour mes biscuits. | Je veux un BladeProfile R-012. |
| Je veux préserver les détails de mon dessin. | Je veux un contour intérieur à 0,3 mm du trait. |

Le vocabulaire visible doit rester celui de l'**usage réel** — matière, forme, taille, intention — jamais celui du moteur.

---

## Principe 2 — Une question doit être indispensable

Avant d'ajouter une question à l'interface, se poser :

> **Le moteur peut-il prendre cette décision avec suffisamment de confiance ?**

| Réponse | Action |
|---------|--------|
| **Oui** | Ne rien demander. Laisser le moteur décider. |
| **Non** | Poser la question — uniquement si la réponse change réellement le résultat. |

Une question qui n'influence pas la fabrication ou qui pourrait être devinée par le moteur est une **friction inutile**.

---

## Principe 3 — Les questions suivent la logique d'un artisan

L'ordre des questions suit le **raisonnement d'un artisan**, jamais celui du pipeline logiciel.

Exemple de progression naturelle :

```
Que souhaitez-vous fabriquer ?
        ↓
Que souhaitez-vous découper ?
        ↓
Quelle taille souhaitez-vous ?
        ↓
(si nécessaire)
Comment interpréter votre dessin ?
```

Le pipeline interne — contour, mesh, solver, manufacturing — **reste invisible**.

L'utilisateur ne doit jamais percevoir les étapes techniques intermédiaires.

---

## Principe 4 — La règle de l'ambiguïté

Ne poser une question que lorsqu'il existe **plusieurs réponses raisonnablement possibles**.

### Toujours demandées

Ces choix structurent l'outil et ne peuvent pas être devinés avec confiance :

- **type d'outil** (emporte-pièce, tampon…)
- **matière** (Material Intent)
- **taille**

### Demandées uniquement si ambiguïté

Ces questions apparaissent **seulement** lorsque le moteur détecte une incertitude :

- contour intérieur / centre / extérieur
- plusieurs objets dans le dessin
- dessin ouvert ou trait ambigu
- ambiguïté détectée par Drawing Intelligence

### Jamais demandées

Ces décisions appartiennent au moteur — les exposer serait du bruit :

- lame (épaisseur, profil)
- renforts
- buse
- filament
- orientation d'impression
- qualité / vitesse d'impression
- recette de fabrication brute

---

## Principe 5 — Le Companion

Le Companion est la **voix de Cutterlab**.

Il n'explique **jamais** les paramètres. Il explique les **décisions** déjà prises. Il traduit les intelligences en bénéfices compréhensibles.

| ✗ Paramètre (interdit) | ✓ Décision (correct) |
|------------------------|----------------------|
| Lame 0,7 mm. | Nous avons renforcé légèrement votre outil afin qu'il reste agréable à utiliser. |
| BladeProfile R-014. | Les petits détails de votre dessin seront préservés. |
| Contour fidelity: inside. | La forme restera fidèle à votre dessin. |

Le Companion :

- **ne pose jamais de questions** ;
- **n'affiche jamais** d'artefacts internes (RuleRef, mm techniques, profils symboliques) ;
- **accompagne la progression** — analyse, préparation, optimisation, outil prêt ;
- reste **compact** — titre, quelques bénéfices, lien discret « Pourquoi ? » si pertinent.

Les réglages restent dans l'**Espace Dialogue**. Le Companion en explique les conséquences.

---

## Principe 6 — Deux espaces

L'interface Atelier se compose de **deux espaces** distincts, chacun avec sa propre question centrale.

### Espace Création

**Question :** *Que suis-je en train de fabriquer ?*

Contient :

- preview 3D
- dessin source
- contour détecté
- type d'outil (choix fondamental)
- futures variantes visuelles

Cet espace montre **l'objet** qui prend forme.

### Espace Dialogue

**Question :** *De quoi Cutterlab a-t-il besoin pour fabriquer le meilleur outil ?*

Contient :

- Companion
- matière (Material Intent)
- taille
- ambiguïtés éventuelles (interprétation du dessin, etc.)
- prix
- commande

Cet espace est une **conversation** avec l'atelier — pas un formulaire.

Les deux espaces coexistent. L'un montre le résultat ; l'autre recueille le minimum d'informations nécessaires.

---

## Principe 7 — Simplicité croissante

Le produit doit devenir **plus simple au fil des années**, jamais plus complexe.

Chaque nouveau moteur — Drawing Intelligence, Material Intelligence, Engineering Intelligence, Manufacturing Intelligence — doit permettre de **retirer des questions** de l'interface, pas d'en ajouter.

| Évolution moteur | Effet UX attendu |
|------------------|------------------|
| Material Intelligence stabilisée | moins de réglages matière |
| Blade Solver fiable | plus de question sur la lame |
| Drawing Intelligence plus précise | moins d'ambiguïtés à résoudre |
| Structure Solver (futur) | moins de questions sur la robustesse |

Si une nouvelle intelligence **nécessite** une question utilisateur permanente, c'est un signal d'alerte produit — le moteur n'est probablement pas assez confiant.

---

## Principe 8 — L'utilisateur fait confiance à Cutterlab

Le moteur **décide**. Le SAV gère les cas particuliers.

Une demande exceptionnelle ne justifie **pas** immédiatement un nouveau réglage dans l'Atelier. Une fonctionnalité n'est ajoutée que lorsqu'un besoin devient **récurrent** et que le moteur ne peut pas le résoudre seul.

L'option « Je vous fais confiance » n'est pas un renoncement — c'est la posture par défaut du produit.

---

## Vision long terme

> **L'objectif ultime est que l'utilisateur ait le sentiment de discuter avec un artisan extrêmement compétent, et non de remplir un configurateur.**

Le pipeline de fabrication reste **invisible**. L'utilisateur ne voit que la conversation.

```mermaid
flowchart TD
    U[Utilisateur] --> B[Besoin]
    B --> DI[Drawing Intelligence]
    DI --> MI[Material Intelligence]
    MI --> EI[Engineering Intelligence]
    EI --> MFI[Manufacturing Intelligence]
    MFI --> P[Production]
    P --> O[Outil physique]

    U -.->|voit uniquement| C[Conversation Atelier]
    C -.-> B
```

```
Utilisateur
    ↓
Besoin
    ↓
Drawing Intelligence
    ↓
Material Intelligence
    ↓
Engineering Intelligence
    ↓
Manufacturing Intelligence
    ↓
Production
    ↓
Outil
```

Ce schéma décrit le **flux interne**. À l'écran, l'utilisateur ne voit que : son dessin, quelques questions essentielles, le Companion, et son outil qui prend forme.

---

## Documents liés

| Document | Lien |
|----------|------|
| Modèle éditeur Atelier | [WORKSHOP_EDITOR_MODEL.md](./WORKSHOP_EDITOR_MODEL.md) |
| Material Intelligence — vocabulaire produit | [MATERIAL_INTELLIGENCE_ENGINE.md](./MATERIAL_INTELLIGENCE_ENGINE.md) |
| Idées futures (Material Tasks, etc.) | [FUTURE_IDEAS.md](../../FUTURE_IDEAS.md) |
| ADR Living Workshop | [ADR-019](../adr/019-living-workshop-pipeline.md) |

---

## Checklist — avant d'ajouter une question UX

1. Le moteur peut-il décider seul avec confiance suffisante ?
2. Existe-t-il plusieurs réponses raisonnablement possibles (ambiguïté réelle) ?
3. La formulation suit-elle la logique d'un artisan, pas celle du pipeline ?
4. L'utilisateur décrit-il un **besoin**, pas une **solution technique** ?
5. Cette question pourra-t-elle être **retirée** quand le moteur s'améliorera ?
6. Le Companion expliquera-t-il la **décision**, pas le paramètre ?

Si une réponse est « non », ne pas ajouter la question — ou repousser jusqu'à ce que le moteur soit prêt.
