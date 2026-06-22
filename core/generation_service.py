"""
Point d'entrée unique pour la génération cutter / tampon.

Contrats métier pour une future migration depuis order_system.py.
L'implémentation active reste dans order_system.generate_preview_tool et
order_system.create_tool_order — ne pas importer depuis app.py pour l'instant.

Étape 2.5 : contrats GenerationRequest / GenerationResult / generate_product.
Étape 4.2 : PreviewGenerationRequest / PreviewGenerationResult (contrat preview léger).
Étape 4.3 : generate_preview délègue à order_system.generate_preview_tool.
Étape 4.6 : OrderRequest / OrderRequestResult / submit_order_request (stub).
Étape 5.2 : contrat commande léger stabilisé (sans session Streamlit ni objets lourds).
Étape 5.4 : submit_order_request délègue à order_system / email_notify.
Contrats legacy PreviewRequest / PreviewResult conservés pour migration future.
TODO (Phase 2+) : déplacer l'implémentation sans réécrire les moteurs 3D.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from core.pricing import PriceEstimate

_NOT_IMPLEMENTED = (
    "Non implémenté — utiliser order_system.generate_preview_tool / "
    "order_system.create_tool_order jusqu'à migration explicite."
)


@dataclass
class GenerationRequest:
    """Entrée unifiée pour une future génération produit (cutter / tampon)."""

    product_type: str
    source_type: str | None = None
    file_name: str | None = None
    file_bytes: bytes | None = None
    motif_svg_bytes: bytes | None = None
    width_mm: float = 80.0
    depth_label: str | None = None
    relief_label: str | None = None
    stamp_mode: str | None = None
    fine_details: bool = False


@dataclass
class GenerationResult:
    """Résultat structuré d'une génération — succès, artefacts ou erreurs."""

    ok: bool
    product_type: str
    stl_bytes: bytes | None = None
    preview_png_bytes: bytes | None = None
    config: dict | None = None
    price_eur: float | None = None
    print_minutes: int | None = None
    warnings: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)


def generate_product(request: GenerationRequest) -> GenerationResult:
    """
    Point d'entrée unique futur pour la génération cutter / tampon.

    Branchement non implémenté — la logique active reste dans order_system.py.
    """
    return GenerationResult(
        ok=False,
        product_type=request.product_type,
        errors=["generation_service_not_implemented"],
    )


@dataclass
class PreviewGenerationRequest:
    """Entrée preview — champs métier sans dépendance UI ni moteurs 3D."""

    product_type: str
    svg_bytes: bytes
    width_mm: float
    params: Any = None
    depth_label: str | None = None
    relief_label: str | None = None
    stamp_mode: str | None = None
    solidity_label: str | None = None
    handle_size: str | None = None
    fine_details: bool = False
    source_type: str | None = None
    source_name: str | None = None


@dataclass
class PreviewGenerationResult:
    """
    Résultat preview léger — contrat API futur.

    legacy_summary est temporaire : pont Streamlit pendant la transition
    (mesh, preview_figure, info). Ne pas l'utiliser comme contrat API.
    """

    ok: bool
    product_type: str
    width_mm: float | None = None
    height_mm: float | None = None
    price_eur: float | None = None
    print_minutes: int | None = None
    stl_bytes: bytes | None = None
    shape_count: int | None = None
    warnings: list[str] = field(default_factory=list)
    error: str | None = None
    legacy_summary: object | None = None

    def to_api_dict(self) -> dict[str, Any]:
        """Payload JSON-sérialisable — sans legacy_summary ni stl_bytes."""
        return {
            "ok": self.ok,
            "product_type": self.product_type,
            "width_mm": self.width_mm,
            "height_mm": self.height_mm,
            "price_eur": self.price_eur,
            "print_minutes": self.print_minutes,
            "shape_count": self.shape_count,
            "warnings": list(self.warnings),
            "error": self.error,
            "has_stl": self.stl_bytes is not None,
        }


