"""
Smoke tests post-refonte UX — sans lancer Streamlit.
Lancer : python tests/test_ux_smoke.py
"""

from __future__ import annotations

import ast
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


REQUIRED_APP_FUNCTIONS = (
    "creation_view",
    "render_create_view",
    "render_shop_view",
    "render_projects_view",
    "render_contact_view",
    "home_view",
    "gallery_view",
    "_render_stage_preview",
    "_render_stage_preview_controls",
    "_render_stage_upload",
    "_render_stage_shape_detection_issue",
    "_render_stage_contour_validation",
    "_render_stage_generation_issue",
    "_render_adjust_drawing_panel",
    "_render_panel_inputs",
    "_render_panel_actions",
    "_render_panel_settings_group",
    "_render_final_panel",
    "_render_quick_settings",
    "_run_pipeline",
    "_inject_mobile_styles",
    "_photo_needs_shape_help",
    "_preparation_message",
    "_render_mvp_step_progress",
    "_resolve_mvp_step_index",
    "_render_projects_disabled_fallback",
)

REMOVED_APP_FUNCTIONS = (
    "_run_instant_configurator",
    "_render_config_panel",
    "_render_sticky_preview_column",
    "_render_tool_chips",
    "_render_import_bar",
    "_render_hero_preview",
    "_render_compact_tool_selector",
)


def _app_function_names() -> set[str]:
    tree = ast.parse((ROOT / "app.py").read_text(encoding="utf-8"))
    return {
        node.name
        for node in ast.walk(tree)
        if isinstance(node, ast.FunctionDef)
    }


def test_app_structure() -> None:
    names = _app_function_names()
    missing = [name for name in REQUIRED_APP_FUNCTIONS if name not in names]
    if missing:
        raise AssertionError(f"Fonctions manquantes dans app.py: {missing}")
    stale = [name for name in REMOVED_APP_FUNCTIONS if name in names]
    if stale:
        raise AssertionError(f"Code mort encore présent: {stale}")
    print("  OK structure app.py (fonctions création / vues)")


