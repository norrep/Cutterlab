"""
Package core — logique métier Cutterlab (Phase 2).

Ce package accueillera progressivement la logique extraite de app.py et
order_system.py. Les modules core/ ne doivent jamais importer Streamlit.

Modules prévus :
- pricing : estimation prix et durée d'impression
- order_model : modèles de données commande / client / produit
- validation_service : validations métier indépendantes de l'UI
- generation_service : génération cutter / tampon (point d'entrée unique)
- storage_service : persistance locale, puis Supabase / S3 (futur)

Étape 2.1 : structures vides — la logique reste dans order_system.py et app.py.
Étape 2.2 : pricing.py implémenté (PriceEstimate, estimate_price, format_print_time).
Étape 2.3 : order_model.py — CustomerInfo, ProductConfig, GeneratedFiles, OrderStatus, Order.
Étape 2.4 : validation_service.py — ValidationIssue, ValidationResult, validate_*.
Étape 2.5 : generation_service.py et storage_service.py — contrats (sans branchement app).
"""

from core.pricing import PriceEstimate, estimate_price, format_print_time

__all__ = (
    "PriceEstimate",
    "estimate_price",
    "format_print_time",
)
