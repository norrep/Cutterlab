"""FE1a — parsing / forwarding ``--user-topology-choices`` (CLI)."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.workshop_clean_cli import parse_user_topology_choices_arg  # noqa: E402

PY = Path(sys.executable)
if not PY.is_file():
    raise RuntimeError(
        f"sys.executable is unusable for CLI transport tests: {sys.executable!r}"
    )

FIXTURES = ROOT / "fixtures"


def _choices_from_topology(topo: dict) -> dict:
    proposals = topo["proposals"]
    kept = [
        p["contourId"]
        for p in proposals
        if p["geometricRole"] in ("outer", "separate_component")
    ]
    interiors = {
        p["contourId"]: "cut"
        for p in proposals
        if p["geometricRole"] == "interior"
    }
    mode = topo.get("proposedComponentMode") or "multiple_shapes"
    connection = None
    if topo.get("proposedConnection") == "bridge_suggested" and topo.get("bridgePairIds"):
        connection = list(topo["bridgePairIds"])
        mode = "single_tool"
    return {
        "componentMode": mode,
        "keptComponentIds": kept if mode == "multiple_shapes" else None,
        "interiorIntents": interiors,
        "connectionGroup": connection,
        "sourceFingerprint": topo["sourceFingerprint"],
    }


def _run_cli(script: str, args: list[str], cwd: Path = ROOT) -> tuple[int, dict]:
    proc = subprocess.run(
        [str(PY), "-B", str(cwd / "scripts" / script), *args],
        cwd=str(cwd),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    stdout = proc.stdout or ""
    lines = [ln for ln in stdout.splitlines() if ln.strip().startswith("{")]
    assert lines, stdout + (proc.stderr or "")
    return proc.returncode, json.loads(lines[-1])


def test_parse_empty_returns_none() -> None:
    assert parse_user_topology_choices_arg("") is None
    assert parse_user_topology_choices_arg("   ") is None


def test_parse_object_forwarded_without_mutation() -> None:
    raw = {
        "componentMode": "single_tool",
        "keptComponentIds": None,
        "interiorIntents": {},
        "connectionGroup": ["c-outer", "c-path-1"],
        "sourceFingerprint": "fp-keep",
    }
    parsed = parse_user_topology_choices_arg(json.dumps(raw))
    assert parsed == raw
    assert parsed is not raw
    assert parsed["sourceFingerprint"] == "fp-keep"
    assert parsed["connectionGroup"] == ["c-outer", "c-path-1"]


def test_parse_invalid_json_raises() -> None:
    with pytest.raises(ValueError, match="JSON invalide"):
        parse_user_topology_choices_arg("{not-json")


def test_parse_non_object_raises() -> None:
    with pytest.raises(ValueError, match="objet JSON"):
        parse_user_topology_choices_arg("[1,2]")
    with pytest.raises(ValueError, match="objet JSON"):
        parse_user_topology_choices_arg('"string"')
    with pytest.raises(ValueError, match="objet JSON"):
        parse_user_topology_choices_arg("42")


def test_contour_cli_rejects_non_object(tmp_path: Path) -> None:
    session = tmp_path / "sess"
    session.mkdir()
    proc = subprocess.run(
        [
            str(PY),
            "-B",
            str(ROOT / "scripts" / "workshop_contour_cli.py"),
            "--session-id",
            "s1",
            "--output-dir",
            str(session),
            "--user-topology-choices",
            "[1]",
        ],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 1
    payload = json.loads(proc.stdout.strip().splitlines()[-1])
    assert payload["ok"] is False
    assert payload["errorCode"] == "topology_choices_invalid"


def test_contour_cli_omits_choices_when_flag_absent(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Sans flag : forwarding None (pending inchangé côté service)."""
    captured: dict = {}

    def fake_reprocess(request):  # noqa: ANN001
        captured["choices"] = request.user_topology_choices
        from core.workshop_import_service import WorkshopImportResult

        return WorkshopImportResult(ok=False, session_id=request.session_id, error="x", error_code="topology_pending_user_confirmation")

    monkeypatch.setattr(
        "scripts.workshop_contour_cli.reprocess_workshop_contour",
        fake_reprocess,
    )
    # Invoke main via import after monkeypatch — call parse path through subprocess is heavy;
    # unit-level: parse empty already covered; here ensure CLI wiring uses None.
    from scripts import workshop_contour_cli as cli

    monkeypatch.setattr(
        sys,
        "argv",
        [
            "workshop_contour_cli.py",
            "--session-id",
            "s1",
            "--output-dir",
            str(tmp_path),
        ],
    )
    rc = cli.main()
    assert rc == 1
    assert captured["choices"] is None


