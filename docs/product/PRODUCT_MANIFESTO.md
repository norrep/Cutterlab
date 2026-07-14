# PRODUCT MANIFESTO

**Construire le meilleur atelier numérique de création d'outils.**

**Type :** manifeste produit  
**Date :** juillet 2026  
**Statut :** boussole produit — toute décision future doit pouvoir s'y confronter  
**Public :** fondateurs, produit, design, développement, partenaires  
**Complément :** [UX_PHILOSOPHY.md](./UX_PHILOSOPHY.md) — principes d'interface détaillés

---

> Ce document ne décrit **pas** l'architecture.  
> Il décrit les **convictions**.  
> Aucune API. Aucun code. Uniquement la vision produit.

---

## Pourquoi Cutterlab existe

Les logiciels actuels demandent aux utilisateurs de **comprendre comment fabriquer un outil** — épaisseur de lame, paramètres d'impression, contraintes mécaniques, orientation, qualité.

Cutterlab fait **l'inverse**.

L'utilisateur **décrit son besoin**. Cutterlab **prend les décisions techniques**.

Nous ne vendons pas des STL.  
Nous vendons une **expertise de fabrication**.

Cutterlab est un **service** : l'utilisateur reçoit un outil physique, prêt à l'emploi — pas un fichier à imprimer chez soi.

---

## Notre promesse

> **Transformer un dessin en outil professionnel en posant le moins de questions possible.**

Chaque question posée à l'utilisateur est un aveu : le moteur n'a pas encore assez de confiance pour décider seul.

Notre travail est de **réduire** ce nombre, jamais de l'augmenter.

---

## Nous croyons que…

- **Le meilleur réglage est celui qui n'a jamais besoin d'être affiché.** Si le moteur peut décider correctement, l'utilisateur ne doit rien voir.

- **Chaque nouvelle intelligence doit supprimer des questions.** Drawing Intelligence, Material Intelligence, Engineering Intelligence — chacune doit retirer de la friction, pas en ajouter.

- **Un utilisateur ne devrait jamais avoir à apprendre l'impression 3D.** La fabrication est notre métier, pas le sien.

- **Le moteur doit expliquer ses décisions, jamais demander des paramètres techniques.** Le Companion traduit ; il ne configure pas.

- **Les cas particuliers sont d'abord traités par le SAV.** Une fonctionnalité n'est créée que lorsqu'un besoin devient **récurrent** — pas à la première demande exceptionnelle.

- **La simplicité est une conséquence de l'intelligence du moteur.** Un produit simple n'est pas un produit vide : c'est un moteur qui a appris à décider.

- **Nous préférons une excellente décision automatique à dix options de configuration.** Le choix paralysant est un échec produit.

- **L'utilisateur décrit un besoin, jamais une solution.** « Je veux découper de l'argile » — pas « je veux une lame de 0,8 mm ».

- **La confiance est le produit.** L'utilisateur doit sentir qu'un artisan compétent prépare son outil — pas qu'il remplit un configurateur.

- **Le pipeline reste invisible.** Drawing, Material, Engineering, Manufacturing, Production — l'utilisateur ne voit qu'une conversation et un objet qui prend forme.

---

## Les 5 filtres Cutterlab

Avant chaque sprint, **évaluer chaque idée** selon ces cinq critères.

| # | Question |
|---|----------|
| **1** | Est-ce que cela permet de **fabriquer un meilleur outil** ? |
| **2** | Est-ce que cela **réduit** le nombre de décisions de l'utilisateur ? |
| **3** | Est-ce que cela **renforce le savoir-faire** Cutterlab ? |
| **4** | Est-ce que cela **améliore réellement** l'expérience utilisateur ? |
| **5** | Est-ce que cela **prépare les futurs outils** ? |

### Tableau de décision

