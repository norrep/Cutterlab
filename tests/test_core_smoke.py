"""
Smoke tests Phase 2 / 3 — package core/ (sans Streamlit).

Lancer :
  pytest tests/test_core_smoke.py
  python tests/test_core_smoke.py
"""

from __future__ import annotations

import ast
import sys
from pathlib import Path

import pytest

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


# ── Structure core/ ──────────────────────────────────────────────────────────


def test_core_package_exists() -> None:
    for rel in CORE_FILES:
        assert (ROOT / rel).is_file(), f"fichier manquant: {rel}"


def test_core_imports_without_streamlit() -> None:
    import core
    import core.generation_service
    import core.order_model
    import core.pricing
    import core.storage_service
    import core.validation_service

    assert core.__doc__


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


# ── pricing ──────────────────────────────────────────────────────────────────


def test_pricing_estimate_returns_price_estimate() -> None:
    from core.pricing import PriceEstimate, estimate_price

    result = estimate_price(80.0, "cutter", False, 12.0)
    assert isinstance(result, PriceEstimate)
    assert result.print_minutes > 0
    assert result.price_eur > 0
    assert result.width_mm == 80.0


def test_pricing_estimate_cutter_vs_stamp() -> None:
    from core.pricing import estimate_price

    cutter = estimate_price(80.0, "cutter", False, 12.0)
    stamp = estimate_price(80.0, "stamp", False, 12.0)
    assert stamp.price_eur > cutter.price_eur
    assert cutter.print_minutes >= 30

    with_fine = estimate_price(80.0, "cutter", True, 12.0)
    assert with_fine.price_eur == cutter.price_eur + 1.0
    assert with_fine.print_minutes >= cutter.print_minutes


def test_mvp_pricing_tiers() -> None:
    """Barème MVP — paliers emporte-pièce / tampon, supplément et plafonds."""
    from core.pricing import estimate_price

    cutter_80 = estimate_price(80.0, "cutter", False, 12.0)
    assert abs(cutter_80.price_eur - 11.90) <= 0.50

    cutter_120 = estimate_price(120.0, "cutter", False, 12.0)
    assert abs(cutter_120.price_eur - 15.90) <= 0.50

    stamp_60 = estimate_price(60.0, "stamp", False, 12.0)
    assert abs(stamp_60.price_eur - 14.90) <= 0.50

    base = estimate_price(80.0, "cutter", False, 12.0)
    with_fine = estimate_price(80.0, "cutter", True, 12.0)
    assert with_fine.price_eur - base.price_eur == 1.0

    stamp_outline_60 = estimate_price(
        60.0, "stamp", False, 12.0, stamp_mode="outline"
    )
    assert abs(stamp_outline_60.price_eur - 12.90) <= 0.50

    stamp_full_100 = estimate_price(100.0, "stamp", False, 12.0, stamp_mode="full_relief")
    assert stamp_full_100.price_eur == 24.90

    for width in (10.0, 50.0, 80.0, 120.0, 150.0, 200.0):
        for product in ("cutter", "stamp"):
            result = estimate_price(width, product, True, 12.0)
            assert result.price_eur >= 8.0
            assert result.price_eur <= 24.90


def test_pricing_format_print_time() -> None:
    from core.pricing import format_print_time

    assert format_print_time(45) == "45 min"
    assert format_print_time(90) == "1 h 30 min"


def test_preview_render_mode_router() -> None:
    """Modes Plotly — current fallback, variantes sans mesh."""
    import config
    import trimesh

    from preview_helpers import build_preview_figure

    mesh = trimesh.creation.box(extents=[20.0, 20.0, 8.0])
    origin = (0.0, 0.0, 0.0)

    def _noop_prepare(m, _origin):
        return m

    for mode in ("current", "studio", "technical", "clay"):
        fig = build_preview_figure(mesh, origin, _noop_prepare, mode=mode)
        assert fig is not None
        assert fig.layout.height is not None

    fig_unknown = build_preview_figure(mesh, origin, _noop_prepare, mode="invalid")
    assert fig_unknown.layout.uirevision == "preview_clean"

    assert config.PREVIEW_RENDER_MODE == "studio"
    fig_default = build_preview_figure(mesh, origin, _noop_prepare)
    assert fig_default.layout.uirevision == "preview_studio"

    original = config.PREVIEW_RENDER_MODE
    try:
        config.PREVIEW_RENDER_MODE = "current"
        fig_cfg = build_preview_figure(mesh, origin, _noop_prepare)
        assert fig_cfg.layout.uirevision == "preview_clean"
    finally:
        config.PREVIEW_RENDER_MODE = original

    assert config.PREVIEW_RENDER_MODE == "studio"
    assert set(config.PREVIEW_RENDER_MODES) >= {
        "current",
        "studio",
        "technical",
        "clay",
    }


