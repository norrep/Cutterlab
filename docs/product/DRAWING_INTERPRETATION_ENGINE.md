# Drawing Interpretation Engine — Audit & plan d’évolution

**Type :** architecture moteur / réflexion produit  
**Date :** juillet 2026  
**Statut :** proposition technique — **aucune refonte codée dans ce sprint**  
**Décision d'architecture :** [ADR-021 — Drawing Interpretation Engine](../adr/021-drawing-interpretation-engine.md)  
**Public :** produit, moteur Python, Atelier web  
**Contexte :** WORKSHOP_EDITOR_MODEL, ADR-019 (Living Workshop), ADR-020 (ToolDesign)

---

## Hiérarchie documentaire

| Document | Rôle |
|----------|------|
| **[ADR-021](../adr/021-drawing-interpretation-engine.md)** | Décision d'architecture — vision, philosophie, principes produit |
| **[ADR-025](../adr/025-inner-contour-default-policy.md)** | Contours intérieurs — inactifs par défaut (cutter MVP) |
| **[INNER_CONTOUR_POLICY.md](./INNER_CONTOUR_POLICY.md)** | Spécification produit + architecture — innerContours, UX, moteur |
| **Ce document** | Spécification technique — algorithmes, heuristiques, migration, implémentation |

L'ADR pose le *pourquoi* et le *quoi* ; ce document pose le *comment*.

---

## Résumé exécutif

Aujourd’hui, Cutterlab **vectorise** une image ou un SVG et en déduit un contour utilisable dans ~90 % des cas simples (trait noir, fond clair, forme fermée, un seul dessin). Le moteur ne **interprète** pas encore le dessin au sens produit : il ne distingue pas plusieurs candidats, ne classe pas les détails internes, ne raisonne pas selon le type d’outil, et n’expose pas de confiance structurée.

**Objectif :** passer de

```
image → contour
```

à

```
image → interprétation du dessin → contour adapté à l’outil choisi
```

Ce document audite l’existant, propose un modèle intermédiaire `DrawingInterpretation`, et décrit une architecture en phases sans imposer une refonte immédiate.

---

## 1 — État des lieux (audit code juillet 2026)

### 1.1 Pipeline actuel

```
Upload (PNG/JPG/SVG)
    ↓
validate_uploaded_file
    ↓
┌─────────────────────┬──────────────────────┐
│ RASTER              │ SVG                  │
│ load + resize 2400  │ load_all_closed_paths│
│ crop (auto/manual)  │ (paths ouverts ignorés)│
│ binarize + CCOMP    │ scale 80 mm fixe     │
│ extract polygons    │                      │
└──────────┬──────────┴──────────┬───────────┘
           ↓                     ↓
    prepare_polygons_for_product(..., "cutter", smooth)
           ↓
    motif.svg  (source fabrication — remplissage noir)
           ↓
    ┌──────┴──────┐
    │ N1 contour  │  _polygons_for_contour_display + contour_fidelity
    │ N3 preview  │  generate_cutter → GLB
    └─────────────┘
```

**Fichiers clés :**

| Fichier | Rôle |
|---------|------|
| `image_vectorizer.py` | Binarisation, crop, extraction polygones, smooth, export SVG |
| `svg_utils.py` | Parse paths **fermés** uniquement, trous par containment |
| `core/workshop_import_service.py` | Import Atelier, N1/N3, settings cleaning |
| `cutter_engine.py` | Fidélité contour (inside/center/outside), mesh cutter |

### 1.2 Ce qui fonctionne bien

| Capacité | Mécanisme |
|----------|-----------|
| Auto-crop photo | Chaîne `detect_crop_box_with_fallback` (feuille, trait coloré, contraste, score centralité) |
| Auto-binarisation | Grille de paramètres (invert × denoise × CLAHE) + score interne |
| Forme fermée épaisse | CCOMP + annulus → centerline cutter via `_polygon_to_centerline` |
| Trous / îlots | `RETR_CCOMP`, `_filter_tiny_holes`, islands dans `generate_cutter` |
| Reprocess rapide | Fast path si seule `contour_fidelity` change |
| Atelier correction | Sliders denoise/smooth/crop + fidélité |

