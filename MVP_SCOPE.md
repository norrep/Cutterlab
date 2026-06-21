# Périmètre MVP — Cutterlab

Ce document définit le périmètre fonctionnel du MVP actuel. Il sert de référence pour prioriser le développement et **éviter la dispersion** : toute demande ou idée doit être évaluée à l’aune de ce cadre avant d’être implémentée.

---

## Contexte produit

**Cutterlab** est un outil web qui permet de transformer un dessin en outil céramique personnalisé (emporte-pièce ou tampon).

Le MVP doit permettre à un utilisateur de :

1. Choisir un type d’outil (emporte-pièce ou tampon)
2. Importer un fichier **SVG**, **PNG** ou **JPG**
3. Valider le contour détecté
4. Ajuster quelques réglages simples
5. Visualiser une **preview 3D**
6. Soumettre une **demande de commande** traitée **manuellement** par l’équipe

Les fichiers nécessaires à la production (STL, SVG, métadonnées, preview, etc.) doivent être **envoyés ou sauvegardés** pour un traitement interne — sans automatisation complète du flux commercial.

---

## Dans le périmètre MVP

| Domaine | Contenu attendu |
|--------|------------------|
| **Outils** | Emporte-pièce, tampon |
| **Import** | SVG, PNG, JPG |
| **Vectorisation / détection** | Détection du contour, validation utilisateur du dessin retenu |
| **Personnalisation** | Réglages simples (taille, profondeur / relief, options essentielles déjà en place) |
| **Preview** | Preview 3D interactive (vue produit et, si utile, vue structure pour contrôle interne) |
| **Commande** | Demande de commande sans paiement automatique ; vérification manuelle |
| **Production interne** | Génération et persistance des fichiers pour l’équipe (commande, STL, preview, configuration) |

**Principe :** chaque évolution doit **accélérer ou fiabiliser** ce parcours, pas l’élargir vers un produit « plateforme » complet.

---

## Hors périmètre (phase actuelle)

Les éléments suivants **ne doivent pas être développés activement** dans cette phase MVP :

- Boutique complète
- Paiement Stripe ou tout paiement automatique
- Comptes utilisateurs
- Authentification
- Page « Mes projets » publique ou globale
- Réédition de projets sauvegardés
- Téléchargement STL public (accès libre pour l’utilisateur final)
- Ribs de tournage
- Formes de poignée
- Footrings
- Rouleaux à empreinte
- Galerie avancée
- Marketplace ou catalogue complet

### « Mes projets » — hors périmètre MVP public, fonctionnalité future

La page **« Mes projets »** (historique, galerie, réédition) est **hors périmètre MVP public** : elle n’est pas accessible aux utilisateurs finaux tant que le MVP est actif (`MVP_MODE = True`, `ENABLE_PROJECTS = False`). Le code et les constantes UI sont conservés pour une réactivation ultérieure ; la sauvegarde interne des commandes (`data/orders`, e-mail admin) continue indépendamment de cette page.

**Pourquoi c’est désactivé en MVP**

Sans compte utilisateur ni authentification, une galerie globale exposerait des commandes, fichiers et previews visibles par tous — ce qui n’est pas acceptable pour une version publique de test.

**Conditions pour réactiver « Mes projets »**

La fonctionnalité pourra revenir lorsque seront en place :

- **authentification utilisateur** ;
- **séparation des projets par compte** (chaque utilisateur ne voit que ses créations) ;
- **stockage fiable hors disque local** (persistance adaptée à un déploiement multi-utilisateur) ;
- **droits d’accès clairs** (qui peut voir, rééditer ou commander quoi) ;
- **éventuellement réédition sécurisée** (rechargement d’un projet depuis l’historique, sans fuite de données entre comptes).

Jusqu’à ces prérequis, le tunnel MVP reste : **Créer → importer → valider → personnaliser → preview → demande de commande**.

### Mention « Bientôt » dans l’interface

Certaines de ces fonctionnalités peuvent déjà apparaître dans l’UI (cartes « Bientôt », outils grisés, liens vers des sections futures). **C’est acceptable** tant qu’elles ne mobilisent pas de développement actif : pas de nouvelle logique métier, pas de finalisation UX, pas de dépendances bloquantes pour le tunnel MVP.

---

## Tunnel MVP (référence)

Le parcours cible, dans l’ordre :

```
Choisir outil
    → Importer dessin
    → Valider contour
    → Personnaliser
    → Preview
    → Demande de commande
```

Toute fonctionnalité doit être justifiable comme **indispensable** ou **directement utile** à une de ces étapes.

---

## Règle de décision

Avant d’ajouter ou de développer une fonctionnalité, poser cette question :

> **Est-ce que cela sert directement le tunnel  
> Choisir outil → Importer dessin → Valider contour → Personnaliser → Preview → Demande de commande ?**

| Réponse | Action |
|--------|--------|
| **Oui, directement** | Peut entrer au backlog MVP (prioriser selon impact / effort). |
| **Oui, mais indirectement** | Repousser sauf bug bloquant ou dette qui casse le tunnel. |
| **Non** | **Refuser** ou classer explicitement « post-MVP » — ne pas développer dans cette phase. |

### Exemples d’application

- Améliorer la preview 3D ou la cote de largeur → **dans le périmètre** (étape Preview).
- Corriger la vectorisation PNG ou la validation du contour → **dans le périmètre** (étapes Import / Valider).
- Ajouter Stripe, comptes ou réédition de projets → **hors périmètre** → refuser ou repousser.
- Enrichir une galerie d’exemples pour faciliter le premier import → **acceptable** si ça alimente « Choisir outil / Importer dessin » sans devenir une marketplace.
- Finaliser les footrings ou rouleaux dans le moteur 3D → **hors périmètre** → ne pas prioriser.

---

## Critères de fin de phase MVP (indicatifs)

Le MVP est atteint lorsqu’un utilisateur peut, **de bout en bout**, sans intervention technique de notre côté sur le parcours :

- créer un emporte-pièce ou un tampon à partir d’un SVG / PNG / JPG ;
- valider le contour et ajuster les réglages prévus ;
- voir une preview 3D fidèle ;
- soumettre une demande de commande ;
- et que l’équipe interne reçoit ou retrouve **tous les fichiers** nécessaires à la production.

---

## Maintenance de ce document

Mettre à jour ce fichier lorsqu’une fonctionnalité **entre** ou **sort** officiellement du périmètre MVP, avec une courte note datée en bas du document si besoin.

---

*Dernière rédaction : périmètre MVP initial — tunnel commande manuelle, emporte-pièce et tampon uniquement ; note « Mes projets » (1.4.6) — fonctionnalité future conditionnée à l’authentification.*
