import * as THREE from "three";

const _vA = new THREE.Vector3();
const _vB = new THREE.Vector3();
const _vC = new THREE.Vector3();
const _edge1 = new THREE.Vector3();
const _edge2 = new THREE.Vector3();
const _faceNormal = new THREE.Vector3();
const _smooth = new THREE.Vector3();

function positionKey(x: number, y: number, z: number, precision: number): string {
  const inv = 1 / precision;
  return `${Math.round(x * inv)},${Math.round(y * inv)},${Math.round(z * inv)}`;
}

/**
 * Recalcule les normales avec crease angle sur géométrie non-indexée.
 * Ne fusionne pas la topologie — seulement l'attribut `normal`.
 * Faces opposées (parois fines) restent séparées si leur angle > crease.
 */
export function computeCreaseNormals(
  geometry: THREE.BufferGeometry,
  creaseAngleDeg: number,
  weldPrecision = 1e-5,
): void {
  const position = geometry.getAttribute("position");
  if (!position || position.count < 3 || position.count % 3 !== 0) return;

  const creaseDot = Math.cos(THREE.MathUtils.degToRad(creaseAngleDeg));
  const faceCount = position.count / 3;
  const faceNormals: THREE.Vector3[] = [];

  for (let fi = 0; fi < faceCount; fi += 1) {
    const i3 = fi * 3;
    _vA.fromBufferAttribute(position, i3);
    _vB.fromBufferAttribute(position, i3 + 1);
    _vC.fromBufferAttribute(position, i3 + 2);
    _edge1.subVectors(_vC, _vB);
    _edge2.subVectors(_vA, _vB);
    _faceNormal.crossVectors(_edge1, _edge2);
    const len = _faceNormal.length();
    faceNormals.push(
      len > 1e-12 ? _faceNormal.divideScalar(len).clone() : new THREE.Vector3(0, 1, 0),
    );
  }

  /** Position soudée → indices de sommets + faces incidentes. */
  const weldGroups = new Map<
    string,
    { vertexIndices: number[]; faceIndices: Set<number> }
  >();

  for (let fi = 0; fi < faceCount; fi += 1) {
    for (let j = 0; j < 3; j += 1) {
      const vi = fi * 3 + j;
      _vA.fromBufferAttribute(position, vi);
      const key = positionKey(_vA.x, _vA.y, _vA.z, weldPrecision);
      let group = weldGroups.get(key);
      if (!group) {
        group = { vertexIndices: [], faceIndices: new Set() };
        weldGroups.set(key, group);
      }
      group.vertexIndices.push(vi);
      group.faceIndices.add(fi);
    }
  }

  const normals = new Float32Array(position.count * 3);

  for (const group of weldGroups.values()) {
    const faces = [...group.faceIndices].map((fi) => faceNormals[fi]);

    for (const vi of group.vertexIndices) {
      const fi = Math.floor(vi / 3);
      const fn = faceNormals[fi];
      _smooth.set(0, 0, 0);
      let count = 0;

      for (const other of faces) {
        if (fn.dot(other) >= creaseDot) {
          _smooth.add(other);
          count += 1;
        }
      }

      if (count > 0) {
        _smooth.divideScalar(count).normalize();
      } else {
        _smooth.copy(fn);
      }

      normals[vi * 3] = _smooth.x;
      normals[vi * 3 + 1] = _smooth.y;
      normals[vi * 3 + 2] = _smooth.z;
    }
  }

  geometry.setAttribute("normal", new THREE.BufferAttribute(normals, 3));
  geometry.attributes.normal.needsUpdate = true;
}
