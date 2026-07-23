"""
Pipeline d'import Atelier — Sprint 5.1 Living Workshop.

Upload → analyse / vectorisation → Preview Asset (GLB + manifest + contour détecté).
Sans Streamlit ni session UI.
"""

from __future__ import annotations

import json
import os
import sys
import traceback
import uuid
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

import numpy as np
import config
from core.validation_service import resolve_upload_format, validate_uploaded_file
from core.drawing_contours import (
    AnalyzeContourResult,
    persist_drawing_contours,
    source_svg_path,
    build_contour_artifacts_from_polygons,
)
from image_vectorizer import (
    VectorizeSettings,
    detect_crop_box_with_fallback,
    load_image,
    vectorize_cropped_image,
)
from svg_utils import load_all_closed_polygons
from order_system import generate_preview_tool
from core.material_intent import MaterialIntelligence, MaterialUserOverrides
from core.companion import companion_intro
from core.engineering_intelligence.cutter_engineering_resolver import (
    EngineeringResolvedCutter,
    resolve_cutter_engineering,
)
from core.material_intent.parameters import MaterialResolveResult
from core.workshop_size import (
    WorkshopSizeSpec,
    bounding_dimensions,
    clamp_max_dimension_mm,
    resolve_workshop_size,
    validate_max_dimension_mm,
    workshop_size_manifest_fragment,
)
from cutter_engine import CutterParams
from presets import build_cutter_preset
from preview_asset import (
    PREVIEW_GEOMETRY_PIPELINE_VERSION,
    PREVIEW_PRODUCT_MESH_PIPELINE_VERSION,
    build_functional_band_descriptor,
    build_preview_asset_from_product,
    build_preview_asset_from_regions,
    build_preview_presentation_regions,
    build_production_mesh_static_preview_asset,
    preview_pipeline_mode,
    write_preview_asset_files,
)
from core.orientation_convention import (
    hero_points_cds_from_polygon,
    polygon_path_d_cds,
)
from core.mesh_boolean_union import MeshBooleanUnionError
from core.mesh_rib_anchor_validation import RibAnchorValidationError
from shapely.geometry import Polygon
from shapely.ops import unary_union
from svg_utils import load_scaled_polygons_from_bytes


VECTORIZE_MAX_SIDE = 2400
HERO_CONTOUR_VIEW_SIZE = 200
HERO_CONTOUR_MAX_POINTS = 120
WORKSHOP_PREVIEW_FINE_DETAILS = True
# Lissage minimal — retire le bruit de vectorisation sans adoucir le motif.
WORKSHOP_DEFAULT_SMOOTH = 1

# Frontière métier autour de ``build_preview_for_motif`` — constante stable,
# aucun import au moment du ``except``. ``SilhouetteHealError`` hérite de
# ``ValueError`` et n'est donc pas listée ; son ``.code`` est lu par
# ``_error_code_for_exception``. Pas de ``RuntimeError`` générique.
PREVIEW_BUSINESS_EXCEPTIONS: tuple[type[BaseException], ...] = (
    ValueError,
    OSError,
    ModuleNotFoundError,
    RibAnchorValidationError,
    MeshBooleanUnionError,
)