def generate_preview(
    request: PreviewGenerationRequest | PreviewRequest,
) -> PreviewGenerationResult | PreviewResult:
    """
    Génère une preview via order_system — contrat léger + legacy_summary temporaire.

    Accepte encore PreviewRequest (legacy) et lève NotImplementedError.
    """
    if isinstance(request, PreviewRequest):
        raise NotImplementedError(_NOT_IMPLEMENTED)

    try:
        from order_system import generate_preview_tool

        summary = generate_preview_tool(
            product_type=request.product_type,
            svg_bytes=request.svg_bytes,
            params=request.params,
            width_mm=request.width_mm,
            fine_details=request.fine_details,
            source_type=request.source_type or "upload",
            file_name=request.source_name or "motif",
            depth=request.depth_label,
            solidity=request.solidity_label,
            stamp_mode=request.stamp_mode,
            relief=request.relief_label,
            handle_size=request.handle_size,
        )
        return PreviewGenerationResult(
            ok=True,
            product_type=summary.product_type,
            width_mm=summary.width_mm,
            height_mm=summary.height_mm,
            price_eur=summary.price_eur,
            print_minutes=summary.print_minutes,
            stl_bytes=summary.stl_bytes,
            shape_count=summary.shape_count,
            legacy_summary=summary,
        )
    except Exception as error:
        return PreviewGenerationResult(
            ok=False,
            product_type=request.product_type,
            error=str(error),
        )


# ── Demande de commande (Phase 5 — contrat léger) ────────────────────────────


@dataclass
class OrderRequest:
    """
    Demande de commande — entrée façade sans dépendance UI.

    Champs client + contexte preview léger. legacy_summary est temporaire
    (compatibilité Streamlit) ; ne pas l'utiliser comme contrat API futur.
    La session Streamlit reste gérée par app.py.
    """

    preview_result: PreviewGenerationResult | None = None
    legacy_summary: object | None = None
    customer_name: str = ""
    customer_email: str = ""
    customer_message: str | None = None
    source_name: str | None = None
    saved_order_dir: str | None = None
    svg_bytes: bytes | None = None
    params: Any = None
    product_type: str | None = None
    width_mm: float | None = None
    fine_details: bool = False
    source_type: str | None = None
    depth_label: str | None = None
    solidity_label: str | None = None
    stamp_mode: str | None = None
    relief_label: str | None = None
    handle_size: str | None = None


@dataclass
class OrderRequestResult:
    """
    Résultat d'une demande de commande — champs légers uniquement.

    Pas de mesh, preview_figure, info ni objet Streamlit.
    app.py mappe order_dir / email_sent vers sa session après l'appel.
    """

    ok: bool
    order_id: str | None = None
    order_dir: str | None = None
    email_sent: bool | None = None
    error: str | None = None
    warnings: list[str] = field(default_factory=list)

    def to_api_dict(self) -> dict[str, Any]:
        """Payload JSON-sérialisable — champs légers uniquement."""
        return {
            "ok": self.ok,
            "order_id": self.order_id,
            "order_dir": self.order_dir,
            "email_sent": self.email_sent,
            "error": self.error,
            "warnings": list(self.warnings),
        }


def _resolve_order_legacy_summary(request: OrderRequest) -> object | None:
    if request.legacy_summary is not None:
        return request.legacy_summary
    if request.preview_result is not None:
        return request.preview_result.legacy_summary
    return None


def _summary_value(summary: object, name: str, default: Any = None) -> Any:
    return getattr(summary, name, default)


