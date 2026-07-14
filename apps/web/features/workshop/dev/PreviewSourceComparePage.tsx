"use client";

import { useCallback, useMemo, useState } from "react";
import { ProductViewer } from "@/features/product-viewer";
import { ViewerErrorBoundary } from "@/features/product-viewer/ViewerErrorBoundary";
import type { PreviewAssetView } from "@/features/product-viewer/types/preview-asset";
import { VIEWER_SURFACE_GRADIENT } from "@/features/product-viewer/config/viewer-config";
import { ProductionStaticValidationPanel } from "@/features/workshop/ProductionStaticValidationPanel";
import {
  resolveDevProductionStaticValidationMode,
  resolveFunctionalBandEnabledForMode,
  resolveHeroMomentEnabledForMode,
  type DevProductionStaticValidationMode,
} from "@/features/product-viewer/materials/resolve-production-static-validation-mode";
import { synthesizeFunctionalBandDescriptor } from "@/features/product-viewer/model/compute-production-static-band-instrumentation";
import sampleManifest from "@/public/preview/sample-cutter.preview.json";
import {
  MANUAL_VISUAL_CHECKS,
  MANUAL_VISUAL_CHECKLIST_CASES,
  PENDING_MANUAL_VISUAL_VALIDATION,
} from "@/features/workshop/dev/preview-compare-manual-checklist";

type CompareFixtureId =
  | "test-star"
  | "coeur"
  | "rib-visible"
  | "petit"
  | "scale-150"
  | "elongated"
  | "complexe";
type CompareSource = "legacy" | "single_source" | "single_product" | "production_mesh_static";
type DevRenderMode =
  | "standard_material"
  | "hero_static"
  | "hero_no_discard"
  | "hero_current";

const DEV_RENDER_MODES: { id: DevRenderMode; label: string; note: string }[] = [
  {
    id: "standard_material",
    label: "standard_material",
    note: "MeshStandardMaterial — référence intacte, pas d'animation",
  },
  {
    id: "hero_static",
    label: "hero_static",
    note: "Shader Hero figé (revealT=1) — isole bande / normales / DoubleSide",
  },
  {
    id: "hero_no_discard",
    label: "hero_no_discard",
    note: "Nouveau chemin — fade + scale Y, sans discard (production cible)",
  },
  {
    id: "hero_current",
    label: "hero_current",
    note: "Ancien reveal par discard — artefacts attendus pendant l'animation",
  },
];

const FIXTURES: Record<
  CompareFixtureId,
  {
    label: string;
    stlUrl: string;
    legacyGlb: string;
    singleGlb: string;
    productGlb: string;
    productionStaticGlb: string;
  }
