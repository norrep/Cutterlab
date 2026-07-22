"""
Système de commandes local Cutterlab.
Sauvegarde, historique et orchestration de génération (sans base de données).
"""

from __future__ import annotations

import os
import sys
import tempfile
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Literal

from config import (
    ORDERS_DIR,
    TEMP_DIR,
    ensure_data_dirs,
)
from core.pricing import PriceEstimate, estimate_price, format_print_time
from core.storage_service import (
    ensure_dir,
    file_exists,
    read_json,
    save_bytes_to_path,
    write_json,
)
from cutter_engine import (
    generate_cutter,
    mesh_to_stl_bytes,
    prepare_mesh_for_preview as prepare_cutter_mesh_for_preview,
)
from presets import product_type_label, stamp_mode_label
from preview_helpers import build_debug_preview_figure
from svg_utils import count_shapes_in_svg_bytes, load_scaled_polygons_from_bytes
from stamp_engine import (
    generate_stamp,
    prepare_mesh_for_preview as prepare_stamp_mesh_for_preview,
)

GeometrySemantics = Literal["legacy_svg", "resolved_motif"]

# ── Modèles de données ───────────────────────────────────────────────────────


@dataclass
class GenerationSummary:
    """Résumé après génération — preview en mémoire ou commande sauvegardée."""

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
    order_dir: Path | None = None
    preview_figure: Any = None
    mesh: Any = None
    info: Any = None
    stl_bytes: bytes = field(default=b"", repr=False)


@dataclass
class OrderHistoryItem:
    """Entrée légère pour l'historique des générations."""

    order_id: str
    created_at: str
    product_type: str
    product_label: str
    file_name: str
    width_mm: float
    status: str
    watertight: bool
    preview_path: Path | None
    order_dir: Path


@dataclass
class SavedOrder:
    """Résultat d'une sauvegarde sur disque."""

    order_id: str
    order_dir: Path
    estimate: PriceEstimate


# ── Identifiants ─────────────────────────────────────────────────────────────


def generate_order_id() -> str:
    """Identifiant unique : order_AAAAMMJJ_HHMMSS_xxxxxx."""
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    suffix = uuid.uuid4().hex[:6]
    return f"order_{stamp}_{suffix}"


# ── Sauvegarde sur disque ────────────────────────────────────────────────────


def _ensure_orders_root() -> Path:
    ensure_data_dirs()
    ensure_dir(ORDERS_DIR)
    return ORDERS_DIR


def save_preview_png(fig, path: Path) -> bool:
    """
    Exporte l'aperçu 3D Plotly en PNG.
    Retourne False si kaleido n'est pas disponible.
    """
    try:
        fig.write_image(str(path), width=900, height=700, scale=2)
        return True
    except Exception:
        return False


def save_preview_html(fig, path: Path) -> bool:
    if fig is None:
        print("[order_system] preview.html non créé : preview_figure absent.")
        return False

    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        fig.write_html(
            str(path),
            include_plotlyjs="cdn",
            full_html=True,
            config={
                "displayModeBar": False,
                "responsive": True,
            },
        )
    except Exception as error:
        print(f"[order_system] preview.html non créé : {error}")
        return False

    ok = path.is_file() and path.stat().st_size > 0
    if not ok:
        print("[order_system] preview.html non créé : fichier absent ou vide après export.")
    return ok


def _build_structure_preview_figure(
    *,
    product_type: str,
    mesh,
    info,
    svg_bytes: bytes,
    width_mm: float,
    geometry_semantics: GeometrySemantics = "legacy_svg",
):
    """Capture PNG — vue « structure » (composants + empreinte SVG).

    ``geometry_semantics`` doit être la **même** que celle passée à
    ``generate_cutter`` / ``load_polygons`` — jamais déduite de
    ``product_type`` ni du nombre de paths.
    """
    overlays = None
    try:
        overlays = load_scaled_polygons_from_bytes(
            svg_bytes,
            width_mm,
            product_type,
            geometry_semantics=geometry_semantics,
        )
    except (ValueError, OSError, ModuleNotFoundError) as error:
        # Best-effort overlay : erreurs métier SVG/échelle uniquement.
        # AttributeError / TypeError / AssertionError se propagent.
        print(
            "[order_system] overlay SVG ignoré "
            f"(erreur métier {type(error).__name__}): {error}",
            file=sys.stderr,
            flush=True,
        )
        overlays = None

    if product_type == "cutter":
        return build_debug_preview_figure(
            mesh,
            info.cutting_frame_origin,
            prepare_cutter_mesh_for_preview,
            overlay_polygons=overlays,
            flip_y=True,
        )
    return build_debug_preview_figure(
        mesh,
        info.imprint_frame_origin,
        prepare_stamp_mesh_for_preview,
        overlay_polygons=overlays,
        flip_y=False,
    )


