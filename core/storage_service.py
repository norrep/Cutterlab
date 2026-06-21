"""
Abstraction de stockage — local aujourd'hui, cloud demain.

Contrats métier pour persister et lister les commandes sans dépendance UI.
L'implémentation active reste dans order_system.py — ne pas importer depuis
app.py pour l'instant.

Étape 2.5 : contrats PersistDraftRequest, OrderBundle, OrderListItem, etc.
Étape 2.6 : helpers locaux StoredFile, save_bytes_to_path, read_bytes, file_exists.
TODO (Phase 2+) : déplacer persist_draft_order, list_orders, save_order_bundle.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from core.order_model import CustomerInfo, GeneratedFiles, OrderStatus
from core.pricing import PriceEstimate

_NOT_IMPLEMENTED = (
    "Non implémenté — utiliser order_system.persist_draft_order / list_orders / "
    "load_order_config jusqu'à migration explicite."
)


@dataclass
class StoredFile:
    """Métadonnées d'un fichier persisté (local ou futur cloud)."""

    name: str
    path: str | None = None
    content_type: str | None = None
    size_bytes: int | None = None


@dataclass
class StoredOrderFiles:
    """Ensemble de fichiers associés à une commande."""

    order_id: str
    files: list[StoredFile]


def save_bytes_to_path(path: Path, data: bytes) -> StoredFile:
    """Écrit des bytes sur disque et retourne les métadonnées du fichier."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return StoredFile(
        name=path.name,
        path=str(path),
        size_bytes=len(data),
    )


def read_bytes(path: Path) -> bytes:
    """Lit et retourne le contenu binaire d'un fichier."""
    return path.read_bytes()


def file_exists(path: Path) -> bool:
    """Indique si le chemin pointe vers un fichier existant."""
    return path.exists() and path.is_file()


@dataclass
class OrderBundle:
    """Artefacts et métadonnées d'une commande prêts à écrire sur disque."""

    order_id: str
    files: GeneratedFiles
    config: dict[str, Any] = field(default_factory=dict)


@dataclass
class PersistDraftRequest:
    """Demande d'enregistrement ou mise à jour d'un brouillon projet."""

    order_id: str | None
    product_type: str
    source_type: str
    file_name: str
    fine_details: bool
    tool_settings: dict[str, Any]
    bundle: OrderBundle
    existing_storage_path: str | None = None


@dataclass
class PersistDraftResult:
    """Chemin du dossier commande après persistance."""

    order_id: str
    storage_path: str


@dataclass
class OrderListItem:
    """Entrée légère pour l'historique — indépendante de pathlib.Path."""

    order_id: str
    created_at: str
    product_type: str
    product_label: str
    file_name: str
    width_mm: float
    status: str
    watertight: bool
    storage_path: str
    preview_png_path: str | None = None


@dataclass
class UpdateCustomerRequest:
    """Mise à jour client sur une commande existante."""

    storage_path: str
    customer: CustomerInfo
    status: OrderStatus = OrderStatus.REQUEST_SENT


def save_order_bundle(bundle: OrderBundle) -> PersistDraftResult:
    """
    Crée un dossier order_xxxx/ avec model.stl, source.svg, config.json, preview.png.

    Implémentation future : local data/orders/, puis backend cloud.
    """
    raise NotImplementedError(_NOT_IMPLEMENTED)


def persist_draft_order(request: PersistDraftRequest) -> PersistDraftResult:
    """
    Enregistre ou met à jour un brouillon — alimente « Mes projets » hors MVP.
    """
    raise NotImplementedError(_NOT_IMPLEMENTED)


def load_order_config(storage_path: str) -> dict[str, Any] | None:
    """Charge config.json d'un dossier commande. Retourne None si absent."""
    raise NotImplementedError(_NOT_IMPLEMENTED)


def list_orders(*, limit: int = 20) -> list[OrderListItem]:
    """Liste les commandes du plus récent au plus ancien."""
    raise NotImplementedError(_NOT_IMPLEMENTED)


def update_order_customer(request: UpdateCustomerRequest) -> dict[str, Any]:
    """Met à jour config.json avec les coordonnées client et le statut."""
    raise NotImplementedError(_NOT_IMPLEMENTED)


__all__ = (
    "StoredFile",
    "StoredOrderFiles",
    "save_bytes_to_path",
    "read_bytes",
    "file_exists",
)