> = {
  "test-star": {
    label: "test-star (80 mm)",
    stlUrl: "/preview/dev-production/test-star/production.stl",
    legacyGlb: "/preview/dev-compare/test-star/legacy-preview.glb",
    singleGlb: "/preview/dev-compare/test-star/single-source-preview.glb",
    productGlb: "/preview/dev-compare/test-star/single-product-preview.glb",
    productionStaticGlb: "/preview/dev-production/test-star/production.glb",
  },
  coeur: {
    label: "coeur (70 mm)",
    stlUrl: "/preview/dev-production/coeur/production.stl",
    legacyGlb: "/preview/dev-compare/coeur/legacy-preview.glb",
    singleGlb: "/preview/dev-compare/coeur/single-source-preview.glb",
    productGlb: "/preview/dev-compare/coeur/single-product-preview.glb",
    productionStaticGlb: "/preview/dev-production/coeur/production.glb",
  },
  "rib-visible": {
    label: "rib-visible (120 mm)",
    stlUrl: "/preview/dev-production/rib-visible/production.stl",
    legacyGlb: "/preview/dev-compare/rib-visible/legacy-preview.glb",
    singleGlb: "/preview/dev-compare/rib-visible/single-source-preview.glb",
    productGlb: "/preview/dev-compare/rib-visible/single-product-preview.glb",
    productionStaticGlb: "/preview/dev-production/rib-visible/production.glb",
  },
  petit: {
    label: "petit cutter (40 mm)",
    stlUrl: "/preview/dev-production/petit/production.stl",
    legacyGlb: "/preview/dev-compare/petit/legacy-preview.glb",
    singleGlb: "/preview/dev-compare/petit/single-source-preview.glb",
    productGlb: "/preview/dev-compare/petit/single-product-preview.glb",
    productionStaticGlb: "/preview/dev-production/petit/production.glb",
  },
  "scale-150": {
    label: "étoile 150 mm + nervures",
    stlUrl: "/preview/dev-production/scale-150/production.stl",
    legacyGlb: "/preview/dev-compare/scale-150/legacy-preview.glb",
    singleGlb: "/preview/dev-compare/scale-150/single-source-preview.glb",
    productGlb: "/preview/dev-compare/scale-150/single-product-preview.glb",
    productionStaticGlb: "/preview/dev-production/scale-150/production.glb",
  },
  elongated: {
    label: "forme allongée (90 mm)",
    stlUrl: "/preview/dev-production/elongated/production.stl",
    legacyGlb: "/preview/dev-compare/elongated/legacy-preview.glb",
    singleGlb: "/preview/dev-compare/elongated/single-source-preview.glb",
    productGlb: "/preview/dev-compare/elongated/single-product-preview.glb",
    productionStaticGlb: "/preview/dev-production/elongated/production.glb",
  },
  complexe: {
    label: "motif complexe (80 mm)",
    stlUrl: "/preview/dev-production/complexe/production.stl",
    legacyGlb: "/preview/dev-compare/complexe/legacy-preview.glb",
    singleGlb: "/preview/dev-compare/complexe/single-source-preview.glb",
    productGlb: "/preview/dev-compare/complexe/single-product-preview.glb",
    productionStaticGlb: "/preview/dev-production/complexe/production.glb",
  },
};

function glbUrlForSource(fixtureId: CompareFixtureId, source: CompareSource): string {
  const paths = FIXTURES[fixtureId];
  if (source === "legacy") return paths.legacyGlb;
  if (source === "single_source") return paths.singleGlb;
  if (source === "production_mesh_static") return paths.productionStaticGlb;
  return paths.productGlb;
}

function buildPreviewManifest(
  fixtureId: CompareFixtureId,
  source: CompareSource,
  revision: number,
  devRenderMode: DevRenderMode,
): PreviewAssetView {
  const base = sampleManifest as unknown as PreviewAssetView;
  const modelUrl = glbUrlForSource(fixtureId, source);
  const pipelineVersion =
    source === "production_mesh_static"
      ? "production_mesh_static_v1"
      : source === "single_product"
        ? "single_product_mesh_v2"
        : source === "single_source"
          ? "single_mesh_source_v1"
          : "legacy";

  return {
    ...base,
    fixtureId: `dev-compare-${fixtureId}-${source}`,
    modelUrl: `${modelUrl}?v=${revision}`,
    metrics: {
      ...base.metrics,
      engineVersion: `dev-compare-${source}`,
    },
    previewGeometry: {
      source: source === "legacy" ? "hero_rebuild" : "production_mesh",
      pipelineVersion,
      regionStrategy:
        source === "single_product"
          ? "shader"
          : source === "production_mesh_static"
            ? "none"
            : "multi_region",
      reconstructed: source === "production_mesh_static" ? false : undefined,
      decimated: source === "production_mesh_static" ? false : undefined,
      optimized: false,
      faceCount: base.metrics.faceCount,
    },
    functionalBand:
      source === "single_product"
        ? {
            enabled: true,
            heightMm: 1,
            color: "#c5ef00",
            bandTopPreviewZ: 7,
            bandBottomPreviewZ: 6,
          }
        : undefined,
    manualVisualValidation:
      source === "single_product" ? { ...PENDING_MANUAL_VISUAL_VALIDATION } : undefined,
    workshopPreview:
      source === "single_product"
        ? { devSingleProductRenderMode: devRenderMode }
        : source === "production_mesh_static"
          ? { rotateY180: true, rotateZ180: false, productionMeshStatic: true }
          : undefined,
  };
}

/**
 * Page dev — bascule legacy / single_source / single_product sans régénérer.
 * Checklist validation visuelle obligatoire — jamais auto-approuvée.
 */
