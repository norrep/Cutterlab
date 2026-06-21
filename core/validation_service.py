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
_ALLOWED_UPLOAD_SUFFIXES = frozenset({".svg", ".png", ".jpg", ".jpeg"})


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


def validate_uploaded_file(
    file_name: str | None,
    file_bytes: bytes | None,
) -> ValidationResult:
    """
    Vérifie la présence d'un fichier et son extension (svg, png, jpg, jpeg).
    Ne lit pas le contenu binaire.
    """
    name = (file_name or "").strip()
    if not name:
        return ValidationResult(
            ok=False,
            issues=[
                ValidationIssue(
                    code="file_missing",
                    message="Aucun fichier sélectionné.",
                )
            ],
        )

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

    suffix = PurePath(name).suffix.lower()
    if suffix not in _ALLOWED_UPLOAD_SUFFIXES:
        return ValidationResult(
            ok=False,
            issues=[
                ValidationIssue(
                    code="unsupported_file_type",
                    message=(
                        f"Format non pris en charge : {suffix or '(sans extension)'}. "
                        "Formats acceptés : SVG, PNG, JPG, JPEG."
                    ),
                )
            ],
        )

    return ValidationResult(ok=True, issues=[])


__all__ = (
    "ValidationIssue",
    "ValidationResult",
    "combine_validation_results",
    "validate_product_type",
    "validate_uploaded_file",
    "validate_width",
)