def test_ui_theme() -> None:
    import ui_theme

    assert ui_theme.ORDER_MVP_TRUST_MSG == (
        "Chaque demande est vérifiée manuellement avant fabrication. "
        "Si votre dessin pose problème, nous vous recontactons avant impression. "
        "Aucun paiement n'est demandé maintenant."
    )
    assert ui_theme.ORDER_MVP_DOCK_TRUST_HINT == (
        "Fichier vérifié avant fabrication."
    )
    assert ui_theme.ORDER_CTA_LABEL == "Envoyer une demande de commande"
    mvp_user_text = " ".join(
        (
            ui_theme.ORDER_CTA_LABEL,
            ui_theme.ORDER_CONFIRMED_MSG,
            ui_theme.ORDER_DIALOG_TRUST_LINE,
            ui_theme.ORDER_DIALOG_FOLLOWUP,
            ui_theme.preview_status_ready_text(mvp_mode=True),
        )
    ).lower()
    for forbidden in (
        "télécharger",
        "prêt à imprimer",
        " stl",
        "fichier à imprimer",
        "stripe",
    ):
        assert forbidden not in mvp_user_text, f"mot interdit MVP: {forbidden}"
    download_labels = " ".join(
        (
            ui_theme.LABEL_DOWNLOAD_PRINT,
            ui_theme.GALLERY_ACTION_DOWNLOAD,
            ui_theme.GALLERY_READY_TO_PRINT,
        )
    ).lower()
    assert "télécharger" in download_labels
    assert len(ui_theme.STEP_TITLES) == 5
    assert ui_theme.STEP_TITLES[0] == "Choisissez"
    assert ui_theme.STEP_TITLES[4] == "Envoyez"
    progress_html = ui_theme.mvp_step_progress_html(ui_theme.STEP_TITLES, 2)
    assert "sa-mvp-step is-active" in progress_html
    assert "Vérifiez" in progress_html
    compact_html = ui_theme.mvp_step_progress_compact_html(ui_theme.STEP_TITLES, 2)
    assert "Étape 3/5" in compact_html
    assert "Vérifiez" in compact_html
    assert "recontactons par e-mail" in ui_theme.ORDER_CONFIRMED_MSG.lower()
    order_text = " ".join(
        (
            ui_theme.ORDER_CTA_LABEL,
            ui_theme.ORDER_CONFIRMED_MSG,
            ui_theme.ORDER_CONFIRMED_EMAIL_FALLBACK,
        )
    ).lower()
    for forbidden in ("solidité", "poignée", "renfort"):
        assert forbidden not in order_text, f"mot interdit: {forbidden}"
    assert ui_theme.PREVIEW_STATUS_GENERATING == "Génération de l'aperçu 3D…"
    preview_msgs = " ".join(
        (
            ui_theme.PREVIEW_STATUS_PREPARING,
            ui_theme.PREVIEW_STATUS_GENERATING,
            ui_theme.PREVIEW_STATUS_READY,
        )
    ).lower()
    for forbidden in ("solidité", "poignée", "structure", "renfort"):
        assert forbidden not in preview_msgs, f"mot interdit: {forbidden}"
    assert ui_theme.CONTOUR_DETECTED_TITLE == "Contour détecté"
    contour_text = ui_theme.CONTOUR_DETECTED_LEAD.lower()
    for forbidden in ("solidité", "poignée", "structure", "renfort"):
        assert forbidden not in contour_text, f"mot interdit: {forbidden}"
    assert ui_theme.LABEL_VIEW_STRUCTURE == "Voir l'intérieur de l'outil"
    assert ui_theme.LABEL_STAMP_HANDLE == "Poignée"
    assert "poignée" not in ui_theme.help_size_text(mvp_mode=True).lower()
    assert "poignée" in ui_theme.help_size_text(mvp_mode=False).lower()
    assert ui_theme.LABEL_DOWNLOAD_PRINT == "Télécharger pour imprimer"
    assert ui_theme.CREATE_PAGE_TITLE == "Créez un emporte-pièce ou un tampon sur mesure"
    assert ui_theme.CREATE_HOW_IT_WORKS_TITLE == "Comment ça marche ?"
    assert len(ui_theme.CREATE_HOW_IT_WORKS_STEPS) == 5
    how_text = " ".join(ui_theme.CREATE_HOW_IT_WORKS_STEPS).lower()
    for forbidden in ("solidité", "poignée", "structure", "renfort"):
        assert forbidden not in how_text, f"mot interdit dans le parcours MVP: {forbidden}"
    assert ui_theme.EXAMPLE_CARD_CTA == "Essayer"
    css = ui_theme.theme_css() + ui_theme.modern_shell_css()
    assert len(css) > 5000, "CSS trop court"
    for marker in (
        "cutterlab-creation-stage",
        "cutterlab-bottom-control-panel",
        "cl-final-panel-zone",
        "cl-final-panel",
        "cl-final-settings-card",
        "cl-final-bottom-row",
        "cl-final-price-card",
        "cl-final-cta-card",
        "cl-final-cta-button",
        "cl-final-panel-end",
        "cl-stage-shape-issue",
        "cutterlab-adjust-drawer",
        "sa-stage-upload",
        "sa-shop-page",
        "sa-nav-item-wrap",
        "sa-create-how-it-works",
        "cl-stage-contour-validation",
        "cl-contour-validation-inner",
        "cl-contour-validation-preview",
        "cl-contour-validation-actions",
        "cl-creation-stack",
        "cl-creation-panel-actions",
        "cl-order-dialog-fields",
        "cl-order-dialog-actions",
        "cl-order-dialog-lead",
        "cl-order-dialog-trust",
        "cl-order-dialog-followup",
        "cl-order-form",
        "sa-order-dialog",
        "cl-stage-preview-ready",
        "cl-panel-cta-zone",
        "cl-mvp-order-trust",
        "cl-notice",
        "cl-notice--compact",
        "cl-projects-disabled-fallback",
        "cl-projects-unavailable",
        "sa-mvp-steps",
        "cl-topbar",
        "cl-topbar-zone",
        "cl-topbar-end",
        "cl-stepbar",
        "cl-stepbar-marker",
    ):
        assert marker in css, f"marqueur CSS absent: {marker}"
    for dead in (
        "cutterlab-tool-chips",
        "cutterlab-preview-sticky-marker",
        "cutterlab-hero-slot",
        "cutterlab-import-zone",
    ):
        assert dead not in css, f"CSS mort encore présent: {dead}"
    print("  OK ui_theme (libellés + CSS création, sans legacy)")