def _workshop_min_area_px(crop_w: int, crop_h: int) -> int:
    """Seuil d'aire minimal — aligné sur le mode « détails fins » Streamlit."""
    base = max(80, int(crop_w * crop_h * 0.001))
    if WORKSHOP_PREVIEW_FINE_DETAILS:
        return max(16, base // 4)
    return max(40, int(crop_w * crop_h * 0.0003))


CONTOUR_FIDELITY_VALUES = ("inside", "center", "outside")
WORKSHOP_DEFAULT_CONTOUR_FIDELITY = "inside"
# Marge viewBox contour-detected.svg — demi-trait + ~8 % (stroke jamais rogné).
CONTOUR_SVG_VIEW_PADDING_RATIO = 0.08

WORKSHOP_IMPORT_LOG_PREFIX = "[workshop-import]"


def _workshop_import_debug_enabled() -> bool:
    return os.environ.get("CUTTERLAB_WORKSHOP_DEBUG", "").lower() in {
        "1",
        "true",
        "yes",
        "on",
    }


def _workshop_log(
    stage: str,
    *,
    session_id: str | None = None,
    detail: str | None = None,
) -> None:
    sid = f" [{session_id[:8]}]" if session_id else ""
    suffix = f" — {detail}" if detail else ""
    print(
        f"{WORKSHOP_IMPORT_LOG_PREFIX}{sid} {stage}{suffix}",
        file=sys.stderr,
        flush=True,
    )


def _workshop_import_failure(
    *,
    session_id: str | None,
    source_type: str | None,
    stage: str,
    error: Exception,
    error_code: str,
    user_message: str | None = None,
) -> WorkshopImportResult:
    debug_message = f"{type(error).__name__}: {error}"
    _workshop_log(stage, session_id=session_id, detail=f"FAILED {debug_message}")
    if _workshop_import_debug_enabled():
        traceback.print_exc(file=sys.stderr)
    return WorkshopImportResult(
        ok=False,
        session_id=session_id,
        source_type=source_type,
        error=user_message or str(error),
        error_code=error_code,
        stage=stage,
        debug_message=debug_message,
    )

def _analyze_failure_result(
    *,
    session_id: str | None,
    source_type: str | None,
    analyze_result: AnalyzeContourResult,
    stage: str | None = None,
    error_message: str | None = None,
    debug_message: str | None = None,
) -> WorkshopImportResult:
    """Échec analyse : propage ``AnalyzeContourResult.error_code`` typé."""
    drawing = analyze_result.drawing
    manifest: dict[str, Any] | None = None
    if drawing is not None and drawing.topology_decision:
        manifest = {"topologyDecision": drawing.topology_decision}
        if drawing.user_decisions:
            manifest["userDecisions"] = drawing.user_decisions

    return WorkshopImportResult(
        ok=False,
        session_id=session_id,
        source_type=source_type,
        error=(
            error_message
            if error_message is not None
            else (analyze_result.error or "Analyse impossible.")
        ),
        error_code=analyze_result.error_code or "analyze_failed",
        stage=stage,
        debug_message=debug_message,
        manifest=manifest,
    )


def _preview_business_failure(
    *,
    session_id: str | None,
    source_type: str | None,
    error: Exception,
) -> WorkshopImportResult:
    """Échec métier de ``build_preview_for_motif`` — stage ``preview_asset``."""
    return _workshop_import_failure(
        session_id=session_id,
        source_type=source_type,
        stage="preview_asset",
        error=error,
        error_code=_error_code_for_exception(error),
        user_message=str(error),
    )



def _user_message_for_analyze_error(message: str) -> str:
    lowered = message.lower()
    contrast_markers = (
        "contour",
        "contrast",
        "contrasté",
        "aucun contour",
        "contour vide",
        "contour détecté",
        "forme exploitable",
    )
    if any(marker in lowered for marker in contrast_markers):
        return message
    return message


def _dependency_error_code(error: Exception) -> str | None:
    if isinstance(error, ModuleNotFoundError):
        missing = str(error).split("'")
        module = missing[1] if len(missing) > 1 else str(error)
        if module in {"PIL", "cv2", "trimesh", "shapely"}:
            return "dependency_missing"
    return None


def _error_code_for_exception(error: Exception) -> str:
    """Mappe une exception métier preview → code API stable.

    Priorité : attribut ``.code`` typé, puis classes connues déjà importées
    au chargement du module, puis heuristiques de message. Aucun import
    dynamique — surtout pas ``cutter_engine``.
    """
    typed = getattr(error, "code", None)
    if isinstance(typed, str) and typed.strip():
        return typed.strip()

    dep = _dependency_error_code(error)
    if dep:
        return dep
    if isinstance(error, RibAnchorValidationError):
        return "mesh_failed"
    if isinstance(error, MeshBooleanUnionError):
        return "mesh_failed"

    message = str(error).lower()
    if (
        "non étanche" in message
        or "watertight" in message
        or "dégénér" in message
        or "degenerat" in message
        or "mesh vide" in message
        or "non volumique" in message
        or "faces dégénérées" in message
    ):
        return "mesh_failed"
    if "glb" in message or "manifest" in message:
        return "preview_failed"
    if "contour" in message or "vector" in message or "svg" in message:
        return "analyze_failed"
    return "preview_failed"



def _ensure_workshop_mesh_params(
    params: CutterParams,
    *,
    depth_label: str,
    solidity_label: str,
    fine_details: bool,
) -> CutterParams:
    """
    Plancher fabrication B3 pour le mesh preview Atelier.

    Le pipeline Engineering peut produire une lame Standard (1.0 mm) incompatible
    avec l'ancrage nervures B3 (1.2 mm). Le mesh preview applique le plancher
    Renforcée validé slicer — sans modifier le manifest Engineering.
    """
    from dataclasses import replace

    reference = build_cutter_preset(depth_label, solidity_label, fine_details)
    b3_floor = build_cutter_preset(depth_label, "Renforcée", fine_details)
    updates: dict[str, Any] = {}

    blade_floor = max(reference.blade_thickness, b3_floor.blade_thickness)
    if params.blade_thickness < blade_floor - 1e-6:
        updates["blade_thickness"] = blade_floor
    if params.main_ribs_max < b3_floor.main_ribs_max:
        updates["main_ribs_max"] = b3_floor.main_ribs_max
    if params.rib_width < b3_floor.rib_width - 1e-6:
        updates["rib_width"] = b3_floor.rib_width
    if params.rim_height < b3_floor.rim_height - 1e-6:
        updates["rim_height"] = b3_floor.rim_height
    if not updates:
        return params
    return replace(params, **updates)


@dataclass
class WorkshopCleaningSettings:
    """Réglages nettoyage — persistés en session Atelier."""

    denoise: int = 0
    smooth: int = WORKSHOP_DEFAULT_SMOOTH
    invert: bool = False
    auto_crop: bool = True
    use_manual_crop: bool = False
    manual_crop: dict[str, float] | None = None
    contour_fidelity: str = WORKSHOP_DEFAULT_CONTOUR_FIDELITY

    def clamped(self) -> "WorkshopCleaningSettings":
        manual = None
        if self.manual_crop:
            manual = {
                "x": max(0.0, min(1.0, float(self.manual_crop.get("x", 0)))),
                "y": max(0.0, min(1.0, float(self.manual_crop.get("y", 0)))),
                "width": max(0.05, min(1.0, float(self.manual_crop.get("width", 0.5)))),
                "height": max(0.05, min(1.0, float(self.manual_crop.get("height", 0.5)))),
            }
        fidelity = (self.contour_fidelity or WORKSHOP_DEFAULT_CONTOUR_FIDELITY).lower()
        if fidelity not in CONTOUR_FIDELITY_VALUES:
            fidelity = WORKSHOP_DEFAULT_CONTOUR_FIDELITY
        return WorkshopCleaningSettings(
            denoise=max(0, min(8, int(self.denoise))),
            smooth=max(0, min(8, int(self.smooth))),
            invert=bool(self.invert),
            auto_crop=bool(self.auto_crop),
            use_manual_crop=bool(self.use_manual_crop),
            manual_crop=manual,
            contour_fidelity=fidelity,
        )


def cleaning_settings_from_session_dict(
    raw: dict[str, Any] | None,
) -> WorkshopCleaningSettings | None:
    """Charge cleaning depuis session.json — camelCase (Next) ou snake_case (Python)."""
    if not isinstance(raw, dict):
        return None
    manual = raw.get("manual_crop", raw.get("manualCrop"))
    fidelity = raw.get("contour_fidelity", raw.get("contourFidelity"))
    return WorkshopCleaningSettings(
        denoise=int(raw.get("denoise", 0)),
        smooth=int(raw.get("smooth", WORKSHOP_DEFAULT_SMOOTH)),
        invert=bool(raw.get("invert")),
        auto_crop=raw.get("auto_crop", raw.get("autoCrop", True)) is not False,
        use_manual_crop=bool(raw.get("use_manual_crop", raw.get("useManualCrop", False))),
        manual_crop=manual if isinstance(manual, dict) else None,
        contour_fidelity=str(fidelity or WORKSHOP_DEFAULT_CONTOUR_FIDELITY),
    ).clamped()


@dataclass
class WorkshopCleanRequest:
    session_id: str
    output_dir: Path
    width_mm: float
    product_type: str = "cutter"
    material_intent: str | None = None
    cleaning: WorkshopCleaningSettings = field(
        default_factory=WorkshopCleaningSettings
    )
    user_topology_choices: dict[str, Any] | None = None


@dataclass
class WorkshopImportRequest:
    file_name: str
    file_bytes: bytes
    mime_type: str | None = None
    product_type: str = "cutter"
    width_mm: float = 80.0
    material_intent: str | None = None
    session_id: str | None = None
    output_dir: Path | None = None
    cleaning: WorkshopCleaningSettings | None = None
    """Choix topologiques persistés (parties / zones intérieures)."""
    user_topology_choices: dict[str, Any] | None = None


@dataclass
class WorkshopImportResult:
    ok: bool
    session_id: str | None = None
    source_type: str | None = None
    source_preview_url: str | None = None
    error: str | None = None
    error_code: str | None = None
    stage: str | None = None
    debug_message: str | None = None
    manifest: dict[str, Any] | None = None
    detected_svg_bytes: bytes | None = None
    warnings: list[str] = field(default_factory=list)

    def to_api_dict(self) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "ok": self.ok,
            "sessionId": self.session_id,
            "sourceType": self.source_type,
            "sourcePreviewUrl": self.source_preview_url,
            "error": self.error,
            "errorCode": self.error_code,
            "preview": self.manifest,
            "warnings": list(self.warnings),
        }
        if self.stage:
            payload["stage"] = self.stage
        if self.debug_message and _workshop_import_debug_enabled():
            payload["debugMessage"] = self.debug_message
        if self.manifest:
            if self.manifest.get("topologyDecision"):
                payload["topologyDecision"] = self.manifest["topologyDecision"]
            if self.manifest.get("userDecisions"):
                payload["userDecisions"] = self.manifest["userDecisions"]
        return payload


def _resize_bgr_if_needed(image_bgr: np.ndarray, max_side: int) -> np.ndarray:
    height, width = image_bgr.shape[:2]
    if max(width, height) <= max_side:
        return image_bgr
    ratio = max_side / max(width, height)
    import cv2

    return cv2.resize(
        image_bgr,
        (max(1, int(width * ratio)), max(1, int(height * ratio))),
        interpolation=cv2.INTER_AREA,
    )


def _crop_from_normalized(image_bgr: np.ndarray, norm: dict[str, float]) -> np.ndarray:
    height, width = image_bgr.shape[:2]
    left = max(0, min(width - 16, int(norm["x"] * width)))
    top = max(0, min(height - 16, int(norm["y"] * height)))
    crop_w = max(16, min(width - left, int(norm["width"] * width)))
    crop_h = max(16, min(height - top, int(norm["height"] * height)))
    return _crop_bgr(image_bgr, {"left": left, "top": top, "width": crop_w, "height": crop_h})


def _resolve_raster_crop(image_bgr: np.ndarray, clean: WorkshopCleaningSettings) -> np.ndarray:
    """Recadrage raster — bbox Atelier (frontend) prioritaire, pas de double détection."""
    if clean.manual_crop:
        return _crop_from_normalized(image_bgr, clean.manual_crop)
    if clean.auto_crop:
        crop_result = detect_crop_box_with_fallback(image_bgr)
        if crop_result.box is not None:
            return _crop_bgr(image_bgr, crop_result.box)
    return image_bgr