| Score | Décision |
|-------|----------|
| **5 / 5** | Sprint immédiat |
| **4 / 5** | Sprint suivant |
| **3 / 5** | Backlog |
| **≤ 2 / 5** | [FUTURE_IDEAS.md](../../FUTURE_IDEAS.md) |

Une idée qui ne fabrique pas un meilleur outil **aujourd'hui** n'a pas sa place dans le sprint en cours — même si elle est séduisante sur le papier.

---

## La règle des 80 %

Si une fonctionnalité concerne **moins de 80 % des utilisateurs**, elle **ne va pas dans l'interface**.

Elle est gérée :

- par le **SAV** ;
- par une **commande spéciale** ;
- ou reste dans **[FUTURE_IDEAS.md](../../FUTURE_IDEAS.md)**.

L'Atelier sert le cas courant. Les exceptions sont humaines — pas des réglages permanents.

---

## La règle de l'ambiguïté

Une question ne peut être posée **que si** :

1. plusieurs réponses **raisonnablement possibles** existent, **et**
2. le moteur **ne peut pas** choisir seul avec confiance suffisante.

Sinon : **le moteur décide**.

Exemples de questions légitimes (ambiguïté réelle) : interprétation d'un dessin ambigu, plusieurs objets, trait ouvert.

Exemples de questions interdites (décision moteur) : lame, renforts, buse, filament, orientation, qualité d'impression.

→ Détail opérationnel : [UX_PHILOSOPHY.md](./UX_PHILOSOPHY.md), principe 4.

---

## Les deux espaces

Nous ne parlons plus de **colonne gauche / colonne droite**.

L'application se compose de **deux espaces** :

### Espace Création

→ **l'objet**

L'utilisateur voit ce qu'il fabrique : preview, dessin, forme, type d'outil.

**Question centrale :** *Que suis-je en train de fabriquer ?*

### Espace Dialogue

→ **la conversation avec l'atelier**

L'utilisateur répond au minimum nécessaire : matière, taille, ambiguïtés éventuelles, prix, commande. Le Companion accompagne.

**Question centrale :** *De quoi Cutterlab a-t-il besoin pour fabriquer le meilleur outil ?*

Création et Dialogue coexistent. L'un montre le résultat ; l'autre recueille l'intention.

---

## Notre ambition

Nous ne voulons pas construire **le meilleur générateur de STL**.

Nous voulons construire **le meilleur atelier numérique**.

Un atelier où l'utilisateur a le sentiment de **discuter avec un artisan extrêmement compétent** — et où chaque année qui passe retire des questions, au lieu d'en ajouter.

---

## Dernière phrase

> **Chaque nouveau réglage ajouté à Cutterlab doit être considéré comme une défaite temporaire de notre intelligence logicielle.**

Cette phrase ne signifie **pas** que les réglages sont mauvais.

Elle signifie qu'ils représentent une **décision que le moteur n'a pas encore appris à prendre seul**.

Un réglage visible est acceptable **aujourd'hui** s'il résout une ambiguïté réelle.  
Notre obligation **demain** est de le faire disparaître — en rendant le moteur plus intelligent, pas en le masquant derrière un menu.

C'est la boussole :  
**moins de réglages, meilleurs outils, plus de confiance.**

---

## Documents liés

| Document | Rôle |
|----------|------|
| [UX_PHILOSOPHY.md](./UX_PHILOSOPHY.md) | Principes d'interface — comment appliquer ce manifeste à l'Atelier |
| [WORKSHOP_EDITOR_MODEL.md](./WORKSHOP_EDITOR_MODEL.md) | Modèle éditeur — ce que l'utilisateur crée |
| [FUTURE_IDEAS.md](../../FUTURE_IDEAS.md) | Idées hors scope — destination des idées ≤ 2/5 aux filtres |
| [MATERIAL_INTELLIGENCE_ENGINE.md](./MATERIAL_INTELLIGENCE_ENGINE.md) | Exemple d'intelligence qui retire des questions matière |
