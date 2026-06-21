# Cutterlab

Configurateur local d'emporte-pièces et tampons céramiques pour impression FDM (Bambu Studio).

**MVP Streamlit** — sans compte utilisateur, sans paiement en ligne, sans téléchargement STL public. Le tunnel public est : **import fichier → preview 3D → demande de commande**. Chaque demande est vérifiée manuellement avant impression.

Les fichiers de production restent **internes** : sauvegardés localement dans `data/orders/` pour préparation et impression. L'interface ne propose pas de télécharger le STL.

## Architecture MVP

```
app.py                          Interface Streamlit (session, navigation, UI)
  ├─ core.generation_service.generate_preview      → preview 3D
  └─ core.generation_service.submit_order_request  → demande de commande
        └─ order_system.py / email_notify.py       → génération, persistance, e-mail admin
```

- **`app.py`** gère `st.session_state` (preview, brouillon, confirmation).
- **`core/generation_service.py`** est une façade légère : contrats `PreviewGenerationRequest` / `OrderRequest`, résultats structurés sans dépendance Streamlit.
- **`order_system.py`** conserve la logique existante de génération et de sauvegarde des commandes.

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
5. **Générer** l'aperçu 3D (via `core.generation_service.generate_preview`)
6. **Envoyer une demande de commande** — prénom + e-mail (via `core.generation_service.submit_order_request`)

### Limites du MVP

- **Pas de compte utilisateur** — pas de connexion, inscription ou historique public.
- **Pas de paiement en ligne** — la commande est une demande, traitée manuellement.
- **Pas de téléchargement STL public** — l'utilisateur ne télécharge pas le fichier depuis l'interface.
- **Production interne** — les fichiers (`model.stl`, `source.svg`, `config.json`, aperçu) sont enregistrés dans `data/orders/` et utilisés en interne pour préparation et impression.
- **E-mail optionnel** — la notification admin dépend de la configuration SMTP (voir ci-dessous). Si SMTP n'est pas configuré, la commande peut quand même être **sauvegardée** sans envoi d'e-mail.

## Commandes et données locales

Les commandes sont persistées sous `data/orders/order_AAAAMMJJ_HHMMSS_xxxxxx/`.

**Git :** les dossiers `data/orders/order_*` sont ignorés par `.gitignore` et **ne doivent pas être committés**. Seul `data/orders/.gitkeep` est suivi pour conserver la structure du dossier.

### Notification e-mail (SMTP)

L'e-mail de notification à l'équipe dépend de la configuration SMTP :

- **Streamlit Cloud / local :** copier `.streamlit/secrets.toml.example` vers `.streamlit/secrets.toml` et renseigner la section `[smtp]`.
- **Variables d'environnement :** `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `SMTP_SENDER`, `SMTP_RECIPIENT`.

Sans configuration SMTP valide, `submit_order_request` enregistre la commande et retourne un succès avec `email_sent=False` ; l'interface affiche le message de confirmation habituel avec une mention de recontact manuel.

## Structure du projet

```
app.py                      Interface Streamlit
config.py                   Constantes, feature flags MVP et chemins
core/
  generation_service.py     Façade preview + commande (generate_preview, submit_order_request)
  validation_service.py     Validations métier (upload, type produit, largeur)
presets.py                  Presets conviviaux (profondeur, relief, empreinte…)
order_system.py             Génération, sauvegarde des commandes et estimations
email_notify.py             Notification e-mail admin (SMTP)
cutter_engine.py            Géométrie emporte-pièces
stamp_engine.py             Géométrie tampons
image_vectorizer.py         PNG/JPG → contour SVG
data/orders/                Commandes générées (order_xxxx/, ignorées par Git)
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

## Tests

```powershell
python scripts/check_core_no_streamlit.py
python -m pytest tests/test_core_smoke.py tests/test_ux_smoke.py tests/test_internal_production_smoke.py -q
python tests/test_stabilization.py
```

Vérifie l'absence de Streamlit dans `core/`, les smoke tests MVP et les flows SVG/PNG → emporte-pièce/tampon → STL + dossier commande.

## Dépannage

| Problème | Solution |
|----------|----------|
| `ModuleNotFoundError` | Activer le venv et `pip install -r requirements.txt` |
| Pas de `preview.png` | Vérifier que `kaleido` est installé |
| Vectorisation image échoue | Augmenter le contraste, ajuster le seuil ou inverser noir/blanc |
| Commande sans e-mail reçu | Vérifier la config SMTP ; la commande reste dans `data/orders/` |
