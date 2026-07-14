# Sprint 4B — Hero Moment

> **Pause renderer.** On ne fabrique pas une vue 3D — on fabrique une **révélation**.

## Promesse émotionnelle

L'utilisateur doit ressentir :

> *« Incroyable… c'est mon dessin. »*

Pas :

> *« Le rendu est joli. »*

## Scène cible

Une personne dessine une fleur. Elle l'importe. **Pendant une seconde**, elle voit cette fleur devenir un véritable outil — sans se demander *« que se passe-t-il ? »*, en comprenant immédiatement *« mon dessin devient réel »*.

## Contraintes du reveal

| Oui | Non |
|-----|-----|
| Premium, calme, élégant | Explosion, particules |
| Très rapide (~0,8–1,4 s) | Magie, Marvel, « startup IA » |
| Le dessin est le héros | Admirer le renderer |
| Une métaphore claire | Effet gadget |

---

## 10+ pistes — storyboards conceptuels

Durée indicative par piste : **0,9 à 1,3 s** sauf mention.

---

### 1 — La ligne se dresse *(extrusion)*

**Ce que voit l'utilisateur**  
Le contour 2D de sa fleur — trait fin, noir ou blanc sur fond calme — se soulève lentement, comme une bande de papier qui prend de la hauteur. Les parois montent le long du tracé. En 1 seconde, la ligne est devenue une lame. Aucune rotation caméra : le dessin reste au même endroit à l'écran.

**Ce qu'il ressent**  
Émerveillement discret. *« Ma ligne… a pris de l'épaisseur. »* Sensation physique, presque tactile.

**Pourquoi ça marche**  
L'extrusion est la métaphore la plus directe de la promesse Cutterlab : **2D → 3D**. L'œil suit le tracé qu'il connaît déjà — pas un objet inconnu qui apparaît.

| Difficulté dev | Impact émotionnel |
|:--------------:|:-----------------:|
| 3 | 5 |

---

### 2 — Construction par plans *(layer by layer)*

**Ce que voit l'utilisateur**  
Une fine tranche horizontale glisse le long de la hauteur de l'outil — comme si on voyait une seule coupe à la fois. Plan après plan (3–5 frames perceptibles), le volume se constitue. Rythme régulier, mécanique mais doux. Pas de pluie de pixels : une **barre de lumière** ou un **plan mat** qui avance.

**Ce qu'il ressent**  
Compréhension : *« On fabrique mon outil. »* Confiance dans la précision.

**Pourquoi ça marche**  
Évoque l'impression 3D sans la caricaturer. L'utilisateur **lit la fabrication** — il devient témoin du processus, pas spectateur d'un tour de magie.

| Difficulté dev | Impact émotionnel |
|:--------------:|:-----------------:|
| 4 | 4 |

---

### 3 — Révélation par la lumière *(light sweep)*

**Ce que voit l'utilisateur**  
Silhouette quasi plate — le contour seul, corps à peine suggéré. Une **vague de lumière douce** traverse l'objet de gauche à droite (ou du haut vers le bas). Là où la lumière passe, la matière apparaît : blanc mat, ombre contact. Le dessin était déjà là ; la lumière le **rend visible**.

**Ce qu'il ressent**  
*« Il était déjà là. On me le montre. »* Intimité, révélation curatoriale — comme allumer une vitrine.

**Pourquoi ça marche**  
Apple utilise cette grammaire depuis des années (MacBook dans le noir). Ici, la lumière ne vante pas le produit : elle **honore le tracé** qui était caché dans la pénombre.

| Difficulté dev | Impact émotionnel |
|:--------------:|:-----------------:|
| 2 | 4 |

---

### 4 — Révélation par la coupe *(the cut)*

**Ce que voit l'utilisateur**  
Le dessin 2D plein écran. Une **lame invisible** parcourt le contour — pas violente : un fin trait lumineux qui **sépare** le dedans du dehors. Derrière la coupe, le volume se dévoile : paroi extérieure, creux intérieur. Comme ouvrir une empreinte.

**Ce qu'il ressent**  
*« Mon dessin a été découpé dans la matière. »* Compréhension immédiate du métier (emporte-pièce, cutter).

**Pourquoi ça marche**  
Nomme l'acte métier sans le dire. L'utilisateur **comprend le produit** en même temps qu'il ressent l'émotion.

| Difficulté dev | Impact émotionnel |
|:--------------:|:-----------------:|
| 4 | 5 |

---

### 5 — La matière arrive *(material settle)*

**Ce que voit l'utilisateur**  
Contour en filigrane. À l'intérieur, une **matière poudreuse ou laiteuse** remplit le volume — de bas en haut, ou de l'extérieur vers l'intérieur — puis se **fige** en surface mate. Pas de liquide flashy : plutôt céramique qui prend forme, ou poudre qui s'agrège.

