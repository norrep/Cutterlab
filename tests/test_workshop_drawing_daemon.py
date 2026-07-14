"""Tests ADR-019 Phase 1 bis — drawing daemon persistant."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
DAEMON = ROOT / "scripts" / "workshop_drawing_daemon.py"
FIXTURES = ROOT / "fixtures"
PYTHON = sys.executable


def _venv_python() -> str:
    venv = ROOT / "venv" / "Scripts" / "python.exe"
    if venv.is_file():
        return str(venv)
    return PYTHON


@pytest.fixture(scope="module")
def png_bytes() -> bytes:
    return (FIXTURES / "test-star.png").read_bytes()


def _start_daemon():
    return subprocess.Popen(
        [_venv_python(), str(DAEMON)],
        cwd=str(ROOT),
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        bufsize=1,
    )


def _read_json_line(proc: subprocess.Popen) -> dict:
    line = proc.stdout.readline()
    assert line, "daemon stdout closed unexpectedly"
    return json.loads(line)


def _write_json(proc: subprocess.Popen, message: dict) -> None:
    proc.stdin.write(json.dumps(message) + "\n")
    proc.stdin.flush()


def _shutdown_daemon(proc: subprocess.Popen) -> None:
    proc.stdin.write("shutdown\n")
    proc.stdin.flush()
    proc.wait(timeout=30)


def test_daemon_ready_and_ping() -> None:
    proc = _start_daemon()
    try:
        ready = _read_json_line(proc)
        assert ready["event"] == "ready"
        assert ready["warmMs"] >= 0

        _write_json(proc, {"id": "ping-1", "command": "ping"})
        pong = _read_json_line(proc)
        assert pong["id"] == "ping-1"
        assert pong["ok"] is True
        assert pong["ready"] is True
    finally:
        _shutdown_daemon(proc)


def test_daemon_contour_raster_warm(png_bytes, tmp_path: Path) -> None:
    from core.workshop_import_service import WorkshopImportRequest, import_workshop_drawing

    session_id = "daemon-raster"
    import_result = import_workshop_drawing(
        WorkshopImportRequest(
            file_name="test-star.png",
            file_bytes=png_bytes,
            mime_type="image/png",
            output_dir=tmp_path,
            session_id=session_id,
            width_mm=80.0,
        )
    )
    assert import_result.ok, import_result.error

    proc = _start_daemon()
    try:
        ready = _read_json_line(proc)
        assert ready["event"] == "ready"

        payload = {
            "sessionId": session_id,
            "outputDir": str(tmp_path),
            "widthMm": 80.0,
            "productType": "cutter",
            "cleaning": {
                "denoise": 0,
                "smooth": 2,
                "invert": False,
                "autoCrop": True,
                "useManualCrop": False,
                "manualCrop": None,
                "contourFidelity": "inside",
            },
        }

        _write_json(proc, {"id": "c1", "command": "contour", "payload": payload})
        first = _read_json_line(proc)
        assert first["ok"], first.get("error")
        assert first["_daemonMs"] < 2000

        payload["cleaning"]["contourFidelity"] = "outside"
        _write_json(proc, {"id": "c2", "command": "contour", "payload": payload})
        second = _read_json_line(proc)
        assert second["ok"], second.get("error")
        assert second["_daemonMs"] < 500
        assert (
            first["preview"]["detectedContour"]["points"]
            != second["preview"]["detectedContour"]["points"]
        )
    finally:
        _shutdown_daemon(proc)


def test_daemon_contour_coalesces_rapid_requests(png_bytes, tmp_path: Path) -> None:
    """Latest-wins : rafale de contours → superseded + un seul traitement effectif."""
    from core.workshop_import_service import WorkshopImportRequest, import_workshop_drawing

    session_id = "daemon-coalesce"
    assert import_workshop_drawing(
        WorkshopImportRequest(
            file_name="test-star.png",
            file_bytes=png_bytes,
            output_dir=tmp_path,
            session_id=session_id,
            width_mm=80.0,
        )
    ).ok

    proc = _start_daemon()
    try:
        assert _read_json_line(proc)["event"] == "ready"

        base_payload = {
            "sessionId": session_id,
            "outputDir": str(tmp_path),
            "widthMm": 80.0,
            "productType": "cutter",
            "cleaning": {"smooth": 2, "contourFidelity": "inside"},
        }

        for i in range(5):
            payload = {
                **base_payload,
                "cleaning": {**base_payload["cleaning"], "denoise": i},
                "revision": i,
            }
            _write_json(
                proc,
                {"id": f"burst-{i}", "command": "contour", "payload": payload},
            )

        responses = [_read_json_line(proc) for _ in range(5)]
        superseded = [r for r in responses if r.get("errorCode") == "superseded"]
        ok_responses = [r for r in responses if r.get("ok")]

        assert len(superseded) == 4, [r.get("errorCode") for r in responses]
        assert len(ok_responses) == 1, responses
        assert ok_responses[0]["id"] == "burst-4"
        assert ok_responses[0]["revision"] == 4
    finally:
        _shutdown_daemon(proc)


def test_daemon_contour_fidelity_fast_path(png_bytes, tmp_path: Path) -> None:
    from core.workshop_import_service import WorkshopImportRequest, import_workshop_drawing

    session_id = "daemon-fast"
    assert import_workshop_drawing(
        WorkshopImportRequest(
            file_name="test-star.png",
            file_bytes=png_bytes,
            output_dir=tmp_path,
            session_id=session_id,
            width_mm=80.0,
        )
    ).ok

    proc = _start_daemon()
    try:
        assert _read_json_line(proc)["event"] == "ready"

        base_payload = {
            "sessionId": session_id,
            "outputDir": str(tmp_path),
            "widthMm": 80.0,
            "productType": "cutter",
            "cleaning": {
                "smooth": 2,
                "contourFidelity": "center",
            },
        }
        _write_json(proc, {"id": "f1", "command": "contour", "payload": base_payload})
        assert _read_json_line(proc)["ok"]

        base_payload["cleaning"]["contourFidelity"] = "inside"
        _write_json(proc, {"id": "f2", "command": "contour", "payload": base_payload})
        resp = _read_json_line(proc)
        assert resp["ok"]
        assert resp["_daemonMs"] < 300
    finally:
        _shutdown_daemon(proc)
