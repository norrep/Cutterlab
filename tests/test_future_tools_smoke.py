"""
Smoke tests futurs outils profil — sans lancer Streamlit.
Lancer : python tests/test_future_tools_smoke.py
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def test_registry() -> None:
    from tools.registry import FUTURE_TOOL_PACKAGES, PROFILE_CORE_PACKAGE

    assert FUTURE_TOOL_PACKAGES["rib_tool"] == "tools.rib_tool"
    assert FUTURE_TOOL_PACKAGES["handle_form_tool"] == "tools.handle_form_tool"
    assert PROFILE_CORE_PACKAGE == "tools.profile_core"
    print("  OK tools.registry")


def test_rib_tool_placeholders() -> None:
    from tools.rib_tool import engine, presets, preview, ux

    assert "Rib de tournage" in engine.__doc__
    assert "bord actif" in engine.__doc__.lower()
    assert len(presets.RIB_FUTURE_SETTINGS) == 7
    labels = [s.label for s in presets.RIB_FUTURE_SETTINGS]
    assert labels == [
        "Longueur",
        "Hauteur",
        "Épaisseur",
        "Rigidité",
        "Bord actif",
        "Trou de suspension",
        "Arrondi des bords",
    ]
    assert preview.__doc__ and "preview" in preview.__doc__.lower()
    assert ux.TOOL_ID == "rib_tool"
    assert ux.TOOL_LABEL == "Rib de tournage"
    assert "colombin" not in ux.COMING_SOON_LEAD.lower()
    print("  OK tools.rib_tool")


def test_handle_form_tool_placeholders() -> None:
    from tools.handle_form_tool import engine, presets, preview, ux

    assert "Forme de poignée" in engine.__doc__ or "poignée" in engine.__doc__.lower()
    assert "colombin" in engine.__doc__.lower()
    assert "moule" in engine.__doc__.lower()
    assert len(presets.HANDLE_FORM_FUTURE_SETTINGS) == 7
    labels = [s.label for s in presets.HANDLE_FORM_FUTURE_SETTINGS]
    assert labels == [
        "Longueur",
        "Largeur du colombin",
        "Courbure",
        "Profondeur de gorge",
        "Base stable",
        "Arrondi doux",
        "Surface lisse",
    ]
    assert preview.__doc__ and "preview" in preview.__doc__.lower()
    assert ux.TOOL_ID == "handle_form_tool"
    assert ux.TOOL_LABEL == "Forme de poignée"
    assert "colombin" in ux.COMING_SOON_LEAD.lower()
    print("  OK tools.handle_form_tool")


def test_profile_core_placeholder() -> None:
    from tools.profile_core import profile_drawing

    assert profile_drawing.__doc__ and "profil" in profile_drawing.__doc__.lower()
    print("  OK tools.profile_core")


def test_presets_link_future_engines() -> None:
    from tools.registry import FUTURE_TOOL_PACKAGES

    source = (ROOT / "presets.py").read_text(encoding="utf-8")
    for tool_id in ("rib_tool", "handle_form_tool"):
        assert tool_id in FUTURE_TOOL_PACKAGES
        assert f'id="{tool_id}"' in source
        assert f'future_engine="{tool_id}"' in source
    assert source.count('product_family="profile_core"') >= 2
    assert "Rib de tournage" in source
    assert "Forme de poignée" in source
    assert "profile_tool" not in source
    print("  OK presets / tools (outils UX separes)")


def main() -> int:
    tests = (
        test_registry,
        test_rib_tool_placeholders,
        test_handle_form_tool_placeholders,
        test_profile_core_placeholder,
        test_presets_link_future_engines,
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
    print("Tous les tests futurs outils OK.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