def _source_preview_url(session_id: str, file_name: str, source_type: str) -> str | None:
    if source_type != "image":
        return None
    suffix = Path(file_name).suffix.lower()
    if not suffix:
        suffix = ".png"
    return f"/preview/sessions/{session_id}/source/original{suffix}"


def _crop_bgr(image_bgr: np.ndarray, box: dict) -> np.ndarray:
    left = max(0, int(box["left"]))
    top = max(0, int(box["top"]))
    width = max(1, int(box["width"]))
    height = max(1, int(box["height"]))
    return image_bgr[top : top + height, left : left + width].copy()


def _default_vectorize_settings(
    crop_w: int,
    crop_h: int,
    cleaning: WorkshopCleaningSettings,
) -> VectorizeSettings:
    clean = cleaning.clamped()
    return VectorizeSettings(
        threshold=config.VECTORIZE_THRESHOLD_DEFAULT,
        use_otsu=True,
        invert=clean.invert,
        denoise=clean.denoise,
        contour_cleanup=0,
        auto_trim=False,
        min_area_px=_workshop_min_area_px(crop_w, crop_h),
        strict_denoise=clean.denoise == 0,
    )


def _resolve_material_intelligence(
    *,
    product_type: str,
    material_intent: str | None = None,
    fine_details: bool = WORKSHOP_PREVIEW_FINE_DETAILS,
):
    return MaterialIntelligence.resolve(
        material_intent,
        tool_type=product_type,
        overrides=MaterialUserOverrides(fine_details=fine_details),
    )


def _resolve_cutter_with_blade_solver(
    *,
    material_intent: str | None,
    width_mm: float,
    context_id: str,
    fine_details: bool = WORKSHOP_PREVIEW_FINE_DETAILS,
    kid_safe: bool = False,
    size_spec: WorkshopSizeSpec | None = None,
) -> EngineeringResolvedCutter:
    """Material Intelligence + Blade + Structure Solver → CutterParams + manifest."""
    return resolve_cutter_engineering(
        material_intent=material_intent,
        context_id=context_id,
        width_mm=width_mm,
        fine_details=fine_details,
        kid_safe=kid_safe,
        size_spec=size_spec,
    )


def _workshop_size_from_svg_bytes(
    svg_bytes: bytes,
    product_type: str,
    max_dimension_mm: float,
) -> WorkshopSizeSpec:
    """Calcule les dimensions cibles depuis le motif source (avant mise à l'échelle)."""
    from cutter_engine import CutterParams, load_polygons
    from svg_utils import load_all_closed_polygons

    path = _svg_bytes_to_temp_path(svg_bytes)
    try:
        if product_type == "cutter":
            params = CutterParams()
            main, _ = load_polygons(
                path, params, geometry_semantics="resolved_motif"
            )
            source_w, source_h = bounding_dimensions(main)
        else:
            # Import local : symbole absent du stamp_engine HEAD archive ;
            # le chemin cutter Atelier ne doit pas en dépendre.
            from stamp_engine import imprint_dimensions

            polygons = load_all_closed_polygons(path, 150, min_area=0.01)
            source_w, source_h = imprint_dimensions(polygons)
        return resolve_workshop_size(source_w, source_h, max_dimension_mm)
    finally:
        if path and Path(path).is_file():
            Path(path).unlink(missing_ok=True)


def _svg_bytes_to_temp_path(svg_bytes: bytes) -> str:
    import os
    import tempfile

    config.TEMP_DIR.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(delete=False, suffix=".svg", dir=config.TEMP_DIR) as tmp:
        tmp.write(svg_bytes)
        return tmp.name


def _material_intent_from_meta(meta: dict[str, Any] | None) -> str | None:
    if not meta:
        return None
    return meta.get("materialIntent")


def _effective_material_intent(
    explicit: str | None,
    meta: dict[str, Any] | None = None,
) -> str | None:
    if explicit:
        return explicit
    return _material_intent_from_meta(meta)