def submit_order_request(request: OrderRequest) -> OrderRequestResult:
    """
    Finalise une demande de commande via order_system / email_notify.

    Réutilise un brouillon draft si saved_order_dir est valide, sinon
    create_tool_order. legacy_summary prouve qu'une génération a eu lieu.
    """
    summary = _resolve_order_legacy_summary(request)
    if summary is None:
        return OrderRequestResult(ok=False, error="missing_generation_summary")

    try:
        from email_notify import send_order_email
        from order_system import (
            create_tool_order,
            load_order_config,
            update_order_customer,
        )

        order_dir: Path | None = None
        if request.saved_order_dir:
            candidate = Path(request.saved_order_dir)
            config = load_order_config(candidate)
            if config and config.get("status") == "draft":
                order_dir = candidate

        if order_dir is None:
            if request.svg_bytes is None or request.params is None:
                return OrderRequestResult(
                    ok=False,
                    error="missing_order_creation_params",
                )

            product_type = request.product_type or _summary_value(
                summary, "product_type"
            )
            width_mm = request.width_mm
            if width_mm is None:
                width_mm = _summary_value(summary, "width_mm")
            if not product_type or width_mm is None:
                return OrderRequestResult(
                    ok=False,
                    error="missing_order_creation_params",
                )

            fine_details = request.fine_details
            if not fine_details:
                fine_details = bool(_summary_value(summary, "fine_details", False))

            created = create_tool_order(
                product_type=product_type,
                svg_bytes=request.svg_bytes,
                params=request.params,
                width_mm=float(width_mm),
                fine_details=fine_details,
                source_type=request.source_type or "upload",
                file_name=request.source_name or "motif",
                depth=request.depth_label,
                solidity=request.solidity_label,
                stamp_mode=request.stamp_mode,
                relief=request.relief_label,
                handle_size=request.handle_size,
            )
            order_dir = created.order_dir

        if order_dir is None:
            return OrderRequestResult(ok=False, error="order_dir_unavailable")

        updated_config = update_order_customer(
            order_dir,
            request.customer_name,
            request.customer_email,
            message=(request.customer_message or "").strip(),
        )
        email_ok, email_msg = send_order_email(order_dir, updated_config)

        warnings: list[str] = []
        if not email_ok and email_msg:
            warnings.append(email_msg)

        order_id = updated_config.get("order_id") or order_dir.name
        return OrderRequestResult(
            ok=True,
            order_id=str(order_id),
            order_dir=str(order_dir),
            email_sent=email_ok,
            warnings=warnings,
        )
    except Exception as error:
        return OrderRequestResult(ok=False, error=str(error))


@dataclass
class PreviewRequest:
    """Entrée normalisée pour une génération preview (sans dépendance UI)."""

    product_type: str
    svg_bytes: bytes
    width_mm: float
    fine_details: bool
    source_type: str
    file_name: str
    params: Any
    depth: str | None = None
    solidity: str | None = None
    stamp_mode: str | None = None
    relief: str | None = None
    handle_size: str | None = None


@dataclass
class PreviewResult:
    """
    Résultat preview sérialisable côté core.

    mesh, info et preview_figure restent hors core (moteurs / Plotly) jusqu'à
    migration ; seuls les champs métier et stl_bytes sont modélisés ici.
    """

    order_id: str
    product_type: str
    width_mm: float
    height_mm: float
    print_minutes: int
    price_eur: float
    mode_label: str
    strength_label: str
    watertight: bool
    fine_details: bool
    estimate: PriceEstimate
    shape_count: int = 0
    stl_bytes: bytes = field(default=b"", repr=False)


@dataclass
class CreateOrderRequest:
    """Entrée pour créer une commande persistée — mêmes champs que PreviewRequest."""

    product_type: str
    svg_bytes: bytes
    width_mm: float
    fine_details: bool
    source_type: str
    file_name: str
    params: Any
    depth: str | None = None
    solidity: str | None = None
    stamp_mode: str | None = None
    relief: str | None = None
    handle_size: str | None = None

    @classmethod
    def from_preview_request(cls, request: PreviewRequest) -> CreateOrderRequest:
        """Copie les champs d'une PreviewRequest."""
        return cls(
            product_type=request.product_type,
            svg_bytes=request.svg_bytes,
            width_mm=request.width_mm,
            fine_details=request.fine_details,
            source_type=request.source_type,
            file_name=request.file_name,
            params=request.params,
            depth=request.depth,
            solidity=request.solidity,
            stamp_mode=request.stamp_mode,
            relief=request.relief,
            handle_size=request.handle_size,
        )


@dataclass
class SavedOrderResult:
    """Résultat d'une commande enregistrée sur disque."""

    order_id: str
    storage_path: str
    estimate: PriceEstimate
    preview: PreviewResult


def create_order(request: CreateOrderRequest) -> SavedOrderResult:
    """
    Génère et persiste une commande complète (model.stl, source.svg, config.json).

    Implémentation future : orchestration generation_service + storage_service.
    """
    raise NotImplementedError(_NOT_IMPLEMENTED)


__all__ = (
    "GenerationRequest",
    "GenerationResult",
    "OrderRequest",
    "OrderRequestResult",
    "PreviewGenerationRequest",
    "PreviewGenerationResult",
    "generate_preview",
    "generate_product",
    "submit_order_request",
)
