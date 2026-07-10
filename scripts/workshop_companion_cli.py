#!/usr/bin/env python3
"""CLI Companion Atelier — bénéfices sans regénération mesh."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from core.companion import resolve_workshop_companion  # noqa: E402


def _configure_stdout_utf8() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")


def main() -> int:
    _configure_stdout_utf8()
    parser = argparse.ArgumentParser(description="Companion Atelier — messages bénéfices.")
    parser.add_argument("--width-mm", type=float, default=80.0)
    parser.add_argument("--height-mm", type=float, default=None)
    parser.add_argument("--max-dimension-mm", type=float, default=None)
    parser.add_argument("--aspect-ratio", type=float, default=None)
    parser.add_argument("--size-class", default=None)
    parser.add_argument("--product-type", default="cutter")
    parser.add_argument("--use-case", default="")
    parser.add_argument("--material-intent", default="")
    parser.add_argument("--fine-details", default="false")
    args = parser.parse_args()

    fine = args.fine_details.strip().lower() in {"1", "true", "yes", "on"}
    payload = resolve_workshop_companion(
        use_case=args.use_case or None,
        material_intent=args.material_intent or None,
        width_mm=args.width_mm,
        product_type=args.product_type,
        fine_details=fine,
        height_mm=args.height_mm,
        max_dimension_mm=args.max_dimension_mm,
        aspect_ratio=args.aspect_ratio,
        size_class=args.size_class,
    )
    print(json.dumps(payload, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
