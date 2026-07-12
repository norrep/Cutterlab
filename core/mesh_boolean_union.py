"""Union booléenne stricte — pas de fallback concat, diagnostics complets."""

from __future__ import annotations

import traceback
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np
import trimesh


BOOLEAN_ENGINE = "manifold"
MIN_OVERLAP_VOLUME_MM3 = 1e-4
MIN_BBOX_OVERLAP_VOLUME_MM3 = 1e-2


@dataclass
class MeshBooleanDiagnostic:
    operation: str
    left_label: str
    right_label: str
    engine: str
    left_faces: int
    right_faces: int
    result_faces: int | None
    left_volume: float | None
    right_volume: float | None
    result_volume: float | None
    left_components: int
    right_components: int
    result_components: int | None
    bbox_overlap: bool
    overlap_volume_mm3: float | None
    exception_type: str | None = None
    exception_message: str | None = None
    traceback: str | None = None
    export_paths: dict[str, str] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "operation": self.operation,
            "leftLabel": self.left_label,
            "rightLabel": self.right_label,
            "engine": self.engine,
            "leftFaces": self.left_faces,
            "rightFaces": self.right_faces,
            "resultFaces": self.result_faces,
            "leftVolumeMm3": self.left_volume,
            "rightVolumeMm3": self.right_volume,
            "resultVolumeMm3": self.result_volume,
            "leftComponents": self.left_components,
            "rightComponents": self.right_components,
            "resultComponents": self.result_components,
            "bboxOverlap": self.bbox_overlap,
            "overlapVolumeMm3": self.overlap_volume_mm3,
            "exceptionType": self.exception_type,
            "exceptionMessage": self.exception_message,
            "traceback": self.traceback,
            "exportPaths": self.export_paths,
        }


class MeshBooleanUnionError(RuntimeError):
    """Échec union volumique — jamais de fallback concat."""

    def __init__(self, message: str, diagnostic: MeshBooleanDiagnostic):
        super().__init__(message)
        self.diagnostic = diagnostic


def _mesh_volume(mesh: trimesh.Trimesh) -> float | None:
    try:
        if mesh.is_volume:
            return float(mesh.volume)
    except Exception:
        return None
    return None


def _component_count(mesh: trimesh.Trimesh) -> int:
    parts = mesh.split(only_watertight=False)
    return len(parts) if parts else 1


def _bounds_overlap(a: trimesh.Trimesh, b: trimesh.Trimesh) -> bool:
    amin, amax = a.bounds
    bmin, bmax = b.bounds
    return bool(
        np.all(amax >= bmin)
        and np.all(bmax >= amin)
    )


def _bounds_overlap_volume(a: trimesh.Trimesh, b: trimesh.Trimesh) -> float:
    if not _bounds_overlap(a, b):
        return 0.0
    amin, amax = a.bounds
    bmin, bmax = b.bounds
    spans = np.maximum(0.0, np.minimum(amax, bmax) - np.maximum(amin, bmin))
    return float(np.prod(spans))


def _intersection_face_count(a: trimesh.Trimesh, b: trimesh.Trimesh) -> int | None:
    try:
        inter = a.intersection(b, engine=BOOLEAN_ENGINE)
        if inter is None or inter.is_empty:
            return 0
        return len(inter.faces)
    except Exception:
        return None


def _estimate_overlap_volume(a: trimesh.Trimesh, b: trimesh.Trimesh) -> float | None:
    if not _bounds_overlap(a, b):
        return 0.0
    try:
        inter = a.intersection(b, engine=BOOLEAN_ENGINE)
        if inter is None or inter.is_empty:
            return 0.0
        if inter.is_volume:
            return float(inter.volume)
        return 0.0
    except Exception:
        return None


def _has_positive_overlap(left: trimesh.Trimesh, right: trimesh.Trimesh) -> tuple[bool, float | None]:
    """Coques ouvertes : bbox 3D suffisant ; solides : volume d'intersection prioritaire."""
    overlap_vol = _estimate_overlap_volume(left, right)
    if overlap_vol is not None and overlap_vol >= MIN_OVERLAP_VOLUME_MM3:
        return True, overlap_vol

    bbox_overlap_vol = _bounds_overlap_volume(left, right)
    if bbox_overlap_vol >= MIN_BBOX_OVERLAP_VOLUME_MM3:
        return True, overlap_vol if overlap_vol is not None else bbox_overlap_vol

    face_count = _intersection_face_count(left, right)
    if face_count is not None and face_count > 0:
        return True, overlap_vol

    return False, overlap_vol


def _export_operand_stls(
    left: trimesh.Trimesh,
    right: trimesh.Trimesh,
    *,
    operation: str,
    export_dir: Path | None,
) -> dict[str, str]:
    if export_dir is None:
        return {}
    export_dir.mkdir(parents=True, exist_ok=True)
    safe = operation.replace(" ", "_")
    left_path = export_dir / f"{safe}_left.stl"
    right_path = export_dir / f"{safe}_right.stl"
    left_path.write_bytes(left.export(file_type="stl"))
    right_path.write_bytes(right.export(file_type="stl"))
    paths = {"left": str(left_path), "right": str(right_path)}
    overlap = _estimate_overlap_volume(left, right)
    if overlap and overlap > MIN_OVERLAP_VOLUME_MM3:
        try:
            inter = left.intersection(right, engine=BOOLEAN_ENGINE)
            if inter is not None and not inter.is_empty:
                inter_path = export_dir / f"{safe}_intersection.stl"
                inter_path.write_bytes(inter.export(file_type="stl"))
                paths["intersection"] = str(inter_path)
        except Exception:
            pass
    return paths


