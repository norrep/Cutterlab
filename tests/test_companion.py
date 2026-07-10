"""Tests Sprint 6.5.1 ter — Cutterlab Companion."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def test_build_companion_messages_from_material_and_blade() -> None:
    from core.companion import build_companion_messages, companion_intro
    from core.engineering_intelligence import derive_analysis, derive_objectives, solve_blade
    from core.engineering_intelligence.workshop_bridge import build_engineering_context
    from core.material_intent import MaterialIntelligence

    material = MaterialIntelligence.resolve("clay", tool_type="cutter")
    context = build_engineering_context(
        material,
        context_id="test",
        product_type="cutter",
        width_mm=80.0,
        fine_details=True,
    )
    decision = solve_blade(context, derive_objectives(context), derive_analysis(context))
    messages, low_note = build_companion_messages(material, decision)

    assert companion_intro().startswith("Nous préparons")
    assert len(messages) >= 2
    assert all("BladeProfile" not in msg for msg in messages)
    assert all("R-" not in msg for msg in messages)
    assert all("mm" not in msg for msg in messages)
    assert low_note is None or "zones délicates" in low_note


def test_resolve_workshop_companion_payload() -> None:
    from core.companion import resolve_workshop_companion

    payload = resolve_workshop_companion(material_intent="clay", width_mm=80.0, product_type="cutter")

    assert payload["ok"] is True
    assert payload["companionIntro"]
    assert len(payload["companionMessages"]) >= 2


def test_companion_french_accents_preserved_in_json() -> None:
    import json

    from core.companion import companion_intro, resolve_workshop_companion

    intro = companion_intro()
    assert "préparons" in intro
    assert "adapté" in intro

    payload = resolve_workshop_companion(material_intent="food_dough", width_mm=80.0)
    encoded = json.dumps(payload, ensure_ascii=False)
    assert "préparons" in encoded
    assert "adapté" in encoded
    assert "détails" in encoded or "découpe" in encoded
    assert "\ufffd" not in encoded
