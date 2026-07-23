"""Nettoyage mesh post-union booléenne — soudure sommets, sans modifier la forme utile."""

from __future__ import annotations

import numpy as np
import trimesh

VERTEX_WELD_DECIMALS = 4
NEAR_VERTEX_TOLERANCE_MM = 1e-6
ZERO_AREA_EPS_MM2 = 1e-10
# Micro-arêtes des slivers booléens (test-star ≈ 0.001–0.007 mm). Au-delà :
# face dégénérée à longues arêtes → pas de collapse ; validation fabrication échoue.
ZERO_AREA_SLIVER_EDGE_MAX_MM = 0.05
# Diamètre / déplacement cumulé max depuis le mesh *initial* (mm). Sans borne de
# provenance multi-passe, chaque passe pourrait re-autoriser +0.05 mm sur des
# positions déjà déplacées et coalescer une chaîne sur plusieurs millimètres.
ZERO_AREA_SLIVER_COMPONENT_MAX_MM = 0.05


def _point_set_diameter_mm(points: np.ndarray) -> float:
    if len(points) <= 1:
        return 0.0
    diam = 0.0
    for i in range(len(points)):
        deltas = points[i + 1 :] - points[i]
        if len(deltas) == 0:
            continue
        diam = max(diam, float(np.linalg.norm(deltas, axis=1).max()))
    return diam


def _max_displacement_to_point_mm(points: np.ndarray, rep: np.ndarray) -> float:
    if len(points) == 0:
        return 0.0
    return float(np.linalg.norm(points - rep, axis=1).max())


class _BoundedUnionFind:
    """
    Union-find déterministe (racine = plus petit index) borné par la provenance
    dans le mesh *initial*, pas seulement par les positions de la passe courante.
    """

    __slots__ = (
        "_parent",
        "_orig_ids",
        "_verts",
        "_original_positions",
        "_max_component_mm",
    )

    def __init__(
        self,
        verts: np.ndarray,
        *,
        original_positions: np.ndarray,
        provenance: list[set[int]],
        max_component_mm: float,
    ) -> None:
        size = len(verts)
        if len(provenance) != size:
            raise ValueError("provenance doit aligner les sommets courants.")
        self._parent = list(range(size))
        self._orig_ids: list[set[int]] = [set(s) for s in provenance]
        self._verts = verts
        self._original_positions = original_positions
        self._max_component_mm = float(max_component_mm)

    def find(self, index: int) -> int:
        parent = self._parent
        root = index
        while parent[root] != root:
            root = parent[root]
        while parent[index] != root:
            parent[index], index = root, parent[index]
        return root

    def _would_exceed_bound(self, merged_orig: set[int], rep_pos: np.ndarray) -> bool:
        pts = self._original_positions[list(merged_orig)]
        if _point_set_diameter_mm(pts) > self._max_component_mm:
            return True
        if _max_displacement_to_point_mm(pts, rep_pos) > self._max_component_mm:
            return True
        return False

    def union(self, a: int, b: int) -> bool:
        root_a = self.find(a)
        root_b = self.find(b)
        if root_a == root_b:
            return False
        merged_orig = self._orig_ids[root_a] | self._orig_ids[root_b]
        surviving = root_a if root_a < root_b else root_b
        rep_pos = self._verts[surviving]
        if self._would_exceed_bound(merged_orig, rep_pos):
            return False
        if root_a < root_b:
            self._parent[root_b] = root_a
            self._orig_ids[root_a] = merged_orig
            self._orig_ids[root_b] = set()
        else:
            self._parent[root_a] = root_b
            self._orig_ids[root_b] = merged_orig
            self._orig_ids[root_a] = set()
        return True

    def remap(self) -> np.ndarray:
        return np.asarray([self.find(i) for i in range(len(self._parent))], dtype=int)

    def provenance_after_remap(self) -> list[set[int]]:
        """Provenance par index courant après unions (avant compactage)."""
        n = len(self._parent)
        out: list[set[int]] = [set() for _ in range(n)]
        for i in range(n):
            root = self.find(i)
            out[root] |= self._orig_ids[root]
        return out

    def max_cumulative_displacement_mm(self) -> float:
        """Déplacement max d'une position d'origine vers le représentant courant."""
        max_disp = 0.0
        for i in range(len(self._parent)):
            root = self.find(i)
            if not self._orig_ids[root]:
                continue
            pts = self._original_positions[list(self._orig_ids[root])]
            max_disp = max(
                max_disp,
                _max_displacement_to_point_mm(pts, self._verts[root]),
            )
        return max_disp


