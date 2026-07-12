"use client";

import { useEffect, useState } from "react";
import { ProductionPreviewViewer } from "@/features/workshop/dev/ProductionPreviewViewer";

const FIXTURE_ID = "test-star";
const ASSET_BASE = `/preview/dev-production/${FIXTURE_ID}`;
const GLB_URL = `${ASSET_BASE}/production.glb`;
const STL_URL = `${ASSET_BASE}/production.stl`;
const PARITY_URL = `${ASSET_BASE}/parity-report.json`;

interface ParityMetrics {
  faceCount: number;
  significantFaceCount: number;
  zeroAreaFaceCount?: number;
  bodyCount: number;
  bboxSize: number[];
  surfaceAreaMm2: number;
  volumeMm3: number | null;
}

interface ParityReport {
  allIdentical: boolean;
  production: ParityMetrics;
  stl: ParityMetrics;
  glbPrintSpace: ParityMetrics;
  meshSourceProof?: {
    singleMeshObject: boolean;
    productionFaceCount: number;
    stlFromSameMesh: boolean;
    glbFromSameMesh: boolean;
  };
}

function formatMm3(value: number | null): string {
  if (value == null) return "—";
  return `${value.toFixed(2)} mm³`;
}

function formatBbox(size: number[]): string {
  return size.map((v) => v.toFixed(2)).join(" × ");
}

export function ProductionPreviewPage() {
  const [parity, setParity] = useState<ParityReport | null>(null);
  const [parityError, setParityError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    fetch(PARITY_URL)
      .then((response) => {
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        return response.json() as Promise<ParityReport>;
      })
      .then((data) => {
        if (!cancelled) setParity(data);
      })
      .catch((error: unknown) => {
        if (!cancelled) {
          setParityError(
            error instanceof Error ? error.message : "Rapport de parité indisponible.",
          );
        }
      });
    return () => {
      cancelled = true;
    };
  }, []);

  return (
    <main className="fixed inset-0">
      <ProductionPreviewViewer glbUrl={GLB_URL} />
      <aside className="pointer-events-auto absolute right-4 top-4 z-10 w-72 rounded-lg border border-neutral-300 bg-white/95 p-4 text-sm text-neutral-800 shadow-md backdrop-blur">
        <p className="mb-2 font-medium">Production Preview — {FIXTURE_ID}</p>
        <div className="mb-3 flex flex-col gap-2">
          <a
            className="rounded border border-neutral-300 px-3 py-1.5 text-center hover:bg-neutral-100"
            href={GLB_URL}
            download="production.glb"
          >
            Télécharger le GLB
          </a>
          <a
            className="rounded border border-neutral-300 px-3 py-1.5 text-center hover:bg-neutral-100"
            href={STL_URL}
            download="production.stl"
          >
            Télécharger le STL
          </a>
        </div>
        {parityError ? (
          <p className="text-xs text-red-700">{parityError}</p>
        ) : parity ? (
          <dl className="space-y-1 text-xs">
            <div className="flex justify-between gap-2">
              <dt>Faces utiles</dt>
              <dd>{parity.production.significantFaceCount.toLocaleString()}</dd>
            </div>
            <div className="flex justify-between gap-2">
              <dt>Composants</dt>
              <dd>{parity.production.bodyCount}</dd>
            </div>
            <div className="flex justify-between gap-2">
              <dt>Bbox (mm)</dt>
              <dd>{formatBbox(parity.production.bboxSize)}</dd>
            </div>
            <div className="flex justify-between gap-2">
              <dt>Surface</dt>
              <dd>{parity.production.surfaceAreaMm2.toFixed(2)} mm²</dd>
            </div>
            <div className="flex justify-between gap-2">
              <dt>Volume</dt>
              <dd>{formatMm3(parity.production.volumeMm3)}</dd>
            </div>
            <div className="flex justify-between gap-2 border-t border-neutral-200 pt-2">
              <dt>Parité STL/GLB</dt>
              <dd className={parity.allIdentical ? "text-green-700" : "text-red-700"}>
                {parity.allIdentical ? "OK" : "ÉCART"}
              </dd>
            </div>
            {parity.meshSourceProof ? (
              <p className="pt-1 text-[11px] text-neutral-500">
                Mesh unique — STL et GLB dérivés du même summary.mesh (
                {parity.meshSourceProof.productionFaceCount.toLocaleString()} faces).
              </p>
            ) : null}
          </dl>
        ) : (
          <p className="text-xs text-neutral-500">Chargement du rapport de parité…</p>
        )}
      </aside>
    </main>
  );
}