# ── validation_service ───────────────────────────────────────────────────────


def test_validate_product_type_cutter_and_stamp_ok() -> None:
    from core.validation_service import validate_product_type

    assert validate_product_type("cutter").ok
    assert validate_product_type("stamp").ok


def test_validate_product_type_invalid() -> None:
    from core.validation_service import validate_product_type

    assert not validate_product_type("bad").ok


def test_validate_uploaded_file_ok_and_ko() -> None:
    from core.validation_service import validate_uploaded_file

    assert validate_uploaded_file("test.svg", b"<svg></svg>").ok
    assert not validate_uploaded_file("test.exe", b"abc").ok


def test_validate_width_normal_values() -> None:
    from config import CUTTER_WIDTH_DEFAULT, STAMP_WIDTH_DEFAULT
    from core.validation_service import validate_width

    assert validate_width("cutter", CUTTER_WIDTH_DEFAULT).ok
    assert validate_width("stamp", STAMP_WIDTH_DEFAULT).ok


def test_validate_width_out_of_bounds() -> None:
    from core.validation_service import validate_width

    assert not validate_width("cutter", 5.0).ok
    assert not validate_width("stamp", 250.0).ok
    assert not validate_width("invalid", 80.0).ok


def test_validation_service_combine_results() -> None:
    from core.validation_service import (
        ValidationIssue,
        combine_validation_results,
        validate_product_type,
        validate_width,
    )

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


# ── generation_service ───────────────────────────────────────────────────────


def test_generation_request_can_be_instantiated() -> None:
    from core.generation_service import GenerationRequest

    req = GenerationRequest(
        product_type="cutter",
        source_type="svg",
        file_name="logo.svg",
        motif_svg_bytes=b"<svg/>",
        width_mm=80.0,
    )
    assert req.product_type == "cutter"
    assert req.width_mm == 80.0


def test_generate_product_not_implemented() -> None:
    from core.generation_service import GenerationRequest, generate_product

    req = GenerationRequest(product_type="stamp", width_mm=45.0)
    result = generate_product(req)
    assert result.ok is False
    assert "generation_service_not_implemented" in result.errors


def test_preview_generation_request_can_be_instantiated() -> None:
    from core.generation_service import PreviewGenerationRequest

    req = PreviewGenerationRequest(
        product_type="stamp",
        svg_bytes=b"<svg></svg>",
        width_mm=45.0,
        source_name="motif.svg",
    )
    assert req.product_type == "stamp"
    assert req.width_mm == 45.0
    assert req.source_name == "motif.svg"


def test_preview_generation_result_can_be_instantiated() -> None:
    from core.generation_service import PreviewGenerationResult

    result = PreviewGenerationResult(
        ok=True,
        product_type="cutter",
        width_mm=80.0,
        height_mm=12.0,
        price_eur=18.5,
        print_minutes=90,
        stl_bytes=b"stl",
        shape_count=1,
    )
    assert result.ok is True
    assert result.legacy_summary is None
    assert result.error is None


def test_preview_generation_result_to_api_dict() -> None:
    from core.generation_service import PreviewGenerationResult

    result = PreviewGenerationResult(
        ok=True,
        product_type="cutter",
        width_mm=80.0,
        height_mm=20.0,
        price_eur=39.0,
        print_minutes=45,
        stl_bytes=b"fake-stl",
        shape_count=1,
        warnings=["test"],
        legacy_summary=object(),
    )
    api = result.to_api_dict()

    assert api["ok"] is True
    assert api["product_type"] == "cutter"
    assert api["has_stl"] is True
    assert "legacy_summary" not in api
    assert "stl_bytes" not in api
    assert "mesh" not in api
    assert "preview_figure" not in api
    assert "info" not in api