def test_inject_mobile_styles_source() -> None:
    source = (ROOT / "app.py").read_text(encoding="utf-8")
    start = source.index("def _inject_mobile_styles")
    end = source.index("\ndef _render_footer", start)
    block = source[start:end]
    assert "theme_css()" in block and "modern_shell_css()" in block
    assert "[data-testid=\"stSidebar\"]" not in block, "CSS inline encore dans app.py"
    print("  OK _inject_mobile_styles délégué à ui_theme")


def test_public_stl_download_guards() -> None:
    """Audit 1.3.1 / 1.3.2 — aucun widget download si flag désactivé."""
    import config

    assert config.ENABLE_PUBLIC_STL_DOWNLOAD is False
    assert config.public_stl_download_enabled() is False
    assert config.public_download_wording_visible() is False
    source = (ROOT / "app.py").read_text(encoding="utf-8")
    assert source.count("st.download_button") == 2, (
        "Attendu : 2 st.download_button publics (#1 preview, #2 galerie)"
    )
    guarded_functions = (
        "_render_stl_download",
        "_render_gallery_card",
    )
    for fn_name in guarded_functions:
        start = source.index(f"def {fn_name}")
        next_def = source.index("\ndef ", start + 1)
        block = source[start:next_def]
        assert "public_stl_download_enabled()" in block, (
            f"{fn_name} doit vérifier public_stl_download_enabled()"
        )
    card_start = source.index("def _gallery_card_html")
    card_end = source.index("\ndef ", card_start + 1)
    card_block = source[card_start:card_end]
    assert "public_download_wording_visible()" in card_block, (
        "_gallery_card_html doit vérifier public_download_wording_visible()"
    )
    # _render_panel_actions : _render_stl_download uniquement si show_stl
    panel_start = source.index("def _render_panel_actions")
    panel_end = source.index("\ndef ", panel_start + 1)
    panel_block = source[panel_start:panel_end]
    assert "show_stl = config.public_stl_download_enabled()" in panel_block
    for call in ("if show_stl:", "if show_order and show_stl:", "elif show_stl:"):
        assert call in panel_block
    assert "1.3.2" in source
    order_start = source.index("def _render_order_block")
    order_end = source.index("\ndef ", order_start + 1)
    order_block = source[order_start:order_end]
    assert "ORDER_CTA_LABEL" in order_block
    assert "_render_mvp_order_dock_hint" not in source
    print("  OK 1.3.2 — 2 download_button gardés, jamais rendus si flag False")


def test_public_stl_download_flag_toggle() -> None:
    """ENABLE_PUBLIC_STL_DOWNLOAD + MVP_MODE pilotent le download public."""
    import config

    original_download = config.ENABLE_PUBLIC_STL_DOWNLOAD
    original_mvp = config.MVP_MODE
    try:
        config.MVP_MODE = False
        config.ENABLE_PUBLIC_STL_DOWNLOAD = True
        assert config.public_stl_download_enabled() is True
        assert config.public_download_wording_visible() is True
        config.MVP_MODE = True
        assert config.public_stl_download_enabled() is False
        assert config.public_download_wording_visible() is False
        config.ENABLE_PUBLIC_STL_DOWNLOAD = False
        config.MVP_MODE = False
        assert config.public_stl_download_enabled() is False
    finally:
        config.ENABLE_PUBLIC_STL_DOWNLOAD = original_download
        config.MVP_MODE = original_mvp
    print("  OK flags ENABLE_PUBLIC_STL_DOWNLOAD / MVP_MODE pilotent le download public")