def build_order_config(
    *,
    order_id: str,
    product_type: str,
    source_type: str,
    file_name: str,
    height_mm: float,
    fine_details: bool,
    estimate: PriceEstimate,
    tool_settings: dict,
    watertight: bool,
    mode_label: str,
    strength_label: str,
    shape_count: int = 0,
) -> dict:
    """Construit le contenu de config.json pour une nouvelle commande."""
    return {
        "order_id": order_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "status": "draft",
        "product_type": product_type,
        "source_type": source_type,
        "file_name": file_name,
        "width_mm": estimate.width_mm,
        "height_mm": estimate.height_mm,
        "fine_details": fine_details,
        "mode_label": mode_label,
        "strength_label": strength_label,
        "estimated_price_eur": estimate.price_eur,
        "estimated_print_minutes": estimate.print_minutes,
        "watertight": watertight,
        "shape_count": shape_count,
        "tool_settings": tool_settings,
        "customer": {"prenom": "", "email": ""},
    }


def save_order_bundle(
    *,
    order_id: str,
    stl_bytes: bytes,
    svg_bytes: bytes,
    preview_figure,
    config: dict,
) -> SavedOrder:
    """
    Crée data/orders/order_xxxx/ avec :
    - model.stl
    - preview.png (optionnel)
    - preview.html (fallback principal)
    - config.json
    - source.svg
    """
    _ensure_orders_root()
    order_dir = ORDERS_DIR / order_id
    order_dir.mkdir(parents=True, exist_ok=False)

    save_bytes_to_path(order_dir / "model.stl", stl_bytes)
    save_bytes_to_path(order_dir / "source.svg", svg_bytes)

    preview_png_saved = save_preview_png(preview_figure, order_dir / "preview.png")
    preview_html_saved = save_preview_html(preview_figure, order_dir / "preview.html")
    config["preview_png_saved"] = preview_png_saved
    config["preview_html_saved"] = preview_html_saved

    write_json(order_dir / "config.json", config)

    estimate = PriceEstimate(
        price_eur=config["estimated_price_eur"],
        print_minutes=config["estimated_print_minutes"],
        width_mm=config["width_mm"],
        height_mm=config["height_mm"],
    )
    return SavedOrder(order_id=order_id, order_dir=order_dir, estimate=estimate)


def refresh_order_bundle(
    order_dir: Path,
    *,
    stl_bytes: bytes,
    svg_bytes: bytes,
    preview_figure,
    config: dict,
) -> None:
    """Met à jour les fichiers d'un dossier commande existant."""
    save_bytes_to_path(order_dir / "model.stl", stl_bytes)
    save_bytes_to_path(order_dir / "source.svg", svg_bytes)
    preview_png_saved = save_preview_png(preview_figure, order_dir / "preview.png")
    preview_html_saved = save_preview_html(preview_figure, order_dir / "preview.html")
    config["preview_png_saved"] = preview_png_saved
    config["preview_html_saved"] = preview_html_saved
    write_json(order_dir / "config.json", config)


def persist_draft_order(
    *,
    preview: GenerationSummary,
    svg_bytes: bytes,
    product_type: str,
    source_type: str,
    file_name: str,
    fine_details: bool,
    tool_settings: dict,
    existing_order_dir: Path | str | None = None,
) -> Path:
    """
    Enregistre ou met à jour un brouillon projet dans data/orders/.
    Appelé après chaque aperçu réussi — alimente « Mes projets ».
    """
    if preview.mesh is None or preview.info is None or not preview.stl_bytes:
        raise RuntimeError("Aperçu incomplet — brouillon non enregistré.")

    order_dir: Path | None = None
    created_at: str | None = None
    if existing_order_dir:
        candidate = Path(existing_order_dir)
        existing = load_order_config(candidate)
        if existing and existing.get("status") == "draft":
            order_dir = candidate
            created_at = existing.get("created_at")

    order_id = order_dir.name if order_dir else generate_order_id()
    config = build_order_config(
        order_id=order_id,
        product_type=product_type,
        source_type=source_type,
        file_name=file_name,
        height_mm=preview.height_mm,
        fine_details=fine_details,
        estimate=preview.estimate,
        tool_settings=tool_settings,
        watertight=preview.watertight,
        mode_label=preview.mode_label,
        strength_label=preview.strength_label,
        shape_count=preview.shape_count,
    )
    if created_at:
        config["created_at"] = created_at

    if order_dir is None:
        saved = save_order_bundle(
            order_id=order_id,
            stl_bytes=preview.stl_bytes,
            svg_bytes=svg_bytes,
            preview_figure=preview.preview_figure,
            config=config,
        )
        return saved.order_dir

    refresh_order_bundle(
        order_dir,
        stl_bytes=preview.stl_bytes,
        svg_bytes=svg_bytes,
        preview_figure=preview.preview_figure,
        config=config,
    )
    return order_dir


