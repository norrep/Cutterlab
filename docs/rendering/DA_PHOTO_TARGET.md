# DA — Le dessin est le héros

> **Matériau PLA mat : VALIDÉ et FIGÉ.**  
> **Intensités lumineuses : FIGÉES** (plus de micro-ajustements ±5 %).  
> Prochains gains : **composition** — caméra, direction de lecture, hiérarchie des plans.

## Sprint DA — exploration radicale (pause renderer)

**En cours :** planche 13 langages visuels — mockups 2D, pas de Three.js.  
→ [`da-exploration/README.md`](da-exploration/README.md)

Le Hero Renderer est **gelé** jusqu'à choix de direction artistique (A–M).

## Promesse

Cutterlab ne vend pas un emporte-pièce.  
Cutterlab vend la **transformation d'un dessin en objet réel**.

Le modèle 3D n'est pas le produit — c'est la **mise en scène du dessin de l'utilisateur**.

## Question centrale

> Qu'est-ce que l'utilisateur regarde en premier ?

| ❌ Mauvaise réponse | ✅ Bonne réponse |
|-------------------|-----------------|
| Le matériau | **Le contour de coupe** (son dessin) |
| Les renforts | |
| La poignée | |
| La qualité du rendu | |
| L'impression 3D | |

## Hiérarchie visuelle (ordre du regard)

1. **Contour de coupe** — dessin utilisateur, zone la plus lisible  
2. **Volume général** de l'outil  
3. **Grandes surfaces**  
4. **Renforts** — visibles à l'observation, jamais en premier plan  
5. **Détails techniques**

Aujourd'hui les niveaux 2–4 sont quasi équivalents.  
Demain ils doivent être **clairement secondaires**.

## Test de validation (1 seconde)

Afficher le rendu **1 seconde**, puis demander :

> *Quelle forme avez-vous retenue ?*

| Réponse | Verdict |
|---------|---------|
| « J'ai vu un joli emporte-pièce » | ❌ Rendu mauvais |
| « J'ai reconnu mon dessin » | ✅ Rendu réussi |

Remplace le test technique « différence immédiate » pour toute passe **hiérarchie / lumière / composition**.

## Conséquences lumière

La lumière **ne cherche plus à éclairer uniformément**. Elle **guide le regard**.

### Contour de coupe (niveau 1)

- Dessus de lame = zone **la plus lisible** du modèle  
- Pas plus brillant, pas plus blanc — **plus lumineux et mieux découpé**  
- Le regard suit immédiatement cette ligne  
- Levier code : `cuttingEdge` + `keyDirection` (directionnels fiables)

### Parois verticales lame (niveau 2 — Sprint DA modelé)

- **Grande softbox latérale** (`wallSoftbox`) — glisse sur les faces verticales, dégradé diffus  
- Pas de rim, pas de highlight — le volume se lit par le gradient, pas par un reflet  
- **Fill caméra atténué** — évite l'éclairage uniforme frontale qui aplatit les parois  
- Levier : `lighting/studio-light-config.ts` → `wallSoftbox`, `fillPanel`, pas le matériau

### Parois intérieures (niveau 3–4)

- **10–15 % moins de lumière** que l'extérieur / le contour  
- Construisent le volume sans voler l'attention  
- Levier : fill caméra bas + N8AO modéré (pas de lumière creux)

### Renforts (niveau 4)

- Visibles si on observe, **jamais avant le contour**  
- Levier : N8AO ciblant les creux, pas de fill sur les renforts

### Ombres (composition)

Deux phénomènes distincts — Sprint DA poids au contact :

| Type | Rôle | Levier |
|------|------|--------|
| **Contact** (`contact` + `contactFalloff`) | Poids au pied — dense sous les lèvres, ~mm | `contact-shadow-config.ts` |
| **Portée** (`directional`) | Direction lumière — diffuse, légère, secondaire | idem — `shadowOpacity` bas |

- Contact **noyau** : `far` court, `blur` modéré, opacité légèrement plus haute  
- Contact **voile** : large, très transparent — évite le flottement sans halo  
- Portée : **ne pas renforcer** quand on cherche du poids (rester ~0.13 opacity)  
- Catcher **circulaire serré** — pas de plan visible  
- Hero reste **lumineux** — pas d'assombrissement global

## Matière — FIGÉ

- Shader, roughness, metalness, envMap : **ne plus toucher**  
- Teinte : `material-profiles.ts` uniquement (`#F6F3EE`)  
- Étapes 6–8 « matériau premium » : **gelées** sauf si service explicite la hiérarchie (ex. sharpen contour)

## Leviers autorisés (priorité composition)

| Levier | Fichier | Statut |
|--------|---------|--------|
| **Caméra / cadrage / ancrage contour** | `viewer-config.ts`, `frame-camera.ts`, `presentation_profiles.py` | **Actif** |
| Direction de lecture (orbit limits) | `viewer-config.ts` → `OrbitController.tsx` | **Actif** |
| Contraste intérieur / extérieur (plans) | `ao/ao-config.ts` | Actif — pas de lumière |
| Ombre contact / portée | `contact-shadow/contact-shadow-config.ts` | **Actif** — contact ≠ portée |
| Normales crease (lisibilité arêtes) | `mesh/normal-config.ts` | Figé |
| Post-process (exposure AgX) | `composer/composer-config.ts` | Figé |
| Rig lumière (softboxes / directionnels) | `lighting/studio-light-config.ts` | **Actif** — matériau figé |
| Focal GLB multi-régions | Sprint 4.6 — nœuds `cutting_edge` | Planifié |

## Capture A/B

| | URL |
|---|-----|
| Rendu cible | `/workshop` |
| Sans AO (intérieur / renforts) | `/workshop?heroAo=0` |