def test_projects_public_guards() -> None:
    """Audit 1.4 — Mes projets masqué en MVP sans authentification."""
    import config

    assert config.ENABLE_PROJECTS is False
    assert config.projects_public_enabled() is False
    source = (ROOT / "app.py").read_text(encoding="utf-8")
    for fn_name in (
        "_nav_item_enabled",
        "_is_app_view_allowed",
        "render_projects_view",
        "_render_gallery_card",
    ):
        start = source.index(f"def {fn_name}")
        next_def = source.index("\ndef ", start + 1)
        block = source[start:next_def]
        assert "projects_public_enabled()" in block, (
            f"{fn_name} doit vérifier projects_public_enabled()"
        )
    assert "list_orders" in source
    projects_start = source.index("def render_projects_view")
    projects_end = source.index("\ndef ", projects_start + 1)
    projects_block = source[projects_start:projects_end]
    guard_pos = projects_block.index("if not config.projects_public_enabled()")
    list_pos = projects_block.index("list_orders")
    assert guard_pos < list_pos, (
        "render_projects_view doit garer avant list_orders"
    )
    assert "return" in projects_block[guard_pos:list_pos]
    assert "_render_projects_disabled_fallback" in projects_block
    assert "1.4" in source
    original_projects = config.ENABLE_PROJECTS
    original_mvp = config.MVP_MODE
    try:
        config.MVP_MODE = False
        config.ENABLE_PROJECTS = True
        assert config.projects_public_enabled() is True
        config.MVP_MODE = True
        assert config.projects_public_enabled() is False
        config.ENABLE_PROJECTS = False
        config.MVP_MODE = False
        assert config.projects_public_enabled() is False
    finally:
        config.ENABLE_PROJECTS = original_projects
        config.MVP_MODE = original_mvp
    print("  OK 1.4 — Mes projets gardé, code galerie conservé")


def _extract_app_function(source: str, name: str) -> str:
    match = re.search(rf"^def {name}\(.*?(?=^def |\Z)", source, re.M | re.S)
    if not match:
        raise AssertionError(f"corps introuvable: {name}")
    return match.group(0)


def test_projects_nav_entry() -> None:
    """1.4.1 — « Mes projets » absent de la navigation en MVP."""
    import config

    source = (ROOT / "app.py").read_text(encoding="utf-8")
    projects_item = next(i for i in config.NAV_ITEMS if i.id == "projects")
    assert projects_item.label == "Mes projets"
    assert projects_item.view == config.VIEW_PROJECTS

    ns: dict = {"config": config}
    for fn_name in ("_nav_item_enabled", "_visible_nav_items"):
        exec(_extract_app_function(source, fn_name), ns)

    original_mvp = config.MVP_MODE
    original_projects = config.ENABLE_PROJECTS
    original_shop = config.ENABLE_SHOP
    try:
        config.MVP_MODE = True
        config.ENABLE_PROJECTS = False
        mvp_nav_ids = [item.id for item in ns["_visible_nav_items"]()]
        assert "projects" not in mvp_nav_ids
        assert "create" in mvp_nav_ids
        assert "contact" in mvp_nav_ids

        config.MVP_MODE = False
        config.ENABLE_PROJECTS = False
        assert "projects" not in [item.id for item in ns["_visible_nav_items"]()]

        config.MVP_MODE = False
        config.ENABLE_PROJECTS = True
        config.ENABLE_SHOP = True
        full_nav_ids = [item.id for item in ns["_visible_nav_items"]()]
        assert "projects" in full_nav_ids
        assert "create" in full_nav_ids
        assert "contact" in full_nav_ids
        assert "shop" in full_nav_ids
    finally:
        config.MVP_MODE = original_mvp
        config.ENABLE_PROJECTS = original_projects
        config.ENABLE_SHOP = original_shop

    topnav_start = source.index("def _render_header_row")
    topnav_end = source.index("\ndef ", topnav_start + 1)
    topnav_block = source[topnav_start:topnav_end]
    assert "_visible_nav_items()" in topnav_block
    assert "_MVP_NAV_IDS" not in source
    assert 'args=(_VIEW_PROJECTS,' not in topnav_block
    set_view_start = source.index("def _set_view")
    set_view_end = source.index("\ndef ", set_view_start + 1)
    set_view_block = source[set_view_start:set_view_end]
    assert "_is_app_view_allowed(view)" in set_view_block
    print("  OK 1.4.1 — Mes projets absent de la navigation en MVP")


