"""
Classification et sélection des contours dessin — source structurée vs fabrication.

Couche 1 : classify + persist (drawing-source.svg + contours.json)
Couche 2 : select_active_contours_for_product
Couche 3 : prepare uniquement les actifs → motif.svg
"""

from __future__ import annotations

import json
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal

from shapely.geometry import Polygon
from shapely.geometry.polygon import orient
from shapely.wkt import dumps as wkt_dumps
from shapely.wkt import loads as wkt_loads

ContourRole = Literal["outer", "secondary", "orphan"]
ContourIntent = Literal["ignore", "cut", "mark"]

CONTOURS_JSON_VERSION = 1
SOURCE_SVG_NAME = "drawing-source.svg"
CONTOURS_JSON_NAME = "contours.json"


@dataclass
class ContourRecord:
    """
    Contour classifié post-vectorisation.

    Sémantique MVP :
    - ``active`` : inclusion dans motif.svg / fabrication courante.
    - ``intent`` : mode futur (ignore | cut | mark) — surtout pour secondary/orphan.
      Pour l'outer actif, ``intent="ignore"`` est normal : l'outer n'a pas de mode
      alternatif au MVP ; seul ``active=True`` le rend fabricable.
    """
    id: str
    role: ContourRole
    geometry: Polygon
    active: bool = False
    intent: ContourIntent = "ignore"
    parent_id: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        bounds = self.geometry.bounds
        return {
            "id": self.id,
            "role": self.role,
            "active": self.active,
            "intent": self.intent,
            "parentId": self.parent_id,
            "geometryWkt": wkt_dumps(self.geometry),
            "metadata": {
                **self.metadata,
                "area": float(self.geometry.area),
                "bounds": [float(v) for v in bounds],
            },
        }

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> ContourRecord:
        meta = dict(payload.get("metadata") or {})
        meta.pop("area", None)
        meta.pop("bounds", None)
        return cls(
            id=str(payload["id"]),
            role=payload["role"],
            geometry=wkt_loads(str(payload["geometryWkt"])),
            active=bool(payload.get("active", False)),
            intent=payload.get("intent", "ignore"),
            parent_id=payload.get("parentId"),
            metadata=meta,
        )


@dataclass
class DrawingContours:
    contours: list[ContourRecord]
    outer_id: str
    diagnostics: list[str] = field(default_factory=list)
    product_type: str | None = None

    def outer(self) -> ContourRecord:
        for record in self.contours:
            if record.id == self.outer_id:
                return record
        raise KeyError(f"outer contour {self.outer_id!r} introuvable")

    def by_role(self, role: ContourRole) -> list[ContourRecord]:
        return [record for record in self.contours if record.role == role]

    def source_geometries(self) -> list[Polygon]:
        """Géométries pour drawing-source.svg — sans doublon des trous topologiques."""
        geoms: list[Polygon] = []
        for record in self.contours:
            if record.metadata.get("kind") == "interior":
                continue
            geoms.append(record.geometry)
        return geoms

    def active_geometries(self) -> list[Polygon]:
        return [
            record.geometry
            for record in self.contours
            if record.active and record.metadata.get("kind") != "interior"
        ]

    def to_dict(self) -> dict[str, Any]:
        return {
            "version": CONTOURS_JSON_VERSION,
            "outerId": self.outer_id,
            "productType": self.product_type,
            "contours": [record.to_dict() for record in self.contours],
            "diagnostics": list(self.diagnostics),
        }

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> DrawingContours:
        return cls(
            contours=[
                ContourRecord.from_dict(item)
                for item in payload.get("contours") or []
            ],
            outer_id=str(payload["outerId"]),
            diagnostics=list(payload.get("diagnostics") or []),
            product_type=payload.get("productType"),
        )


def _normalize_polygon(polygon: Polygon) -> Polygon:
    if polygon.is_empty:
        return polygon
    oriented = orient(polygon, sign=1.0)
    if not oriented.is_valid:
        repaired = oriented.buffer(0)
        if isinstance(repaired, Polygon):
            return repaired
    return oriented


def _contained_in(outer: Polygon, inner: Polygon) -> bool:
    if inner.is_empty or outer.is_empty:
        return False
    try:
        return outer.contains(inner.representative_point())
    except Exception:
        return False


def _interior_already_covered(interior: Polygon, separate_paths: list[Polygon]) -> bool:
    if not separate_paths:
        return False
    interior_centroid = interior.representative_point()
    for path in separate_paths:
        try:
            if path.contains(interior_centroid) or path.equals(interior):
                return True
            if interior.area > 0 and abs(path.area - interior.area) / interior.area < 0.05:
                if path.centroid.distance(interior.centroid) < max(interior.area ** 0.5 * 0.05, 1.0):
                    return True
        except Exception:
            continue
    return False