def significant_face_count(mesh: trimesh.Trimesh) -> int:
    if mesh.is_empty or len(mesh.faces) == 0:
        return 0
    return int((mesh.area_faces >= ZERO_AREA_EPS_MM2).sum())


def zero_area_face_count(mesh: trimesh.Trimesh) -> int:
    if mesh.is_empty or len(mesh.faces) == 0:
        return 0
    return int((mesh.area_faces < ZERO_AREA_EPS_MM2).sum())


def weld_coincident_vertices(mesh: trimesh.Trimesh, *, decimals: int = VERTEX_WELD_DECIMALS) -> trimesh.Trimesh:
    """Fusionne les sommets de coordonnées identiques (arrondi mm)."""
    m = mesh.copy()
    verts = m.vertices.view(np.ndarray)
    rounded = np.round(verts, decimals)
    canonical: dict[tuple[float, ...], int] = {}
    remap = np.zeros(len(verts), dtype=int)
    new_verts: list[np.ndarray] = []
    for old_i, key in enumerate(map(tuple, rounded)):
        if key not in canonical:
            canonical[key] = len(new_verts)
            new_verts.append(verts[old_i])
        remap[old_i] = canonical[key]
    m.vertices = np.asarray(new_verts, dtype=float)
    m.faces = remap[m.faces]
    m.remove_unreferenced_vertices()
    return m


def collapse_near_duplicate_vertices(
    mesh: trimesh.Trimesh,
    *,
    tolerance_mm: float = NEAR_VERTEX_TOLERANCE_MM,
) -> trimesh.Trimesh:
    """Collapse sommets quasi-dupliqués (artefacts union manifold)."""
    m = mesh.copy()
    verts = m.vertices.view(np.ndarray)
    remap = np.arange(len(verts), dtype=int)
    buckets: dict[tuple[int, int, int], list[int]] = {}
    scale = 1.0 / tolerance_mm
    for idx, v in enumerate(verts):
        key = (
            int(round(float(v[0]) * scale)),
            int(round(float(v[1]) * scale)),
            int(round(float(v[2]) * scale)),
        )
        merged = False
        for candidate in buckets.get(key, []):
            if float(np.linalg.norm(verts[candidate] - v)) <= tolerance_mm:
                remap[idx] = candidate
                merged = True
                break
        if not merged:
            buckets.setdefault(key, []).append(idx)
    for i in range(len(remap)):
        while remap[i] != remap[remap[i]]:
            remap[i] = remap[remap[i]]
    m.faces = remap[m.faces]
    faces = m.faces
    valid = ~(
        (faces[:, 0] == faces[:, 1])
        | (faces[:, 1] == faces[:, 2])
        | (faces[:, 0] == faces[:, 2])
    )
    m.update_faces(valid)
    m.remove_unreferenced_vertices()
    m.fix_normals()
    return m


def remove_collapsed_index_faces(mesh: trimesh.Trimesh) -> trimesh.Trimesh:
    """Retire les triangles dont deux sommets partagent le même index."""
    m = mesh.copy()
    faces = m.faces
    valid = ~(
        (faces[:, 0] == faces[:, 1])
        | (faces[:, 1] == faces[:, 2])
        | (faces[:, 0] == faces[:, 2])
    )
    m.update_faces(valid)
    m.remove_unreferenced_vertices()
    m.fix_normals()
    return m


def _compact_mesh_with_provenance(
    mesh: trimesh.Trimesh,
    provenance: list[set[int]],
) -> list[set[int]]:
    """Compacte les sommets non référencés en préservant la provenance."""
    if mesh.is_empty or len(mesh.faces) == 0:
        mesh.vertices = np.zeros((0, 3), dtype=float)
        mesh.faces = np.zeros((0, 3), dtype=int)
        return []
    verts = mesh.vertices.view(np.ndarray)
    used = np.unique(mesh.faces.reshape(-1))
    used_sorted = np.sort(used)
    old_to_new = np.full(len(verts), -1, dtype=int)
    new_verts: list[np.ndarray] = []
    new_prov: list[set[int]] = []
    for new_i, old_i in enumerate(int(i) for i in used_sorted):
        old_to_new[old_i] = new_i
        new_verts.append(np.asarray(verts[old_i], dtype=float))
        new_prov.append(set(provenance[old_i]))
    mesh.vertices = np.asarray(new_verts, dtype=float)
    mesh.faces = old_to_new[mesh.faces]
    return new_prov


