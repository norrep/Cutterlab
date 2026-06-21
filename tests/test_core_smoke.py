"""
Smoke tests Phase 2.1 — package core/ (squelettes, sans Streamlit).

Lancer : python tests/test_core_smoke.py
"""

from __future__ import annotations

import ast
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

CORE_FILES = (
    "core/__init__.py",
    "core/pricing.py",
    "core/order_model.py",
    "core/validation_service.py",
    "core/generation_service.py",
    "core/storage_service.py",
)


def test_core_package_exists() -> None:
    for rel in CORE_FILES:
        path = ROOT / rel
        assert path.is_file(), f"fichier manquant: {rel}"
    print("  OK core/ et 6 fichiers présents")


def test_core_imports_without_streamlit() -> None:
    import core
    import core.generation_service
    import core.order_model
    import core.pricing
    import core.storage_service
    import core.validation_service

    assert core.__doc__
    print("  OK imports core/* sans erreur")


def test_core_no_streamlit_import() -> None:
    for rel in CORE_FILES:
        source = (ROOT / rel).read_text(encoding="utf-8")
        tree = ast.parse(source)
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    assert alias.name != "streamlit", f"streamlit import dans {rel}"
            elif isinstance(node, ast.ImportFrom):
                assert node.module != "streamlit", f"streamlit import dans {rel}"
    print("  OK aucun import streamlit dans core/")


def test_order_system_uses_core_pricing() -> None:
    """order_system.py délègue le pricing à core.pricing (2.2)."""
    import order_system
    from core import pricing

    source = (ROOT / "order_system.py").read_text(encoding="utf-8")
    assert "from core.pricing import" in source
    assert order_system.estimate_price is pricing.estimate_price
    assert order_system.PriceEstimate is pricing.PriceEstimate
    assert order_system.format_print_time is pricing.format_print_time
    print("  OK order_system.py — pricing via core.pricing")


def test_pricing_estimate() -> None:
    from core.pricing import estimate_price

    cutter = estimate_price(80.0, "cutter", False, 12.0)
    stamp = estimate_price(80.0, "stamp", False, 12.0)
    assert stamp.price_eur > cutter.price_eur
    assert cutter.print_minutes >= 30
    assert cutter.width_mm == 80.0

    with_fine = estimate_price(80.0, "cutter", True, 12.0)
    assert with_fine.price_eur > cutter.price_eur
    assert with_fine.print_minutes >= cutter.print_minutes
    print("  OK core.pricing.estimate_price — formule inchangée")


def test_pricing_format_print_time() -> None:
    from core.pricing import format_print_time

    assert format_print_time(45) == "45 min"
    assert format_print_time(90) == "1 h 30 min"
    print("  OK core.pricing.format_print_time")


def test_order_model_dataclasses() -> None:
    from core.order_model import (
        CustomerInfo,
        GeneratedFiles,
        Order,
        OrderStatus,
        ProductConfig,
    )

    customer = CustomerInfo(name="Alice", email="alice@example.com")
    product = ProductConfig(product_type="cutter", width_mm=80.0, fine_details=True)
    order = Order(
        order_id="order_test_001",
        customer=customer,
        product=product,
        status=OrderStatus.DRAFT,
        created_at="2026-06-09T12:00:00Z",
        price_eur=19.2,
        print_minutes=165,
    )
    assert order.customer.name == "Alice"
    assert order.product.width_mm == 80.0
    assert order.status is OrderStatus.DRAFT
    assert OrderStatus.REQUEST_SENT.value == "request_sent"

    files = GeneratedFiles(stl_bytes=b"stl", config_json={"width_mm": 80.0})
    assert files.preview_png_bytes is None
    assert files.config_json["width_mm"] == 80.0
    print("  OK core.order_model — dataclasses et OrderStatus")


def test_validation_service() -> None:
    from core.validation_service import (
        ValidationIssue,
        combine_validation_results,
        validate_product_type,
        validate_uploaded_file,
        validate_width,
    )

    assert validate_product_type("cutter").ok
    assert validate_product_type("stamp").ok
    assert not validate_product_type("other").ok

    assert validate_width("cutter", 80.0).ok
    assert not validate_width("cutter", 5.0).ok
    assert not validate_width("stamp", 250.0).ok
    assert not validate_width("invalid", 80.0).ok

    assert validate_uploaded_file("logo.svg", b"<svg/>").ok
    assert validate_uploaded_file("photo.PNG", b"\x89PNG").ok
    assert not validate_uploaded_file(None, b"data").ok
    assert not validate_uploaded_file("doc.pdf", b"%PDF").ok

    combined = combine_validation_results(
        validate_product_type("cutter"),
        validate_width("cutter", 80.0),
    )
    assert combined.ok
    assert combined.issues == []

    failed = combine_validation_results(
        validate_product_type("cutter"),
        validate_width("cutter", 999.0),
    )
    assert not failed.ok
    assert len(failed.issues) == 1
    assert failed.issues[0].code == "width_above_max"

    issue = ValidationIssue(code="test", message="msg", severity="warning")
    assert issue.severity == "warning"
    print("  OK core.validation_service — validations métier")


