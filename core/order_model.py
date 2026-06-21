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
from typing import Any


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

    def to_dict(self) -> dict[str, str]:
        return {
            "name": self.name,
            "email": self.email,
            "message": self.message,
        }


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

    def to_dict(self) -> dict[str, Any]:
        return {
            "product_type": self.product_type,
            "width_mm": self.width_mm,
            "height_mm": self.height_mm,
            "depth_label": self.depth_label,
            "relief_label": self.relief_label,
            "stamp_mode": self.stamp_mode,
            "fine_details": self.fine_details,
        }


@dataclass
class GeneratedFiles:
    """Artefacts produits par la génération (mémoire ou disque)."""

    stl_bytes: bytes | None = None
    source_svg_bytes: bytes | None = None
    preview_png_bytes: bytes | None = None
    config_json: dict | None = field(default=None)

    def to_dict(self) -> dict[str, Any]:
        return {
            "has_stl": self.stl_bytes is not None,
            "has_source_svg": self.source_svg_bytes is not None,
            "has_preview_png": self.preview_png_bytes is not None,
            "config_json": dict(self.config_json) if self.config_json else None,
        }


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

    def to_dict(self) -> dict[str, Any]:
        return {
            "order_id": self.order_id,
            "customer": self.customer.to_dict(),
            "product": self.product.to_dict(),
            "status": self.status.value,
            "created_at": self.created_at,
            "price_eur": self.price_eur,
            "print_minutes": self.print_minutes,
        }


__all__ = (
    "CustomerInfo",
    "GeneratedFiles",
    "Order",
    "OrderStatus",
    "ProductConfig",
)
