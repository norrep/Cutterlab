export function PreviewLights() {
  return (
    <>
      <ambientLight intensity={0.32} />
      <hemisphereLight args={["#fafaf8", "#d8cfc4", 0.35]} />
      <directionalLight
        position={[3.5, 5.5, 2.5]}
        intensity={1.15}
        castShadow
        shadow-mapSize={[2048, 2048]}
        shadow-camera-near={0.5}
        shadow-camera-far={15}
        shadow-camera-left={-2}
        shadow-camera-right={2}
        shadow-camera-top={2}
        shadow-camera-bottom={-2}
        shadow-bias={-0.0002}
      />
      <directionalLight position={[-2.5, 3, -1.5]} intensity={0.28} />
    </>
  );
}
