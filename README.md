# Cutterlab

Configurateur local d'emporte-pièces et tampons céramiques pour impression FDM (Bambu Studio).

**Version MVP** — sans compte, sans paiement en ligne. Chaque demande est vérifiée manuellement avant impression. Les fichiers de production sont sauvegardés localement dans `data/orders/` et peuvent être transmis en interne pour traitement.

## Prérequis

- Python 3.10 ou plus récent
- Windows, macOS ou Linux

## Installation

```powershell
cd Cutterlab
python -m venv venv
venv\Scripts\activate        # macOS/Linux : source venv/bin/activate
pip install -r requirements.txt
```

## Lancer l'application

```powershell
streamlit run app.py
```

Ouvrir l'URL affichée (par défaut http://localhost:8501).

## Utilisation

1. **Choisir** un emporte-pièce ou un tampon
2. **Importer** un fichier SVG, PNG ou JPG
3. **Vérifier** le contour détecté (photos et images raster)
4. **Ajuster** les réglages simples : taille, hauteur de découpe ou relief, empreinte (tampon), petits détails
5. **Générer** l'aperçu 3D
6. **Envoyer une demande de commande** — vérifiée manuellement avant impression (prénom + e-mail)

### Limites du MVP

- **Pas de paiement en ligne** — la commande est une demande, traitée manuellement.
- **Téléchargement STL public désactivé** — l'utilisateur ne télécharge pas le fichier depuis l'interface.
- **Production interne** — les fichiers (`model.stl`, `source.svg`, `config.json`, aperçu) sont enregistrés dans `data/orders/` et utilisés en interne pour préparation et impression.

## Structure du projet

```
app.py              Interface Streamlit
config.py           Constantes et chemins
presets.py          Presets conviviaux (profondeur, relief, empreinte…)
order_system.py     Sauvegarde des commandes et estimations
cutter_engine.py    Géométrie emporte-pièces
stamp_engine.py     Géométrie tampons
image_vectorizer.py PNG/JPG → contour SVG
data/orders/        Commandes générées (order_xxxx/)
```

## Fichiers créés par génération

Chaque commande crée un dossier `data/orders/order_AAAAMMJJ_HHMMSS_xxxxxx/` :

| Fichier       | Description                    |
|---------------|--------------------------------|
| `model.stl`   | Modèle 3D prêt pour le slicer  |
| `source.svg`  | Motif source                   |
| `config.json` | Réglages, estimation, statut   |
| `preview.png` | Aperçu 3D (si kaleido installé) |

## CLI (cutter simple)

```powershell
python generate.py
```

Utilise `input.svg` → `output.stl` (sans interface web).

## Tests de stabilisation

```powershell
python tests/test_stabilization.py
```

Vérifie les flows SVG/PNG → emporte-pièce/tampon → STL + dossier commande.

## Dépannage

| Problème | Solution |
|----------|----------|
| `ModuleNotFoundError` | Activer le venv et `pip install -r requirements.txt` |
| Pas de `preview.png` | Vérifier que `kaleido` est installé |
| Vectorisation image échoue | Augmenter le contraste, ajuster le seuil ou inverser noir/blanc |
