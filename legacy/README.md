# Legacy — Streamlit prototype

Le prototype Streamlit (`app.py`, `ui_theme.py`) reste **à la racine du repository** pour Sprint 1 afin de ne pas casser les imports existants.

## Lancement

```powershell
streamlit run app.py
```

## Migration future

Déplacement prévu vers `legacy/streamlit/` avec shims d'import — action post-Sprint 1, documentée dans ROADMAP.

## Règle

Ne pas développer de nouvelles features publiques dans Streamlit. Toute UX V2 vit dans `apps/web`.
