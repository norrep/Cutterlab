"""
Smoke tests — production interne (STL / fichiers commande).

Vérifie que le masquage UI public n'affecte pas :
- la génération STL,
- la sauvegarde du dossier commande,
- l'inventaire des pièces jointes e-mail admin.

Sections couvertes : 1.3.3 (download public), 1.4.5 (Mes projets).

Lancer : python tests/test_internal_production_smoke.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

INPUT_SVG = ROOT / "input.svg"
PRODUCTION_FILES = ("model.stl", "source.svg", "config.json")


def _check_production_bundle(order_dir: Path, *, label: str) -> None:
    missing = [name for name in PRODUCTION_FILES if not (order_dir / name).is_file()]
    if missing:
        raise AssertionError(f"{label}: fichiers manquants {missing} dans {order_dir}")

    stl_size = (order_dir / "model.stl").stat().st_size
    if stl_size < 100:
        raise AssertionError(f"{label}: model.stl trop petit ({stl_size} octets)")

    svg_size = (order_dir / "source.svg").stat().st_size
    if svg_size < 16:
        raise AssertionError(f"{label}: source.svg vide ou absent ({svg_size} octets)")

    with open(order_dir / "config.json", encoding="utf-8") as handle:
        cfg = json.load(handle)
    if not cfg.get("order_id"):
        raise AssertionError(f"{label}: order_id absent de config.json")

    preview_path = order_dir / "preview.png"
    if cfg.get("preview_png_saved"):
        if not preview_path.is_file() or preview_path.stat().st_size < 64:
            raise AssertionError(f"{label}: preview.png attendu mais absent ou trop petit")
    print(
        f"  OK {label} -> {order_dir.name} "
        f"(STL {stl_size} o, preview={'oui' if preview_path.is_file() else 'non'})"
    )


def test_create_tool_order_bundle() -> None:
    """Une commande test produit model.stl, source.svg et config.json."""
    from order_system import create_tool_order
    from presets import build_cutter_preset

    svg_bytes = INPUT_SVG.read_bytes()
    preset = build_cutter_preset("Standard", "Standard", False)
    summary = create_tool_order(
        product_type="cutter",
        svg_bytes=svg_bytes,
        params=preset,
        width_mm=80.0,
        fine_details=False,
        source_type="svg",
        file_name="input.svg",
        depth="Standard",
        solidity="Standard",
    )
    assert summary.stl_bytes and len(summary.stl_bytes) >= 100
    _check_production_bundle(summary.order_dir, label="create_tool_order")


def test_preview_generates_stl_bytes_without_public_download() -> None:
    """generate_preview_tool produit toujours stl_bytes (indépendant du flag UI)."""
    import config
    from order_system import generate_preview_tool
    from presets import build_cutter_preset

    assert config.public_stl_download_enabled() is False
    svg_bytes = INPUT_SVG.read_bytes()
    preset = build_cutter_preset("Standard", "Standard", False)
    summary = generate_preview_tool(
        product_type="cutter",
        svg_bytes=svg_bytes,
        params=preset,
        width_mm=80.0,
        fine_details=False,
        source_type="svg",
        file_name="input.svg",
        depth="Standard",
        solidity="Standard",
    )
    assert summary.mesh is not None
    assert summary.stl_bytes and len(summary.stl_bytes) >= 100
    print("  OK generate_preview_tool — stl_bytes en mémoire sans download public")


def test_order_pipeline_independent_of_public_download_flag() -> None:
    """order_system et le flux commande ne consultent pas le flag de download public."""
    order_source = (ROOT / "order_system.py").read_text(encoding="utf-8")
    app_source = (ROOT / "app.py").read_text(encoding="utf-8")
    core_source = (ROOT / "core/generation_service.py").read_text(encoding="utf-8")

    for token in (
        "ENABLE_PUBLIC_STL_DOWNLOAD",
        "public_stl_download_enabled",
    ):
        assert token not in order_source, f"order_system ne doit pas dépendre de {token}"

    submit_start = app_source.index("def _submit_order")
    submit_end = app_source.index("\ndef ", submit_start + 1)
    submit_block = app_source[submit_start:submit_end]
    assert "public_stl_download_enabled" not in submit_block
    assert "submit_order_request(" in submit_block

    submit_req_start = core_source.index("def submit_order_request")
    submit_req_end = core_source.index("\ndef ", submit_req_start + 1)
    submit_req_block = core_source[submit_req_start:submit_req_end]
    for token in ("ENABLE_PUBLIC_STL_DOWNLOAD", "public_stl_download_enabled"):
        assert token not in submit_req_block, (
            f"submit_order_request ne doit pas dépendre de {token}"
        )
    assert "create_tool_order(" in submit_req_block or "update_order_customer(" in submit_req_block
    assert "send_order_email(" in submit_req_block
    print("  OK pipeline commande indépendant du masquage download public")


def test_order_pipeline_independent_of_projects_flag() -> None:
    """1.4.5 — masquer Mes projets n'affecte pas la sauvegarde interne."""
    import config

    order_source = (ROOT / "order_system.py").read_text(encoding="utf-8")
    app_source = (ROOT / "app.py").read_text(encoding="utf-8")

    assert config.MVP_MODE is True
    assert config.ENABLE_PROJECTS is False
    assert config.projects_public_enabled() is False
    assert config.ENABLE_MANUAL_ORDER_REQUEST is True

    for token in (
        "ENABLE_PROJECTS",
        "projects_public_enabled",
        "VIEW_PROJECTS",
        "MVP_MODE",
        "ENABLE_PUBLIC_STL_DOWNLOAD",
        "public_stl_download_enabled",
    ):
        assert token not in order_source, (
            f"order_system ne doit pas dépendre de {token}"
        )

    submit_start = app_source.index("def _submit_order")
    submit_end = app_source.index("\ndef ", submit_start + 1)
    submit_block = app_source[submit_start:submit_end]
    for token in ("projects_public_enabled()", "config.ENABLE_PROJECTS", "list_orders("):
        assert token not in submit_block, (
            f"_submit_order ne doit pas dépendre de {token}"
        )
    assert "submit_order_request(" in submit_block

    core_source = (ROOT / "core/generation_service.py").read_text(encoding="utf-8")
    submit_req_start = core_source.index("def submit_order_request")
    submit_req_end = core_source.index("\ndef ", submit_req_start + 1)
    submit_req_block = core_source[submit_req_start:submit_req_end]
    for token in (
        "ENABLE_PROJECTS",
        "projects_public_enabled",
        "VIEW_PROJECTS",
        "MVP_MODE",
        "ENABLE_PUBLIC_STL_DOWNLOAD",
        "public_stl_download_enabled",
    ):
        assert token not in submit_req_block, (
            f"submit_order_request ne doit pas dépendre de {token}"
        )
    assert "create_tool_order(" in submit_req_block
    assert "send_order_email(" in submit_req_block

    preview_start = app_source.index("def _auto_preview")
    preview_end = app_source.index("\ndef ", preview_start + 1)
    preview_block = app_source[preview_start:preview_end]
    assert "persist_draft_order(" in preview_block
    assert "projects_public_enabled()" not in preview_block

    order_start = app_source.index("def _render_order_block")
    order_end = app_source.index("\ndef ", order_start + 1)
    order_block = app_source[order_start:order_end]
    assert "ORDER_CTA_LABEL" in order_block
    assert "projects_public_enabled()" not in order_block

    print("  OK pipeline commande indépendant du masquage Mes projets")