### 1.3 Lacunes structurelles

| Gap | Constat code |
|-----|--------------|
| **Un seul « gagnant » implicite** | Tous les polygones exportés, mais Hero/UI = `polygons[0]` seulement |
| **Pas de candidats utilisateur** | Scores internes (`_score_crop_detection`, `_score_vectorization_binary`) jamais exposés |
| **Pas de warnings produit** | `WorkshopImportResult.warnings` existe mais reste vide côté workshop |
| **Grille / papier ligné** | Aucune détection ; pénalité indirecte (trop de composants) insuffisante |
| **Traits fins / ouverts** | Raster = régions remplies ; SVG = `isclosed()` obligatoire ; pas de skeleton |
| **toolType stamp** | UI « tampon » ; backend rejette `product_type != "cutter"` |
| **Interprétation sémantique** | Aucune couche outline / internalLines / decoration |
| **Contours intérieurs** | Tout path séparé devient îlot moteur — **non conforme** à [ADR-025 / INNER_CONTOUR_POLICY](../adr/025-inner-contour-default-policy.md) (cible : inactifs par défaut) |
| **Crop** | Une seule bbox ; pas de candidats multiples ni confiance API |

> **Décision produit juillet 2026 :** les contours intérieurs sont **conservés** mais **désactivés par défaut** pour le cutter MVP. Voir [INNER_CONTOUR_POLICY.md](./INNER_CONTOUR_POLICY.md).

### 1.4 Hypothèse de maturité

| Niveau | Description | Couverture estimée |
|--------|-------------|-------------------|
| **L0 — Vectorisation** | Binariser → polygones → SVG | ~90 % cas simples |
| **L1 — Sélection** | Candidats + score + auto-pick | Cible sprint moteur 1 |
| **L2 — Interprétation** | Classification géométrique + toolType | Cible sprint moteur 2 |
| **L3 — Product Intelligence** | Warnings, suggestions, correction guidée | Cible sprint moteur 3 |

**Nous sommes en L0.** L’Atelier masque une partie des échecs via correction manuelle (crop, sliders), ce qui ne scale pas sur les cas réels listés ci-dessous.

---

## 2 — Modèle cible : `DrawingInterpretation`

### 2.1 Contrat TypeScript (référence produit)

```ts
interface DrawingInterpretation {
  sourceType: "raster" | "svg";
  sourceMeta: {
    widthPx?: number;
    heightPx?: number;
    estimatedDpi?: number;
    svgShapeCount?: number;
  };
  crop?: {
    bounds: Bounds;           // zone analysée (px ou normalisée)
    method: string;           // "paper_sheet" | "ink_cluster" | "manual" | "full_frame"
    confidence: number;       // 0–1
  };
  candidates: DrawingCandidate[];
  selectedCandidateId: string;
  confidence: number;         // confiance globale de la sélection
  warnings: DrawingWarning[];
  /** Réglages moteur recommandés (pre-fill Atelier) */
  suggestedCleaning?: Partial<WorkshopCleaningSettings>;
}

interface DrawingCandidate {
  id: string;
  label?: string;             // "Dessin principal", "Forme en haut à droite"
  bounds: Bounds;
  score: number;                // ranking interne normalisé
  scoreBreakdown?: {
    size: number;
    centrality: number;
    closure: number;
    contrast: number;
    simplicity: number;
  };
  /** Géométrie interprétée — pas encore fabriquée */
  mainContour?: Path2DLike;     // contour extérieur fermé (prioritaire cutter)
  islands: Path2DLike[];        // composants séparés même niveau
  holes: Path2DLike[];          // trous dans mainContour
  internalLines: Path2DLike[];  // traits internes (yeux, nervures…)
  filledRegions: Path2DLike[];  // surfaces pleines (tampon relief)
  openPaths: Path2DLike[];      // tracés non fermés
  decoration: Path2DLike[];     // hachures, ombres probables
  ignoredNoise: Path2DLike[];   // composants rejetés
  metrics?: {
    estimatedStrokeWidthMm?: number;
    closureGapMm?: number;
    isClosed: boolean;
    areaMm2: number;
    holeCount: number;
    islandCount: number;
  };
}

interface DrawingWarning {
  code:
    | "multiple_candidates"
    | "open_contour"
    | "thin_line"
    | "grid_detected"
    | "low_contrast"
    | "too_many_details"
    | "small_islands"
    | "svg_stroke_not_expanded"
    | "crop_uncertain"
    | "detail_too_fine_for_tool";
  severity: "info" | "warning" | "blocking";
  message: string;
  candidateId?: string;
  remediation?: "manual_crop" | "increase_smooth" | "close_gap" | "select_candidate" | "switch_tool";
}
```

