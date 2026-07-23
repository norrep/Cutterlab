#!/usr/bin/env python3
"""CLI nettoyage Atelier — regénère contour + preview depuis la source session."""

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
    reprocess_workshop_session,
)


def _parse_bool(value: str) -> bool:
    return value.strip().lower() in {"1", "true", "yes", "on"}


def parse_user_topology_choices_arg(raw: str) -> dict | None:
    """Parse ``--user-topology-choices`` : objet JSON ou vide → None.

    Pas de valeur inventée. Refuse tout type non-objet.
    """
    text = (raw or "").strip()
    if not text:
        return None
    try:
        value = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ValueError(f"userTopologyChoices JSON invalide : {exc.msg}") from exc
    if not isinstance(value, dict):
        raise ValueError("userTopologyChoices doit être un objet JSON.")
    return value


def main() -> int:
    parser = argparse.ArgumentParser(description="Nettoyage Atelier — reprocess session.")
    parser.add_argument("--session-id", required=True)
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--width-mm", type=float, default=80.0)
    parser.add_argument("--product-type", default="cutter")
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
    parser.add_argument(
        "--user-topology-choices",
        default="",
        help="JSON objet UserTopologyChoices (forwarding brut).",
    )
    args = parser.parse_args()

    manual_crop = None
    if args.manual_crop.strip():
        manual_crop = json.loads(args.manual_crop)

    try:
        choices = parse_user_topology_choices_arg(args.user_topology_choices)
    except ValueError as exc:
        print(
            json.dumps(
                {
                    "ok": False,
                    "error": str(exc),
                    "errorCode": "topology_choices_invalid",
                },
                ensure_ascii=False,
            )
        )
        return 1

    cleaning = WorkshopCleaningSettings(
        denoise=args.denoise,
        smooth=args.smooth,
        invert=_parse_bool(args.invert),
        auto_crop=_parse_bool(args.auto_crop),
        use_manual_crop=_parse_bool(args.use_manual_crop),
        manual_crop=manual_crop,
        contour_fidelity=args.contour_fidelity,
    ).clamped()

    result = reprocess_workshop_session(
        WorkshopCleanRequest(
            session_id=args.session_id,
            output_dir=Path(args.output_dir),
            width_mm=args.width_mm,
            product_type=args.product_type,
            cleaning=cleaning,
            user_topology_choices=choices,
        )
    )

    print(json.dumps(result.to_api_dict(), ensure_ascii=False))
    return 0 if result.ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
