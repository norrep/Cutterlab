"""
Smoke tests galerie — sans lancer Streamlit.
Lancer : venv\\Scripts\\python.exe tests\\test_gallery_smoke.py
"""

from __future__ import annotations

import re
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def test_ui_theme_gallery() -> None:
    import ui_theme

    assert ui_theme.GALLERY_LEAD == (
        "Retrouvez vos créations, rééditez-les ou commandez-les à nouveau."
    )
    assert ui_theme.GALLERY_CTA_NEW == "Nouvelle création"
    assert ui_theme.GALLERY_CTA_START == "Créer mon premier outil"
    assert ui_theme.GALLERY_EMPTY_TITLE == "Vos outils apparaîtront ici"
    assert ui_theme.GALLERY_ACTION_DOWNLOAD == "Télécharger"
    assert ui_theme.GALLERY_LOAD_ERROR_TITLE == "Impossible de charger vos projets"
    assert ui_theme.LABEL_DOWNLOAD_PRINT == "Télécharger pour imprimer"
    css = ui_theme.theme_css() + ui_theme.modern_shell_css()
    for marker in (
        "sa-gallery-grid",
        "sa-gallery-card-slot",
        "cl-gallery-notice",
        "cl-gallery-page-head",
        "--cl-gallery-card-h",
    ):
        assert marker in css, f"marqueur CSS absent: {marker}"
    for dead in ("cl-gallery-actions", "cl-gallery-thumb"):
        assert dead not in css, f"CSS mort encore présent: {dead}"
    print("  OK ui_theme galerie")


def test_list_orders() -> None:
    from order_system import OrderHistoryItem, list_orders

    orders = list_orders(limit=24)
    assert isinstance(orders, list)
    for item in orders:
        assert isinstance(item, OrderHistoryItem)
        assert item.file_name
        assert item.product_label
        assert item.order_dir.is_dir()
        cfg = item.order_dir / "config.json"
        assert cfg.is_file(), f"config.json manquant: {item.order_dir}"
    print(f"  OK list_orders ({len(orders)} projet(s))")


def test_gallery_helpers_from_source() -> None:
    """Exécute les helpers purs (sans Streamlit) extraits de app.py."""
    source = (ROOT / "app.py").read_text(encoding="utf-8")
    for fn in (
        "_format_created_at",
        "_gallery_motif_label",
        "_gallery_print_file_name",
        "_gallery_status_label",
    ):
        assert f"def {fn}(" in source, f"fonction absente: {fn}"

    ns: dict = {
        "datetime": datetime,
        "html": __import__("html"),
        "re": re,
        "Path": Path,
        "OrderHistoryItem": type("OrderHistoryItem", (), {}),
        "GALLERY_STATUS_ORDERED": "Commande envoyée",
        "GALLERY_STATUS_SAVED": "Enregistré",
        "GALLERY_READY_TO_PRINT": "Prêt à imprimer",
    }

    def _extract_function(name: str) -> str:
        match = re.search(rf"^def {name}\(.*?(?=^def |\Z)", source, re.M | re.S)
        assert match, f"corps introuvable: {name}"
        return match.group(0)

    for fn in (
        "_format_created_at",
        "_gallery_motif_label",
        "_gallery_print_file_name",
        "_gallery_status_label",
    ):
        exec(_extract_function(fn), ns)

    iso = datetime(2026, 6, 11, 12, 24, tzinfo=timezone.utc).isoformat()
    formatted = ns["_format_created_at"](iso)
    assert re.search(r"11 juin 2026 · \d{2}h24", formatted), formatted

    assert ns["_gallery_motif_label"]("logo-atelier.svg") == "logo atelier"
    assert ns["_gallery_print_file_name"](
        type("Item", (), {"file_name": "logo-atelier.svg", "product_type": "cutter"})()
    ) == "emporte-piece-logo-atelier.stl"
    assert ns["_gallery_status_label"]("draft") == "Enregistré"
    print("  OK helpers galerie")


def test_gallery_view_wiring() -> None:
    source = (ROOT / "app.py").read_text(encoding="utf-8")
    assert "load_error = False" in source
    assert "GALLERY_LOAD_ERROR_TITLE" in source
    assert "persist_draft_order" in source
    assert "sa-gallery-card-slot" in source
    assert 'st.container(border=True)' not in source.split("def _render_gallery_card")[1].split("def gallery_view")[0]
    print("  OK câblage gallery_view / cartes")


def main() -> int:
    tests = (
        test_ui_theme_gallery,
        test_list_orders,
        test_gallery_helpers_from_source,
        test_gallery_view_wiring,
    )
    failed = []
    for fn in tests:
        print(f"\n[{fn.__name__}]")
        try:
            fn()
        except Exception as exc:
            print(f"  ECHEC: {exc}")
            failed.append(fn.__name__)
    print("\n" + "=" * 50)
    if failed:
        print(f"ECHECS: {', '.join(failed)}")
        return 1
    print("Smoke tests galerie OK.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
