"""
Abstraction de stockage — local aujourd'hui, cloud demain.

Rôle futur :
- Persister les dossiers commande (model.stl, source.svg, config.json, preview.png).
- Lister l'historique (Mes projets).
- Remplacer progressivement data/orders/ local par Supabase / S3 (hors MVP).

Étape 2.1 : squelette uniquement — voir order_system.py pour persist_draft_order,
list_orders, save_order_bundle, etc.

TODO (Phase 2+) : déplacer persist_draft_order, list_orders, load_order_config,
save_order_bundle, update_order_customer depuis order_system.py.
"""

from __future__ import annotations

# TODO: persist_draft_order(...)
# TODO: list_orders(limit)
# TODO: load_order_config(order_dir)
# TODO: save_order_bundle(...)
# TODO: update_order_customer(order_dir, prenom, email)
