#!/usr/bin/env python3
"""CLI génération preview Atelier — mesh + GLB (Niveau 2)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from core.workshop_import_service import (  # noqa: E402
    WORKSHOP_DEFAULT_SMOOTH,
    WorkshopCleanRequest,
    WorkshopCleaningSettings,
    generate_workshop_preview,
)
from core.material_intent.migrate import legacy_use_case_to_material_intent  # noqa: E402
from scripts.workshop_clean_cli import _parse_bool  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="Génération preview Atelier — mesh + GLB.")
    parser.add_argument("--session-id", required=True)
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--width-mm", type=float, default=80.0)
    parser.add_argument("--product-type", default="cutter")
    parser.add_argument("--use-case", default="")
    parser.add_argument("--material-intent", default="")
    parser.add_argument("--denoise", type=int, default=0)
    parser.add_argument("--smooth", type=int, default=WORKSHOP_DEFAULT_SMOOTH)
    parser.add_argument("--invert", default="false")
    parser.add_argument("--auto-crop", default="true")
    parser.add_argument("--use-manual-crop", default="false")
    parser.add_argument("--manual-crop", default="")
    parser.add_argument(
        "--contour-fidelity",
        default="inside",
        choices=["inside", "center", "outside"],
    )
    args = parser.parse_args()

    manual_crop = None
    if args.manual_crop.strip():
        manual_crop = json.loads(args.manual_crop)

    cleaning = WorkshopCleaningSettings(
        denoise=args.denoise,
        smooth=args.smooth,
        invert=_parse_bool(args.invert),
        auto_crop=_parse_bool(args.auto_crop),
        use_manual_crop=_parse_bool(args.use_manual_crop),
        manual_crop=manual_crop,
        contour_fidelity=args.contour_fidelity,
    ).clamped()

    material_intent = None
    if args.material_intent.strip():
        material_intent = legacy_use_case_to_material_intent(args.material_intent).value
    elif args.use_case.strip():
        material_intent = legacy_use_case_to_material_intent(args.use_case).value

    result = generate_workshop_preview(
        WorkshopCleanRequest(
            session_id=args.session_id,
            output_dir=Path(args.output_dir),
            width_mm=args.width_mm,
            product_type=args.product_type,
            material_intent=material_intent,
            cleaning=cleaning,
        )
    )

    print(json.dumps(result.to_api_dict(), ensure_ascii=False))
    return 0 if result.ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