### 2.2 Équivalent Python (persisté session)

```python
@dataclass
class DrawingInterpretation:
    source_type: Literal["raster", "svg"]
    candidates: list[DrawingCandidate]
    selected_candidate_id: str
    confidence: float
    warnings: list[DrawingWarning]
    crop: CropInterpretation | None = None
    suggested_cleaning: dict[str, Any] | None = None

# Artefact session (nouveau, à côté de motif.svg)
# interpretation.json — versionné, schemaVersion
```

**Invariant :** `motif.svg` reste la **sortie fabrication** dérivée de l’interprétation + toolType + dimensions — pas le document source.

### 2.3 Relation avec Tool Design (ADR-020)

| Couche | Contenu |
|--------|---------|
| **Source** | Fichier original (`source/original.*`) |
| **Interpretation** | `interpretation.json` — compréhension du dessin |
| **Motif** | `motif.svg` — géométrie normalisée pour la fab |
| **Presentation** | `contour-detected.svg`, Hero points, GLB |

L’utilisateur corrige l’**interprétation** (choix candidat, fermeture gap, inclusion îlots) ; le moteur régénère motif + preview.

---

## 3 — Stratégies par cas réel

### 3.1 Plusieurs dessins sur une photo

**Problème actuel :** le crop fusionne un cluster central ; `extract_all_drawing_polygons_from_binary` retourne tout, mais l’UI ne montre que le plus grand polygone.

**Stratégie proposée :**

```
Phase A — Détection
  1. Binariser (même pipeline qu’aujourd’hui)
  2. CCOMP → liste composants significatifs (area > min_area adaptatif)
  3. Cluster spatial (DBSCAN ou merge bbox proximité) → N groupes
  4. Chaque groupe → un DrawingCandidate avec score

Phase B — Scoring candidat
  score = w1·log(area) + w2·centrality + w3·contrast + w4·closure
        - w5·corner_penalty - w6·shadow_penalty (forme très diffuse)

Phase C — Décision
  if top.score > 0.75 && (top.score - second.score) > 0.25:
      auto-pick top
  elif count(candidates with score > 0.45) == 1:
      auto-pick
  else:
      warning multiple_candidates (severity: warning)
      UI: vignettes candidats sur photo source (comme sélection OCR)
```

**Rejeter gribouillis / ombre :**

- Composants area < 1 % du max → `ignoredNoise`
- Composants eccentricity extrême + faible solidité → pénalité
- Ombre : gradient doux, faible contraste local → `decoration` ou ignoré

**Réponse aux questions produit :**

| Question | Réponse |
|----------|---------|
| Auto plus grande ? | Oui **si** confiance forte ; sinon non |
| Choix utilisateur ? | Oui dès que ≥ 2 candidats crédibles (score > 0.45) |
| Plusieurs `DrawingCandidates` ? | **Oui**, toujours en interne ; un seul `selected` |

---

### 3.2 Papier quadrillé / ligné / texture

**Problème actuel :** aucune détection ; les lignes peuvent devenir des milliers de micro-composants ou des traits parasites dans le motif.

**Méthodes proposées (pipeline additive, ordre recommandé) :**

| Étape | Technique | Objectif |
|-------|-----------|----------|
| **G1 — Détection grille** | FFT 2D ou Hough sur lignes horizontales/verticales régulières | `grid_detected` warning |
| **G2 — Suppression orientée** | Morph opening avec SE long fin (horizontal + vertical) | Enlever lignes papier avant CCOMP |
| **G3 — Filtrage périodique** | Autocorrélation espacement régulier | Confirmer grille vs traits dessin |
| **G4 — Ranking épaisseur** | Distance transform max par composant | Garder traits plus épais que la grille |
| **G5 — Mode utilisateur** | Toggle « Papier quadrillé » (pre-fill si G1 confiant) | Évite faux négatifs |

