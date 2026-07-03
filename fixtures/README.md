# Fixtures de test — rendu & atelier

## SVG de référence

| Fichier | Usage |
|---------|--------|
| [`test-star.svg`](test-star.svg) | **Fixture principale** — étoile 5 branches |
| [`test-star.png`](test-star.png) | Référence visuelle 2D (import utilisateur) |

Tous les previews web (`sample-cutter.glb`) et tests atelier sont générés depuis `test-star.svg`.

## Régénérer le Preview Asset

```bash
python scripts/generate_preview_sample.py
# ou explicitement :
python scripts/generate_preview_sample.py fixtures/test-star.svg --width 80
```

Sorties : `apps/web/public/preview/sample-cutter.{glb,preview.json,stl}`