def test_generate_preview_is_callable() -> None:
    from core import generation_service

    assert callable(generation_service.generate_preview)


@pytest.mark.parametrize("svg_bytes", [b"", b"not-a-valid-svg"])
def test_generate_preview_invalid_svg_returns_structured_error(
    monkeypatch: pytest.MonkeyPatch, svg_bytes: bytes
) -> None:
    """Erreur structurée sans génération lourde — order_system simulé."""
    import order_system
    from core.generation_service import (
        PreviewGenerationRequest,
        PreviewGenerationResult,
        generate_preview,
    )

    def _fail_on_bad_svg(**kwargs: object) -> object:
        payload = kwargs.get("svg_bytes")
        if not payload or payload == b"not-a-valid-svg":
            raise ValueError("SVG vide ou invalide.")
        raise AssertionError("unexpected svg_bytes in test")

    monkeypatch.setattr(order_system, "generate_preview_tool", _fail_on_bad_svg)

    req = PreviewGenerationRequest(
        product_type="cutter",
        svg_bytes=svg_bytes,
        width_mm=80.0,
        params=object(),
    )
    result = generate_preview(req)

    assert isinstance(result, PreviewGenerationResult)
    assert result.ok is False
    assert result.error
    assert result.product_type == "cutter"
    assert result.legacy_summary is None