def update_order_customer(
    order_dir: Path,
    prenom: str,
    email: str,
    message: str = "",
) -> dict:
    """Met à jour config.json avec les coordonnées client."""
    config_path = order_dir / "config.json"
    config = read_json(config_path)

    config["status"] = "ordered"
    config["ordered_at"] = datetime.now(timezone.utc).isoformat()
    customer: dict[str, str] = {
        "prenom": prenom.strip(),
        "email": email.strip(),
    }
    message_clean = message.strip()
    if message_clean:
        customer["message"] = message_clean
    config["customer"] = customer

    write_json(config_path, config)

    return config


# ── Historique ───────────────────────────────────────────────────────────────


def load_order_config(order_dir: Path) -> dict | None:
    """Charge config.json d'un dossier commande. Retourne None si absent."""
    config_path = order_dir / "config.json"
    if not file_exists(config_path):
        return None
    return read_json(config_path)


def list_orders(limit: int = 20) -> list[OrderHistoryItem]:
    """
    Liste les générations précédentes, du plus récent au plus ancien.
    Prépare une future page galerie / historique.
    """
    _ensure_orders_root()
    items: list[OrderHistoryItem] = []

    for order_dir in sorted(ORDERS_DIR.iterdir(), reverse=True):
        if not order_dir.is_dir() or not order_dir.name.startswith("order_"):
            continue
        config = load_order_config(order_dir)
        if config is None:
            continue

        preview = order_dir / "preview.png"
        items.append(
            OrderHistoryItem(
                order_id=config.get("order_id", order_dir.name),
                created_at=config.get("created_at", ""),
                product_type=config.get("product_type", ""),
                product_label=product_type_label(config.get("product_type", "")),
                file_name=config.get("file_name") or "motif",
                width_mm=float(config.get("width_mm", 0)),
                status=config.get("status", "draft"),
                watertight=bool(config.get("watertight", False)),
                preview_path=preview if file_exists(preview) else None,
                order_dir=order_dir,
            )
        )
        if len(items) >= limit:
            break

    return items


def get_order(order_id: str) -> dict | None:
    """Retourne la config complète d'une commande par son identifiant."""
    order_dir = ORDERS_DIR / order_id
    return load_order_config(order_dir)


# ── Orchestration de génération ──────────────────────────────────────────────


def generate_preview_tool(
    *,
    product_type: str,
    svg_bytes: bytes,
    params,
    width_mm: float,
    fine_details: bool,
    source_type: str,
    file_name: str,
    depth: str | None = None,
    solidity: str | None = None,
    stamp_mode: str | None = None,
    relief: str | None = None,
    handle_size: str | None = None,
    workshop_fast: bool = False,
    geometry_semantics: GeometrySemantics = "legacy_svg",
    contour_fidelity: str = "outside",
) -> GenerationSummary:
    """
    Génère mesh, STL en mémoire et prix estimé — sans dossier data/orders.
    Utilisé pour la preview automatique dans l'interface.

    ``geometry_semantics`` (cutter uniquement) — défaut ``legacy_svg`` pour
    les appelants génériques (commandes, scripts, generation_service).
    L'Atelier doit passer explicitement ``resolved_motif`` ; jamais déduit
    de ``product_type``, du nombre de formes ou du nom de fichier.

    ``workshop_fast`` : skip overlay/STL (requis par tests B + appelants Atelier
    HEAD existants) — hors sémantique géométrique stricte.
    """
    ensure_data_dirs()
    ensure_dir(TEMP_DIR)
    shape_count = count_shapes_in_svg_bytes(svg_bytes)

    with tempfile.NamedTemporaryFile(delete=False, suffix=".svg", dir=TEMP_DIR) as tmp:
        tmp.write(svg_bytes)
        svg_path = tmp.name

    try:
        if product_type == "cutter":
            mesh, info = generate_cutter(
                svg_path,
                params,
                target_cutting_width_mm=width_mm,
                depth_label=depth or "Standard",
                solidity_label=solidity or "Standard",
                geometry_semantics=geometry_semantics,
                contour_fidelity=contour_fidelity,
            )
            height_mm = float(info.total_height)
            mode_label = product_type_label("cutter")
            strength_label = solidity or "Standard"
            preview_fig = (
                None
                if workshop_fast
                else _build_structure_preview_figure(
                    product_type="cutter",
                    mesh=mesh,
                    info=info,
                    svg_bytes=svg_bytes,
                    width_mm=width_mm,
                    geometry_semantics=geometry_semantics,
                )
            )
        else:
            mesh, info = generate_stamp(
                svg_path,
                params,
                target_imprint_width_mm=width_mm,
                relief_label=relief or "Standard",
                handle_label=handle_size or "Standard",
            )
            height_mm = float(info.total_height)
            mode_label = stamp_mode_label(stamp_mode or "")
            strength_label = relief or "Standard"
            preview_fig = (
                None
                if workshop_fast
                else _build_structure_preview_figure(
                    product_type="stamp",
                    mesh=mesh,
                    info=info,
                    svg_bytes=svg_bytes,
                    width_mm=width_mm,
                    geometry_semantics=geometry_semantics,
                )
            )

        if workshop_fast:
            estimate = estimate_price(
                width_mm, product_type, fine_details, height_mm, stamp_mode=stamp_mode
            )
            return GenerationSummary(
                order_id="preview",
                order_dir=None,
                product_type=product_type,
                width_mm=estimate.width_mm,
                height_mm=estimate.height_mm,
                print_minutes=estimate.print_minutes,
                price_eur=estimate.price_eur,
                mode_label=mode_label,
                strength_label=strength_label,
                watertight=info.watertight,
                fine_details=fine_details,
                estimate=estimate,
                shape_count=shape_count,
                preview_figure=None,
                mesh=mesh,
                info=info,
                stl_bytes=b"",
            )

        stl_bytes = mesh_to_stl_bytes(mesh)
        estimate = estimate_price(
            width_mm, product_type, fine_details, height_mm, stamp_mode=stamp_mode
        )

        return GenerationSummary(
            order_id="preview",
            order_dir=None,
            product_type=product_type,
            width_mm=estimate.width_mm,
            height_mm=estimate.height_mm,
            print_minutes=estimate.print_minutes,
            price_eur=estimate.price_eur,
            mode_label=mode_label,
            strength_label=strength_label,
            watertight=info.watertight,
            fine_details=fine_details,
            estimate=estimate,
            shape_count=shape_count,
            preview_figure=preview_fig,
            mesh=mesh,
            info=info,
            stl_bytes=stl_bytes,
        )
    finally:
        if os.path.exists(svg_path):
            os.remove(svg_path)