**Ce qu'il ressent**  
*« Ma forme a reçu une matière. »* Chaleur artisanale, atelier propre.

**Pourquoi ça marche**  
Connecte au choix matière (céramique, pâtisserie, polymère) sans UI. Le reveal **préfigure le profil métier**.

| Difficulté dev | Impact émotionnel |
|:--------------:|:-----------------:|
| 3 | 4 |

---

### 6 — Silhouette d'abord *(outline → volume)*

**Ce que voit l'utilisateur**  
Pendant 400 ms : **uniquement le contour** — trait net, corps absent. Puis le volume **gonfle** très légèrement depuis la ligne (pas cartoon : 2–3 mm perceptibles, easing parfait). Ombre contact apparaît en dernier — ancrage réel.

**Ce qu'il ressent**  
*« C'est mon dessin… qui a pris du corps. »* Clarté maximale : dessin reconnu avant tout.

**Pourquoi ça marche**  
Aligné avec la planche DA (Contour héros, Floating Line, Progressive Reveal). **Le tracé précède toujours le volume** — jamais l'inverse.

| Difficulté dev | Impact émotionnel |
|:--------------:|:-----------------:|
| 2 | 5 |

---

### 7 — Impression 3D éditorialisée *(build plate)*

**Ce que voit l'utilisateur**  
Plateau discret, gris chaud. Une **couche fine** se dépose — on devine le contour — puis une deuxième, une troisième. Pas le timelapse bruyant d'une imprimante : **trois temps** visibles, rythme respiration. L'objet final est mat, premium ; le plateau disparaît en fondu.

**Ce qu'il ressent**  
*« Ma fleur a été fabriquée. »* Lien direct avec la réalité maker sans le bruit technique.

**Pourquoi ça marche**  
Crédibilité pour l'audience qui imprime ou commande. La promesse *« objet réel »* est **montrée**, pas supposée.

| Difficulté dev | Impact émotionnel |
|:--------------:|:-----------------:|
| 4 | 4 |

---

### 8 — Le moule se referme *(moulage)*

**Ce que voit l'utilisateur**  
Deux demi-formes translucides — à peine visibles — s'écartent légèrement. Entre elles, le contour de la fleur. Les coques **se rapprochent**, disparaissent, et laissent l'outil mat. Ou : une empreinte négative se remplit, les parois du moule s'effacent.

**Ce qu'il ressent**  
*« Mon dessin a été moulé. »* Élégance industrielle, processus noble (céramique, pâtisserie).

**Pourquoi ça marche**  
Parle aux use cases pâtisserie / céramique. Métaphore **physique et honnête** — pas de sci-fi.

| Difficulté dev | Impact émotionnel |
|:--------------:|:-----------------:|
| 4 | 3 |

---

### 9 — Précision atelier *(industrie calme)*

**Ce que voit l'utilisateur**  
Plan serré sur le contour. Un **fin passage** — laser, fraise ou jet d'eau, suggéré par une ligne de lumière qui suit le tracé — laisse une **rainure** qui devient paroi. Son : aucun, ou un clic très sourd. Vue élargit imperceptiblement : l'outil est là.

**Ce qu'il ressent**  
*« C'est propre. C'est exact. »* Respect de la précision — confiance avant le panier.

**Pourquoi ça marche**  
Teenage Engineering aime ce registre : **outil qui travaille**, pas spectacle. Rassure sur la qualité de coupe.

| Difficulté dev | Impact émotionnel |
|:--------------:|:-----------------:|
| 5 | 3 |

---

### 10 — Le dessin reste, le monde change *(focus / context shift)*

**Ce que voit l'utilisateur**  
Le dessin 2D importé occupe le cadre — même cadrage que la feuille. Le fond **passe** du papier au studio (dégradé, 300 ms). Le trait **ne bouge pas** ; seule la profondeur naît. Le papier devient plateau, le trait devient lame. Continuité spatiale totale.

**Ce qu'il ressent**  
*« Rien n'a changé sauf que… c'est réel. »* Zéro rupture cognitive.

**Pourquoi ça marche**  
Supprime la question *« que se passe-t-il ? »* — **même image, autre nature**. Continuité = compréhension instantanée.

| Difficulté dev | Impact émotionnel |
|:--------------:|:-----------------:|
| 3 | 5 |

---

### 11 — Naissance du contour *(progressive reveal — DA K)*

**Ce que voit l'utilisateur**  
Le contour est **parfait dès la frame 1** — net, noir ou blanc, 100 % reconnu. Le reste de l'objet **émerge par dégradé d'opacité** depuis la ligne vers l'intérieur et le bas. Comme si l'outil **poussait depuis le dessin**.

**Ce qu'il ressent**  
*« Mon tracé était le germe. »* Poétique mais lisible.

**Pourquoi ça marche**  
Déjà validé en exploration DA. Le reveal **est** la hiérarchie visuelle Cutterlab, animée.