def test_generate_preview_success_returns_preview_generation_result(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """PreviewGenerationResult léger + legacy_summary — sans génération lourde."""
    import order_system
    from core.generation_service import (
        PreviewGenerationRequest,
        PreviewGenerationResult,
        generate_preview,
    )

    class _FakeSummary:
        product_type = "cutter"
        width_mm = 80.0
        height_mm = 12.0
        price_eur = 19.0
        print_minutes = 90
        stl_bytes = b"stl-bytes"
        shape_count = 2

    monkeypatch.setattr(
        order_system,
        "generate_preview_tool",
        lambda **_kwargs: _FakeSummary(),
    )

    result = generate_preview(
        PreviewGenerationRequest(
            product_type="cutter",
            svg_bytes=b"<svg></svg>",
            width_mm=80.0,
            params=object(),
        )
    )

    assert isinstance(result, PreviewGenerationResult)
    assert result.ok is True
    assert result.width_mm == 80.0
    assert result.height_mm == 12.0
    assert result.price_eur == 19.0
    assert result.print_minutes == 90
    assert result.stl_bytes == b"stl-bytes"
    assert result.shape_count == 2
    assert result.legacy_summary is not None


def test_order_request_can_be_instantiated() -> None:
    """OrderRequest — champs client (Phase 5.3), sans app.py ni Streamlit."""
    from core.generation_service import OrderRequest, PreviewGenerationResult

    preview = PreviewGenerationResult(ok=True, product_type="stamp", width_mm=45.0)
    req = OrderRequest(
        preview_result=preview,
        legacy_summary=None,
        customer_name="Alice",
        customer_email="alice@example.com",
        customer_message="Merci !",
        source_name="motif.svg",
    )
    assert req.customer_name == "Alice"
    assert req.customer_email == "alice@example.com"
    assert req.customer_message == "Merci !"
    assert req.preview_result is preview
    assert req.legacy_summary is None


def test_order_request_result_can_be_instantiated() -> None:
    from core.generation_service import OrderRequestResult

    error_result = OrderRequestResult(ok=False, error="test_error")
    assert error_result.ok is False
    assert error_result.error == "test_error"
    assert error_result.order_id is None

    success_result = OrderRequestResult(
        ok=True,
        order_id="order_test_001",
        order_dir="/tmp/order_test_001",
        email_sent=True,
        warnings=["test warning"],
    )
    assert success_result.ok is True
    assert success_result.order_id == "order_test_001"
    assert success_result.warnings == ["test warning"]


def test_order_request_result_to_api_dict() -> None:
    import json

    from core.generation_service import OrderRequestResult

    result = OrderRequestResult(
        ok=True,
        order_id="order_test",
        order_dir="data/orders/order_test",
        email_sent=False,
        warnings=["smtp_not_configured"],
        error=None,
    )
    api = result.to_api_dict()

    assert api["ok"] is True
    assert api["order_id"] == "order_test"
    assert api["order_dir"] == "data/orders/order_test"
    assert api["email_sent"] is False
    assert api["warnings"] == ["smtp_not_configured"]
    assert "legacy_summary" not in api
    assert "preview_result" not in api
    json.dumps(api)


def test_submit_order_request_without_summary_returns_structured_error() -> None:
    """Phase 5.5 — pas d'exception, pas de data/orders, pas d'e-mail, pas de 3D."""
    from core.generation_service import (
        OrderRequest,
        OrderRequestResult,
        PreviewGenerationResult,
        submit_order_request,
    )

    requests = (
        OrderRequest(
            customer_name="Bob",
            customer_email="bob@example.com",
        ),
        OrderRequest(
            customer_name="Bob",
            customer_email="bob@example.com",
            preview_result=PreviewGenerationResult(
                ok=True,
                product_type="cutter",
                legacy_summary=None,
            ),
        ),
    )

    for req in requests:
        result = submit_order_request(req)
        assert isinstance(result, OrderRequestResult)
        assert result.ok is False
        assert result.error is not None
        assert "missing_generation_summary" in result.error
        assert result.order_id is None
        assert result.order_dir is None
        assert result.email_sent is None


def test_submit_order_request_missing_creation_params() -> None:
    from core.generation_service import OrderRequest, submit_order_request

    result = submit_order_request(
        OrderRequest(
            legacy_summary=object(),
            customer_name="Bob",
            customer_email="bob@example.com",
        )
    )
    assert result.ok is False
    assert result.error == "missing_order_creation_params"


def test_submit_order_request_reuses_draft_order(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Chemin brouillon draft — sans create_tool_order ni data/orders réel."""
    import order_system
    from core.generation_service import OrderRequest, submit_order_request

    order_dir = tmp_path / "order_test_draft"
    order_dir.mkdir()

    def _load_order_config(path: Path) -> dict | None:
        if path == order_dir:
            return {"status": "draft", "order_id": "order_test_draft"}
        return None

    def _update_customer(
        path: Path,
        prenom: str,
        email: str,
        message: str = "",
    ) -> dict:
        assert path == order_dir
        customer = {"prenom": prenom, "email": email}
        if message.strip():
            customer["message"] = message.strip()
        return {
            "order_id": "order_test_draft",
            "status": "ordered",
            "customer": customer,
        }

    def _send_email(path: Path, config: dict) -> tuple[bool, str]:
        assert path == order_dir
        return True, "E-mail de commande envoyé."

    create_called = {"value": False}

    def _create_tool_order(**_kwargs: object) -> object:
        create_called["value"] = True
        raise AssertionError("create_tool_order ne doit pas être appelé")

    monkeypatch.setattr(order_system, "load_order_config", _load_order_config)
    monkeypatch.setattr(order_system, "update_order_customer", _update_customer)
    monkeypatch.setattr(order_system, "create_tool_order", _create_tool_order)
    monkeypatch.setattr(
        "email_notify.send_order_email",
        _send_email,
    )

    result = submit_order_request(
        OrderRequest(
            legacy_summary=object(),
            saved_order_dir=str(order_dir),
            customer_name="Alice",
            customer_email="alice@example.com",
        )
    )

    assert result.ok is True
    assert result.order_id == "order_test_draft"
    assert result.order_dir == str(order_dir)
    assert result.email_sent is True
    assert create_called["value"] is False


def test_submit_order_request_forwards_customer_message(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """customer_message est transmis à update_order_customer."""
    import order_system
    from core.generation_service import OrderRequest, submit_order_request

    order_dir = tmp_path / "order_test_msg"
    order_dir.mkdir()
    captured: dict[str, str] = {}

    def _load_order_config(path: Path) -> dict | None:
        if path == order_dir:
            return {"status": "draft", "order_id": "order_test_msg"}
        return None

    def _update_customer(
        path: Path,
        prenom: str,
        email: str,
        message: str = "",
    ) -> dict:
        captured["message"] = message
        return {
            "order_id": "order_test_msg",
            "status": "ordered",
            "customer": {
                "prenom": prenom,
                "email": email,
                "message": message,
            },
        }

    monkeypatch.setattr(order_system, "load_order_config", _load_order_config)
    monkeypatch.setattr(order_system, "update_order_customer", _update_customer)
    monkeypatch.setattr(
        "email_notify.send_order_email",
        lambda _path, _config: (True, "ok"),
    )

    result = submit_order_request(
        OrderRequest(
            legacy_summary=object(),
            saved_order_dir=str(order_dir),
            customer_name="Alice",
            customer_email="alice@example.com",
            customer_message="Merci de vérifier les petits détails.",
        )
    )

    assert result.ok is True
    assert captured["message"] == "Merci de vérifier les petits détails."


def test_email_format_body_includes_customer_message() -> None:
    from email_notify import _format_body

    body = _format_body(
        {
            "order_id": "order_test",
            "customer": {
                "prenom": "Alice",
                "email": "alice@example.com",
                "message": "Pouvez-vous vérifier les petits détails ?",
            },
            "tool_settings": {},
        }
    )
    assert "Message client" in body
    assert "Pouvez-vous vérifier les petits détails ?" in body

    body_empty = _format_body(
        {
            "order_id": "order_test",
            "customer": {"prenom": "Alice", "email": "alice@example.com"},
            "tool_settings": {},
        }
    )
    assert "Message client" not in body_empty


def test_submit_order_request_create_path(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Chemin create_tool_order mocké — sans génération lourde."""
    import order_system
    from core.generation_service import OrderRequest, submit_order_request

    order_dir = tmp_path / "order_test_new"
    order_dir.mkdir()

    class _CreatedOrder:
        pass

    created = _CreatedOrder()
    created.order_dir = order_dir

    def _create_tool_order(**kwargs: object) -> _CreatedOrder:
        assert kwargs["product_type"] == "cutter"
        assert kwargs["svg_bytes"] == b"<svg></svg>"
        assert kwargs["params"] is not None
        return created

    def _update_customer(
        path: Path,
        prenom: str,
        email: str,
        message: str = "",
    ) -> dict:
        customer = {"prenom": prenom, "email": email}
        if message.strip():
            customer["message"] = message.strip()
        return {
            "order_id": "order_test_new",
            "status": "ordered",
            "customer": customer,
        }

    def _send_email(_path: Path, _config: dict) -> tuple[bool, str]:
        return False, "Configuration SMTP absente."

    monkeypatch.setattr(order_system, "create_tool_order", _create_tool_order)
    monkeypatch.setattr(order_system, "update_order_customer", _update_customer)
    monkeypatch.setattr(
        "email_notify.send_order_email",
        _send_email,
    )

    class _Summary:
        product_type = "cutter"
        width_mm = 80.0
        fine_details = False

    result = submit_order_request(
        OrderRequest(
            legacy_summary=_Summary(),
            customer_name="Bob",
            customer_email="bob@example.com",
            svg_bytes=b"<svg></svg>",
            params=object(),
        )
    )

    assert result.ok is True
    assert result.order_id == "order_test_new"
    assert result.order_dir == str(order_dir)
    assert result.email_sent is False
    assert result.warnings == ["Configuration SMTP absente."]


def test_generation_service_legacy_stubs_raise() -> None:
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
    saved = SavedOrderResult(
        order_id="order_test",
        storage_path="/tmp/order_test",
        estimate=estimate,
        preview=result,
    )
    assert saved.preview.order_id == "preview"

    with pytest.raises(NotImplementedError):
        generate_preview(req)
    with pytest.raises(NotImplementedError):
        create_order(order_req)


# ── storage_service ──────────────────────────────────────────────────────────


def test_storage_file_helpers(tmp_path: Path) -> None:
    from core.storage_service import file_exists, read_bytes, save_bytes_to_path

    target = tmp_path / "nested" / "sample.bin"
    payload = b"cutterlab-smoke-test"

    stored = save_bytes_to_path(target, payload)
    assert stored.name == "sample.bin"
    assert stored.size_bytes == len(payload)
    assert file_exists(target)
    assert read_bytes(target) == payload
    assert not file_exists(tmp_path / "missing.bin")


def test_storage_service_legacy_stubs_raise() -> None:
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
    draft = PersistDraftRequest(
        order_id=None,
        product_type="stamp",
        source_type="svg",
        file_name="motif.svg",
        fine_details=False,
        tool_settings={"relief": "Standard"},
        bundle=bundle,
    )
    item = OrderListItem(
        order_id="order_test",
        created_at="2026-06-09T12:00:00Z",
        product_type="stamp",
        product_label="Tampon",
        file_name="motif.svg",
        width_mm=45.0,
        status="draft",
        watertight=True,
        storage_path="/tmp/order_test",
    )
    update = UpdateCustomerRequest(
        storage_path="/tmp/order_test",
        customer=CustomerInfo(name="Alice", email="alice@example.com"),
    )
    assert item.preview_png_path is None
    assert update.status is OrderStatus.REQUEST_SENT

    with pytest.raises(NotImplementedError):
        save_order_bundle(bundle)
    with pytest.raises(NotImplementedError):
        persist_draft_order(draft)
    with pytest.raises(NotImplementedError):
        load_order_config("/tmp/order_test")
    with pytest.raises(NotImplementedError):
        list_orders(limit=5)
    with pytest.raises(NotImplementedError):
        update_order_customer(update)


# ── order_model ──────────────────────────────────────────────────────────────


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
    assert order.status is OrderStatus.DRAFT

    files = GeneratedFiles(stl_bytes=b"stl", config_json={"width_mm": 80.0})
    assert files.preview_png_bytes is None


def test_order_model_serialization() -> None:
    """Étape 9.7 — to_dict() produit des dicts JSON-sérialisables."""
    import json

    from core.order_model import (
        CustomerInfo,
        GeneratedFiles,
        Order,
        OrderStatus,
        ProductConfig,
    )

    customer = CustomerInfo(name="Alice", email="alice@example.com", message="Hi")
    product = ProductConfig(
        product_type="cutter",
        width_mm=80.0,
        height_mm=20.0,
        depth_label="medium",
        fine_details=True,
    )
    files = GeneratedFiles(
        stl_bytes=b"stl",
        source_svg_bytes=b"<svg/>",
        config_json={"width_mm": 80.0},
    )
    order = Order(
        order_id="order_test_001",
        customer=customer,
        product=product,
        status=OrderStatus.REQUEST_SENT,
        created_at="2026-06-09T12:00:00Z",
        price_eur=39.0,
        print_minutes=45,
    )

    customer_dict = customer.to_dict()
    product_dict = product.to_dict()
    files_dict = files.to_dict()
    order_dict = order.to_dict()

    assert isinstance(customer_dict, dict)
    assert isinstance(product_dict, dict)
    assert isinstance(files_dict, dict)
    assert isinstance(order_dict, dict)

    json.dumps(customer_dict)
    json.dumps(product_dict)
    json.dumps(files_dict)
    json.dumps(order_dict)

    assert isinstance(order_dict["status"], str)
    assert order_dict["status"] == "request_sent"
    assert order_dict["status"] == OrderStatus.REQUEST_SENT.value

    for status in OrderStatus:
        serialized = Order(
            order_id="order_test",
            customer=customer,
            product=product,
            status=status,
            created_at="2026-06-09T12:00:00Z",
        ).to_dict()
        assert isinstance(serialized["status"], str)
        assert serialized["status"] == status.value
        json.dumps(serialized)


# ── Intégration order_system (non régression) ────────────────────────────────


def test_order_system_uses_core_pricing() -> None:
    import order_system
    from core import pricing

    source = (ROOT / "order_system.py").read_text(encoding="utf-8")
    assert "from core.pricing import" in source
    assert order_system.estimate_price is pricing.estimate_price
    assert order_system.PriceEstimate is pricing.PriceEstimate


def test_order_system_legacy_models_unchanged() -> None:
    import order_system

    assert hasattr(order_system, "GenerationSummary")
    assert hasattr(order_system, "OrderHistoryItem")
    source = (ROOT / "order_system.py").read_text(encoding="utf-8")
    assert "from core.order_model import" not in source


def test_order_system_unchanged_entrypoint() -> None:
    import order_system

    assert callable(order_system.generate_preview_tool)
    assert callable(order_system.create_tool_order)
    source = (ROOT / "order_system.py").read_text(encoding="utf-8")
    assert "def estimate_price(" not in source
    assert "class PriceEstimate" not in source


def main() -> int:
    import pytest as _pytest

    print("Smoke tests core/ — pytest\n")
    return _pytest.main([__file__, "-q"])


if __name__ == "__main__":
    raise SystemExit(main())