def test_create_tool_order_under_mvp_config() -> None:
    """1.4.5 — create_tool_order produit toujours le bundle en config MVP."""
    import config
    from order_system import create_tool_order
    from presets import build_cutter_preset

    assert config.projects_public_enabled() is False
    svg_bytes = INPUT_SVG.read_bytes()
    preset = build_cutter_preset("Standard", "Standard", False)
    summary = create_tool_order(
        product_type="cutter",
        svg_bytes=svg_bytes,
        params=preset,
        width_mm=80.0,
        fine_details=False,
        source_type="svg",
        file_name="input.svg",
        depth="Standard",
        solidity="Standard",
    )
    _check_production_bundle(summary.order_dir, label="create_tool_order_mvp_config")
    print("  OK create_tool_order — bundle complet avec Mes projets masqué")


def test_email_attachment_inventory() -> None:
    """E-mail admin — pièces jointes prévues si SMTP configuré."""
    from email_notify import _ATTACHMENT_FILES

    assert _ATTACHMENT_FILES == (
        "config.json",
        "model.stl",
        "source.svg",
        "preview.png",
    )
    print("  OK inventaire pièces jointes e-mail admin")


def main() -> int:
    tests = (
        test_create_tool_order_bundle,
        test_preview_generates_stl_bytes_without_public_download,
        test_order_pipeline_independent_of_public_download_flag,
        test_order_pipeline_independent_of_projects_flag,
        test_create_tool_order_under_mvp_config,
        test_email_attachment_inventory,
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
    print("Tests production interne 1.3.3 / 1.4.5 OK.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
