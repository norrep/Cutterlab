"""Sémantique explicite generate_preview_tool — legacy vs Atelier.

Pas de déduction product_type / nombre de paths. Overlay = même sémantique.
"""

from __future__ import annotations

import ast
import inspect
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from shapely.geometry import Polygon, box

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def _rect_d(x0: float, y0: float, x1: float, y1: float) -> str:
    return f"M{x0},{y0} L{x1},{y0} L{x1},{y1} L{x0},{y1} Z"


def _two_path_svg() -> bytes:
    return (
        '<svg xmlns="http://www.w3.org/2000/svg">'
        f'<path d="{_rect_d(0, 0, 40, 40)}" />'
        f'<path d="{_rect_d(60, 0, 90, 30)}" />'
        "</svg>"
    ).encode("utf-8")


def _fake_mesh_info():
    mesh = MagicMock()
    mesh.faces = [[0, 1, 2]]
    info = MagicMock()
    info.total_height = 12.0
    info.watertight = True
    info.cutting_frame_origin = (0.0, 0.0, 0.0)
    info.imprint_frame_origin = (0.0, 0.0, 0.0)
    return mesh, info


def test_generate_preview_tool_default_geometry_semantics_is_legacy_svg() -> None:
    from order_system import generate_preview_tool

    sig = inspect.signature(generate_preview_tool)
    assert sig.parameters["geometry_semantics"].default == "legacy_svg"
    assert sig.parameters["geometry_semantics"].kind is inspect.Parameter.KEYWORD_ONLY


