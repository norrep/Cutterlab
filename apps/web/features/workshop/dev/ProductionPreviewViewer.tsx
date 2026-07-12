"use client";

import { Suspense, useEffect, useLayoutEffect, useMemo } from "react";
import { Canvas, useLoader, useThree } from "@react-three/fiber";
import { OrbitControls } from "@react-three/drei";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";
import * as THREE from "three";

const NEUTRAL_BACKGROUND = "#e6e6e6";
const MESH_COLOR = "#b8b8b8";

function ProductionMesh({ url }: { url: string }) {
  const gltf = useLoader(GLTFLoader, url);
  const scene = useMemo(() => gltf.scene.clone(true), [gltf]);

  useLayoutEffect(() => {
    scene.traverse((child) => {
      if (!(child instanceof THREE.Mesh)) return;
      child.material = new THREE.MeshStandardMaterial({
        color: MESH_COLOR,
        metalness: 0.05,
        roughness: 0.72,
      });
      child.castShadow = false;
      child.receiveShadow = false;
    });
  }, [scene]);

  return <primitive object={scene} />;
}

/** Cadre caméra mm — Z-up, sans normalisation ni rotation (fidèle Bambu). */
function FitCamera() {
  const { camera, scene } = useThree();

  useEffect(() => {
    const box = new THREE.Box3().setFromObject(scene);
    if (box.isEmpty()) return;

    const center = box.getCenter(new THREE.Vector3());
    const size = box.getSize(new THREE.Vector3());
    const maxDim = Math.max(size.x, size.y, size.z, 1);
    const distance = maxDim * 2.2;

    camera.up.set(0, 0, 1);
    camera.position.set(
      center.x + distance * 0.55,
      center.y - distance * 0.75,
      center.z + distance * 0.45,
    );
    camera.lookAt(center);
    camera.near = maxDim * 0.01;
    camera.far = maxDim * 20;
    camera.updateProjectionMatrix();
  }, [camera, scene]);

  return null;
}

function Scene({ glbUrl }: { glbUrl: string }) {
  return (
    <>
      <ambientLight intensity={0.55} />
      <directionalLight position={[60, -80, 120]} intensity={0.9} />
      <directionalLight position={[-40, 50, 60]} intensity={0.25} />
      <ProductionMesh url={glbUrl} />
      <FitCamera />
      <OrbitControls makeDefault enablePan={false} />
    </>
  );
}

export function ProductionPreviewViewer({ glbUrl }: { glbUrl: string }) {
  return (
    <div className="h-full w-full" style={{ background: NEUTRAL_BACKGROUND }}>
      <Canvas
        camera={{ fov: 42, near: 0.1, far: 5000, up: [0, 0, 1] }}
        gl={{ antialias: true }}
        style={{ background: NEUTRAL_BACKGROUND }}
      >
        <Suspense fallback={null}>
          <Scene glbUrl={glbUrl} />
        </Suspense>
      </Canvas>
    </div>
  );
}