def test_contour_cli_forwards_choices_verbatim(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    captured: dict = {}
    choices = {
        "componentMode": "multiple_shapes",
        "keptComponentIds": ["c-outer"],
        "interiorIntents": {"c-hole-0": "cut"},
        "connectionGroup": None,
        "sourceFingerprint": "fp-abc",
    }

    def fake_reprocess(request):  # noqa: ANN001
        captured["choices"] = request.user_topology_choices
        from core.workshop_import_service import WorkshopImportResult

        return WorkshopImportResult(ok=True, session_id=request.session_id)

    monkeypatch.setattr(
        "scripts.workshop_contour_cli.reprocess_workshop_contour",
        fake_reprocess,
    )
    from scripts import workshop_contour_cli as cli

    monkeypatch.setattr(
        sys,
        "argv",
        [
            "workshop_contour_cli.py",
            "--session-id",
            "s1",
            "--output-dir",
            str(tmp_path),
            "--user-topology-choices",
            json.dumps(choices),
        ],
    )
    rc = cli.main()
    assert rc == 0
    assert captured["choices"] == choices


@pytest.mark.parametrize(
    ("fixture_name", "min_polygons", "min_holes"),
    [
        ("test-person-silhouette.svg", 1, 0),
        ("test-abc-letters.svg", 2, 1),
    ],
)
def test_pending_import_reprocess_cycle_via_cli(
    tmp_path: Path, fixture_name: str, min_polygons: int, min_holes: int
) -> None:
    """Import pending → session persistée → contour/clean avec choix → motif + GLB."""
    from svg_utils import load_polygons_from_svg_bytes

    fixture = FIXTURES / fixture_name
    session_id = f"cycle-{fixture_name[:8]}"
    rc1, pending = _run_cli(
        "workshop_import_cli.py",
        [
            "--input",
            str(fixture),
            "--file-name",
            fixture.name,
            "--output-dir",
            str(tmp_path),
            "--session-id",
            session_id,
            "--width-mm",
            "80",
            "--product-type",
            "cutter",
        ],
    )
    assert rc1 != 0
    assert pending.get("errorCode") == "topology_pending_user_confirmation"
    topo = pending.get("topologyDecision")
    assert isinstance(topo, dict)
    assert (tmp_path / "session.json").is_file()
    assert (tmp_path / "source").is_dir()
    assert not (tmp_path / "motif.svg").is_file()

    choices = _choices_from_topology(topo)
    if fixture_name == "test-person-silhouette.svg":
        assert choices["componentMode"] == "single_tool"
        assert choices["connectionGroup"] == topo["bridgePairIds"]

    shared = [
        "--session-id",
        session_id,
        "--output-dir",
        str(tmp_path),
        "--width-mm",
        "80",
        "--product-type",
        "cutter",
        "--user-topology-choices",
        json.dumps(choices),
    ]
    rc2, contoured = _run_cli("workshop_contour_cli.py", shared)
    assert rc2 == 0, contoured
    assert contoured.get("ok") is True
    assert (tmp_path / "motif.svg").is_file()

    motif_polys = load_polygons_from_svg_bytes((tmp_path / "motif.svg").read_bytes())
    hole_count = sum(len(p.interiors) for p in motif_polys)
    assert len(motif_polys) >= min_polygons
    assert hole_count >= min_holes

    rc3, cleaned = _run_cli("workshop_clean_cli.py", shared)
    assert rc3 == 0, cleaned
    assert cleaned.get("ok") is True
    glb = tmp_path / "model.glb"
    assert glb.is_file() and glb.stat().st_size > 0
