export function PreviewLights() {
  return (
    <>
      <ambientLight intensity={0.52} color="#fffdf9" />
      <hemisphereLight args={["#ffffff", "#e8dfd2", 0.42]} />
      <directionalLight position={[2.4, 5.2, 2.6]} intensity={0.78} color="#fffef9" />
      <directionalLight position={[-2.8, 3.6, -2.0]} intensity={0.28} color="#fff8f0" />
      <directionalLight position={[0.6, 2.8, -3.8]} intensity={0.14} color="#fffaf5" />
    </>
  );
}