export function PreviewSourceComparePage() {
  const [fixtureId, setFixtureId] = useState<CompareFixtureId>("test-star");
  const [source, setSource] = useState<CompareSource>("legacy");
  const [devRenderMode, setDevRenderMode] = useState<DevRenderMode>("hero_no_discard");
  const [revision, setRevision] = useState(1);
  const [showDebugPanel, setShowDebugPanel] = useState(false);
  const [checklistOpen, setChecklistOpen] = useState(true);
  const [validationMode, setValidationMode] =
    useState<DevProductionStaticValidationMode>("production_static_reference");
  const [diagnosticEnabled, setDiagnosticEnabled] = useState(false);
  const [validationReplayKey, setValidationReplayKey] = useState(0);

  const resolvedValidationMode = resolveDevProductionStaticValidationMode(validationMode);

  const handleValidationModeChange = useCallback(
    (mode: DevProductionStaticValidationMode) => {
      setValidationMode(mode);
      if (resolveHeroMomentEnabledForMode(mode)) {
        setValidationReplayKey((key) => key + 1);
        setRevision((r) => r + 1);
      }
    },
    [],
  );

  const preview = useMemo(() => {
    const base = buildPreviewManifest(fixtureId, source, revision, devRenderMode);
    if (source !== "production_mesh_static") return base;
    return {
      ...base,
      functionalBand: resolveFunctionalBandEnabledForMode(resolvedValidationMode)
        ? (base.functionalBand ?? synthesizeFunctionalBandDescriptor(base.bounds))
        : undefined,
      workshopPreview: {
        ...base.workshopPreview,
        devProductionStaticValidationMode: resolvedValidationMode,
        devFunctionalBandDiagnostic: diagnosticEnabled,
      },
    };
  }, [
    devRenderMode,
    diagnosticEnabled,
    fixtureId,
    resolvedValidationMode,
    revision,
    source,
  ]);

  const paths = FIXTURES[fixtureId];
  const manualStatus = preview.manualVisualValidation?.status ?? "n/a";
  const activeRenderNote = DEV_RENDER_MODES.find((m) => m.id === devRenderMode)?.note ?? "";

  return (
    <div className="flex min-h-screen flex-col bg-background">
      <header className="border-b border-foreground/10 bg-foreground/5 px-4 py-3">
        <p className="text-xs font-semibold uppercase tracking-wide text-amber-700">
          Dev only — Preview Source Compare
        </p>
        <p className="mt-1 text-sm text-foreground/70">
          Atelier public = <strong>legacy</strong>. Référence fidèle ={" "}
          <strong>production_mesh_static</strong>. Comparez les quatre pipelines ici.
        </p>
        <div className="mt-3 flex flex-wrap items-center gap-3">
          <label className="flex items-center gap-2 text-sm">
            Motif
            <select
              className="rounded border border-foreground/20 bg-background px-2 py-1"
              value={fixtureId}
              onChange={(e) => {
                setFixtureId(e.target.value as CompareFixtureId);
                setRevision((r) => r + 1);
              }}
            >
              {(Object.keys(FIXTURES) as CompareFixtureId[]).map((id) => (
                <option key={id} value={id}>
                  {FIXTURES[id].label}
                </option>
              ))}
            </select>
          </label>
          <div className="flex rounded border border-foreground/20 p-0.5 text-sm">
            {(
              [
                "legacy",
                "production_mesh_static",
                "single_source",
                "single_product",
              ] as CompareSource[]
            ).map((mode) => (
              <button
                key={mode}
                type="button"
                className={`rounded px-3 py-1 ${source === mode ? "bg-foreground/10 font-medium" : ""}`}
                onClick={() => {
                  setSource(mode);
                  setRevision((r) => r + 1);
                }}
              >
                {mode}
              </button>
            ))}
          </div>
          {source === "single_product" ? (
            <label className="flex items-center gap-2 text-sm">
              Rendu dev
              <select
                className="max-w-[14rem] rounded border border-foreground/20 bg-background px-2 py-1"
                value={devRenderMode}
                onChange={(e) => {
                  setDevRenderMode(e.target.value as DevRenderMode);
                  setRevision((r) => r + 1);
                }}
              >
                {DEV_RENDER_MODES.map((mode) => (
                  <option key={mode.id} value={mode.id}>
                    {mode.label}
                  </option>
                ))}
              </select>
            </label>
          ) : null}
          <label className="flex items-center gap-2 text-sm">
            <input
              type="checkbox"
              checked={showDebugPanel}
              onChange={(e) => setShowDebugPanel(e.target.checked)}
            />
            Repères debug
          </label>
          <a className="text-sm text-accent underline" href={paths.stlUrl} download>
            STL production
          </a>
          <a className="text-sm text-foreground/60 underline" href={paths.legacyGlb} download>
            GLB legacy
          </a>
          <a className="text-sm text-foreground/60 underline" href={paths.singleGlb} download>
            GLB single_source
          </a>
          <a className="text-sm text-foreground/60 underline" href={paths.productionStaticGlb} download>
            GLB production_static
          </a>
        </div>
        <p className="mt-2 text-xs text-foreground/50">
          Console : bloc <code>[preview-performance]</code> après chargement. Validation visuelle :{" "}
          <code>{manualStatus}</code> — seul un humain peut approuver.
          {source === "single_product" ? (
            <>
              {" "}
              Mode rendu : <code>{devRenderMode}</code> — {activeRenderNote}
            </>
          ) : null}
        </p>
      </header>

      {source === "single_product" ? (
        <section className="border-b border-foreground/10 bg-sky-50/60 px-4 py-3 dark:bg-sky-950/20">
          <p className="text-sm font-semibold text-sky-900 dark:text-sky-200">
            Isolation artefacts rendu — même GLB, même caméra
          </p>
          <ol className="mt-2 list-decimal space-y-1 pl-5 text-sm text-foreground/80">
            <li>
              <strong>standard_material</strong> — intact → le GLB est sain ; la cause est dans le
              shader Hero ou l&apos;animation.
            </li>
            <li>
              <strong>hero_static</strong> — intact → le discard / scale animation est en cause, pas
              la bande ni les normales de base.
            </li>
            <li>
              <strong>hero_no_discard</strong> — intact → chemin production validé (fade + scale).
            </li>
            <li>
              <strong>hero_current</strong> — artefacts pendant l&apos;animation → confirme le discard
              fragment sur mesh monobloc.
            </li>
          </ol>
          <p className="mt-2 text-xs text-foreground/50">
            Hypothèse confirmée par code : le discard apparaît pour la première fois en{" "}
            <code>hero_current</code>. Production et <code>hero_no_discard</code> n&apos;injectent plus
            de discard.
          </p>
        </section>
      ) : null}

      {checklistOpen ? (
        <section className="border-b border-foreground/10 bg-amber-50/50 px-4 py-3 dark:bg-amber-950/20">
          <div className="flex items-start justify-between gap-4">
            <div>
              <p className="text-sm font-semibold text-amber-900 dark:text-amber-200">
                Checklist validation visuelle manuelle (obligatoire)
              </p>
              <p className="mt-1 text-xs text-foreground/60">
                Les tests automatisés ne couvrent pas le rendu perçu. Cochez après inspection réelle
                dans le viewer ci-dessous.
              </p>
            </div>
            <button
              type="button"
              className="text-xs text-foreground/50 underline"
              onClick={() => setChecklistOpen(false)}
            >
              Masquer
            </button>
          </div>
          <div className="mt-3 grid gap-4 md:grid-cols-2">
            <div>
              <p className="text-xs font-medium uppercase tracking-wide text-foreground/50">
                Cas à valider
              </p>
              <ul className="mt-2 space-y-1 text-sm">
                {MANUAL_VISUAL_CHECKLIST_CASES.map((item) => (
                  <li key={item.id} className="flex items-center gap-2">
                    <input type="checkbox" disabled={!item.fixtureAvailable} aria-label={item.label} />
                    <span className={item.fixtureAvailable ? "" : "text-foreground/40"}>
                      {item.label}
                      {!item.fixtureAvailable ? " (générer via script)" : ""}
                    </span>
                  </li>
                ))}
              </ul>
            </div>
            <div>
              <p className="text-xs font-medium uppercase tracking-wide text-foreground/50">
                Critères par cas
              </p>
              <ul className="mt-2 space-y-1 text-sm">
                {MANUAL_VISUAL_CHECKS.map((check) => (
                  <li key={check} className="flex items-start gap-2">
                    <input type="checkbox" className="mt-0.5" aria-label={check} />
                    <span>{check}</span>
                  </li>
                ))}
              </ul>
            </div>
          </div>
          <p className="mt-3 text-xs text-foreground/50">
            Manifest attendu :{" "}
            <code>manualVisualValidation.status = &quot;pending&quot;</code> tant qu&apos;aucun
            validateur Atelier n&apos;a approuvé.
          </p>
        </section>
      ) : (
        <button
          type="button"
          className="border-b border-foreground/10 px-4 py-2 text-left text-xs text-amber-800 underline dark:text-amber-300"
          onClick={() => setChecklistOpen(true)}
        >
          Afficher checklist validation visuelle
        </button>
      )}

      {showDebugPanel ? (
        <aside className="border-b border-foreground/10 bg-foreground/5 px-4 py-2 font-mono text-xs text-foreground/70">
          <p className="font-sans text-sm font-medium text-foreground">Repères debug (dev-only)</p>
          <dl className="mt-2 grid gap-1 sm:grid-cols-2">
            <div>
              <dt className="text-foreground/40">pipeline</dt>
              <dd>{preview.previewGeometry?.pipelineVersion ?? "—"}</dd>
            </div>
            <div>
              <dt className="text-foreground/40">frameOrigin</dt>
              <dd>{preview.orientation?.frameOrigin?.join(", ") ?? "—"}</dd>
            </div>
            <div>
              <dt className="text-foreground/40">bounds min</dt>
              <dd>{preview.bounds?.min?.join(", ") ?? "—"}</dd>
            </div>
            <div>
              <dt className="text-foreground/40">bounds max</dt>
              <dd>{preview.bounds?.max?.join(", ") ?? "—"}</dd>
            </div>
            <div>
              <dt className="text-foreground/40">bandTopPreviewZ</dt>
              <dd>{preview.functionalBand?.bandTopPreviewZ ?? "—"}</dd>
            </div>
            <div>
              <dt className="text-foreground/40">bandBottomPreviewZ</dt>
              <dd>{preview.functionalBand?.bandBottomPreviewZ ?? "—"}</dd>
            </div>
          </dl>
          <p className="mt-2 text-foreground/50">
            cuttingProfileBox = calcul client (normalize-geometry). Legacy = union cutting_edge +
            cutting_zone. Single product = bbox produit XZ + tranche bande Y — voir REGRESSION-DIAGNOSIS
            §D.
          </p>
        </aside>
      ) : null}

      <div
        className="relative min-h-[70vh] flex-1"
        style={{ background: VIEWER_SURFACE_GRADIENT }}
      >
        <ViewerErrorBoundary
          fallback={
            <p className="p-8 text-sm text-foreground/60">Échec chargement viewer dev.</p>
          }
        >
          <ProductViewer
            key={`${fixtureId}-${source}-${devRenderMode}-${revision}-${resolvedValidationMode}`}
            preview={preview}
            modelRevision={revision}
            heroMoment={
              source === "production_mesh_static"
                ? resolveHeroMomentEnabledForMode(resolvedValidationMode)
                : source !== "production_mesh_static"
            }
            heroReplayKey={revision + validationReplayKey}
            workshopOrientation={
              source === "production_mesh_static"
                ? { rotateY180: true, rotateZ180: false }
                : undefined
            }
            className="h-full min-h-[70vh]"
          />
        </ViewerErrorBoundary>
        {source === "production_mesh_static" ? (
          <ProductionStaticValidationPanel
            validationMode={resolvedValidationMode}
            diagnosticEnabled={diagnosticEnabled}
            onValidationModeChange={handleValidationModeChange}
            onDiagnosticChange={setDiagnosticEnabled}
          />
        ) : null}
      </div>
    </div>
  );
}
