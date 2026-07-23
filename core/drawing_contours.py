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
from collections.abc import Callable, Sequence
from typing import Any, Literal

from shapely.geometry import Polygon
from shapely.geometry.polygon import orient
from shapely.wkt import dumps as wkt_dumps
from shapely.wkt import loads as wkt_loads

from core.hole_matching import GEOM_ERRORS

# Extension générique post-prepare (ex. dosage raster côté appelant).
# Entrée : polygones préparés ; sortie : polygones + diagnostics neutres.
PreparedGeometryTransform = Callable[
    [list[Polygon]],
    tuple[list[Polygon], Sequence[str]],
]

# Remplace prepare_polygons_for_product lorsque la couche d'orchestration
# injecte felt / centerline / échelle. Signature (polygons, type, cleanup).
ProductGeometryPrepare = Callable[[list[Polygon], str, int], list[Polygon]]

ContourRole = Literal["outer", "secondary", "orphan"]
ContourIntent = Literal["ignore", "cut", "mark"]

CONTOURS_JSON_VERSION = 2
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
    topology_decision: dict[str, Any] | None = None
    user_decisions: dict[str, Any] | None = None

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
        payload: dict[str, Any] = {
            "version": CONTOURS_JSON_VERSION,
            "outerId": self.outer_id,
            "productType": self.product_type,
            "contours": [record.to_dict() for record in self.contours],
            "diagnostics": list(self.diagnostics),
        }
        if self.topology_decision is not None:
            payload["topologyDecision"] = self.topology_decision
        if self.user_decisions is not None:
            payload["userDecisions"] = self.user_decisions
        return payload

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
            topology_decision=payload.get("topologyDecision"),
            user_decisions=payload.get("userDecisions"),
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
        return bool(outer.contains(inner.representative_point()))
    except GEOM_ERRORS:
        # Fallback géométrique : centroïde uniquement s'il est dans l'outer.
        try:
            centroid = inner.centroid
            return bool(outer.contains(centroid) or outer.covers(centroid))
        except GEOM_ERRORS:
            return False