def assert_union_preconditions(
    left: trimesh.Trimesh,
    right: trimesh.Trimesh,
    *,
    operation: str,
    left_label: str,
    right_label: str,
) -> float | None:
    if left.is_empty or right.is_empty:
        raise MeshBooleanUnionError(
            f"Union impossible ({operation}) — opérande vide.",
            MeshBooleanDiagnostic(
                operation=operation,
                left_label=left_label,
                right_label=right_label,
                engine=BOOLEAN_ENGINE,
                left_faces=len(left.faces),
                right_faces=len(right.faces),
                result_faces=None,
                left_volume=_mesh_volume(left),
                right_volume=_mesh_volume(right),
                result_volume=None,
                left_components=_component_count(left),
                right_components=_component_count(right),
                result_components=None,
                bbox_overlap=_bounds_overlap(left, right),
                overlap_volume_mm3=None,
                exception_message="empty operand",
            ),
        )
    if not _bounds_overlap(left, right):
        raise MeshBooleanUnionError(
            f"Union impossible ({operation}) — bbox sans chevauchement.",
            MeshBooleanDiagnostic(
                operation=operation,
                left_label=left_label,
                right_label=right_label,
                engine=BOOLEAN_ENGINE,
                left_faces=len(left.faces),
                right_faces=len(right.faces),
                result_faces=None,
                left_volume=_mesh_volume(left),
                right_volume=_mesh_volume(right),
                result_volume=None,
                left_components=_component_count(left),
                right_components=_component_count(right),
                result_components=None,
                bbox_overlap=False,
                overlap_volume_mm3=0.0,
                exception_message="no bbox overlap",
            ),
        )
    overlap_ok, overlap_vol = _has_positive_overlap(left, right)
    if not overlap_ok:
        raise MeshBooleanUnionError(
            f"Union impossible ({operation}) — chevauchement volumique insuffisant "
            f"({overlap_vol if overlap_vol is not None else 0.0:.6f} mm³).",
            MeshBooleanDiagnostic(
                operation=operation,
                left_label=left_label,
                right_label=right_label,
                engine=BOOLEAN_ENGINE,
                left_faces=len(left.faces),
                right_faces=len(right.faces),
                result_faces=None,
                left_volume=_mesh_volume(left),
                right_volume=_mesh_volume(right),
                result_volume=None,
                left_components=_component_count(left),
                right_components=_component_count(right),
                result_components=None,
                bbox_overlap=True,
                overlap_volume_mm3=overlap_vol,
                exception_message="insufficient overlap volume",
            ),
        )
    return overlap_vol


def union_two_meshes_strict(
    left: trimesh.Trimesh,
    right: trimesh.Trimesh,
    *,
    operation: str,
    left_label: str = "left",
    right_label: str = "right",
    export_dir: Path | None = None,
) -> trimesh.Trimesh:
    overlap_vol = assert_union_preconditions(
        left,
        right,
        operation=operation,
        left_label=left_label,
        right_label=right_label,
    )
    diagnostic = MeshBooleanDiagnostic(
        operation=operation,
        left_label=left_label,
        right_label=right_label,
        engine=BOOLEAN_ENGINE,
        left_faces=len(left.faces),
        right_faces=len(right.faces),
        result_faces=None,
        left_volume=_mesh_volume(left),
        right_volume=_mesh_volume(right),
        result_volume=None,
        left_components=_component_count(left),
        right_components=_component_count(right),
        result_components=None,
        bbox_overlap=True,
        overlap_volume_mm3=overlap_vol,
    )
    try:
        result = trimesh.boolean.union([left, right], engine=BOOLEAN_ENGINE)
    except Exception as exc:
        diagnostic.exception_type = type(exc).__name__
        diagnostic.exception_message = str(exc)
        diagnostic.traceback = traceback.format_exc()
        diagnostic.export_paths = _export_operand_stls(
            left, right, operation=operation, export_dir=export_dir
        )
        raise MeshBooleanUnionError(
            f"Union booléenne échouée ({operation}) : {exc}",
            diagnostic,
        ) from exc

    if result is None or result.is_empty:
        diagnostic.exception_message = "union returned empty mesh"
        diagnostic.export_paths = _export_operand_stls(
            left, right, operation=operation, export_dir=export_dir
        )
        raise MeshBooleanUnionError(
            f"Union booléenne vide ({operation}).",
            diagnostic,
        )

    diagnostic.result_faces = len(result.faces)
    diagnostic.result_volume = _mesh_volume(result)
    diagnostic.result_components = _component_count(result)
    return result


def union_meshes_strict(
    parts: list[trimesh.Trimesh],
    *,
    operation: str = "union",
    export_dir: Path | None = None,
) -> trimesh.Trimesh:
    """Union séquentielle — plus stable que N-ary pour lame + nervures."""
    meshes = [p for p in parts if p is not None]
    if not meshes:
        raise ValueError("Aucune pièce à assembler.")
    if len(meshes) == 1:
        return meshes[0]

    result = meshes[0]
    for index, nxt in enumerate(meshes[1:], start=1):
        result = union_two_meshes_strict(
            result,
            nxt,
            operation=f"{operation}_step_{index}",
            left_label=f"accumulated_{index - 1}",
            right_label=f"part_{index}",
            export_dir=export_dir,
        )
    return result