def create_tool_order(
    *,
    product_type: str,
    svg_bytes: bytes,
    params,
    width_mm: float,
    fine_details: bool,
    source_type: str,
    file_name: str,
    # Réglages cutter
    depth: str | None = None,
    solidity: str | None = None,
    # Réglages tampon
    stamp_mode: str | None = None,
    relief: str | None = None,
    handle_size: str | None = None,
    geometry_semantics: GeometrySemantics = "legacy_svg",
) -> GenerationSummary:
    """
    Sauvegarde une commande sur disque — uniquement à la demande utilisateur.

    Propager ``geometry_semantics`` depuis la source (ex. Atelier
    ``resolved_motif``) — ne jamais le déduire ici.
    """
    preview = generate_preview_tool(
        product_type=product_type,
        svg_bytes=svg_bytes,
        params=params,
        width_mm=width_mm,
        fine_details=fine_details,
        source_type=source_type,
        file_name=file_name,
        depth=depth,
        solidity=solidity,
        stamp_mode=stamp_mode,
        relief=relief,
        handle_size=handle_size,
        geometry_semantics=geometry_semantics,
    )
    if preview.mesh is None or preview.info is None:
        raise RuntimeError("Génération impossible.")

    if product_type == "cutter":
        tool_settings = {
            "depth": depth,
            "solidity": solidity,
            "width_mm": width_mm,
        }
    else:
        tool_settings = {
            "stamp_mode": stamp_mode,
            "relief": relief,
            "handle_size": handle_size,
            "width_mm": width_mm,
        }

    order_id = generate_order_id()
    config = build_order_config(
        order_id=order_id,
        product_type=product_type,
        source_type=source_type,
        file_name=file_name,
        height_mm=preview.height_mm,
        fine_details=fine_details,
        estimate=preview.estimate,
        tool_settings=tool_settings,
        watertight=preview.watertight,
        mode_label=preview.mode_label,
        strength_label=preview.strength_label,
        shape_count=preview.shape_count,
    )
    saved = save_order_bundle(
        order_id=order_id,
        stl_bytes=preview.stl_bytes,
        svg_bytes=svg_bytes,
        preview_figure=preview.preview_figure,
        config=config,
    )

    return GenerationSummary(
        order_id=saved.order_id,
        order_dir=saved.order_dir,
        product_type=preview.product_type,
        width_mm=preview.width_mm,
        height_mm=preview.height_mm,
        print_minutes=preview.print_minutes,
        price_eur=preview.price_eur,
        mode_label=preview.mode_label,
        strength_label=preview.strength_label,
        watertight=preview.watertight,
        fine_details=preview.fine_details,
        estimate=preview.estimate,
        shape_count=preview.shape_count,
        preview_figure=preview.preview_figure,
        mesh=preview.mesh,
        info=preview.info,
        stl_bytes=preview.stl_bytes,
    )
