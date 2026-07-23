#!/usr/bin/env python3
"""
Drawing Engine daemon — ADR-019 Phase 1 bis (+ latest-wins coalescing).

Processus Python persistant : imports lourds une seule fois, N1 contour via JSON lines.
Contour : coalesce les requêtes en attente — seule la dernière par rafale est exécutée.
"""

from __future__ import annotations

import json
import sys
import threading
import time
import traceback
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

CONTOUR_COALESCE_S = 0.025


def _log(message: str) -> None:
    print(f"[drawing-daemon] {message}", file=sys.stderr, flush=True)


def _warm_imports() -> None:
    import cv2  # noqa: F401
    import numpy  # noqa: F401
    from core.workshop_import_service import (  # noqa: F401
        WorkshopCleanRequest,
        WorkshopCleaningSettings,
        reprocess_workshop_contour,
    )


def _emit(obj: dict[str, Any]) -> None:
    sys.stdout.write(json.dumps(obj, ensure_ascii=False) + "\n")
    sys.stdout.flush()


def _cleaning_from_payload(data: dict[str, Any]) -> WorkshopCleaningSettings:
    from core.workshop_import_service import WORKSHOP_DEFAULT_SMOOTH, WorkshopCleaningSettings

    manual = data.get("manualCrop")
    return WorkshopCleaningSettings(
        denoise=int(data.get("denoise", 0)),
        smooth=int(data.get("smooth", WORKSHOP_DEFAULT_SMOOTH)),
        invert=bool(data.get("invert")),
        auto_crop=data.get("autoCrop", True) is not False,
        use_manual_crop=bool(data.get("useManualCrop")),
        manual_crop=manual if isinstance(manual, dict) else None,
        contour_fidelity=str(data.get("contourFidelity") or "inside"),
    ).clamped()


def _handle_contour(payload: dict[str, Any], req_id: str | None) -> dict[str, Any]:
    from core.workshop_import_service import WorkshopCleanRequest, reprocess_workshop_contour

    session_id = str(payload.get("sessionId") or "").strip()
    output_dir = Path(str(payload.get("outputDir") or ""))
    revision = payload.get("revision")
    if not session_id or not output_dir:
        return {
            "ok": False,
            "error": "sessionId ou outputDir manquant.",
            "errorCode": "invalid_payload",
        }

    cleaning = _cleaning_from_payload(payload.get("cleaning") or {})
    width_mm = float(payload.get("widthMm") or 80.0)
    product_type = str(payload.get("productType") or "cutter")
    choices = payload.get("userTopologyChoices")
    if choices is not None and not isinstance(choices, dict):
        return {
            "ok": False,
            "error": "userTopologyChoices doit être un objet JSON.",
            "errorCode": "topology_choices_invalid",
        }

    rev_label = f" rev={revision}" if revision is not None else ""
    _log(f"contour start id={req_id}{rev_label} session={session_id[:8]}")
    t0 = time.perf_counter()
    result = reprocess_workshop_contour(
        WorkshopCleanRequest(
            session_id=session_id,
            output_dir=output_dir,
            width_mm=width_mm,
            product_type=product_type,
            cleaning=cleaning,
            user_topology_choices=choices if isinstance(choices, dict) else None,
        )
    )
    elapsed_ms = (time.perf_counter() - t0) * 1000
    _log(
        f"contour end id={req_id}{rev_label} session={session_id[:8]} "
        f"ok={result.ok} duration={elapsed_ms:.0f}ms"
    )

    api = result.to_api_dict()
    api["_daemonMs"] = round(elapsed_ms, 1)
    if revision is not None:
        api["revision"] = revision
    return api


def _emit_superseded(message: dict[str, Any]) -> None:
    req_id = message.get("id")
    revision = (message.get("payload") or {}).get("revision")
    _log(f"contour superseded id={req_id} rev={revision}")
    body: dict[str, Any] = {
        "id": req_id,
        "ok": False,
        "error": "Requête remplacée par une plus récente.",
        "errorCode": "superseded",
    }
    if revision is not None:
        body["revision"] = revision
    _emit(body)


def _handle_ping(req_id: str | None) -> dict[str, Any]:
    return {"ok": True, "ready": True, "pid": __import__("os").getpid()}


def _dispatch_sync(message: dict[str, Any]) -> None:
    req_id = message.get("id")
    command = message.get("command")
    try:
        if command == "ping":
            body = _handle_ping(req_id)
        else:
            body = {
                "ok": False,
                "error": f"Commande inconnue: {command}",
                "errorCode": "unknown_command",
            }
    except Exception as error:
        trace = traceback.format_exc()
        _log(f"error id={req_id}: {error}\n{trace}")
        body = {
            "ok": False,
            "error": str(error),
            "errorCode": "daemon_exception",
            "debugMessage": trace,
        }
    _emit({"id": req_id, **body})


class ContourCoalescer:
    """Garde uniquement le dernier contour en attente ; supersede les précédents."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._latest: dict[str, Any] | None = None
        self._event = threading.Event()
        self._shutdown = False

    def submit_contour(self, message: dict[str, Any]) -> None:
        with self._lock:
            if self._latest is not None:
                _emit_superseded(self._latest)
            self._latest = message
        self._event.set()

    def shutdown(self) -> None:
        self._shutdown = True
        self._event.set()

    def worker_loop(self) -> None:
        while not self._shutdown:
            if not self._event.wait(timeout=0.5):
                continue
            time.sleep(CONTOUR_COALESCE_S)
            message = self._take_latest()
            if not message:
                continue
            req_id = message.get("id")
            try:
                body = _handle_contour(message.get("payload") or {}, req_id)
            except Exception as error:
                _log(f"error id={req_id}: {error}\n{traceback.format_exc()}")
                body = {
                    "ok": False,
                    "error": str(error),
                    "errorCode": "daemon_exception",
                }
            _emit({"id": req_id, **body})

    def _take_latest(self) -> dict[str, Any] | None:
        with self._lock:
            message = self._latest
            self._latest = None
            if message is None:
                self._event.clear()
            return message


def _stdin_reader(coalescer: ContourCoalescer) -> None:
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        if line == "shutdown":
            _log("shutdown requested")
            coalescer.shutdown()
            break
        try:
            message = json.loads(line)
        except json.JSONDecodeError as error:
            _emit({"ok": False, "error": f"JSON illisible: {error}", "errorCode": "bad_json"})
            continue

        if message.get("command") == "shutdown":
            _log("shutdown requested")
            coalescer.shutdown()
            break

        command = message.get("command")
        if command == "contour":
            coalescer.submit_contour(message)
        else:
            _dispatch_sync(message)


def main() -> int:
    t0 = time.perf_counter()
    _warm_imports()
    warm_ms = (time.perf_counter() - t0) * 1000
    pid = __import__("os").getpid()
    _log(f"ready warm_ms={warm_ms:.0f} pid={pid}")

    _emit({"event": "ready", "warmMs": round(warm_ms, 1), "pid": pid})

    coalescer = ContourCoalescer()
    worker = threading.Thread(target=coalescer.worker_loop, name="contour-worker", daemon=True)
    worker.start()
    _stdin_reader(coalescer)
    coalescer.shutdown()
    worker.join(timeout=5.0)
    _log("exit")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