def _update_session_material_intent(output_dir: Path, material_intent: str | None) -> None:
    if not material_intent:
        return
    meta_path = _session_meta_path(output_dir)
    if not meta_path.is_file():
        return
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    meta["materialIntent"] = material_intent
    meta_path.write_text(
        json.dumps(meta, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


def _session_meta_path(output_dir: Path) -> Path:
    return output_dir / "session.json"


def _guard_max_dimension(width_mm: float, product_type: str) -> WorkshopImportResult | None:
    """Bloque les requêtes hors limites produit (plus grande dimension en mm)."""
    validation = validate_max_dimension_mm(width_mm, product_type)
    if validation.ok:
        return None
    issue = validation.issues[0]
    return WorkshopImportResult(
        ok=False,
        error=issue.message,
        error_code=issue.code,
    )


def _persist_topology_pending_session(
    *,
    output_dir: Path,
    file_name: str,
    file_bytes: bytes,
    source_type: str,
    cleaning: WorkshopCleaningSettings,
    material_intent: str | None,
    analyze_result: AnalyzeContourResult,
) -> None:
    """Source + contours topologiques — reprocess contour/clean après pending."""
    output_dir.mkdir(parents=True, exist_ok=True)
    _persist_session_source(
        output_dir,
        file_name=file_name,
        file_bytes=file_bytes,
        source_type=source_type,
        cleaning=cleaning,
        material_intent=material_intent,
    )
    drawing = analyze_result.drawing
    if drawing is not None and analyze_result.source_svg_bytes:
        persist_drawing_contours(
            output_dir, drawing, analyze_result.source_svg_bytes
        )
    manifest: dict[str, Any] = {}
    if drawing is not None and drawing.topology_decision:
        manifest["topologyDecision"] = drawing.topology_decision
        if drawing.user_decisions:
            manifest["userDecisions"] = drawing.user_decisions
    if manifest:
        _manifest_path(output_dir).write_text(
            json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )


def _persist_session_source(
    output_dir: Path,
    *,
    file_name: str,
    file_bytes: bytes,
    source_type: str,
    cleaning: WorkshopCleaningSettings,
    material_intent: str | None = None,
) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    source_dir = output_dir / "source"
    source_dir.mkdir(parents=True, exist_ok=True)
    suffix = Path(file_name).suffix.lower()
    if not suffix:
        suffix = ".svg" if source_type == "svg" else ".png"
    (source_dir / f"original{suffix}").write_bytes(file_bytes)
    meta = {
        "fileName": file_name,
        "sourceType": source_type,
        "cleaning": asdict(cleaning.clamped()),
    }
    if material_intent:
        meta["materialIntent"] = material_intent
    _session_meta_path(output_dir).write_text(
        json.dumps(meta, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


def _load_session_source(output_dir: Path) -> tuple[bytes, dict[str, Any]]:
    meta_path = _session_meta_path(output_dir)
    if not meta_path.is_file():
        raise FileNotFoundError("Session Atelier introuvable — réimportez le dessin.")

    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    source_dir = output_dir / "source"
    candidates = sorted(source_dir.glob("original.*"))
    if not candidates:
        raise FileNotFoundError("Fichier source absent pour cette session.")

    return candidates[0].read_bytes(), meta


def _polygon_outline_path_d(
    polygon: Polygon, minx: float, miny: float, maxy: float
) -> str | None:
    return polygon_path_d_cds(polygon, minx, miny, maxy)


def polygons_to_contour_outline_svg(polygons: list[Polygon]) -> str:
    """SVG contour trait (affichage Atelier) — sans remplissage."""
    if not polygons:
        raise ValueError("Aucun polygone à exporter en SVG.")

    union = unary_union(polygons)
    minx, miny, maxx, maxy = union.bounds
    width = max(maxx - minx, 1.0)
    height = max(maxy - miny, 1.0)
    stroke = max(1.0, min(width, height) * 0.012)
    pad_x = width * CONTOUR_SVG_VIEW_PADDING_RATIO + stroke / 2.0
    pad_y = height * CONTOUR_SVG_VIEW_PADDING_RATIO + stroke / 2.0
    view_w = width + 2.0 * pad_x
    view_h = height + 2.0 * pad_y

    path_parts = []
    for polygon in polygons:
        if polygon.is_empty:
            continue
        path_d = _polygon_outline_path_d(polygon, minx, miny, maxy)
        if path_d:
            path_parts.append(
                f'<path d="{path_d}" fill="none" stroke="#1A1A1A" '
                f'stroke-width="{stroke:.2f}" stroke-linejoin="round" '
                f'stroke-linecap="round"/>'
            )

    if not path_parts:
        raise ValueError("Impossible de créer le SVG : contour vide.")

    paths_xml = "\n  ".join(path_parts)
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<svg xmlns="http://www.w3.org/2000/svg" '
        f'viewBox="0 0 {view_w:.3f} {view_h:.3f}" '
        f'preserveAspectRatio="xMidYMid meet">\n'
        f'  <g transform="translate({pad_x:.3f},{pad_y:.3f})">\n'
        f"    {paths_xml}\n"
        f"  </g>\n"
        "</svg>"
    )


def hero_contour_descriptor_from_polygon(
    polygon, *, view_size: int = HERO_CONTOUR_VIEW_SIZE
) -> dict[str, float | str | int]:
    """Points + viewBox alignés sur le même repère CDS que contour-detected.svg."""
    return hero_points_cds_from_polygon(
        polygon, view_size=view_size, max_points=HERO_CONTOUR_MAX_POINTS
    )


def hero_contour_points_from_polygon(polygon, *, view_size: int = HERO_CONTOUR_VIEW_SIZE) -> str:
    """Points « x,y » normalisés pour l'animation Hero Moment."""
    return str(hero_contour_descriptor_from_polygon(polygon, view_size=view_size)["points"])


def _load_raw_polygons_from_svg_bytes(file_bytes: bytes, samples: int = 150) -> list:
    """Polygones SVG bruts — sans préparation produit ni mise à l'échelle."""
    from svg_utils import load_polygons_from_svg_bytes

    return load_polygons_from_svg_bytes(file_bytes, samples=samples)


def analyze_raster_to_svg(
    file_bytes: bytes,
    cleaning: WorkshopCleaningSettings | None = None,
    product_type: str = "cutter",
    user_topology_choices: dict[str, Any] | None = None,
) -> AnalyzeContourResult:
    """
    Photo / raster → source structurée + motif de fabrication (outer actif seul pour cutter).
    """
    clean = (cleaning or WorkshopCleaningSettings()).clamped()

    try:
        image_bgr = load_image(file_bytes)
    except ValueError as error:
        return AnalyzeContourResult(b"", [], b"", _empty_drawing_contours(), str(error))

    image_bgr = _resize_bgr_if_needed(image_bgr, VECTORIZE_MAX_SIDE)

    from core.raster_crop_assessment import (
        assess_raster_crop_confirmation,
        build_crop_topology_decision,
    )

    crop_assessment = assess_raster_crop_confirmation(image_bgr, clean)
    if crop_assessment.needs_crop:
        drawing = _empty_drawing_contours()
        topology = build_crop_topology_decision(crop_assessment)
        drawing.topology_decision = topology.to_dict()
        return AnalyzeContourResult(
            b"",
            [],
            b"",
            drawing,
            "Confirmez le recadrage du dessin avant de continuer.",
            error_code="crop_confirmation_required",
        )

    cropped = _resolve_raster_crop(image_bgr, clean)

    crop_h, crop_w = cropped.shape[:2]
    settings = _default_vectorize_settings(crop_w, crop_h, clean)

    try:
        result = vectorize_cropped_image(cropped, settings)
    except Exception as error:
        return AnalyzeContourResult(
            b"", [], b"", _empty_drawing_contours(),
            f"Impossible de détecter un contour dans cette image : {error}",
        )

    if not result.polygons:
        return AnalyzeContourResult(
            b"", [], b"", _empty_drawing_contours(),
            "Aucun contour détecté. Essayez un dessin plus contrasté ou un fichier SVG.",
        )

    return build_contour_artifacts_from_polygons(
        result.polygons,
        product_type=product_type,
        cleanup=clean.smooth,
        user_topology_choices=user_topology_choices,
        source_kind="raster",
        manual_crop=getattr(clean, "manual_crop", None),
        invert=bool(getattr(clean, "invert", False)),
    )


def analyze_svg_bytes(
    file_bytes: bytes,
    cleaning: WorkshopCleaningSettings | None = None,
    product_type: str = "cutter",
    user_topology_choices: dict[str, Any] | None = None,
) -> AnalyzeContourResult:
    """SVG uploadé → source structurée + motif de fabrication."""
    clean = (cleaning or WorkshopCleaningSettings()).clamped()
    try:
        polygons = _load_raw_polygons_from_svg_bytes(file_bytes)
    except Exception as error:
        return AnalyzeContourResult(
            b"", [], b"", _empty_drawing_contours(),
            f"SVG illisible ou sans forme utilisable : {error}",
        )

    if not polygons:
        return AnalyzeContourResult(
            b"", [], b"", _empty_drawing_contours(),
            "Le SVG ne contient aucune forme exploitable.",
        )

    return build_contour_artifacts_from_polygons(
        polygons,
        product_type=product_type,
        cleanup=clean.smooth,
        user_topology_choices=user_topology_choices,
        source_kind="svg",
        manual_crop=None,
        invert=False,
    )


def _empty_drawing_contours():
    from core.drawing_contours import DrawingContours

    return DrawingContours(contours=[], outer_id="")


def build_preview_for_motif(
    *,
    session_id: str,
    output_dir: Path,
    product_type: str,
    svg_bytes: bytes,
    width_mm: float,
    file_name: str,
    source_type: str,
    prepared_polygons: list,
    main_polygon,
    contour_fidelity: str = WORKSHOP_DEFAULT_CONTOUR_FIDELITY,
    material_intent: str | None = None,
) -> tuple[dict[str, Any], bytes]:
    """Génère GLB + manifest + enrichit detectedContour."""
    from core.workshop_clean_timer import get_clean_timer

    timer = get_clean_timer()
    engineering_fragment: dict[str, Any] | None = None
    resolution: EngineeringResolvedCutter | None = None
    size_spec = _workshop_size_from_svg_bytes(svg_bytes, product_type, width_mm)
    solidity_label = "Standard"
    if product_type == "cutter":
        _workshop_log("engineering resolved", session_id=session_id, detail="start")
        resolution = _resolve_cutter_with_blade_solver(
            material_intent=material_intent,
            width_mm=width_mm,
            context_id=f"workshop-{session_id}",
            fine_details=WORKSHOP_PREVIEW_FINE_DETAILS,
            size_spec=size_spec,
        )
        _workshop_log("engineering resolved", session_id=session_id, detail="done")
        material = resolution.material
        params = resolution.cutter_params
        engineering_fragment = resolution.engineering_intelligence
        solidity_label = resolution.solidity_label
    else:
        material = _resolve_material_intelligence(
            product_type=product_type,
            material_intent=material_intent,
        )
        params = material.stamp_params
        if params is None:
            raise ValueError("Material Intelligence n'a pas produit de paramètres tampon.")

    depth_label = material.depth_label or "Standard"

    mesh_params = params
    if product_type == "cutter":
        mesh_params = _ensure_workshop_mesh_params(
            params,
            depth_label=depth_label,
            solidity_label=solidity_label,
            fine_details=WORKSHOP_PREVIEW_FINE_DETAILS,
        )

    if timer:
        timer.mark("mesh generation start")
    _workshop_log("mesh generated", session_id=session_id, detail="start")
    summary = generate_preview_tool(
        product_type=product_type,
        svg_bytes=svg_bytes,
        params=mesh_params,
        width_mm=width_mm,
        fine_details=WORKSHOP_PREVIEW_FINE_DETAILS,
        source_type=source_type,
        file_name=file_name,
        depth=depth_label,
        solidity=solidity_label,
        workshop_fast=True,
        contour_fidelity=contour_fidelity,
        geometry_semantics="resolved_motif",
    )

    if summary.mesh is None or summary.info is None:
        raise ValueError("Échec de génération 3D — mesh ou métadonnées absentes.")

    if timer:
        timer.mark("mesh generation done")
        timer.mark("svg generated")
    _workshop_log(
        "mesh generated",
        session_id=session_id,
        detail=f"{len(summary.mesh.faces):,} faces",
    )

    frame_origin = tuple(float(v) for v in summary.info.cutting_frame_origin)
    display_polygons, main_fidelity = _polygons_for_contour_display(
        svg_bytes,
        width_mm,
        product_type,
        contour_fidelity,
        material_intent=material_intent,
        output_dir=output_dir,
    )
    if main_fidelity is None:
        raise ValueError("Impossible de dériver le contour avec fidélité.")

    fixture_id = f"workshop-{session_id}"
    model_url = f"/preview/sessions/{session_id}/model.glb"
    contour_url = f"/preview/sessions/{session_id}/contour-detected.svg"

    pipeline_mode = preview_pipeline_mode()

    if pipeline_mode == "production_mesh_static" and product_type == "cutter":
        preview_result = build_production_mesh_static_preview_asset(
            summary.mesh,
            frame_origin,
            fixture_id=fixture_id,
            model_url=model_url,
            tool_type=product_type,
        )
        semantic_regions = getattr(summary.info, "semantic_regions", None)
        production_functional_band = build_functional_band_descriptor(
            semantic_regions,
            params,
            frame_origin,
        )
    else:
        production_functional_band = None
        regions = build_preview_presentation_regions(
            summary.mesh,
            main_fidelity,
            params,
            frame_origin,
            semantic_regions=getattr(summary.info, "semantic_regions", None),
        )
        semantic_regions = getattr(summary.info, "semantic_regions", None)

        if pipeline_mode == "single_product_mesh" and product_type == "cutter":
            product_region = regions.get("product")
            if product_region is None:
                raise ValueError("Région product absente — pipeline single_product_mesh.")
            functional_band = build_functional_band_descriptor(
                semantic_regions,
                params,
                frame_origin,
            )
            preview_geometry = {
                "source": "production_mesh",
                "pipelineVersion": PREVIEW_PRODUCT_MESH_PIPELINE_VERSION,
                "regionStrategy": "shader",
                "faceCount": int(len(product_region.faces)),
            }
            preview_result = build_preview_asset_from_product(
                product_region,
                frame_origin,
                product_type,
                fixture_id=fixture_id,
                model_url=model_url,
                functional_band=functional_band,
                preview_geometry=preview_geometry,
                enforce_face_budget=False,
            )
        else:
            preview_geometry = None
            if pipeline_mode == "single_source_regions" and product_type == "cutter":
                product_region = regions.get("product")
                preview_geometry = {
                    "source": "production_mesh",
                    "pipelineVersion": PREVIEW_GEOMETRY_PIPELINE_VERSION,
                    "optimized": False,
                    "faceCount": int(len(product_region.faces)) if product_region is not None else 0,
                }
            preview_result = build_preview_asset_from_regions(
                regions,
                frame_origin,
                product_type,
                fixture_id=fixture_id,
                model_url=model_url,
                preview_geometry=preview_geometry,
                enforce_face_budget=pipeline_mode != "single_source_regions",
            )

    manifest = dict(preview_result.manifest)
    manifest["sourceFileName"] = file_name
    manifest["workshopSize"] = workshop_size_manifest_fragment(size_spec)
    manifest["detectedContour"] = {
        "svgUrl": contour_url,
        **hero_contour_descriptor_from_polygon(main_fidelity),
        "contourFidelity": contour_fidelity,
    }
    manifest["workshopPreview"] = {
        "rotateY180": True,
        "rotateZ180": False,
        **(
            {"productionMeshStatic": True}
            if pipeline_mode == "production_mesh_static"
            else {}
        ),
    }
    if (
        pipeline_mode == "production_mesh_static"
        and product_type == "cutter"
        and production_functional_band is not None
        and production_functional_band.get("enabled")
    ):
        manifest["functionalBand"] = production_functional_band
    manifest["materialIntelligence"] = MaterialIntelligence.manifest_fragment(material)
    if engineering_fragment is not None:
        manifest["engineeringIntelligence"] = engineering_fragment
    if product_type == "cutter" and resolution is not None:
        manifest["companionIntro"] = companion_intro()
        manifest["companionMessages"] = list(resolution.companion_messages)
        if resolution.low_confidence_note:
            manifest["lowConfidenceNote"] = resolution.low_confidence_note
    else:
        from core.companion import build_companion_messages

        companion_messages, low_confidence_note = build_companion_messages(material)
        manifest["companionIntro"] = companion_intro()
        manifest["companionMessages"] = companion_messages
        if low_confidence_note:
            manifest["lowConfidenceNote"] = low_confidence_note

    output_dir.mkdir(parents=True, exist_ok=True)
    glb_path = output_dir / "model.glb"
    manifest_path = output_dir / "manifest.preview.json"
    if timer:
        timer.mark("glb generation start")
    _workshop_log("preview asset generated", session_id=session_id, detail="start")
    write_preview_asset_files(preview_result, glb_path, manifest_path)
    if timer:
        timer.mark("glb generation done")
    _workshop_log("preview asset generated", session_id=session_id, detail="done")

    manifest_path.write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    contour_svg = polygons_to_contour_outline_svg(display_polygons).encode("utf-8")
    (output_dir / "contour-detected.svg").write_bytes(contour_svg)

    return manifest, contour_svg


def _process_source_to_preview(
    *,
    session_id: str,
    output_dir: Path,
    product_type: str,
    file_name: str,
    file_bytes: bytes,
    source_type: str,
    width_mm: float,
    cleaning: WorkshopCleaningSettings,
    material_intent: str | None = None,
    user_topology_choices: dict[str, Any] | None = None,
) -> WorkshopImportResult:
    clean = cleaning.clamped()
    _workshop_log("upload received", session_id=session_id, detail=file_name)
    _workshop_log("file type detected", session_id=session_id, detail=source_type)

    if source_type == "svg":
        _workshop_log("source decoded", session_id=session_id, detail="svg")
        analyze_result = analyze_svg_bytes(
            file_bytes, clean, product_type,
            user_topology_choices=user_topology_choices,
        )
    else:
        _workshop_log("source decoded", session_id=session_id, detail="raster")
        analyze_result = analyze_raster_to_svg(
            file_bytes, clean, product_type,
            user_topology_choices=user_topology_choices,
        )

    from core.workshop_clean_timer import get_clean_timer

    timer = get_clean_timer()
    if timer and analyze_result.ok:
        timer.mark("contour vectorized")

    if not analyze_result.ok:
        _workshop_log(
            "contours extracted",
            session_id=session_id,
            detail=f"FAILED {analyze_result.error}",
        )
        if analyze_result.error_code == "topology_pending_user_confirmation":
            _persist_topology_pending_session(
                output_dir=output_dir,
                file_name=file_name,
                file_bytes=file_bytes,
                source_type=source_type,
                cleaning=clean,
                material_intent=material_intent,
                analyze_result=analyze_result,
            )
        return _analyze_failure_result(
            session_id=session_id,
            source_type=source_type,
            analyze_result=analyze_result,
            stage="contour_extract",
            error_message=_user_message_for_analyze_error(analyze_result.error or ""),
            debug_message=analyze_result.error,
        )

    svg_bytes = analyze_result.motif_svg_bytes
    polygons = analyze_result.prepared_polygons
    drawing = analyze_result.drawing

    _workshop_log(
        "contours extracted",
        session_id=session_id,
        detail=(
            f"{len(drawing.contours)} classified, "
            f"{len(polygons)} fab polygon(s), "
            f"{len(drawing.by_role('secondary'))} secondary"
        ),
    )
    if drawing.diagnostics:
        _workshop_log(
            "contour diagnostics",
            session_id=session_id,
            detail="; ".join(drawing.diagnostics),
        )
    _workshop_log("motif normalized", session_id=session_id)

    main_polygon = polygons[0] if polygons else None

    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "motif.svg").write_bytes(svg_bytes)
    persist_drawing_contours(output_dir, drawing, analyze_result.source_svg_bytes)

    try:
        manifest, _ = build_preview_for_motif(
            session_id=session_id,
            output_dir=output_dir,
            product_type=product_type,
            svg_bytes=svg_bytes,
            width_mm=width_mm,
            file_name=file_name,
            source_type=source_type,
            prepared_polygons=polygons,
            main_polygon=main_polygon,
            contour_fidelity=clean.contour_fidelity,
            material_intent=material_intent,
        )
    except PREVIEW_BUSINESS_EXCEPTIONS as error:
        return _preview_business_failure(
            session_id=session_id,
            source_type=source_type,
            error=error,
        )

    if drawing.topology_decision:
        manifest["topologyDecision"] = drawing.topology_decision
    if drawing.user_decisions:
        manifest["userDecisions"] = drawing.user_decisions

    _workshop_log("manifest written", session_id=session_id)

    _persist_session_source(
        output_dir,
        file_name=file_name,
        file_bytes=file_bytes,
        source_type=source_type,
        cleaning=clean,
        material_intent=material_intent,
    )

    return WorkshopImportResult(
        ok=True,
        session_id=session_id,
        source_type=source_type,
        source_preview_url=_source_preview_url(session_id, file_name, source_type),
        manifest=manifest,
        detected_svg_bytes=svg_bytes,
    )


def _motif_svg_path(output_dir: Path) -> Path:
    return output_dir / "motif.svg"


def _manifest_path(output_dir: Path) -> Path:
    return output_dir / "manifest.preview.json"


def _update_session_cleaning(
    output_dir: Path, cleaning: WorkshopCleaningSettings
) -> None:
    meta_path = _session_meta_path(output_dir)
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    meta["cleaning"] = asdict(cleaning.clamped())
    meta_path.write_text(
        json.dumps(meta, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


def _read_existing_manifest(output_dir: Path) -> dict[str, Any] | None:
    path = _manifest_path(output_dir)
    if not path.is_file():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return None


def _analyze_session_source(
    *,
    file_bytes: bytes,
    source_type: str,
    cleaning: WorkshopCleaningSettings,
    product_type: str = "cutter",
    user_topology_choices: dict[str, Any] | None = None,
) -> AnalyzeContourResult:
    if source_type == "svg":
        return analyze_svg_bytes(
            file_bytes, cleaning, product_type,
            user_topology_choices=user_topology_choices,
        )
    return analyze_raster_to_svg(
        file_bytes, cleaning, product_type,
        user_topology_choices=user_topology_choices,
    )


def _vectorization_inputs_changed(
    previous: WorkshopCleaningSettings,
    current: WorkshopCleaningSettings,
) -> bool:
    """True si smooth/denoise/crop/invert changent — nécessite re-vectorisation."""
    prev = previous.clamped()
    curr = current.clamped()
    if prev.denoise != curr.denoise:
        return True
    if prev.smooth != curr.smooth:
        return True
    if prev.invert != curr.invert:
        return True
    if prev.auto_crop != curr.auto_crop:
        return True
    if prev.use_manual_crop != curr.use_manual_crop:
        return True
    return json.dumps(prev.manual_crop, sort_keys=True) != json.dumps(
        curr.manual_crop, sort_keys=True
    )


def _polygons_for_contour_display(
    svg_bytes: bytes,
    width_mm: float,
    product_type: str,
    contour_fidelity: str,
    material_intent: str | None = None,
    output_dir: Path | None = None,
) -> tuple[list, Any]:
    """
    Polygones échelonnés + offset fidélité (N1 preview 2D).

    Overlay hybride volontaire (MVP cutter) :
    - outer actif → ``motif.svg`` (préparé produit : lissage, centerline cutter)
    - secondaries inactifs → ``drawing-source.svg`` (géométrie source, paths [1:])
    Un seul outer est rendu (pas de double trace) ; les secondaries ne reçoivent
    pas l'offset fidélité lame — affichage informatif uniquement.
    """
    from cutter_engine import SAMPLES_FINE, apply_contour_fidelity_to_shapes

    sample_count = SAMPLES_FINE if WORKSHOP_PREVIEW_FINE_DETAILS else 150
    motif_polygons = load_scaled_polygons_from_bytes(
        svg_bytes, width_mm, product_type, samples=sample_count
    )
    if not motif_polygons:
        return [], None

    secondary_polygons: list = []
    if output_dir is not None:
        source_path = source_svg_path(output_dir)
        if source_path.is_file():
            source_polygons = load_scaled_polygons_from_bytes(
                source_path.read_bytes(),
                width_mm,
                product_type,
                samples=sample_count,
            )
            if len(source_polygons) > 1:
                secondary_polygons = source_polygons[1:]

    if not secondary_polygons and len(motif_polygons) > 1:
        secondary_polygons = motif_polygons[1:]

    main_prepared = motif_polygons[0]

    resolution = _resolve_cutter_with_blade_solver(
        material_intent=material_intent,
        width_mm=width_mm,
        context_id="workshop-contour",
        fine_details=WORKSHOP_PREVIEW_FINE_DETAILS,
    )
    params = resolution.cutter_params
    main_out, _ = apply_contour_fidelity_to_shapes(
        main_prepared, [], params, contour_fidelity
    )
    display = [main_out, *secondary_polygons]
    return display, main_out


def _write_contour_artifacts(
    *,
    session_id: str,
    output_dir: Path,
    display_polygons: list,
    main_polygon,
    contour_fidelity: str,
    existing_manifest: dict[str, Any] | None,
) -> dict[str, Any]:
    contour_svg = polygons_to_contour_outline_svg(display_polygons).encode("utf-8")
    (output_dir / "contour-detected.svg").write_bytes(contour_svg)

    manifest = _merge_detected_contour_manifest(
        session_id=session_id,
        main_polygon=main_polygon,
        existing=existing_manifest,
        contour_fidelity=contour_fidelity,
    )
    _manifest_path(output_dir).write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return manifest


def _reapply_contour_from_motif(
    *,
    session_id: str,
    output_dir: Path,
    width_mm: float,
    product_type: str,
    file_name: str,
    source_type: str,
    cleaning: WorkshopCleaningSettings,
    material_intent: str | None = None,
) -> WorkshopImportResult:
    """Fast path N1 — réapplique fidélité depuis motif.svg sans re-vectoriser."""
    from core.workshop_clean_timer import get_clean_timer

    clean = cleaning.clamped()
    svg_bytes = _motif_svg_path(output_dir).read_bytes()
    timer = get_clean_timer()
    if timer:
        timer.mark("motif loaded (fast path)")

    try:
        display_polygons, main_polygon = _polygons_for_contour_display(
            svg_bytes,
            width_mm,
            product_type,
            clean.contour_fidelity,
            material_intent=material_intent,
            output_dir=output_dir,
        )
    except ValueError as error:
        return WorkshopImportResult(
            ok=False,
            session_id=session_id,
            source_type=source_type,
            error=str(error),
            error_code="fidelity_failed",
        )

    if timer:
        timer.mark("contour fidelity applied")

    # Fast path : pas d'analyse. Préserver topologyDecision / userDecisions
    # déjà présents dans le manifest (via merge existant) — ne rien inventer.
    existing = _read_existing_manifest(output_dir)
    manifest = _write_contour_artifacts(
        session_id=session_id,
        output_dir=output_dir,
        display_polygons=display_polygons,
        main_polygon=main_polygon,
        contour_fidelity=clean.contour_fidelity,
        existing_manifest=existing,
    )
    _update_session_cleaning(output_dir, clean)

    if timer:
        timer.mark("contour artifact written")

    return WorkshopImportResult(
        ok=True,
        session_id=session_id,
        source_type=source_type,
        source_preview_url=_source_preview_url(session_id, file_name, source_type),
        manifest=manifest,
        detected_svg_bytes=svg_bytes,
    )


def _process_source_to_contour(
    *,
    session_id: str,
    output_dir: Path,
    product_type: str,
    width_mm: float,
    file_name: str,
    file_bytes: bytes,
    source_type: str,
    cleaning: WorkshopCleaningSettings,
    material_intent: str | None = None,
    user_topology_choices: dict[str, Any] | None = None,
) -> WorkshopImportResult:
    """Niveau 1 — vectorisation + preview fidélité, sans GLB."""
    clean = cleaning.clamped()
    analyze_result = _analyze_session_source(
        file_bytes=file_bytes,
        source_type=source_type,
        cleaning=clean,
        product_type=product_type,
        user_topology_choices=user_topology_choices,
    )

    from core.workshop_clean_timer import get_clean_timer

    timer = get_clean_timer()
    if timer and analyze_result.ok:
        timer.mark("contour vectorized")

    if not analyze_result.ok:
        return _analyze_failure_result(
            session_id=session_id,
            source_type=source_type,
            analyze_result=analyze_result,
        )

    svg_bytes = analyze_result.motif_svg_bytes
    output_dir.mkdir(parents=True, exist_ok=True)
    _motif_svg_path(output_dir).write_bytes(svg_bytes)
    persist_drawing_contours(
        output_dir, analyze_result.drawing, analyze_result.source_svg_bytes
    )

    try:
        display_polygons, main_polygon = _polygons_for_contour_display(
            svg_bytes,
            width_mm,
            product_type,
            clean.contour_fidelity,
            material_intent=material_intent,
            output_dir=output_dir,
        )
    except ValueError as error:
        return WorkshopImportResult(
            ok=False,
            session_id=session_id,
            source_type=source_type,
            error=str(error),
            error_code="fidelity_failed",
        )

    if timer:
        timer.mark("contour fidelity applied")

    manifest = _write_contour_artifacts(
        session_id=session_id,
        output_dir=output_dir,
        display_polygons=display_polygons,
        main_polygon=main_polygon,
        contour_fidelity=clean.contour_fidelity,
        existing_manifest=_read_existing_manifest(output_dir),
    )
    _update_session_cleaning(output_dir, clean)

    if timer:
        timer.mark("contour artifact written")

    return WorkshopImportResult(
        ok=True,
        session_id=session_id,
        source_type=source_type,
        source_preview_url=_source_preview_url(session_id, file_name, source_type),
        manifest=manifest,
        detected_svg_bytes=svg_bytes,
    )


def _merge_detected_contour_manifest(
    *,
    session_id: str,
    main_polygon,
    existing: dict[str, Any] | None,
    contour_fidelity: str = WORKSHOP_DEFAULT_CONTOUR_FIDELITY,
) -> dict[str, Any]:
    contour_url = f"/preview/sessions/{session_id}/contour-detected.svg"
    manifest = dict(existing or {})
    manifest["detectedContour"] = {
        "svgUrl": contour_url,
        **hero_contour_descriptor_from_polygon(main_polygon),
        "contourFidelity": contour_fidelity,
    }
    manifest.setdefault(
        "workshopPreview", {"rotateY180": True, "rotateZ180": False}
    )
    if "modelUrl" not in manifest:
        manifest["modelUrl"] = f"/preview/sessions/{session_id}/model.glb"
        manifest["fixtureId"] = f"workshop-{session_id}"
    return manifest


def _process_motif_to_preview(
    *,
    session_id: str,
    output_dir: Path,
    product_type: str,
    file_name: str,
    source_type: str,
    width_mm: float,
    cleaning: WorkshopCleaningSettings,
    svg_bytes: bytes,
    polygons: list | None = None,
    material_intent: str | None = None,
) -> WorkshopImportResult:
    """Niveau 2 — mesh + GLB depuis motif vectorisé."""
    clean = cleaning.clamped()
    if polygons is None:
        sample_count = 1500 if WORKSHOP_PREVIEW_FINE_DETAILS else 150
        polygons = load_scaled_polygons_from_bytes(
            svg_bytes, width_mm, product_type, samples=sample_count
        )
    main_polygon = polygons[0] if polygons else None

    try:
        manifest, _ = build_preview_for_motif(
            session_id=session_id,
            output_dir=output_dir,
            product_type=product_type,
            svg_bytes=svg_bytes,
            width_mm=width_mm,
            file_name=file_name,
            source_type=source_type,
            prepared_polygons=polygons,
            main_polygon=main_polygon,
            contour_fidelity=clean.contour_fidelity,
            material_intent=material_intent,
        )
    except PREVIEW_BUSINESS_EXCEPTIONS as error:
        return _preview_business_failure(
            session_id=session_id,
            source_type=source_type,
            error=error,
        )

    _update_session_cleaning(output_dir, clean)
    return WorkshopImportResult(
        ok=True,
        session_id=session_id,
        source_type=source_type,
        source_preview_url=_source_preview_url(session_id, file_name, source_type),
        manifest=manifest,
        detected_svg_bytes=svg_bytes,
    )


def reprocess_workshop_contour(request: WorkshopCleanRequest) -> WorkshopImportResult:
    """Re-vectorise la source session — contour SVG + motif, sans GLB."""
    size_error = _guard_max_dimension(request.width_mm, request.product_type)
    if size_error:
        return WorkshopImportResult(
            ok=False,
            session_id=request.session_id,
            error=size_error.error,
            error_code=size_error.error_code,
        )

    from core.workshop_clean_timer import clear_clean_timer, start_clean_timer

    timer = start_clean_timer(request.session_id[:8])
    try:
        timer.mark("session load start")
        try:
            file_bytes, meta = _load_session_source(request.output_dir)
        except FileNotFoundError as error:
            timer.mark("session load failed")
            return WorkshopImportResult(
                ok=False,
                session_id=request.session_id,
                error=str(error),
                error_code="session_not_found",
            )

        timer.mark("session loaded")
        file_name = str(meta.get("fileName") or "motif")
        source_type = str(meta.get("sourceType") or "image")
        cleaning = request.cleaning.clamped()
        material_intent = _effective_material_intent(request.material_intent, meta)

        prev_cleaning_raw = meta.get("cleaning")
        prev_cleaning = cleaning_settings_from_session_dict(
            prev_cleaning_raw if isinstance(prev_cleaning_raw, dict) else None
        )
        motif_path = _motif_svg_path(request.output_dir)
        can_fast_path = (
            motif_path.is_file()
            and prev_cleaning is not None
            and not _vectorization_inputs_changed(prev_cleaning, cleaning)
        )

        timer.mark("contour cleaning start")
        if can_fast_path:
            timer.mark("fast path (fidelity only)")
            result = _reapply_contour_from_motif(
                session_id=request.session_id,
                output_dir=request.output_dir,
                width_mm=request.width_mm,
                product_type=request.product_type,
                file_name=file_name,
                source_type=source_type,
                cleaning=cleaning,
                material_intent=material_intent,
            )
        else:
            result = _process_source_to_contour(
                session_id=request.session_id,
                output_dir=request.output_dir,
                product_type=request.product_type,
                width_mm=request.width_mm,
                file_name=file_name,
                file_bytes=file_bytes,
                source_type=source_type,
                cleaning=cleaning,
                material_intent=material_intent,
                user_topology_choices=request.user_topology_choices,
            )
        timer.mark("contour cleaning done" if result.ok else "contour cleaning failed")
        timer.mark("response ready")
        return result
    finally:
        summary = timer.summary()
        print(
            f"[contour] [{request.session_id[:8]}] pipeline summary total={summary['total_ms']}ms",
            file=sys.stderr,
            flush=True,
        )
        clear_clean_timer()


def generate_workshop_preview(request: WorkshopCleanRequest) -> WorkshopImportResult:
    """Génère mesh + GLB depuis motif.svg (ou re-analyse si absent)."""
    size_error = _guard_max_dimension(request.width_mm, request.product_type)
    if size_error:
        return WorkshopImportResult(
            ok=False,
            session_id=request.session_id,
            error=size_error.error,
            error_code=size_error.error_code,
        )

    from core.workshop_clean_timer import clear_clean_timer, start_clean_timer

    timer = start_clean_timer(request.session_id[:8])
    try:
        timer.mark("session load start")
        try:
            file_bytes, meta = _load_session_source(request.output_dir)
        except FileNotFoundError as error:
            timer.mark("session load failed")
            return WorkshopImportResult(
                ok=False,
                session_id=request.session_id,
                error=str(error),
                error_code="session_not_found",
            )

        timer.mark("session loaded")
        file_name = str(meta.get("fileName") or "motif")
        source_type = str(meta.get("sourceType") or "image")
        cleaning = request.cleaning.clamped()
        material_intent = _effective_material_intent(request.material_intent, meta)

        motif_path = _motif_svg_path(request.output_dir)
        if motif_path.is_file():
            svg_bytes = motif_path.read_bytes()
            timer.mark("motif loaded")
        else:
            timer.mark("motif missing — re-analyze")
            analyze_result = _analyze_session_source(
                file_bytes=file_bytes,
                source_type=source_type,
                cleaning=cleaning,
                product_type=request.product_type,
            )
            if not analyze_result.ok:
                return _analyze_failure_result(
                    session_id=request.session_id,
                    source_type=source_type,
                    analyze_result=analyze_result,
                )
            svg_bytes = analyze_result.motif_svg_bytes
            motif_path.write_bytes(svg_bytes)

        timer.mark("preview generation start")
        result = _process_motif_to_preview(
            session_id=request.session_id,
            output_dir=request.output_dir,
            product_type=request.product_type,
            file_name=file_name,
            source_type=source_type,
            width_mm=request.width_mm,
            cleaning=cleaning,
            svg_bytes=svg_bytes,
            material_intent=material_intent,
        )
        timer.mark("preview generation done" if result.ok else "preview generation failed")
        timer.mark("response ready")
        return result
    finally:
        summary = timer.summary()
        print(
            f"[generate] [{request.session_id[:8]}] pipeline summary total={summary['total_ms']}ms",
            file=sys.stderr,
            flush=True,
        )
        clear_clean_timer()


def reprocess_workshop_session(request: WorkshopCleanRequest) -> WorkshopImportResult:
    """Re-analyse la source session avec de nouveaux réglages de nettoyage."""
    size_error = _guard_max_dimension(request.width_mm, request.product_type)
    if size_error:
        return WorkshopImportResult(
            ok=False,
            session_id=request.session_id,
            error=size_error.error,
            error_code=size_error.error_code,
        )

    from core.workshop_clean_timer import clear_clean_timer, start_clean_timer

    timer = start_clean_timer(request.session_id[:8])
    try:
        timer.mark("session load start")
        try:
            file_bytes, meta = _load_session_source(request.output_dir)
        except FileNotFoundError as error:
            timer.mark("session load failed")
            return WorkshopImportResult(
                ok=False,
                session_id=request.session_id,
                error=str(error),
                error_code="session_not_found",
            )

        timer.mark("session loaded")
        file_name = str(meta.get("fileName") or "motif")
        source_type = str(meta.get("sourceType") or "image")
        cleaning = request.cleaning.clamped()
        material_intent = _effective_material_intent(request.material_intent, meta)

        timer.mark("contour cleaning start")
        result = _process_source_to_preview(
            session_id=request.session_id,
            output_dir=request.output_dir,
            product_type=request.product_type,
            file_name=file_name,
            file_bytes=file_bytes,
            source_type=source_type,
            width_mm=request.width_mm,
            cleaning=cleaning,
            material_intent=material_intent,
            user_topology_choices=request.user_topology_choices,
        )
        timer.mark("contour cleaning done" if result.ok else "contour cleaning failed")
        if result.ok:
            timer.mark("preview asset generated")
        timer.mark("response ready")
        return result
    finally:
        summary = timer.summary()
        print(
            f"[clean] [{request.session_id[:8]}] pipeline summary total={summary['total_ms']}ms",
            file=sys.stderr,
            flush=True,
        )
        clear_clean_timer()


def import_workshop_drawing(request: WorkshopImportRequest) -> WorkshopImportResult:
    """Point d'entrée — import intelligent Atelier."""
    validation = validate_uploaded_file(
        request.file_name,
        request.file_bytes,
        request.mime_type,
    )
    if not validation.ok:
        issue = validation.issues[0]
        return WorkshopImportResult(
            ok=False,
            error=issue.message,
            error_code=issue.code,
        )

    upload_format = resolve_upload_format(
        request.file_name,
        request.file_bytes,
        request.mime_type,
    )
    if upload_format not in ("svg", "image"):
        return WorkshopImportResult(
            ok=False,
            error="Format non reconnu. Utilisez SVG, PNG ou JPG.",
            error_code="format_unknown",
        )

    session_id = request.session_id or uuid.uuid4().hex
    if request.output_dir is not None:
        output_dir = request.output_dir
    else:
        output_dir = Path(config.TEMP_DIR) / "workshop-sessions" / session_id

    if request.product_type != "cutter":
        return WorkshopImportResult(
            ok=False,
            error="Seul l'emporte-pièce est supporté pour l'instant (Sprint 5.1).",
            error_code="product_unsupported",
        )

    source_type = upload_format
    cleaning = (request.cleaning or WorkshopCleaningSettings()).clamped()

    size_error = _guard_max_dimension(request.width_mm, request.product_type)
    if size_error:
        return size_error

    return _process_source_to_preview(
        session_id=session_id,
        output_dir=output_dir,
        product_type=request.product_type,
        file_name=request.file_name,
        file_bytes=request.file_bytes,
        source_type=source_type,
        width_mm=request.width_mm,
        cleaning=cleaning,
        material_intent=request.material_intent,
        user_topology_choices=request.user_topology_choices,
    )


__all__ = (
    "WORKSHOP_DEFAULT_CONTOUR_FIDELITY",
    "WORKSHOP_DEFAULT_SMOOTH",
    "WorkshopCleaningSettings",
    "WorkshopCleanRequest",
    "WorkshopImportRequest",
    "WorkshopImportResult",
    "import_workshop_drawing",
    "reprocess_workshop_session",
    "reprocess_workshop_contour",
    "generate_workshop_preview",
    "hero_contour_points_from_polygon",
)