def test_generation_service_contracts() -> None:
    from core.generation_service import (
        CreateOrderRequest,
        PreviewRequest,
        PreviewResult,
        SavedOrderResult,
        create_order,
        generate_preview,
    )
    from core.pricing import PriceEstimate

    req = PreviewRequest(
        product_type="cutter",
        svg_bytes=b"<svg/>",
        width_mm=80.0,
        fine_details=False,
        source_type="svg",
        file_name="logo.svg",
        params=object(),
        depth="Standard",
    )
    order_req = CreateOrderRequest.from_preview_request(req)
    assert order_req.product_type == "cutter"
    assert order_req.width_mm == 80.0

    estimate = PriceEstimate(price_eur=12.0, print_minutes=90, width_mm=80.0, height_mm=10.0)
    result = PreviewResult(
        order_id="preview",
        product_type="cutter",
        width_mm=80.0,
        height_mm=10.0,
        print_minutes=90,
        price_eur=12.0,
        mode_label="Emporte-pièce",
        strength_label="Standard",
        watertight=True,
        fine_details=False,
        estimate=estimate,
        stl_bytes=b"stl",
    )
    assert result.stl_bytes == b"stl"

    saved = SavedOrderResult(
        order_id="order_test",
        storage_path="/data/orders/order_test",
        estimate=estimate,
        preview=result,
    )
    assert saved.preview.order_id == "preview"

    try:
        generate_preview(req)
        assert False, "generate_preview devrait lever NotImplementedError"
    except NotImplementedError:
        pass
    try:
        create_order(order_req)
        assert False, "create_order devrait lever NotImplementedError"
    except NotImplementedError:
        pass
    print("  OK core.generation_service — contrats et stubs")


def test_storage_service_contracts() -> None:
    from core.order_model import CustomerInfo, GeneratedFiles, OrderStatus
    from core.storage_service import (
        OrderBundle,
        OrderListItem,
        PersistDraftRequest,
        UpdateCustomerRequest,
        list_orders,
        load_order_config,
        persist_draft_order,
        save_order_bundle,
        update_order_customer,
    )

    bundle = OrderBundle(
        order_id="order_test",
        files=GeneratedFiles(stl_bytes=b"stl", source_svg_bytes=b"<svg/>"),
        config={"status": "draft", "width_mm": 80.0},
    )
    assert bundle.config["status"] == "draft"

    draft = PersistDraftRequest(
        order_id=None,
        product_type="stamp",
        source_type="svg",
        file_name="motif.svg",
        fine_details=False,
        tool_settings={"relief": "Standard"},
        bundle=bundle,
    )
    assert draft.product_type == "stamp"

    item = OrderListItem(
        order_id="order_test",
        created_at="2026-06-09T12:00:00Z",
        product_type="stamp",
        product_label="Tampon",
        file_name="motif.svg",
        width_mm=45.0,
        status="draft",
        watertight=True,
        storage_path="/data/orders/order_test",
    )
    assert item.preview_png_path is None

    update = UpdateCustomerRequest(
        storage_path="/data/orders/order_test",
        customer=CustomerInfo(name="Alice", email="alice@example.com"),
    )
    assert update.status is OrderStatus.REQUEST_SENT

    for fn in (
        save_order_bundle,
        persist_draft_order,
        load_order_config,
        list_orders,
        update_order_customer,
    ):
        try:
            if fn is list_orders:
                fn(limit=5)
            elif fn is load_order_config:
                fn("/tmp/order_test")
            elif fn is update_order_customer:
                fn(update)
            elif fn is save_order_bundle:
                fn(bundle)
            else:
                fn(draft)
            assert False, f"{fn.__name__} devrait lever NotImplementedError"
        except NotImplementedError:
            pass
    print("  OK core.storage_service — contrats et stubs")


def test_order_system_legacy_models_unchanged() -> None:
    """GenerationSummary et OrderHistoryItem restent dans order_system (2.3)."""
    import order_system

    assert hasattr(order_system, "GenerationSummary")
    assert hasattr(order_system, "OrderHistoryItem")
    assert hasattr(order_system, "SavedOrder")
    source = (ROOT / "order_system.py").read_text(encoding="utf-8")
    assert "from core.order_model import" not in source
    print("  OK order_system.py — modèles legacy intacts")


def test_order_system_unchanged_entrypoint() -> None:
    """order_system.py reste l'implémentation active (pas une façade vide)."""
    import order_system

    assert callable(order_system.estimate_price)
    assert callable(order_system.generate_preview_tool)
    assert callable(order_system.create_tool_order)
    assert hasattr(order_system, "GenerationSummary")
    source = (ROOT / "order_system.py").read_text(encoding="utf-8")
    assert "def estimate_price(" not in source
    assert "class PriceEstimate" not in source
    print("  OK order_system.py — réexporte l'API pricing historique")


def main() -> int:
    tests = (
        test_core_package_exists,
        test_core_imports_without_streamlit,
        test_core_no_streamlit_import,
        test_pricing_estimate,
        test_pricing_format_print_time,
        test_order_system_uses_core_pricing,
        test_order_model_dataclasses,
        test_validation_service,
        test_generation_service_contracts,
        test_storage_service_contracts,
        test_order_system_legacy_models_unchanged,
        test_order_system_unchanged_entrypoint,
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
    print("Smoke tests core/ 2.5 OK.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