def test_projects_view_access() -> None:
    """1.4.2 — accès direct à VIEW_PROJECTS bloqué en MVP."""
    import config

    source = (ROOT / "app.py").read_text(encoding="utf-8")
    ns: dict = {
        "config": config,
        "_VIEW_CREATE": config.VIEW_CREATE,
        "_VIEW_SHOP": config.VIEW_SHOP,
        "_VIEW_PROJECTS": config.VIEW_PROJECTS,
    }

    class _SessionState:
        def __init__(self, app_view: str) -> None:
            self._data = {"app_view": app_view}

        def get(self, key: str, default=None):
            return self._data.get(key, default)

        def __setitem__(self, key: str, value) -> None:
            self._data[key] = value

    for fn_name in ("_is_app_view_allowed", "_resolve_app_view"):
        exec(_extract_app_function(source, fn_name), ns)

    original_mvp = config.MVP_MODE
    original_projects = config.ENABLE_PROJECTS
    original_shop = config.ENABLE_SHOP
    try:
        config.MVP_MODE = True
        config.ENABLE_PROJECTS = False
        assert ns["_is_app_view_allowed"](config.VIEW_PROJECTS) is False
        assert ns["_is_app_view_allowed"](config.VIEW_SHOP) is False
        assert ns["_is_app_view_allowed"](config.VIEW_CREATE) is True

        ns["st"] = type("st", (), {})()
        ns["st"].session_state = _SessionState(config.VIEW_PROJECTS)
        assert ns["_resolve_app_view"]() == config.VIEW_CREATE

        ns["st"].session_state = _SessionState(config.LEGACY_VIEW_GALLERY)
        assert ns["_resolve_app_view"]() == config.VIEW_CREATE

        config.MVP_MODE = False
        config.ENABLE_PROJECTS = False
        assert ns["_is_app_view_allowed"](config.VIEW_PROJECTS) is False

        config.MVP_MODE = False
        config.ENABLE_PROJECTS = True
        config.ENABLE_SHOP = True
        assert ns["_is_app_view_allowed"](config.VIEW_PROJECTS) is True
        ns["st"].session_state = _SessionState(config.VIEW_PROJECTS)
        assert ns["_resolve_app_view"]() == config.VIEW_PROJECTS
    finally:
        config.MVP_MODE = original_mvp
        config.ENABLE_PROJECTS = original_projects
        config.ENABLE_SHOP = original_shop

    dispatch = source.split("# ── Dispatch ──")[1]
    assert "_active_view = _resolve_app_view()" in dispatch
    assert "st.session_state.app_view = _active_view" in dispatch
    assert "elif _active_view == _VIEW_PROJECTS:" in dispatch
    print("  OK 1.4.2 — accès direct projects/gallery redirigé vers Créer en MVP")


def test_projects_gallery_ctas_hidden() -> None:
    """1.4.3 — aucun CTA/texte galerie visible en MVP."""
    import config
    import ui_theme

    source = (ROOT / "app.py").read_text(encoding="utf-8")

    def _function_block(name: str) -> str:
        start = source.index(f"def {name}")
        end = source.index("\ndef ", start + 1)
        return source[start:end]

    for public_view in ("render_create_view", "creation_view"):
        block = _function_block(public_view)
        for token in ("GALLERY_", "list_orders", "_reedit_order", "VIEW_PROJECTS"):
            assert token not in block, (
                f"{token} ne doit pas apparaître dans {public_view}"
            )
    create_block = _function_block("render_create_view")
    assert "_show_projects_disabled_notice" in create_block
    assert "_render_projects_disabled_fallback" in create_block

    gallery_constants = (
        ui_theme.GALLERY_LEAD,
        ui_theme.GALLERY_CTA_NEW,
        ui_theme.GALLERY_CTA_START,
        ui_theme.GALLERY_EMPTY_TITLE,
        ui_theme.GALLERY_EMPTY_BODY,
        ui_theme.GALLERY_ACTION_EDIT,
        ui_theme.GALLERY_ACTION_DOWNLOAD,
        ui_theme.GALLERY_READY_TO_PRINT,
    )
    assert all(isinstance(text, str) and text for text in gallery_constants)

    card_block = _function_block("_render_gallery_card")
    assert "if not config.projects_public_enabled():" in card_block
    assert card_block.index("if not config.projects_public_enabled()") < card_block.index(
        "GALLERY_ACTION_EDIT"
    )

    card_html_block = _function_block("_gallery_card_html")
    assert "public_download_wording_visible()" in card_html_block

    assert config.MVP_MODE is True
    assert config.projects_public_enabled() is False
    assert config.public_stl_download_enabled() is False

    topnav_block = _function_block("_render_header_row")
    assert "_visible_nav_items()" in topnav_block
    assert "for col, item in zip(nav_cols, nav_items)" in topnav_block
    assert "GALLERY_" not in topnav_block

    print("  OK 1.4.3 — CTA galerie confinés hors page Créer / MVP")