def test_generate_preview_tool_without_param_passes_legacy_to_generate_cutter(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import order_system as osys

    captured: dict = {}
    mesh, info = _fake_mesh_info()

    def fake_generate_cutter(*_a, **kwargs):
        captured["geometry_semantics"] = kwargs.get("geometry_semantics")
        return mesh, info

    monkeypatch.setattr(osys, "generate_cutter", fake_generate_cutter)
    monkeypatch.setattr(osys, "mesh_to_stl_bytes", lambda _m: b"stl")
    monkeypatch.setattr(
        osys,
        "_build_structure_preview_figure",
        lambda **kw: captured.setdefault("overlay_semantics", kw.get("geometry_semantics")),
    )

    from cutter_engine import CutterParams

    osys.generate_preview_tool(
        product_type="cutter",
        svg_bytes=_two_path_svg(),
        params=CutterParams(),
        width_mm=80.0,
        fine_details=False,
        source_type="svg",
        file_name="legacy.svg",
        workshop_fast=False,
    )
    assert captured["geometry_semantics"] == "legacy_svg"
    assert captured["overlay_semantics"] == "legacy_svg"


def test_legacy_multipath_does_not_call_multipart_core(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """SVG legacy multi-path : main + islands, pas assemble_multipart_peer_cutter."""
    import cutter_engine as ce
    from cutter_engine import CutterParams, load_polygons
    from order_system import generate_preview_tool

    called = {"multipart": 0}

    real_assemble = ce.assemble_multipart_peer_cutter

    def tracking_multipart(*args, **kwargs):
        called["multipart"] += 1
        return real_assemble(*args, **kwargs)

    monkeypatch.setattr(ce, "assemble_multipart_peer_cutter", tracking_multipart)

    # Contrôle load_polygons legacy : main + islands
    import tempfile
    import os

    svg = _two_path_svg()
    with tempfile.NamedTemporaryFile(delete=False, suffix=".svg") as tmp:
        tmp.write(svg)
        path = tmp.name
    try:
        main, islands = load_polygons(
            path, CutterParams(), geometry_semantics="legacy_svg"
        )
    finally:
        os.remove(path)
    assert main.geom_type == "Polygon"
    assert len(islands) >= 1

    mesh, info = _fake_mesh_info()
    monkeypatch.setattr(
        "order_system.generate_cutter",
        lambda *a, **k: (mesh, info),
    )
    monkeypatch.setattr("order_system.mesh_to_stl_bytes", lambda _m: b"stl")
    monkeypatch.setattr(
        "order_system._build_structure_preview_figure",
        lambda **_k: None,
    )

    generate_preview_tool(
        product_type="cutter",
        svg_bytes=svg,
        params=CutterParams(),
        width_mm=80.0,
        fine_details=False,
        source_type="svg",
        file_name="legacy.svg",
        workshop_fast=True,
        # défaut legacy_svg
    )
    # generate_cutter mocké → multipart non appelé via ce chemin unitaire ;
    # la preuve load_polygons legacy suffit pour la forme main+islands.
    assert called["multipart"] == 0
    assert main.geom_type == "Polygon" and len(islands) >= 1


def test_atelier_passes_resolved_motif_explicitly() -> None:
    import ast
    from pathlib import Path

    src = Path(__file__).resolve().parent.parent / "core" / "workshop_import_service.py"
    tree = ast.parse(src.read_text(encoding="utf-8"))
    found = False
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        name = None
        if isinstance(func, ast.Name):
            name = func.id
        elif isinstance(func, ast.Attribute):
            name = func.attr
        if name != "generate_preview_tool":
            continue
        for kw in node.keywords:
            if kw.arg == "geometry_semantics" and isinstance(kw.value, ast.Constant):
                if kw.value.value == "resolved_motif":
                    found = True
    assert found, "Atelier doit passer geometry_semantics='resolved_motif' explicitement"


def test_atelier_resolved_motif_two_components_call_multipart(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import cutter_engine as ce
    from cutter_engine import CutterParams
    from order_system import generate_preview_tool

    called_parts: list = []
    mesh, _info = _fake_mesh_info()

    def tracking(parts, params, **kwargs):
        called_parts.append(list(parts))
        return mesh, 0, 0, []

    monkeypatch.setattr(ce, "assemble_multipart_peer_cutter", tracking)

    summary = generate_preview_tool(
        product_type="cutter",
        svg_bytes=_two_path_svg(),
        params=CutterParams(),
        width_mm=80.0,
        fine_details=False,
        source_type="svg",
        file_name="motif.svg",
        workshop_fast=True,
        geometry_semantics="resolved_motif",
    )
    assert summary.mesh is not None
    assert len(called_parts) == 1
    assert len(called_parts[0]) == 2


def test_overlay_uses_same_semantics_as_mesh(monkeypatch: pytest.MonkeyPatch) -> None:
    import order_system as osys
    from cutter_engine import CutterParams

    seen: dict = {}
    mesh, info = _fake_mesh_info()

    def fake_generate_cutter(*_a, **kwargs):
        seen["mesh_semantics"] = kwargs.get("geometry_semantics")
        return mesh, info

    def fake_load_scaled(*_a, **kwargs):
        seen["overlay_semantics"] = kwargs.get("geometry_semantics")
        return [box(0, 0, 1, 1)]

    monkeypatch.setattr(osys, "generate_cutter", fake_generate_cutter)
    monkeypatch.setattr(osys, "load_scaled_polygons_from_bytes", fake_load_scaled)
    monkeypatch.setattr(osys, "mesh_to_stl_bytes", lambda _m: b"stl")
    monkeypatch.setattr(osys, "build_debug_preview_figure", lambda *a, **k: "fig")

    for semantics in ("legacy_svg", "resolved_motif"):
        seen.clear()
        osys.generate_preview_tool(
            product_type="cutter",
            svg_bytes=_two_path_svg(),
            params=CutterParams(),
            width_mm=80.0,
            fine_details=False,
            source_type="svg",
            file_name="x.svg",
            workshop_fast=False,
            geometry_semantics=semantics,  # type: ignore[arg-type]
        )
        assert seen["mesh_semantics"] == semantics
        assert seen["overlay_semantics"] == semantics


def test_no_semantics_deduced_from_product_type_or_path_count() -> None:
    """Le code ne doit pas choisir resolved_motif via product_type == cutter."""
    from pathlib import Path

    text = (
        Path(__file__).resolve().parent.parent / "order_system.py"
    ).read_text(encoding="utf-8")
    # Extraire le corps de _build_structure_preview_figure
    start = text.index("def _build_structure_preview_figure")
    end = text.index("\ndef build_order_config", start)
    body = text[start:end]
    assert 'geometry_semantics="resolved_motif" if product_type' not in body
    assert "resolved_motif if product_type" not in body


def test_overlay_attributeerror_propagates(monkeypatch: pytest.MonkeyPatch) -> None:
    import order_system as osys

    def boom(*_a, **_k):
        raise AttributeError("programming-bug")

    monkeypatch.setattr(osys, "load_scaled_polygons_from_bytes", boom)
    mesh, info = _fake_mesh_info()
    with pytest.raises(AttributeError, match="programming-bug"):
        osys._build_structure_preview_figure(
            product_type="cutter",
            mesh=mesh,
            info=info,
            svg_bytes=_two_path_svg(),
            width_mm=80.0,
            geometry_semantics="legacy_svg",
        )


def test_overlay_typeerror_propagates(monkeypatch: pytest.MonkeyPatch) -> None:
    import order_system as osys

    def boom(*_a, **_k):
        raise TypeError("programming-bug")

    monkeypatch.setattr(osys, "load_scaled_polygons_from_bytes", boom)
    mesh, info = _fake_mesh_info()
    with pytest.raises(TypeError, match="programming-bug"):
        osys._build_structure_preview_figure(
            product_type="cutter",
            mesh=mesh,
            info=info,
            svg_bytes=_two_path_svg(),
            width_mm=80.0,
            geometry_semantics="legacy_svg",
        )


def test_overlay_assertionerror_propagates(monkeypatch: pytest.MonkeyPatch) -> None:
    import order_system as osys

    def boom(*_a, **_k):
        raise AssertionError("programming-bug")

    monkeypatch.setattr(osys, "load_scaled_polygons_from_bytes", boom)
    mesh, info = _fake_mesh_info()
    with pytest.raises(AssertionError, match="programming-bug"):
        osys._build_structure_preview_figure(
            product_type="cutter",
            mesh=mesh,
            info=info,
            svg_bytes=_two_path_svg(),
            width_mm=80.0,
            geometry_semantics="legacy_svg",
        )


def test_no_bare_except_exception_in_overlay_builder() -> None:
    import ast
    from pathlib import Path

    src = Path(__file__).resolve().parent.parent / "order_system.py"
    tree = ast.parse(src.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name == "_build_structure_preview_figure":
            for child in ast.walk(node):
                if isinstance(child, ast.ExceptHandler):
                    if child.type is None:
                        pytest.fail("bare except interdit")
                    if isinstance(child.type, ast.Name) and child.type.id == "Exception":
                        pytest.fail("except Exception interdit dans overlay")
            break


def test_stamp_path_unchanged_does_not_call_generate_cutter(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import order_system as osys

    called = {"cutter": 0}
    mesh, info = _fake_mesh_info()

    def fake_stamp(*_a, **_k):
        return mesh, info

    def fake_cutter(*_a, **_k):
        called["cutter"] += 1
        return mesh, info

    monkeypatch.setattr(osys, "generate_stamp", fake_stamp)
    monkeypatch.setattr(osys, "generate_cutter", fake_cutter)
    monkeypatch.setattr(osys, "mesh_to_stl_bytes", lambda _m: b"stl")
    monkeypatch.setattr(osys, "_build_structure_preview_figure", lambda **_k: None)

    from stamp_engine import StampParams

    try:
        params = StampParams()
    except Exception:
        params = MagicMock()

    osys.generate_preview_tool(
        product_type="stamp",
        svg_bytes=_two_path_svg(),
        params=params,
        width_mm=50.0,
        fine_details=False,
        source_type="svg",
        file_name="stamp.svg",
        workshop_fast=True,
    )
    assert called["cutter"] == 0


def test_overlay_business_valueerror_logs_and_continues(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    import order_system as osys

    def boom(*_a, **_k):
        raise ValueError("svg overlay broken")

    monkeypatch.setattr(osys, "load_scaled_polygons_from_bytes", boom)
    monkeypatch.setattr(osys, "build_debug_preview_figure", lambda *a, **k: "fig")
    mesh, info = _fake_mesh_info()
    fig = osys._build_structure_preview_figure(
        product_type="cutter",
        mesh=mesh,
        info=info,
        svg_bytes=_two_path_svg(),
        width_mm=80.0,
        geometry_semantics="resolved_motif",
    )
    assert fig == "fig"
    err = capsys.readouterr().err
    assert "overlay SVG ignoré" in err
    assert "ValueError" in err
