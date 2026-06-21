# API Ready Notes

## API-ready aujourd'hui
- PreviewGenerationResult.to_api_dict()
- OrderRequestResult.to_api_dict()
- Modèles order_model sérialisables si ajoutés
- storage_service indépendant de Streamlit
- validation_service indépendant de Streamlit
- pricing indépendant de Streamlit

## Encore Streamlit-compatible seulement
- legacy_summary
- preview_figure
- mesh
- rendu 3D interactif actuel
- session_state dans app.py

## À ne pas exposer dans une API
- legacy_summary
- mesh
- preview_figure
- info brut
- stl_bytes en réponse JSON directe
- données SMTP
- chemins locaux internes si API publique

## Futur endpoint possible, non implémenté
- POST /preview
- POST /orders
- GET /orders/{id}
- GET /orders/{id}/files

## Décisions
- Pas de FastAPI pour l'instant.
- Pas de Supabase pour l'instant.
- Pas de Stripe pour l'instant.
- Le MVP reste Streamlit.