**Seuil adaptatif :** après suppression grille, ré-appliquer Otsu local (tile) pour traits faibles restants.

**Produit :** warning `grid_detected` (info) + suggestion d’activer le filtre ; si détails grille dans motif final → `too_many_details` (warning).

---

### 3.3 Dessin en plusieurs parties

**Problème actuel :** islands supportés en fabrication cutter ; pas de politique fusion / rejet ; Hero ignore les îlots.

**Logique proposée :**

```
Pour chaque composant connecté C:
  classify(C) → { mainCandidatePart | island | hole | internalDetail | noise }

Règles fusion (cutter):
  - Containment > 85% → hole (si dans main) ou island (si externe)
  - Distance gap < k · strokeWidth → fusionner en mainContour (Morph buffer)
  - Island area < min_island_mm² → ignoredNoise ou warning small_islands

Règles fusion (tampon plein):
  - Islands proches → union filledRegions
  - internalDetails → relief si width > min_relief_mm

Règles (tampon contour):
  - Conserver internalLines séparés
  - openPaths acceptés si longueur > min et width > min
```

**Fabricabilité :** après interprétation, passe `ManufacturabilityValidator(toolType)` :

- Cutter : mainContour fermé obligatoire ; islands optionnels ; internalLines ignorés par défaut
- Tampon plein : au moins une filledRegion ; pas de trait plus fin que `min_relief`
- Tampon contour : pas de surface min ; warning si tout est openPaths

---

### 3.4 Ligne très fine

**Problème actuel :** morphologie agressive + `min_area_px` efface les traits ; pas d’estimation stroke width en entrée.

**Proposition :**

| Brique | Description |
|--------|-------------|
| **Stroke width estimation** | Distance transform sur binarisé : median radius le long du squelette |
| **Mode trait fin auto** | Si median < 2 px → réduire denoise, SE morpho min, `min_area` ÷ 2 |
| **Skeleton + closing** | `thin` → skeletonize → `buffer(ε)` pour fermer gaps < ε |
| **Adaptive denoise** | Kernel ∝ estimatedStrokeWidth, plafonné |
| **Warning** | `thin_line` si width < seuil fab (ex. 0.3 mm @ target width) |

**Product Intelligence :** message non bloquant « Votre trait est très fin — le rendu peut perdre des détails » + suggestion smooth=0, denoise=0.

---

### 3.5 Dessin non fermé

**Critique pour cutter ; plus souple pour tampon contour.**

**Détection :**

```python
gap_mm = length(open_boundary)  # ou distance entre extrémités après skeleton
is_closed = gap_mm < closure_tolerance_mm(stroke_width)
```

**Politique par toolType :**

| toolType | Gap faible (< 0.5× stroke) | Gap moyen | Gap large |
|----------|------------------------------|-----------|-----------|
| **cutter** | Auto-close (arc/segment) | Warning + propose close | **blocking** open_contour |
| **stamp_full** | Auto-close pour filled region | Warning | blocking si pas de surface |
| **stamp_outline** | Accept openPaths | Info | Warning seulement |

**Fermeture auto :** convex hull **non** par défaut (trahit le dessin) ; préférer :

1. Segment direct si gap < seuil
2. Arc circulaire tangent si corners détectés
3. Sinon → UI « fermer le trait » (snap extrémités)

---

### 3.6 Détails à l’intérieur du contour

**Classification proposée (ordre d’application) :**

```
1. mainContour = plus grand anneau externe fermé
2. holes = anneaux intérieurs directement contenus (CCOMP existant)
3. internalLines = composants connectés DANS bbox main, NON contenus comme hole,
                  area < α · main.area, elongation élevée
4. filledRegions = composants internes compacts (solidité > S)
5. decoration = hachures parallèles régulières, faible area, pattern répétitif
6. ignoredNoise = reste sous min_area
```

**Application toolType :**