def classify_drawing_contours(polygons: list[Polygon]) -> DrawingContours:
    """
    Classifie les contours post-vectorisation.

    - outer : plus grande aire
    - secondary : path séparé contenu dans outer, ou trou topologique (interior)
    - orphan : path séparé non contenu dans outer
    """
    cleaned = [_normalize_polygon(poly) for poly in polygons if poly and not poly.is_empty]
    if not cleaned:
        raise ValueError("Aucun contour à classifier.")

    ordered = sorted(cleaned, key=lambda shape: shape.area, reverse=True)
    outer_poly = ordered[0]
    outer_id = "c-outer"
    diagnostics: list[str] = []

    records: list[ContourRecord] = [
        ContourRecord(
            id=outer_id,
            role="outer",
            geometry=outer_poly,
            metadata={"kind": "path"},
        )
    ]

    separate_secondaries: list[Polygon] = []
    orphan_count = 0
    for index, polygon in enumerate(ordered[1:], start=1):
        if _contained_in(outer_poly, polygon):
            role: ContourRole = "secondary"
            parent_id = outer_id
            separate_secondaries.append(polygon)
        else:
            role = "orphan"
            parent_id = None
            orphan_count += 1
        records.append(
            ContourRecord(
                id=f"c-path-{index}",
                role=role,
                geometry=polygon,
                parent_id=parent_id,
                metadata={"kind": "path"},
            )
        )

    for hole_index, ring in enumerate(outer_poly.interiors):
        hole = _normalize_polygon(Polygon(ring.coords))
        if hole.is_empty:
            continue
        if _interior_already_covered(hole, separate_secondaries):
            continue
        records.append(
            ContourRecord(
                id=f"c-hole-{hole_index}",
                role="secondary",
                geometry=hole,
                parent_id=outer_id,
                metadata={"kind": "interior"},
            )
        )

    if orphan_count:
        diagnostics.append(
            f"{orphan_count} contour(s) indépendant(s) conservé(s) hors forme principale (orphan)."
        )

    return DrawingContours(
        contours=records,
        outer_id=outer_id,
        diagnostics=diagnostics,
    )


def select_active_contours_for_product(
    drawing: DrawingContours,
    product_type: str,
) -> DrawingContours:
    """Applique la politique produit — MVP cutter : outer seul actif."""
    drawing.product_type = product_type
    for record in drawing.contours:
        if product_type == "cutter":
            record.active = record.role == "outer"
        elif product_type == "stamp":
            record.active = record.role in ("outer", "secondary")
        else:
            record.active = record.role == "outer"
    return drawing


def persist_drawing_contours(
    output_dir: Path,
    drawing: DrawingContours,
    source_svg_bytes: bytes,
) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    source_path = output_dir / SOURCE_SVG_NAME
    source_path.write_bytes(source_svg_bytes)
    json_path = output_dir / CONTOURS_JSON_NAME
    json_path.write_text(
        json.dumps(drawing.to_dict(), indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return json_path


def load_drawing_contours(output_dir: Path) -> DrawingContours | None:
    json_path = output_dir / CONTOURS_JSON_NAME
    if not json_path.is_file():
        return None
    payload = json.loads(json_path.read_text(encoding="utf-8"))
    return DrawingContours.from_dict(payload)


def source_svg_path(output_dir: Path) -> Path:
    return output_dir / SOURCE_SVG_NAME


@dataclass
class AnalyzeContourResult:
    motif_svg_bytes: bytes
    prepared_polygons: list[Polygon]
    source_svg_bytes: bytes
    drawing: DrawingContours
    error: str | None = None

    @property
    def ok(self) -> bool:
        return self.error is None


def build_contour_artifacts_from_polygons(
    raw_polygons: list[Polygon],
    *,
    product_type: str,
    cleanup: int,
) -> AnalyzeContourResult:
    """
    Pipeline complet : classify → select → source SVG → prepare actifs → motif SVG.
    """
    from image_vectorizer import polygons_to_svg, prepare_polygons_for_product

    try:
        drawing = classify_drawing_contours(raw_polygons)
    except ValueError as error:
        return AnalyzeContourResult(b"", [], b"", DrawingContours([], ""), str(error))

    select_active_contours_for_product(drawing, product_type)

    source_geoms = drawing.source_geometries()
    if not source_geoms:
        return AnalyzeContourResult(
            b"", [], b"", drawing, "Aucun contour source exploitable."
        )

    try:
        source_svg_text = polygons_to_svg(source_geoms)
    except ValueError as error:
        return AnalyzeContourResult(b"", [], b"", drawing, str(error))

    active_geoms = drawing.active_geometries()
    if not active_geoms:
        return AnalyzeContourResult(
            b"", [], source_svg_text.encode("utf-8"), drawing,
            "Aucun contour actif pour la fabrication.",
        )

    prepared = prepare_polygons_for_product(active_geoms, product_type, cleanup)
    if not prepared:
        return AnalyzeContourResult(
            b"", [], source_svg_text.encode("utf-8"), drawing,
            "Le contour actif est invalide pour la fabrication.",
        )

    try:
        motif_svg_text = polygons_to_svg(prepared)
    except ValueError as error:
        return AnalyzeContourResult(
            b"", [], source_svg_text.encode("utf-8"), drawing, str(error)
        )

    return AnalyzeContourResult(
        motif_svg_bytes=motif_svg_text.encode("utf-8"),
        prepared_polygons=prepared,
        source_svg_bytes=source_svg_text.encode("utf-8"),
        drawing=drawing,
    )


def new_contour_id(prefix: str = "c") -> str:
    return f"{prefix}-{uuid.uuid4().hex[:8]}"