def collapse_zero_area_face_edges(
    mesh: trimesh.Trimesh,
    *,
    area_eps_mm2: float = ZERO_AREA_EPS_MM2,
    max_edge_mm: float = ZERO_AREA_SLIVER_EDGE_MAX_MM,
    max_component_mm: float = ZERO_AREA_SLIVER_COMPONENT_MAX_MM,
    max_passes: int = 16,
    pass_results: list[bool] | None = None,
) -> trimesh.Trimesh:
    """
    Répare les slivers d'aire nulle issus d'unions booléennes.

    Pour chaque face d'aire < ``area_eps_mm2``, si la plus petite arête est
    ≤ ``max_edge_mm`` (défaut 0.05 mm), propose la fusion de ses extrémités.
    Les candidats sont triés par ``(min_idx, max_idx)`` puis tentés via
    union-find déterministe (racine = plus petit index).

    La borne ``max_component_mm`` s'applique au **diamètre et au déplacement
    cumulés depuis les positions du mesh initial**, y compris à travers
    plusieurs passes (la provenance des sommets d'origine est conservée).

    ``pass_results`` (optionnel, tests) : pour chaque passe qui examine des
    faces dégénérées, append ``True`` si au moins une union a été appliquée,
    ``False`` si des candidats ont été examinés mais toutes les unions
    refusées (borne de provenance, etc.).

    Les faces dégénérées non réparables restent détectables par
    ``zero_area_face_count`` et font échouer la validation fabrication.
    """
    m = mesh.copy()
    if m.is_empty or len(m.faces) == 0:
        return m
    original_positions = np.asarray(m.vertices, dtype=float).copy()
    provenance: list[set[int]] = [{i} for i in range(len(original_positions))]

    for _ in range(max_passes):
        if m.is_empty or len(m.faces) == 0:
            break
        areas = m.area_faces
        degen = np.where(areas < area_eps_mm2)[0]
        if len(degen) == 0:
            break
        verts = np.asarray(m.vertices, dtype=float)
        uf = _BoundedUnionFind(
            verts,
            original_positions=original_positions,
            provenance=provenance,
            max_component_mm=max_component_mm,
        )
        # Collecte puis tri canonique → indépendant de l'ordre des faces.
        candidates: list[tuple[int, int]] = []
        for face_index in sorted(int(i) for i in degen):
            tri = m.faces[face_index]
            pts = verts[tri]
            pairs = ((0, 1), (1, 2), (2, 0))
            lengths = [float(np.linalg.norm(pts[a] - pts[b])) for a, b in pairs]
            shortest = int(np.argmin(lengths))
            if lengths[shortest] > max_edge_mm:
                continue
            a, b = pairs[shortest]
            i, j = int(tri[a]), int(tri[b])
            if i == j:
                continue
            lo, hi = (i, j) if i < j else (j, i)
            candidates.append((lo, hi))
        candidates = sorted(set(candidates))
        changed = False
        for lo, hi in candidates:
            if uf.union(lo, hi):
                changed = True
        if pass_results is not None:
            pass_results.append(changed)
        if not changed:
            break
        remap = uf.remap()
        merged_prov = uf.provenance_after_remap()
        m.faces = remap[m.faces]
        faces = m.faces
        valid = ~(
            (faces[:, 0] == faces[:, 1])
            | (faces[:, 1] == faces[:, 2])
            | (faces[:, 0] == faces[:, 2])
        )
        m.update_faces(valid)
        # Compactage maison : préserve la provenance (pas remove_unreferenced
        # de trimesh, qui ne connaît pas nos métadonnées).
        for i in range(len(merged_prov)):
            if remap[i] != i:
                merged_prov[i] = set()
        provenance = _compact_mesh_with_provenance(m, merged_prov)
        m.fix_normals()
    return m


def clean_boolean_union_mesh(mesh: trimesh.Trimesh) -> trimesh.Trimesh:
    """
    Nettoie une copie post-union :
    1. soudure positions identiques ;
    2. collapse quasi-dupliqués ;
    3. retrait triangles index effondré ;
    4. collapse des micro-arêtes des faces d'aire nulle (slivers booléens).
    """
    cleaned = weld_coincident_vertices(mesh)
    cleaned = collapse_near_duplicate_vertices(cleaned)
    cleaned = remove_collapsed_index_faces(cleaned)
    cleaned = collapse_zero_area_face_edges(cleaned)
    return cleaned