| Classe | Cutter | Tampon plein | Tampon contour |
|--------|--------|--------------|----------------|
| outline (main) | ✓ lame | ✓ silhouette | ✓ ligne |
| holes | ✓ découpe | ✓ creux relief | ✓ ligne |
| internalLines | ✗ ignore ( défaut ) | ✓ relief si large | ✓ conserve |
| filledRegions | ✗ | ✓ | optionnel |
| decoration | ✗ | warning | info |
| ignoredNoise | ✗ | ✗ | ✗ |

**UI Atelier (futur) :** calques togglables « Détails internes » / « Ignorer hachures » — sans re-vectoriser si déjà classé.

---

### 3.7 Upload SVG direct

**Pipeline SVG distinct (ne pas réutiliser le raster) :**

```
SVG bytes
  ↓
parse (lxml / svg.path) — tous les éléments, pas seulement paths fermés
  ↓
normalize transforms (flatten groups, apply matrix)
  ↓
classify elements:
  - path closed + fill → filledRegions candidate
  - path closed + stroke only → expand stroke (offset) → contour
  - path open → openPaths
  - text → outline (convert) ou warning
  ↓
validate manufacturability(toolType)
  ↓
DrawingInterpretation
  ↓
motif.svg (export unifié CDS)
```

**Décisions produit :**

| Question | Réponse |
|----------|---------|
| Respecter exactement le SVG ? | **Oui** pour la géométrie ; simplification contrôlée (tolerance mm) |
| Nettoyer quand même ? | Smooth optionnel ; merge doublons ; fix self-intersections |
| Strokes non expandés ? | **Expand** avec `stroke-width` ; warning `svg_stroke_not_expanded` si absent |
| Informer fiabilité SVG ? | Info permanente : « SVG vectoriel — résultat plus fidèle qu’une photo » |

**Gap actuel :** `iter_closed_svg_paths` ignore paths ouverts, strokes, texte, fill-rule complexe.

---

### 3.8 Recadrage intelligent

**État actuel :** `detect_crop_box_with_fallback` — bon sur cas simples ; une bbox ; pas de confiance API.

**Architecture cible :**

```
RasterCropInterpreter
  ↓
  [PaperDetector] → candidat feuille (4 coins, perspective optionnelle phase 2)
  [InkClusterDetector] → candidat dessin (existant _box_from_ink_mask)
  [ContrastDetector] → candidat haute différence (existant)
  ↓
  CropCandidate[] { bounds, method, confidence, previewThumb }
  ↓
  if best.confidence > 0.8: auto
  elif len > 1 && best.confidence > 0.5: UI picker
  else: full frame + warning crop_uncertain + manual crop suggéré
```

**Cas difficiles :**

| Cas | Approche |
|-----|----------|
| Feuille inclinée | Phase 2 : homographie ; Phase 1 : bbox axis-aligned + warning |
| Ombres / mains | Exclure zones peau (HSV) / très faible contraste bord image |
| Plusieurs dessins | Crop = union du candidat **sélectionné**, pas de la feuille entière |
| Dessin près bord | Padding adaptatif ; warning si marge < 2 % |

**Atelier :** conserver éditeur crop manuel comme **override** toujours disponible.

---

## 4 — Interprétation selon type d’outil

### 4.1 Matrice de sortie

| Sortie interprétation | Cutter | Tampon plein | Tampon contour | Futur (rouleau, pochoir) |
|----------------------|--------|--------------|----------------|--------------------------|
| `mainContour` | **requis** | silhouette | optionnel | profile 2D |
| `holes` | optionnel | creux | lignes | découpes |
| `islands` | optionnel | fusionnés | lignes | ribs |
| `internalLines` | ignorés défaut | relief | **conservés** | texture |
| `filledRegions` | — | **requis** | rare | surface |
| `openPaths` | **rejet** | fermer | **accepté** | variable |

### 4.2 Pipeline de transformation

```
DrawingInterpretation + ToolDesign.toolType + dimensions
    ↓
ToolInterpretationPolicy(toolType)
    ↓
NormalizedMotif (polygones + métadonnées rôle)
    ↓
motif.svg + ManufacturingBundle
```

