# incoming — cas utilisateurs avant annotation

## Ingestion rapide (Sprint M3)

Déposez des images dans **`raw/`** puis :

```bash
python benchmark/scripts/ingest_images.py --source benchmark/incoming/raw --family real_world
```

Voir [raw/README.md](./raw/README.md) — **~1 minute pour 50 images**.

---

Ce dossier reçoit aussi les **cas détaillés** remontés depuis l'Atelier — workflow manuel ci-dessous.

---

## Quand utiliser `incoming/` ?

- Un utilisateur n'obtient pas un outil exploitable sans corrections lourdes
- Un bug moteur est reproduit sur un dessin réel
- Un cas n'existe pas dans `fixtures/synthetic/` ni `real_world/`

---

## Structure d'un cas entrant (manuel)

```
incoming/
  2026-07-06_grid_leaf_clem/
    source.png              # ou source.svg — obligatoire
    notes.md                # contexte libre
    bug.md                  # comportement observé vs attendu
    context.json            # optionnel — outil, dimensions, session
```

### `notes.md` — exemple

```markdown
# Grid paper oak leaf

- Utilisateur : bêta interne
- Outil visé : cutter 80 mm
- Problème : quadrillage absorbé dans le contour
```

### `bug.md` — exemple

```markdown
## Observé
Motif SVG contient les lignes bleues du papier.

## Attendu
Quadrillage ignoré ; seule la feuille de chêne découpée.
```

### `context.json` — exemple

```json
{
  "toolType": "cutter",
  "widthMm": 80,
  "reportedAt": "2026-07-06",
  "severity": "blocking"
}
```

---

## Promouvoir un cas vers le benchmark

1. **Valider** le cas (reproductible, intéressant pour le moteur)
2. **Ingestion batch** : déposer dans `raw/` + `ingest_images.py`  
   **ou** copier manuellement vers `fixtures/real_world/{id}/`
3. **Annoter** :
   - tracer `ground_truth.svg`
   - compléter `expected.json` (`annotationStatus`: `partial` puis `gold`)
4. **Vérifier** :

```bash
python benchmark/scripts/view_benchmark.py --path fixtures/real_world/...
python benchmark/scripts/generate_report.py --engine engine_v0
```

---

## Règle

Les cas `incoming/` ne comptent **pas** dans le gate release tant qu'ils ne sont pas promus et évalués.

Une évolution DIE significative reste soumise au **CBG complet** (`benchmark.json` + Boss).