def test_projects_disabled_fallback() -> None:
    """1.4.4 — fallback Mes projets : redirection Créer + message, sans list_orders."""
    import config
    import ui_theme

    source = (ROOT / "app.py").read_text(encoding="utf-8")
    assert ui_theme.PROJECTS_DISABLED_MSG == (
        "Les projets sauvegardés arriveront dans une prochaine version. "
        "Pour cette version de test, créez un nouvel outil ou contactez-nous."
    )
    assert ui_theme.PROJECTS_DISABLED_CTA == "Créer un outil"

    resolve_block = _extract_app_function(source, "_resolve_app_view")
    assert "_show_projects_disabled_notice" in resolve_block
    assert "_VIEW_PROJECTS" in resolve_block

    set_view_block = _extract_app_function(source, "_set_view")
    assert "_show_projects_disabled_notice" in set_view_block

    fallback_block = _extract_app_function(source, "_render_projects_disabled_fallback")
    assert "PROJECTS_DISABLED_MSG" in fallback_block
    assert "PROJECTS_DISABLED_CTA" in fallback_block
    assert "list_orders" not in fallback_block

    ns: dict = {
        "config": config,
        "_VIEW_CREATE": config.VIEW_CREATE,
        "_VIEW_PROJECTS": config.VIEW_PROJECTS,
        "_VIEW_SHOP": config.VIEW_SHOP,
    }

    class _SessionState:
        def __init__(self, app_view: str) -> None:
            self._data = {"app_view": app_view}

        def get(self, key: str, default=None):
            return self._data.get(key, default)

        def __setitem__(self, key: str, value) -> None:
            self._data[key] = value

    for fn_name in ("_is_app_view_allowed", "_resolve_app_view"):
        exec(_extract_app_function(source, fn_name), ns)

    original_mvp = config.MVP_MODE
    original_projects = config.ENABLE_PROJECTS
    try:
        config.MVP_MODE = True
        config.ENABLE_PROJECTS = False
        session = _SessionState(config.VIEW_PROJECTS)
        ns["st"] = type("st", (), {"session_state": session})()
        assert ns["_resolve_app_view"]() == config.VIEW_CREATE
        assert session._data.get("_show_projects_disabled_notice") is True
    finally:
        config.MVP_MODE = original_mvp
        config.ENABLE_PROJECTS = original_projects

    print("  OK 1.4.4 — fallback Mes projets sans exposition galerie")


def test_platform_config() -> None:
    import config
    import presets

    assert len(config.NAV_ITEMS) == 4
    assert config.NAV_ITEMS[0].label == "Créer"
    assert config.public_stl_download_enabled() is False
    assert config.public_download_wording_visible() is False
    assert config.projects_public_enabled() is False
    assert config.ENABLE_MANUAL_ORDER_REQUEST is True
    assert config.normalize_app_view("home") == config.VIEW_CREATE
    assert config.normalize_app_view("gallery") == config.VIEW_PROJECTS
    assert len(config.SHOP_CATEGORIES) == 4
    assert len(config.SHOP_PRODUCTS) >= 5

    ids = [tool.id for tool in presets.TOOL_OPTIONS]
    assert ids == [
        "cutter",
        "stamp",
        "rib_tool",
        "handle_form_tool",
        "footring",
        "texture_roller",
    ]
    rib = presets.get_tool_by_id("rib_tool")
    assert rib is not None
    assert rib.product_family == "profile_core"
    assert rib.future_engine == "rib_tool"
    handle = presets.get_tool_by_id("handle_form_tool")
    assert handle is not None
    assert handle.product_family == "profile_core"
    assert handle.future_engine == "handle_form_tool"
    print("  OK config / presets plateforme")


def main() -> int:
    tests = (
        test_app_structure,
        test_platform_config,
        test_public_stl_download_guards,
        test_public_stl_download_flag_toggle,
        test_projects_public_guards,
        test_projects_nav_entry,
        test_projects_view_access,
        test_projects_gallery_ctas_hidden,
        test_projects_disabled_fallback,
        test_ui_theme,
        test_inject_mobile_styles_source,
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
    print("Smoke tests UX OK.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