**Aujourd’hui :** `prepare_polygons_for_product(..., "cutter")` hardcodé ; stamp rejeté API.

**Cible :** policies pluggables alignées ADR-008 ToolEngine Registry.

---

## 5 — Architecture moteur proposée

### 5.1 Modules (Python)

```
core/drawing_interpretation/
  __init__.py
  types.py              # DrawingCandidate, Warning, Interpretation
  raster_pipeline.py    # Orchestrateur photo
  svg_pipeline.py       # Orchestrateur SVG
  crop_interpreter.py   # Multi-candidats crop
  component_classifier.py  # outline / hole / island / line / noise
  stroke_analysis.py    # width, thin mode
  closure_analysis.py   # gaps, auto-close
  grid_suppression.py   # papier quadrillé
  candidate_ranker.py   # scores + auto-pick
  manufacturability.py  # blocking rules par toolType
  motif_builder.py      # Interpretation → motif.svg (remplace partie analyze_*)
```

**Principe :** chaque étape est **pure** (entrée/sortie dataclass), testable, journalisable.

### 5.2 Intégration Living Workshop (ADR-019)

| Niveau | Aujourd’hui | Après interprétation |
|--------|-------------|----------------------|
| **N0 — Import interpret** | import = vectorize + GLB | import = interpret → motif → GLB |
| **N1 — Contour** | re-vectorize ou fast fidelity | re-run interpret (si cleaning change) ou adjust interpretation |
| **N2/N3 — Preview** | inchangé | inchangé |

**Nouveau artefact N0 :** `interpretation.json` retourné dans manifest (`detectedInterpretation`).

**Latence :** classification + candidats ajoutent ~50–200 ms sur raster typique ; acceptable si N1 reste < 500 ms (daemon chaud).

### 5.3 Contrat API (évolution manifest)

```json
{
  "detectedContour": { "...": "existant" },
  "drawingInterpretation": {
    "confidence": 0.82,
    "selectedCandidateId": "cand_0",
    "candidateCount": 2,
    "warnings": [
      { "code": "multiple_candidates", "severity": "warning", "message": "..." }
    ]
  }
}
```

**Atelier :** afficher warnings via Product Intelligence (non bloquant sauf `blocking`).

---

## 6 — UX / Atelier (implications, hors scope code)

| Moment | Comportement |
|--------|--------------|
| Import | Si `multiple_candidates` → écran choix avant Hero |
| Correction | Sliders = re-interpret (pas seulement re-vectorize) |
| Warnings | Bandeau discret + action suggérée (`remediation`) |
| SVG | Badge « Fichier vectoriel » |
| Blocking | Empêcher commande ; proposer correction guidée |

---

## 7 — Plan d’évolution par phases

### Phase 0 — Instrumentation (1–2 sem.) **sans changer le résultat visible**

- [ ] Exposer scores crop/binarize dans logs structurés
- [ ] Peupler `WorkshopImportResult.warnings` (grid heuristique simple, thin line, multi-component)
- [ ] Écrire `interpretation.json` en parallèle du pipeline actuel (shadow mode)
- [ ] Tests golden sur fixtures existants (`test_stabilization`, `test-star`)

**Critère :** parité motif.svg ± tolérance ; warnings cohérents.

### Phase 1 — Candidats & crop (2–3 sem.)

- [ ] `CropCandidate[]` + confiance API
- [ ] Multi-dessins : ranking + auto-pick + UI sélection (Atelier)
- [ ] Hero contour = candidat sélectionné (plus seulement `[0]`)

### Phase 2 — Classification géométrique (3–4 sem.)

- [ ] `component_classifier` : holes / islands / internalLines
- [ ] Stroke width + mode trait fin
- [ ] Closure detection + auto-close cutter
- [ ] Grid suppression v1

### Phase 3 — SVG pipeline (2–3 sem.)

- [ ] Paths ouverts, stroke expand, text outline
- [ ] Warnings SVG spécifiques
- [ ] Parité tests SVG réels utilisateurs

### Phase 4 — ToolType policies (2 sem.)

