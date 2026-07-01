"""
Validations métier indépendantes de l'interface Streamlit.

Retourne des résultats structurés réutilisables par l'UI ou une future API.
L'app continue d'utiliser ses validations inline jusqu'à branchement explicite.

Étape 2.4 : product_type, largeur, fichier uploadé.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import PurePath

from config import (
    CUTTER_WIDTH_MAX,
    CUTTER_WIDTH_MIN,
    STAMP_WIDTH_MAX,
    STAMP_WIDTH_MIN,
)

_VALID_PRODUCT_TYPES = frozenset({"cutter", "stamp"})
_ALLOWED_UPLOAD_SUFFIXES = frozenset({".svg", ".png", ".jpg", ".jpeg", ".webp"})
_HEIC_SUFFIXES = frozenset({".heic", ".heif"})
_RASTER_MIMES = frozenset(
    {
        "image/png",
        "image/jpeg",
        "image/jpg",
        "image/pjpeg",
        "image/webp",
    }
)
_HEIC_MIMES = frozenset(
    {
        "image/heic",
        "image/heif",
        "image/heic-sequence",
        "image/heif-sequence",
    }
)
_MAX_UPLOAD_BYTES = 15 * 1024 * 1024  # 15 Mo — photos mobile incluses

HEIC_UNSUPPORTED_MESSAGE = (
    "Les photos HEIC ne sont pas encore prises en charge. "
    "Convertissez la photo en JPG ou prenez une capture d'écran."
)
UPLOAD_FORMATS_MESSAGE = "Formats acceptés : SVG, PNG, JPG, JPEG ou WEBP."
FILE_TOO_LARGE_MESSAGE = (
    "Cette image est trop lourde. Essayez de la recadrer ou de l'envoyer en taille moyenne."
)


@dataclass
class ValidationIssue:
    """Problème détecté lors d'une validation métier."""

    code: str
    message: str
    severity: str = "error"  # error | warning | info


@dataclass
class ValidationResult:
    """Résultat agrégé d'une ou plusieurs validations."""

    ok: bool
    issues: list[ValidationIssue] = field(default_factory=list)


def combine_validation_results(*results: ValidationResult) -> ValidationResult:
    """Fusionne plusieurs résultats ; ok si tous le sont."""
    issues: list[ValidationIssue] = []
    for result in results:
        issues.extend(result.issues)
    return ValidationResult(ok=all(r.ok for r in results), issues=issues)


def validate_product_type(product_type: str) -> ValidationResult:
    """Accepte uniquement « cutter » et « stamp »."""
    if product_type in _VALID_PRODUCT_TYPES:
        return ValidationResult(ok=True, issues=[])
    return ValidationResult(
        ok=False,
        issues=[
            ValidationIssue(
                code="invalid_product_type",
                message=f"Type de produit invalide : {product_type!r}.",
            )
        ],
    )


def validate_width(product_type: str, width_mm: float) -> ValidationResult:
    """Vérifie la largeur selon les limites config.py du type de produit."""
    type_result = validate_product_type(product_type)
    if not type_result.ok:
        return type_result

    if product_type == "cutter":
        width_min, width_max = CUTTER_WIDTH_MIN, CUTTER_WIDTH_MAX
        label = "emporte-pièce"
    else:
        width_min, width_max = STAMP_WIDTH_MIN, STAMP_WIDTH_MAX
        label = "tampon"

    if width_mm < width_min:
        return ValidationResult(
            ok=False,
            issues=[
                ValidationIssue(
                    code="width_below_min",
                    message=(
                        f"Largeur trop petite pour un {label} "
                        f"({width_mm:g} mm, minimum {width_min:g} mm)."
                    ),
                )
            ],
        )

    if width_mm > width_max:
        return ValidationResult(
            ok=False,
            issues=[
                ValidationIssue(
                    code="width_above_max",
                    message=(
                        f"Largeur trop grande pour un {label} "
                        f"({width_mm:g} mm, maximum {width_max:g} mm)."
                    ),
                )
            ],
        )

    return ValidationResult(ok=True, issues=[])


