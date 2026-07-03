# Planche composition — Directeur Artistique

> **Le Hero Renderer n'a pas une caméra. Il a un Directeur Artistique.**

Choisir une **vision artistique**, pas une valeur de FOV.

## Planche A–J — intentions (pas paramètres)

| | Vision | Narration |
|---|--------|-----------|
| **A** | Vitrine musée | Objet de luxe minuscule dans un océan de vide |
| **B** | Dessin extrudé | Le contour est une ligne — pas un volume |
| **C** | Plan technique | Prototype d'atelier — plongée documentaire |
| **D** | Fragment macro | Un morceau coupé — le reste hors cadre |
| **E** | Contre-plongée rim | Le dessin devient volume — vue depuis le sol |
| **F** | Coin éditorial | Poster Nothing — objet dans un coin |
| **G** | Pictogramme | Marque graphique — picto centré, vide maximal |
| **H** | Ombre graphique | L'ombre participe — objet en hauteur |
| **I** | Silhouette profil | Découpe papier — quasi 2D |
| **J** | Catalogue générique | E-commerce banal — volontairement sans personnalité |

Presets : `composition-board-presets.ts`

## Mode aveugle

Sur `/composition-board`, activer **« Mode aveugle »** : les titres disparaissent.
Si chaque tuile reste identifiable par sa composition seule, la planche est réussie.

## Leviers composition (nouveaux)

| Champ | Rôle |
|-------|------|
| `opticalCenterNdcX/Y` | Place l'objet dans le cadre (coin, haut, bas) |
| `centerPullX/Y` | 0 = pas de recentrage auto (asymétrie) |
| `allowClip` | Débordement intentionnel (macro, poster) |
| `targetAnchor` | base / volume / silhouette / cutting_edge |

## Workflow

1. Planche live ou PNG → mode aveugle
2. Choisir 1–2 visions
3. Implémenter le profil Directeur Artistique cutter
4. Profils tampon, rouleau, circulaire, etc. — histoires distinctes

## Captures

```bash
cd apps/web && npm run capture:composition-board
```

Sortie : `docs/rendering/composition-board/`

## Figé

- Matériau PLA, intensités lumineuses
- Pas de merge prod avant choix utilisateur
