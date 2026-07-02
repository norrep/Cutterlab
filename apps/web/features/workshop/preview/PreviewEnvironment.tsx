import { Environment } from "@react-three/drei";

export function PreviewEnvironment() {
  return <Environment preset="studio" environmentIntensity={0.5} background={false} />;
}
