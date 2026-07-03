# ADR-017 — Preview Asset GLB pour le web, STL pour la fabrication

## Contexte

L’Atelier Cutterlab affiche une preview 3D interactive — le **héros** de l’interface. Jusqu’ici, l’architecture V1 prévoyait un STL simplifié (~8000 faces) servi par l’API et rendu directement dans React Three Fiber via `STLLoader`.

Plusieurs itérations sur matériau, lumière et fond ont montré un **plafond qualité** : le STL est un format fabrication (triangles sans normales lissées, sans matériau, sans sémantique visuelle). Le rendu reste proche d’un viewer brut malgré des shaders custom.

Par ailleurs :

- Le moteur Python produit déjà une **séparation logique** entre mesh fabrication et mesh preview (`prepare_mesh_for_preview()`, `simplify_mesh_for_preview()`).
- L’architecture domaine prévoit des **Assets** distincts, dont un `ManufacturableAsset` immutable à la commande (ADR-007).
- Plotly + PNG existent pour l’admin legacy — pas adaptés au hero web.

Un audit rendu (juin 2026) et une spec produit ([PREVIEW_ASSET_SPEC.md](../PREVIEW_ASSET_SPEC.md)) ont validé un changement de stratégie avant implémentation.

## Décision

1. **Fabrication** : le STL (puis éventuellement 3MF) reste le **seul** format de production. Il alimente `ManufacturableAsset`, figé à la commande.

2. **Affichage web** : le ProductViewer consomme un **Preview Asset** au format **GLB** (glTF 2.0 binaire), dérivé du mesh fabrication dans le **même job de génération**.

3. **Nomenclature** : on parle de **Preview Asset** (et non « Preview Mesh ») pour couvrir le GLB interactif MVP et, plus tard, miniatures PNG, métadonnées de présentation et futurs formats d’aperçu — sans lier le concept à un seul type de fichier.

4. **Pipeline worker** (par génération réussie) :
   ```
   mesh fabrication
     → ManufacturableAsset (.stl)
     → prepare_mesh_for_preview(simplify=False) → Preview Asset (.glb)
   ```
   **Amendement MVP (juillet 2026)** : la decimation quadric (`simplify_mesh_for_preview`) est **désactivée par défaut** — elle dégradait les parois fines (triangles aberrants, mesh « explosé »). Le GLB embarque le mesh preview recentré complet (hard limit 25k faces). Draco / meshopt reportés post-MVP. Réactivation opt-in via `build_preview_asset(..., simplify=True)` quand l’algorithme le permettra.

5. **ProductViewer** :
   - charge le GLB via `modelUrl` ;
   - applique rendu PLA, cadrage, interactions et **révélation** (orchestration interne) ;
   - recadre la caméra **uniquement** si la bbox ou la silhouette change significativement (~10 %) ou si le type d’outil change ; les ajustements mineurs ne bougent pas la caméra.

6. **Post-processing SSAO** : activé sur desktop si coût faible ; **désactivé par défaut sur mobile**.

7. **Thumbnail PNG** : **hors MVP** — sprint dédié (galerie, historique, partage, emails).

8. **Atelier** : fournit `modelUrl`, `modelVersionId` et `revealMode` (`first` | `update` | `none`). L’orchestration des animations de révélation appartient au **ProductViewer**, pas à l’Atelier.

9. **Plotly** : reste réservé aux exports admin legacy (`preview.html`, e-mail) — pas pour le web V2.

## Alternatives envisagées

| Alternative | Verdict |
|-------------|---------|
| Continuer STL + `meshStandardMaterial` R3F | ❌ Plafond qualité atteint, ROI négatif |
| Convertir STL → GLB côté client | ❌ Géométrie non préparée, parse lourd, logique métier au mauvais endroit |
| GLB seul (sans dual asset STL) | ❌ Incompatible fabrication / commande immutable |
| PNG serveur comme hero Atelier | ❌ Pas interactif ; complément post-MVP uniquement |
| Lib tierce (model-viewer, Sketchfab embed) | ❌ Perte de contrôle UX (toolbar, cadrage, révélation) |
| Path tracing temps réel | ❌ Trop lourd pour orbit fluide — report V3 |

## Pourquoi cette décision a été retenue

- **Qualité** : GLB + normales lissées côté worker + Environment HDR côté viewer = saut qualité réaliste vs tweaks shader sur STL.
- **Architecture** : aligne l’implémentation avec ADR-007 (Assets), le découplage worker/web et la règle « STL = vérité fabrication ».
- **Performance web** : GLB plus léger et plus rapide à parser que STL équivalent.
- **Évolutivité** : « Preview Asset » accueille thumbnails et métadonnées sans renommer le concept.
- **MVP pragmatique** : le ProductViewer existant (`modelUrl`) change peu ; l’effort principal est côté worker + swap loader.

## Conséquences positives

- Fin des micro-ajustements shader sans gain produit.
- Séparation claire fabrication / présentation.
- Spec produit et critères d’acceptation testables ([PREVIEW_ASSET_SPEC.md](../PREVIEW_ASSET_SPEC.md)).
- Révélation et recadrage intelligents encapsulés dans le viewer — Atelier reste simple.

## Inconvénients assumés

- **Double asset** par génération : sync et versionning à maintenir (même job id).
- **Parité visuelle** : en MVP le mesh preview est **non simplifié** — parité stricte avec le mesh recentré ; la decimation (~8000 faces) reste une option post-MVP si elle respecte les parois fines.
- **Contradiction doc** : remplace la ligne « Pas de glTF en V1 » de `ARCHITECTURE.md` — assumée explicitement ici.
- **SSAO desktop-only** : léger écart visuel mobile/desktop — acceptable pour perf.

## Peut-on revenir dessus plus tard ? (Oui / Non)

**Oui**, partiellement :

- Le STL fabrication ne change pas — seul le format preview web est réversible.
- En cas d’échec GLB, fallback temporaire STL côté viewer reste techniquement possible (non prévu MVP).
- Draco, meshopt, thumbnails, decimation preview opt-in, matériaux multi-zones sont des extensions, pas des remplacements.

**Non** pour le principe dual asset : la commande doit toujours référencer un mesh fabrication immutable, jamais un asset preview.

---

## Documents liés

| Document | Contenu |
|----------|---------|
| [PREVIEW_ASSET_SPEC.md](../PREVIEW_ASSET_SPEC.md) | Spec produit détaillée |
| [ARCHITECTURE.md](../ARCHITECTURE.md) | Synthèse architecture (section Preview 3D mise à jour) |
| ADR-007 | Assets générés |
| ADR-009 | Cacher la complexité technique (langage UI) |
