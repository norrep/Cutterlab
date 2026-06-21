"""
Modèles de données commande, client et produit.

Contrat stable pour une future API et un stockage normalisé, indépendant de
Streamlit. Les modèles actifs de l'app (GenerationSummary, OrderHistoryItem,
SavedOrder) restent dans order_system.py jusqu'à migration progressive.

Étape 2.3 : dataclasses métier de base.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class OrderStatus(str, Enum):
    """Cycle de vie d'une commande."""

    DRAFT = "draft"
    REQUEST_SENT = "request_sent"
    REVIEWED = "reviewed"
    PAID = "paid"
    IN_PRODUCTION = "in_production"
    SHIPPED = "shipped"
    CANCELLED = "cancelled"


@dataclass
class CustomerInfo:
    """Coordonnées et message du client."""

    name: str = ""
    email: str = ""
    message: str = ""


@dataclass
class ProductConfig:
    """Paramètres produit saisis ou dérivés de la session."""

    product_type: str
    width_mm: float
    height_mm: float | None = None
    depth_label: str | None = None
    relief_label: str | None = None
    stamp_mode: str | None = None
    fine_details: bool = False


@dataclass
class GeneratedFiles:
    """Artefacts produits par la génération (mémoire ou disque)."""

    stl_bytes: bytes | None = None
    source_svg_bytes: bytes | None = None
    preview_png_bytes: bytes | None = None
    config_json: dict | None = field(default=None)


@dataclass
class Order:
    """Commande métier complète — sans dépendance UI ni moteur 3D."""

    order_id: str
    customer: CustomerInfo
    product: ProductConfig
    status: OrderStatus
    created_at: str
    price_eur: float | None = None
    print_minutes: int | None = None


__all__ = (
    "CustomerInfo",
    "GeneratedFiles",
    "Order",
    "OrderStatus",
    "ProductConfig",
)
