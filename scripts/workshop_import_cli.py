#!/usr/bin/env python3
"""
CLI import Atelier — appelé par l'API Next.js (/api/workshop/import).

Usage :
  python scripts/workshop_import_cli.py \\
    --input /path/to/file.png \\
    --file-name drawing.png \\
    --output-dir apps/web/public/preview/sessions/abc123 \\
    --width-mm 80
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from core.workshop_import_service import (  # noqa: E402
    WorkshopImportRequest,
    import_workshop_drawing,
)


def main() -> int:
    parser = argparse.ArgumentParser(description="Import Atelier — analyse + Preview Asset.")
    parser.add_argument("--input", required=True, help="Fichier source (svg/png/jpg)")
    parser.add_argument("--file-name", required=True, help="Nom original du fichier")
    parser.add_argument("--mime", default=None, help="MIME type optionnel")
    parser.add_argument("--session-id", default=None, help="ID session (sinon UUID)")
    parser.add_argument("--output-dir", required=True, help="Dossier de sortie GLB/manifest")
    parser.add_argument("--width-mm", type=float, default=80.0)
    parser.add_argument("--product-type", default="cutter")
    args = parser.parse_args()

    input_path = Path(args.input)
    if not input_path.is_file():
        print(json.dumps({"ok": False, "error": f"Fichier introuvable : {input_path}"}))
        return 1

    result = import_workshop_drawing(
        WorkshopImportRequest(
            file_name=args.file_name,
            file_bytes=input_path.read_bytes(),
            mime_type=args.mime,
            product_type=args.product_type,
            width_mm=args.width_mm,
            session_id=args.session_id,
            output_dir=Path(args.output_dir),
        )
    )

    print(json.dumps(result.to_api_dict(), ensure_ascii=True))
    return 0 if result.ok else 1


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as error:
        dep_code = None
        if isinstance(error, ModuleNotFoundError):
            dep_code = "dependency_missing"
        print(
            json.dumps(
                {
                    "ok": False,
                    "error": str(error),
                    "errorCode": dep_code or "server_error",
                    "stage": "cli_startup",
                    "debugMessage": f"{type(error).__name__}: {error}",
                },
                ensure_ascii=True,
            )
        )
        raise SystemExit(1)