def _interior_already_covered(interior: Polygon, separate_paths: list[Polygon]) -> bool:
    if not separate_paths:
        return False
    try:
        interior_centroid = interior.representative_point()
    except GEOM_ERRORS:
        return False
    for path in separate_paths:
        try:
            if path.contains(interior_centroid) or path.equals(interior):
                return True
            if interior.area > 0 and abs(path.area - interior.area) / interior.area < 0.05:
                if path.centroid.distance(interior.centroid) < max(interior.area ** 0.5 * 0.05, 1.0):
                    return True
        except GEOM_ERRORS:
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

    # Trous topologiques embarqués sur un composant non-outer (secondary/orphan)
    # — ex. une lettre B qui porte sa propre contre-forme, tracée comme
    # sous-chemin de son propre <path> SVG (compound path). Sans cette
    # extraction, le trou reste imbriqué dans ``record.geometry`` mais n'a
    # jamais de ``ContourRecord`` interior propre : ``assemble`` reconstruit
    # ensuite ce composant depuis son seul exterior (exterior-only rebuild) et
    # le trou disparaît silencieusement, sans diagnostic. On l'extrait ici pour
    # que ``ownerComponentId`` (assess_topology_decision) et ``holes_by_owner``
    # (assemble) le rattachent explicitement à son propriétaire réel.
    for owner_record in list(records[1:]):
        if owner_record.metadata.get("kind") != "path":
            continue
        for hole_index, ring in enumerate(owner_record.geometry.interiors):
            hole = _normalize_polygon(Polygon(ring.coords))
            if hole.is_empty:
                continue
            if _interior_already_covered(hole, separate_secondaries):
                continue
            records.append(
                ContourRecord(
                    id=f"c-hole-{owner_record.id}-{hole_index}",
                    role="secondary",
                    geometry=hole,
                    parent_id=owner_record.id,
                    metadata={"kind": "interior"},
                )
            )

    if orphan_count:
        diagnostics.append(
            f"{orphan_count} contour(s) indépendant(s) conservé(s) hors forme principale (orphan)."
        )
    peer_hole_count = sum(
        1
        for record in records
        if record.metadata.get("kind") == "interior" and record.parent_id != outer_id
    )
    if peer_hole_count:
        diagnostics.append(
            f"{peer_hole_count} trou(s) topologique(s) conservé(s) sur composant(s) non-outer."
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
    """
    Politique produit héritée.

    Pour le cutter, l'état actif / intent / fab_role est désormais fixé une seule
    fois par ``resolve_fabrication_state`` — ne pas réécraser ici.
    """
    drawing.product_type = product_type
    if product_type == "cutter":
        # Déjà résolu (ou en attente de confirmation) : ne pas réinitialiser.
        if any(
            (c.metadata or {}).get("fab_role") or (c.metadata or {}).get("geometricRole")
            for c in drawing.contours
        ):
            return drawing
        for record in drawing.contours:
            record.active = record.role == "outer"
        return drawing
    for record in drawing.contours:
        if product_type == "stamp":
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
    # Code typé de l'erreur (TopologyChoicesError.code / FabricationStateError.code /
    # HolePreservationError.code) — préservé en plus du message aplati, pour un
    # traitement programmatique sans parser ``diagnostics``.
    error_code: str | None = None

    @property
    def ok(self) -> bool:
        return self.error is None


def build_contour_artifacts_from_polygons(
    raw_polygons: list[Polygon],
    *,
    product_type: str,
    cleanup: int,
    max_dimension_mm: float | None = None,
    source_max_px: float | None = None,
    product_geometry_prepare: ProductGeometryPrepare | None = None,
    prepared_geometry_transform: PreparedGeometryTransform | None = None,
    user_topology_choices: dict[str, Any] | None = None,
    source_kind: str = "svg",
    manual_crop: dict[str, Any] | None = None,
    invert: bool = False,
) -> AnalyzeContourResult:
    """
    Pipeline : classify → assess → fingerprint → résoudre choix (une fois) → motif.

    ``user_topology_choices`` : décisions persistées (componentMode, interiors…).
    Sans choix, une décision ``confirm_*`` n'applique pas de pont silencieux.

    Préparation produit : par défaut, pour un cutter topologique,
    ``prepare_polygons_for_product(..., preserve_counter_holes=True)`` —
    intention explicite (contre-formes), jamais déduite du nombre de trous.
    Felt / raster / centerline passent par ``product_geometry_prepare``
    (couche appelante) sans changer silencieusement cette politique.

    ``prepared_geometry_transform`` : hook optionnel *après* la préparation
    (ex. dosage raster). Absent → pas de transformation. Erreurs de
    programmation des callbacks remontent (pas de catch global).
    """
    from image_vectorizer import polygons_to_svg, prepare_polygons_for_product
    from core.topology_decision import (
        TopologyChoicesError,
        compute_topology_source_fingerprint,
        resolve_fabrication_state,
        UserTopologyChoices,
        assess_topology_decision,
    )

    try:
        drawing = classify_drawing_contours(raw_polygons)
    except ValueError as error:
        return AnalyzeContourResult(b"", [], b"", DrawingContours([], ""), str(error))

    fingerprint = compute_topology_source_fingerprint(
        raw_polygons,
        source_kind=source_kind,
        manual_crop=manual_crop,
        invert=invert,
    )
    topology = assess_topology_decision(drawing)
    topology.source_fingerprint = fingerprint
    drawing.topology_decision = topology.to_dict()

    choices = None
    if user_topology_choices is not None:
        try:
            choices = UserTopologyChoices.from_dict(
                user_topology_choices,
                topology=topology,
                expected_fingerprint=fingerprint,
            )
        except TopologyChoicesError as error:
            drawing.diagnostics.append(f"topology_choices_error={error.code}")
            return AnalyzeContourResult(
                b"",
                [],
                b"",
                drawing,
                str(error),
                error_code=error.code,
            )
        if choices is not None:
            # Persister avec fingerprint serveur (source de vérité).
            if not choices.source_fingerprint:
                choices.source_fingerprint = fingerprint
            drawing.user_decisions = choices.to_dict()

    try:
        resolve_fabrication_state(
            drawing, topology, choices, product_type=product_type
        )
    except TopologyChoicesError as error:
        drawing.diagnostics.append(f"topology_choices_error={error.code}")
        return AnalyzeContourResult(b"", [], b"", drawing, str(error), error_code=error.code)

    source_geoms = drawing.source_geometries()
    if not source_geoms:
        return AnalyzeContourResult(
            b"", [], b"", drawing, "Aucun contour source exploitable."
        )

    try:
        source_svg_text = polygons_to_svg(source_geoms)
    except ValueError as error:
        return AnalyzeContourResult(b"", [], b"", drawing, str(error))

    if product_type == "cutter":
        from core.contour_fabrication import (
            FabricationStateError,
            HolePreservationError,
            assemble_cutter_fabrication_geometries,
        )

        try:
            active_geoms, fab_diag = assemble_cutter_fabrication_geometries(
                drawing,
                max_dimension_mm=max_dimension_mm,
                source_max_px=source_max_px,
            )
        except (FabricationStateError, HolePreservationError) as error:
            drawing.diagnostics.append(f"fabrication_state_error={error.code}")
            return AnalyzeContourResult(
                b"", [], source_svg_text.encode("utf-8"), drawing,
                str(error), error_code=error.code,
            )
        drawing.diagnostics.extend(fab_diag)

        # S1 : une confirmation topologique reste en attente (composant(s) non
        # décidé(s)) — ne pas livrer un motif fabricable qui collapse
        # silencieusement le multi-composant en un outer seul. ``assemble``
        # a déjà tagué ce cas via ``topology_pending_user_confirmation``.
        if "topology_pending_user_confirmation" in fab_diag:
            return AnalyzeContourResult(
                b"", [], source_svg_text.encode("utf-8"), drawing,
                "Confirmation utilisateur requise : composant(s) en attente de "
                "choix avant fabrication (pas de motif partiel).",
                error_code="topology_pending_user_confirmation",
            )
    else:
        active_geoms = drawing.active_geometries()

    if not active_geoms:
        return AnalyzeContourResult(
            b"", [], source_svg_text.encode("utf-8"), drawing,
            "Aucun contour actif pour la fabrication.",
        )

    if product_geometry_prepare is not None:
        prepared = product_geometry_prepare(active_geoms, product_type, cleanup)
    elif product_type == "cutter":
        # Chemin topology / resolved motif : conservation explicite des trous.
        prepared = prepare_polygons_for_product(
            active_geoms,
            product_type,
            cleanup,
            preserve_counter_holes=True,
        )
    else:
        # Stamp / autres : politique legacy (défaut prepare).
        prepared = prepare_polygons_for_product(active_geoms, product_type, cleanup)
    if not prepared:
        return AnalyzeContourResult(
            b"", [], source_svg_text.encode("utf-8"), drawing,
            "Le contour actif est invalide pour la fabrication.",
        )

    if prepared_geometry_transform is not None:
        prepared, transform_diags = prepared_geometry_transform(prepared)
        drawing.diagnostics.extend(transform_diags)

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
