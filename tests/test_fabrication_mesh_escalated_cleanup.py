"""Safety tests for calibrated fabrication ZA escalation (C1 harden)."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest
import trimesh

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

# Documented geometric thresholds (CALIBRATION.md / C1_BOUNDED_REPORT.md).
VOL_REL_MAX = 0.01
BBOX_REL_MAX = 0.01


def _extent_rel(a: trimesh.Trimesh, b: trimesh.Trimesh) -> float:
    ae = np.asarray(a.extents, dtype=float)
    be = np.asarray(b.extents, dtype=float)
    return float(np.max(np.abs(be - ae) / np.maximum(ae, 1e-9)))


def _capture_residual_after_default_clean(build_fn) -> trimesh.Trimesh:
    """Residual ZA state after default 0.05 mm clean, before destructive merge."""
    import cutter_engine as ce

    captured: dict[str, trimesh.Trimesh] = {}
    orig = ce.make_watertight

    def hooked(mesh, *, require_watertight=True, context="fabrication"):
        from core.mesh_union_cleanup import clean_boolean_union_mesh, zero_area_face_count

        m = mesh.copy()
        m.fix_normals()
        if zero_area_face_count(m) > 0:
            m = clean_boolean_union_mesh(m)
        captured["m"] = m.copy()
        raise RuntimeError("C1_SAFETY_CAPTURE")

    ce.make_watertight = hooked  # type: ignore[assignment]
    try:
        try:
            build_fn()
        except RuntimeError as exc:
            if "C1_SAFETY_CAPTURE" not in str(exc):
                raise
    finally:
        ce.make_watertight = orig

    mesh = captured["m"]
    from core.mesh_union_cleanup import zero_area_face_count

    assert zero_area_face_count(mesh) > 0
    assert mesh.is_watertight and mesh.is_volume
    return mesh


def _build_concave_assembly() -> None:
    from cutter_engine import (
        assemble_cutter,
        is_viable_cutter_shape,
        load_polygons,
        scale_shapes_to_max_dimension,
    )
    from presets import build_cutter_preset

    fixture = ROOT / "fixtures" / "baseline-b3" / "test-concave.svg"
    params = build_cutter_preset("Standard", "Renforcée", fine_details=True)
    main, islands = load_polygons(str(fixture), params)
    main, islands, _ = scale_shapes_to_max_dimension(main, islands, 80.0)
    islands = [i for i in islands if is_viable_cutter_shape(i, params) or i.area > 0]
    assemble_cutter(main, islands, params)


@pytest.fixture(scope="module")
def residual_concave_solid() -> trimesh.Trimesh:
    return _capture_residual_after_default_clean(_build_concave_assembly)


def test_make_watertight_repairs_representative_residual_sliver(
    residual_concave_solid: trimesh.Trimesh,
) -> None:
    from core.mesh_union_cleanup import zero_area_face_count
    from cutter_engine import make_watertight

    mesh = residual_concave_solid.copy()
    before_vol = float(mesh.volume)
    out = make_watertight(mesh, require_watertight=True, context="c1-safety")
    assert zero_area_face_count(out) == 0
    assert out.is_watertight and out.is_volume
    assert abs(float(out.volume) - before_vol) / abs(before_vol) <= VOL_REL_MAX
    assert _extent_rel(mesh, out) <= BBOX_REL_MAX


def test_make_watertight_zero_za_watertight_volume_after_escalation(
    residual_concave_solid: trimesh.Trimesh,
) -> None:
    from core.mesh_union_cleanup import zero_area_face_count
    from cutter_engine import make_watertight

    out = make_watertight(
        residual_concave_solid.copy(), require_watertight=True, context="c1-za"
    )
    assert zero_area_face_count(out) == 0
    assert out.is_watertight and out.is_volume


def test_make_watertight_cumulative_displacement_within_bound(
    residual_concave_solid: trimesh.Trimesh,
) -> None:
    from core.mesh_union_cleanup import (
        ZERO_AREA_EPS_MM2,
        _BoundedUnionFind,
        collapse_zero_area_face_edges,
        zero_area_face_count,
    )
    from cutter_engine import _FAB_ZERO_AREA_ESCALATION_MM, make_watertight

    mesh = residual_concave_solid.copy()
    bound = _FAB_ZERO_AREA_ESCALATION_MM
    esc = collapse_zero_area_face_edges(
        mesh, max_edge_mm=bound, max_component_mm=bound
    )
    assert zero_area_face_count(esc) == 0

    verts = np.asarray(mesh.vertices, dtype=float)
    areas = mesh.area_faces
    degen = np.where(areas < ZERO_AREA_EPS_MM2)[0]
    prov = [{i} for i in range(len(verts))]
    uf = _BoundedUnionFind(
        verts.copy(),
        original_positions=verts.copy(),
        provenance=prov,
        max_component_mm=bound,
    )
    for fi in degen:
        tri = mesh.faces[int(fi)]
        pts = verts[tri]
        pairs = ((0, 1), (1, 2), (2, 0))
        lengths = [float(np.linalg.norm(pts[a] - pts[b])) for a, b in pairs]
        shortest = int(np.argmin(lengths))
        if lengths[shortest] > bound:
            continue
        a, b = pairs[shortest]
        i, j = int(tri[a]), int(tri[b])
        lo, hi = (i, j) if i < j else (j, i)
        uf.union(lo, hi)
    assert uf.max_cumulative_displacement_mm() <= bound + 1e-9

    out = make_watertight(mesh, require_watertight=True, context="c1-disp")
    assert out.is_watertight and out.is_volume
    assert zero_area_face_count(out) == 0


def test_make_watertight_volume_bbox_variation_under_thresholds(
    residual_concave_solid: trimesh.Trimesh,
) -> None:
    from cutter_engine import make_watertight

    mesh = residual_concave_solid.copy()
    before_vol = float(mesh.volume)
    out = make_watertight(mesh, require_watertight=True, context="c1-var")
    assert abs(float(out.volume) - before_vol) / abs(before_vol) <= VOL_REL_MAX
    assert _extent_rel(mesh, out) <= BBOX_REL_MAX


def test_make_watertight_determinism_under_face_permutation(
    residual_concave_solid: trimesh.Trimesh,
) -> None:
    from core.mesh_union_cleanup import zero_area_face_count
    from cutter_engine import make_watertight

    mesh = residual_concave_solid.copy()
    faces = mesh.faces.copy()
    perm = np.random.default_rng(0).permutation(len(faces))
    mesh_b = trimesh.Trimesh(
        vertices=mesh.vertices.copy(), faces=faces[perm], process=False
    )
    out_a = make_watertight(mesh, require_watertight=True, context="c1-det-a")
    out_b = make_watertight(mesh_b, require_watertight=True, context="c1-det-b")
    assert zero_area_face_count(out_a) == zero_area_face_count(out_b) == 0
    key_a = {tuple(np.round(v, 7)) for v in out_a.vertices}
    key_b = {tuple(np.round(v, 7)) for v in out_b.vertices}
    assert key_a == key_b
    assert abs(float(out_a.volume) - float(out_b.volume)) < 1e-5


def test_collapse_does_not_merge_za_face_above_bound() -> None:
    from core.mesh_union_cleanup import collapse_zero_area_face_edges, zero_area_face_count
    from cutter_engine import _FAB_ZERO_AREA_ESCALATION_MM

    bound = _FAB_ZERO_AREA_ESCALATION_MM
    short = bound + 0.25
    box = trimesh.creation.box(extents=[10.0, 10.0, 10.0])
    face = box.faces[0]
    v0, v1 = box.vertices[face[0]], box.vertices[face[1]]
    tip = v0 + (v1 - v0) * (short / (float(np.linalg.norm(v1 - v0)) + 1e-15))
    verts = np.vstack([box.vertices, tip])
    faces = np.vstack([box.faces, [int(face[0]), int(face[1]), len(verts) - 1]])
    mesh = trimesh.Trimesh(vertices=verts, faces=faces, process=False)
    before = zero_area_face_count(mesh)
    assert before >= 1
    after = collapse_zero_area_face_edges(
        mesh, max_edge_mm=bound, max_component_mm=bound
    )
    assert zero_area_face_count(after) == before
    assert np.allclose(after.vertices, mesh.vertices)
    assert np.array_equal(after.faces, mesh.faces)


def test_make_watertight_rejects_when_escalation_bound_insufficient(
    residual_concave_solid: trimesh.Trimesh, monkeypatch: pytest.MonkeyPatch
) -> None:
    """If bound is too small to clear residual ZA, strict validation still rejects."""
    import cutter_engine as ce
    from cutter_engine import make_watertight

    # Force escalation to default clean scale so residual (~0.15–0.69 mm) remains.
    monkeypatch.setattr(ce, "_FAB_ZERO_AREA_ESCALATION_MM", 0.05)
    with pytest.raises(ValueError, match=r"Mesh non|Faces d|volumique|R.paration"):
        make_watertight(
            residual_concave_solid.copy(),
            require_watertight=True,
            context="c1-overbound",
        )


def test_micro_fusion_chain_cannot_exceed_cumulative_bound() -> None:
    from core.mesh_union_cleanup import (
        _BoundedUnionFind,
        collapse_zero_area_face_edges,
        zero_area_face_count,
    )
    from cutter_engine import _FAB_ZERO_AREA_ESCALATION_MM

    bound = _FAB_ZERO_AREA_ESCALATION_MM
    step = 1.0
    n_seg = 5
    assert step < bound
    assert n_seg * step > bound

    chain = np.array([[i * step, 0.0, 0.0] for i in range(n_seg + 1)], dtype=float)
    long_edge = np.array(
        [[100.0, 0.0, 0.0], [110.0, 0.0, 0.0], [120.0, 0.0, 0.0]], dtype=float
    )
    anchor = np.array([[0.0, 1.0, 0.0]], dtype=float)
    verts = np.vstack([chain, long_edge, anchor])
    chain_faces = np.array([[i, i + 1, i + 2] for i in range(n_seg - 1)], dtype=int)
    long_i0 = n_seg + 1
    long_face = np.array([[long_i0, long_i0 + 1, long_i0 + 2]], dtype=int)
    anchor_i = len(verts) - 1
    span_face = np.array([[0, n_seg, anchor_i]], dtype=int)
    faces = np.vstack([chain_faces, long_face, span_face])
    mesh = trimesh.Trimesh(vertices=verts.copy(), faces=faces, process=False)
    assert zero_area_face_count(mesh) >= n_seg - 1

    after = collapse_zero_area_face_edges(
        mesh, max_edge_mm=bound, max_component_mm=bound
    )
    assert zero_area_face_count(after) > 0
    chain_xs = after.vertices[after.vertices[:, 0] < 50.0][:, 0]
    assert len(chain_xs) > 1
    span_after = float(chain_xs.max() - chain_xs.min())
    span_before = float(chain[-1, 0] - chain[0, 0])
    assert span_after >= span_before - bound - 1e-9

    prov = [{i} for i in range(len(chain))]
    uf = _BoundedUnionFind(
        chain.copy(),
        original_positions=chain.copy(),
        provenance=prov,
        max_component_mm=bound,
    )
    for lo, hi in [(i, i + 1) for i in range(n_seg)]:
        uf.union(lo, hi)
    assert uf.max_cumulative_displacement_mm() <= bound + 1e-12
    assert len({uf.find(i) for i in range(n_seg + 1)}) > 1


def test_useful_synthetic_detail_above_bound_not_coalesced() -> None:
    from core.mesh_union_cleanup import collapse_zero_area_face_edges, zero_area_face_count
    from cutter_engine import _FAB_ZERO_AREA_ESCALATION_MM

    bound = _FAB_ZERO_AREA_ESCALATION_MM
    verts = np.array(
        [[0.0, 0.0, 0.0], [5.0, 0.0, 0.0], [10.0, 0.0, 0.0]], dtype=float
    )
    faces = np.array([[0, 1, 2]], dtype=int)
    mesh = trimesh.Trimesh(vertices=verts, faces=faces, process=False)
    assert zero_area_face_count(mesh) == 1
    after = collapse_zero_area_face_edges(
        mesh, max_edge_mm=bound, max_component_mm=bound
    )
    assert zero_area_face_count(after) == 1
    assert np.allclose(after.vertices, mesh.vertices)
    assert np.array_equal(after.faces, mesh.faces)


def test_escalation_constant_calibrated_below_legacy_two() -> None:
    from core.mesh_union_cleanup import ZERO_AREA_SLIVER_EDGE_MAX_MM
    from cutter_engine import _FAB_ZERO_AREA_ESCALATION_MM

    assert ZERO_AREA_SLIVER_EDGE_MAX_MM == 0.05
    assert _FAB_ZERO_AREA_ESCALATION_MM == 1.8
    assert _FAB_ZERO_AREA_ESCALATION_MM < 2.0
