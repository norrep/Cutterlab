"""
Instrumentation pipeline nettoyage Atelier — logs horodatés stderr.

Format :
  [clean] <message> +<step_ms>ms (total <total_ms>ms)
  [clean] WARNING SLOW STEP <message> +<step_ms>ms (>2000ms)
"""

from __future__ import annotations

import sys
import time
from contextlib import contextmanager
from typing import Iterator

SLOW_STEP_THRESHOLD_S = 2.0


class CleanPipelineTimer:
    """Chronomètre par requête — une instance par reprocess."""

    def __init__(self, request_id: str = "") -> None:
        self.request_id = request_id
        self._t0 = time.perf_counter()
        self._step_start = self._t0
        self.steps: list[tuple[str, float, float]] = []

    def _emit(self, message: str, step_s: float, total_s: float) -> None:
        step_ms = step_s * 1000
        total_ms = total_s * 1000
        suffix = ""
        if step_s > SLOW_STEP_THRESHOLD_S:
            suffix = f" WARNING SLOW STEP ({step_ms:.0f}ms)"
        prefix = f"[clean] {message}"
        if self.request_id:
            prefix = f"[clean] [{self.request_id}] {message}"
        print(
            f"{prefix} +{step_ms:.0f}ms (total {total_ms:.0f}ms){suffix}",
            file=sys.stderr,
            flush=True,
        )

    def mark(self, message: str) -> None:
        now = time.perf_counter()
        step_s = now - self._step_start
        total_s = now - self._t0
        self.steps.append((message, step_s, total_s))
        self._emit(message, step_s, total_s)
        self._step_start = now

    @contextmanager
    def step(self, message: str) -> Iterator[None]:
        start = time.perf_counter()
        try:
            yield
        finally:
            elapsed = time.perf_counter() - start
            total_s = time.perf_counter() - self._t0
            self.steps.append((message, elapsed, total_s))
            self._emit(message, elapsed, total_s)
            self._step_start = time.perf_counter()

    def summary(self) -> dict[str, float]:
        total = time.perf_counter() - self._t0
        return {
            "total_ms": round(total * 1000, 1),
            "steps": {name: round(step * 1000, 1) for name, step, _ in self.steps},
        }


_timer: CleanPipelineTimer | None = None


def start_clean_timer(request_id: str = "") -> CleanPipelineTimer:
    global _timer
    _timer = CleanPipelineTimer(request_id)
    _timer.mark("request received")
    return _timer


def get_clean_timer() -> CleanPipelineTimer | None:
    return _timer


def clear_clean_timer() -> None:
    global _timer
    _timer = None