| Difficulté dev | Impact émotionnel |
|:--------------:|:-----------------:|
| 2 | 5 |

---

### 12 — L'ombre prend volume *(shadow first)*

**Ce que voit l'utilisateur**  
Fond studio vide. Une **ombre portée** apparaît — forme exacte de la fleur. Puis l'objet **descend** imperceptiblement depuis hors-champ (2 mm) jusqu'à toucher le sol. L'ombre se resserre. Contact.

**Ce qu'il ressent**  
*« Quelque chose vient d'atterrir. »* Présence physique, gravité, réel.

**Pourquoi ça marche**  
Pas de métaphore fabrication — métaphore **monde réel**. L'ombre vend le poids.

| Difficulté dev | Impact émotionnel |
|:--------------:|:-----------------:|
| 2 | 3 |

---

## Synthèse comparative

| # | Piste | Dev | Impact | Métaphore en 3 mots |
|---|-------|:---:|:------:|---------------------|
| 1 | Ligne se dresse | 3 | 5 | Extrusion calme |
| 2 | Plans empilés | 4 | 4 | Fabrication visible |
| 3 | Balayage lumière | 2 | 4 | Déjà là, révélé |
| 4 | La coupe | 4 | 5 | Dessin découpé |
| 5 | Matière arrive | 3 | 4 | Forme remplie |
| 6 | Silhouette d'abord | 2 | 5 | Dessin puis corps |
| 7 | Impression 3D | 4 | 4 | Couches réelles |
| 8 | Moule | 4 | 3 | Empreinte moulée |
| 9 | Atelier précis | 5 | 3 | Outil qui trace |
| 10 | Même cadre | 3 | 5 | Continuité papier→objet |
| 11 | Naissance contour | 2 | 5 | Ligne → outil |
| 12 | Ombre volume | 2 | 3 | Atterrissage réel |

---

## Séquence recommandée — storyboard « signature » (concept hybride)

**Nom de travail : *The Line Stands Up* / « La ligne se dresse »**

Fusion des pistes **1 + 6 + 10 + 11** — une seule grammaire, quatre temps :

```
t=0 ms     Import. Le dessin 2D occupe le cadre (même position que la feuille).
t=0–200 ms Pause respiration — une frame de calme (Apple).
t=200–700 ms Le contour seulement, trait parfait. Puis les parois montent le long du tracé.
t=700–1000 ms Matière se fige (blanc mat). Ombre contact. Fond studio en fondu depuis le papier.
t=1000 ms+ Objet au repos. Le contour reste la zone la plus lisible (DA Contour héros).
```

**Durée totale : ~1,0 s.** Une seule caméra. Aucune rotation. Le dessin ne quitte jamais sa place.

---

## Si Jony Ive, Apple Design et Teenage Engineering étaient autour de la table

### Choix commun (production)

**#11 Naissance du contour** ou le hybride **« La ligne se dresse »**.

- **Ive / Apple** : minimal, une idée, pas d'ornement. Le contour d'abord. Lumière et matière en second. *« We don't show the renderer — we show your intention made physical. »*
- **Teenage Engineering** : un mécanisme lisible (extrusion / couche), rythme quasi-musical, durée courte, pas de verbosité.
- **Accord** : la **ligne utilisateur ne bouge pas** ; le monde se transforme autour d'elle.

### Rejet rapide

- #9 Atelier bruyant — trop proche d'une pub machine-outil.
- #8 Moule — fort pour céramique seule, faible comme signature universelle.
- #7 Impression 3D pure — risque « gadget maker », moins poétique.

---

## Signature visuelle Cutterlab

**« La ligne se dresse »** — *The Line Stands Up*

> Ton dessin ne *devient* pas un objet.  
> Il **se dresse**. Il prend de l'épaisseur. Il reste le tien.

**Pourquoi ça devient la signature :**

1. **Propre à Cutterlab** — personne ne vend « emporte-pièce » ; vous vendez **la transformation du tracé**.
2. **Reconnaissable en 1 seconde** — même en silence, même sans titre.
3. **Compatible toutes pistes DA** (Ghost, Clay, Dual Material…) — le reveal est **temporel** ; le langage visuel reste modulable.
4. **Premium par retenue** — pas d'effet, une **métaphore physique** : extrusion calme.
5. **Test émotionnel** : à la fin, l'utilisateur pointe son contour — pas la qualité du rendu.

---

## Prochaine étape (quand vous serez prêts — pas maintenant)

1. **Valider les 12 frames** — [`hero-moment/storyboard-12-frames.html`](hero-moment/storyboard-12-frames.html) + PNG `frames/01–12`
2. Tester avec 5 personnes : *« Qu'est-ce qui vient de se passer ? »*
3. Seulement ensuite : spec technique reveal (shader morph, opacity ramp, ou crossfade 2D→3D).

---

*Sprint 4B — exploration narrative. Hero Renderer gelé jusqu'à validation du moment.*
