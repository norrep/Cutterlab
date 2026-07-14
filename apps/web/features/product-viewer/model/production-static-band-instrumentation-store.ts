import type { ProductionStaticBandInstrumentation } from "@/features/product-viewer/model/compute-production-static-band-instrumentation";

let snapshot: ProductionStaticBandInstrumentation | null = null;
const listeners = new Set<() => void>();

export function publishProductionStaticBandInstrumentation(
  next: ProductionStaticBandInstrumentation | null,
): void {
  snapshot = next;
  for (const listener of listeners) listener();
}

export function getProductionStaticBandInstrumentation(): ProductionStaticBandInstrumentation | null {
  return snapshot;
}

export function subscribeProductionStaticBandInstrumentation(
  listener: () => void,
): () => void {
  listeners.add(listener);
  return () => listeners.delete(listener);
}
