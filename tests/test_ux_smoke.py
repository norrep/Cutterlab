"""
Smoke tests post-refonte UX — sans lancer Streamlit.
Lancer : python tests/test_ux_smoke.py
"""

from __future__ import annotations

import ast
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


REQUIRED_APP_FUNCTIONS = (
    "creation_view",
    "home_view",
    "gallery_view",
    "_render_stage_preview",
    "_render_stage_preview_controls",
    "_render_stage_upload",
    "_render_stage_shape_detection_issue",
    "_render_stage_generation_issue",
    "_render_adjust_drawing_drawer",
    "_render_panel_inputs",
    "_render_panel_actions",
    "_render_compact_tool_selector",
    "_render_panel_settings_group",
    "_render_quick_settings",
    "_run_pipeline",
    "_inject_mobile_styles",
    "_photo_needs_shape_help",
    "_preparation_message",
)

REMOVED_APP_FUNCTIONS = (
    "_run_instant_configurator",
    "_render_config_panel",
    "_render_sticky_preview_column",
    "_render_tool_chips",
    "_render_import_bar",
    "_render_hero_preview",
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

    assert ui_theme.LABEL_RESISTANCE == "Solidité", ui_theme.LABEL_RESISTANCE
    assert ui_theme.LABEL_VIEW_STRUCTURE == "Voir l'intérieur de l'outil"
    assert ui_theme.LABEL_STAMP_HANDLE == "Poignée"
    assert ui_theme.LABEL_DOWNLOAD_PRINT == "Télécharger pour imprimer"
    css = ui_theme.theme_css() + ui_theme.modern_shell_css()
    assert len(css) > 5000, "CSS trop court"
    for marker in (
        "cutterlab-creation-stage",
        "cutterlab-bottom-control-panel",
        "cl-stage-shape-issue",
        "cutterlab-adjust-drawer",
        "sa-stage-upload",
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


def main() -> int:
    tests = (
        test_app_structure,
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