- [ ] Débloquer stamp workshop
- [ ] `ToolInterpretationPolicy` cutter vs stamp_full vs stamp_outline
- [ ] Manufacturability blocking

### Phase 5 — Product Intelligence (continu)

- [ ] Remediation UX
- [ ] Calques détails internes
- [ ] Perspective crop / feuille inclinée

---

## 8 — Risques & garde-fous

| Risque | Mitigation |
|--------|------------|
| Régression cas simples 90 % | Shadow mode + tests golden ; feature flags |
| Latence Atelier | Interprétation incrémentale ; cache par session |
| Complexité UX | Auto-pick agressif ; choix utilisateur seulement si ambigu |
| Faux positif grille | Toggle manuel ; jamais blocking seul |
| Over-engineering | Phases livrables indépendamment ; L0 reste fallback |

---

## 9 — Métriques de succès

| Métrique | Baseline | Cible |
|----------|----------|-------|
| Taux import OK sans correction manuelle | ~90 % cas labo | ≥ 85 % sur corpus 50 photos réelles |
| Cas multi-dessins résolus (auto ou UI) | ~0 % | ≥ 70 % |
| Grille papier sans artefact motif | faible | ≥ 80 % fixtures quadrillé |
| Traits fins préservés (< 1 mm @ 80 mm) | variable | ≥ 75 % |
| Contours ouverts cutter détectés avant fab | 0 % | 100 % (blocking) |
| Warnings actionnables | 0 | ≥ 3 codes par cas limite |

**Corpus tests :** [benchmark/](../../benchmark/) — CBG M0 (555 fixtures) + **M1** visualizer & scoring.

### Gate CBG — règle de complétion

> **Aucune évolution significative du Drawing Interpretation Engine ne peut être considérée comme terminée tant qu’elle n’a pas été évaluée sur le benchmark.**

Chaque phase se clôt par : run moteur → `results/{engine}/` → `generate_report.py` → Boss passants.

| Sprint benchmark | Livrable |
|------------------|----------|
| **M0** | Corpus + prompts + `expected.json` stub |
| **M1** | Gold standard, `score.json`, visualizer, rapports, `incoming/` |
| **M2** | `run_engine.py`, `geometric_v1`, `interpretation.json` run stub |
| **M3+** | Runner CI + scoring sémantique multi-candidats |

Voir [benchmark/README.md](../../benchmark/README.md), `generator/scoring.yaml`.

---

## 10 — Décisions ouvertes (à trancher produit)

1. **Auto-pick vs choix** — seuils 0.75 / 0.25 proposés : valider ?
2. **Grille** — filtre auto silencieux vs opt-in utilisateur ?
3. **Détails internes cutter** — toujours ignorés par défaut ou opt-in « découper les détails » ?
4. **SVG** — simplification tolerance fixe (mm) vs relative (%) ?
5. **Interprétation éditable** — calques Atelier phase 2 ou 3 ?

---

## 11 — Liens

| Document | Lien |
|----------|------|
| Modèle éditeur | `WORKSHOP_EDITOR_MODEL.md` |
| Pipeline Atelier | ADR-019 |
| ToolDesign entity | ADR-020 |
| Code raster | `image_vectorizer.py` |
| Code workshop | `core/workshop_import_service.py` |
| Tests stabilisation | `tests/test_stabilization.py` |

---

## Annexe A — Mapping code actuel → cible

| Capacité cible | Code existant à réutiliser | À créer |
|----------------|---------------------------|---------|
| Crop candidats | `_box_from_ink_mask`, `_score_crop_detection` | Wrapper multi-candidats + API |
| Binarisation | `preprocess_image_auto` | — |
| Composants | `extract_all_drawing_polygons_from_binary` | Classifier sémantique |
| Stroke width | `_annulus_half_width` | `stroke_analysis` généralisé |
| Centerline cutter | `_polygon_to_centerline` | — |
| SVG closed | `load_all_closed_polygons` | `svg_pipeline` complet |
| Islands fab | `cutter_engine.load_polygons` | Policy par tool |
| Warnings | champ `warnings` vide | Remplir depuis interpret |

---

*Document rédigé après audit code juillet 2026 — ne constitue pas une spec d’implémentation figée.*
