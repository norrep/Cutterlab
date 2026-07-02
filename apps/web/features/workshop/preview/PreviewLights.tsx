export function PreviewLights() {
  return (
    <>
      <ambientLight intensity={0.85} color="#fffaf4" />
      <hemisphereLight args={["#fffdf9", "#e5d9c8", 0.28]} />
      <directionalLight position={[2.2, 4.8, 2.4]} intensity={0.55} color="#fff9f2" />
      <directionalLight position={[-2.6, 3.4, -1.8]} intensity={0.18} color="#fff5eb" />
    </>
  );
}
