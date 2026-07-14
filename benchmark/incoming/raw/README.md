# raw — dépôt rapide d'images

Déposez ici vos fichiers **sans créer de fixture à la main**.

## Formats acceptés

`.png` · `.jpg` · `.jpeg` · `.webp` · `.svg`

## Ingestion

```bash
python benchmark/scripts/ingest_images.py --source benchmark/incoming/raw --family real_world
```

Avec moteur + rapport :

```bash
python benchmark/scripts/ingest_images.py --source benchmark/incoming/raw --family real_world --run-engine engine_v0 --report
```

## Résultat

Chaque image devient une fixture dans `fixtures/real_world/{id}/` avec :

- `source.png` ou `source.svg`
- `original.ext` (raster — copie du fichier d'origine)
- `meta.json`, `expected.json`, `prompt.md`, `notes.md`

Le manifest `benchmark.json` est mis à jour automatiquement.

## Doublons

Même nom de fichier → suffixe `_002`, `_003`…  
Pour écraser : `--overwrite` (désactivé par défaut).

## Exemple

```
raw/
  dessin_001.jpg
  feuille_test.png
  logo.svg
```

→ 3 fixtures en une commande.
