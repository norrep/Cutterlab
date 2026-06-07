# Cutterlab

Configurateur local d'emporte-pièces et tampons céramiques pour impression FDM (Bambu Studio).

Prototype sans compte, sans paiement en ligne — chaque génération est sauvegardée localement dans `data/orders/`.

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

1. **Importer** un fichier SVG ou une image PNG/JPG
2. **Préparer** le motif (recadrage + contour pour les images)
3. **Choisir** emporte-pièce ou tampon
4. **Régler** largeur, profondeur, solidité…
5. **Créer mon outil** — génère le STL et enregistre la commande
6. **Commander cet outil** — formulaire prénom + e-mail (sans paiement)

## Structure du projet

```
app.py              Interface Streamlit
config.py           Constantes et chemins
presets.py          Presets conviviaux (profondeur, solidité…)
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