def _detect_suffix_from_bytes(file_bytes: bytes) -> str | None:
    """Signature binaire — repli si l'extension ou le MIME mobile est absent."""
    if len(file_bytes) >= 3 and file_bytes[:3] == b"\xff\xd8\xff":
        return ".jpg"
    if len(file_bytes) >= 8 and file_bytes[:8] == b"\x89PNG\r\n\x1a\n":
        return ".png"
    if (
        len(file_bytes) >= 12
        and file_bytes[:4] == b"RIFF"
        and file_bytes[8:12] == b"WEBP"
    ):
        return ".webp"
    start = file_bytes[:512].lstrip()
    if start.startswith(b"<?xml") or start.startswith(b"<svg") or b"<svg" in start[:256]:
        return ".svg"
    return None


def is_heic_upload(
    file_name: str | None,
    file_bytes: bytes | None,
    mime_type: str | None = None,
) -> bool:
    """True si le fichier ressemble à une photo HEIC/HEIF (iPhone)."""
    suffix = PurePath((file_name or "").strip()).suffix.lower()
    if suffix in _HEIC_SUFFIXES:
        return True
    mime = (mime_type or "").strip().lower()
    if mime in _HEIC_MIMES:
        return True
    if file_bytes and len(file_bytes) >= 12:
        brand = file_bytes[4:12]
        if brand[:4] == b"ftyp" and any(
            marker in brand for marker in (b"heic", b"heix", b"mif1", b"hevc")
        ):
            return True
    return False


def resolve_upload_format(
    file_name: str | None,
    file_bytes: bytes | None,
    mime_type: str | None = None,
) -> str | None:
    """
    Détecte le format uploadé : « svg », « image », « heic », ou None si inconnu.
    Ne dépend pas uniquement de l'extension (noms mobiles souvent absents).
    """
    if is_heic_upload(file_name, file_bytes, mime_type):
        return "heic"

    mime = (mime_type or "").strip().lower()
    if mime == "image/svg+xml":
        return "svg"
    if mime in _RASTER_MIMES:
        return "image"

    suffix = PurePath((file_name or "").strip()).suffix.lower()
    if suffix == ".svg":
        return "svg"
    if suffix in _ALLOWED_UPLOAD_SUFFIXES - {".svg"}:
        return "image"

    if file_bytes:
        detected = _detect_suffix_from_bytes(file_bytes)
        if detected == ".svg":
            return "svg"
        if detected in _ALLOWED_UPLOAD_SUFFIXES:
            return "image"

    return None


def validate_uploaded_file(
    file_name: str | None,
    file_bytes: bytes | None,
    mime_type: str | None = None,
) -> ValidationResult:
    """
    Vérifie présence, taille et format (svg, png, jpg, jpeg, webp).
    Extension, MIME mobile ou signature binaire — pas le MIME seul.
    """
    if not file_bytes:
        return ValidationResult(
            ok=False,
            issues=[
                ValidationIssue(
                    code="file_empty",
                    message="Le fichier est vide ou illisible.",
                )
            ],
        )

    if len(file_bytes) > _MAX_UPLOAD_BYTES:
        return ValidationResult(
            ok=False,
            issues=[
                ValidationIssue(
                    code="file_too_large",
                    message=FILE_TOO_LARGE_MESSAGE,
                )
            ],
        )

    upload_format = resolve_upload_format(file_name, file_bytes, mime_type)
    if upload_format == "heic":
        return ValidationResult(
            ok=False,
            issues=[
                ValidationIssue(
                    code="heic_unsupported",
                    message=HEIC_UNSUPPORTED_MESSAGE,
                )
            ],
        )

    if upload_format is None:
        suffix = PurePath((file_name or "").strip()).suffix.lower()
        return ValidationResult(
            ok=False,
            issues=[
                ValidationIssue(
                    code="unsupported_file_type",
                    message=(
                        f"Format non pris en charge : {suffix or '(sans extension)'}. "
                        f"{UPLOAD_FORMATS_MESSAGE}"
                    ),
                )
            ],
        )

    return ValidationResult(ok=True, issues=[])


__all__ = (
    "ValidationIssue",
    "ValidationResult",
    "HEIC_UNSUPPORTED_MESSAGE",
    "UPLOAD_FORMATS_MESSAGE",
    "combine_validation_results",
    "is_heic_upload",
    "resolve_upload_format",
    "validate_product_type",
    "validate_uploaded_file",
    "validate_width",
)
