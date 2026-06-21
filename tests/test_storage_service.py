"""
Tests unitaires — helpers locaux core/storage_service.py (Phase 7.3).

Utilise tmp_path uniquement — jamais data/orders/.
Lancer : pytest tests/test_storage_service.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def test_ensure_dir_creates_directory(tmp_path: Path) -> None:
    from core.storage_service import ensure_dir

    target = tmp_path / "nested" / "orders" / "sandbox"
    assert not target.exists()

    result = ensure_dir(target)

    assert result == target
    assert target.is_dir()


def test_save_bytes_to_path_and_read_bytes(tmp_path: Path) -> None:
    from core.storage_service import read_bytes, save_bytes_to_path

    target = tmp_path / "bundle" / "model.stl"
    payload = b"\x00stl-bytes-smoke"

    stored = save_bytes_to_path(target, payload)

    assert target.is_file()
    assert read_bytes(target) == payload
    assert stored.name == "model.stl"
    assert stored.path == str(target)
    assert stored.size_bytes == len(payload)


def test_file_exists(tmp_path: Path) -> None:
    from core.storage_service import file_exists, save_bytes_to_path

    existing = tmp_path / "present.bin"
    missing = tmp_path / "absent.bin"

    assert file_exists(existing) is False
    save_bytes_to_path(existing, b"x")
    assert file_exists(existing) is True
    assert file_exists(missing) is False
    assert file_exists(tmp_path) is False


def test_save_text_to_path_and_read_text(tmp_path: Path) -> None:
    from core.storage_service import read_text, save_text_to_path

    target = tmp_path / "notes" / "readme.txt"
    content = "Cutterlab — test UTF-8 : éàù"

    stored = save_text_to_path(target, content)

    assert read_text(target) == content
    assert stored.name == "readme.txt"
    assert stored.path == str(target)
    assert stored.size_bytes == len(content.encode("utf-8"))


def test_write_json_and_read_json(tmp_path: Path) -> None:
    from core.storage_service import read_json, write_json

    target = tmp_path / "order" / "config.json"
    payload = {
        "order_id": "order_test",
        "status": "draft",
        "customer": {"prenom": "Alice", "email": "alice@example.com"},
        "width_mm": 80.0,
        "note": "accentué",
    }

    stored = write_json(target, payload)

    assert read_json(target) == payload
    assert stored.name == "config.json"
    assert stored.path == str(target)
    expected_text = json.dumps(payload, ensure_ascii=False, indent=2)
    assert stored.size_bytes == len(expected_text.encode("utf-8"))

    raw = target.read_text(encoding="utf-8")
    assert json.loads(raw) == payload
    assert raw == expected_text


def test_stored_file_fields(tmp_path: Path) -> None:
    from core.storage_service import StoredFile, save_bytes_to_path

    target = tmp_path / "artifact.bin"
    data = b"12345"

    stored = save_bytes_to_path(target, data)

    assert isinstance(stored, StoredFile)
    assert stored.name == "artifact.bin"
    assert stored.path == str(target)
    assert stored.size_bytes == 5
    assert stored.content_type is None


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-q"]))
