"use client";

import { useSyncExternalStore } from "react";
import type { DevProductionStaticValidationMode } from "@/features/product-viewer/materials/resolve-production-static-validation-mode";
import {
  DEV_PRODUCTION_STATIC_VALIDATION_MODES,
  resolveHeroMomentEnabledForMode,
} from "@/features/product-viewer/materials/resolve-production-static-validation-mode";
import {
  getProductionStaticBandInstrumentation,
  subscribeProductionStaticBandInstrumentation,
} from "@/features/product-viewer/model/production-static-band-instrumentation-store";
import type {
  DevRevealFreezeMarker,
  DevRevealPlaybackSpeed,
  DevRevealTestState,
} from "@/features/workshop/hero-moment/preview-v2-reveal-dev-control";
import {
  getPreviewV2RevealInstrumentation,
  subscribePreviewV2RevealInstrumentation,
} from "@/features/workshop/hero-moment/preview-v2-reveal-instrumentation-store";

function formatMm(value: number, unitsPerMm: number): string {
  if (!Number.isFinite(value) || unitsPerMm <= 0) return "—";
  return `${(value / unitsPerMm).toFixed(2)} mm`;
}

function formatRange(min: number, max: number, unitsPerMm: number): string {
  return `${formatMm(min, unitsPerMm)} → ${formatMm(max, unitsPerMm)}`;
}

const REVEAL_TEST_STATES: { id: DevRevealTestState; label: string }[] = [
  { id: "static_reference", label: "Référence statique" },
  { id: "reveal_paused_50", label: "Arc figé 50 %" },
  { id: "reveal_live", label: "Presentation arc live" },
];

const REVEAL_FREEZE_MARKERS: { id: DevRevealFreezeMarker; label: string }[] = [
  { id: "jump_cut", label: "Jump cut" },
  { id: "impulse_end", label: "Impulsion" },
  { id: "apex", label: "Packshot" },
  { id: "hold", label: "Hold" },
  { id: "descent_start", label: "Retour" },
  { id: "orbit_handoff", label: "Handoff Orbit" },
];

interface ProductionStaticValidationPanelProps {
  validationMode: DevProductionStaticValidationMode;
  diagnosticEnabled: boolean;
  revealTestState: DevRevealTestState;
  revealPaused: boolean;
  revealScrubProgress: number;
  revealPlaybackSpeed: DevRevealPlaybackSpeed;
  revealFreezeMarker: DevRevealFreezeMarker | null;
  onValidationModeChange: (mode: DevProductionStaticValidationMode) => void;
  onDiagnosticChange: (enabled: boolean) => void;
  onRevealTestStateChange: (state: DevRevealTestState) => void;
  onRevealPausedChange: (paused: boolean) => void;
  onRevealScrubProgressChange: (progress: number) => void;
  onRevealFreezeMarkerChange: (marker: DevRevealFreezeMarker | null) => void;
  onReplayReveal: () => void;
  onPlaybackSpeedChange: (speed: DevRevealPlaybackSpeed) => void;
}

export function ProductionStaticValidationPanel({
  validationMode,
  diagnosticEnabled,
  revealTestState,
  revealPaused,
  revealScrubProgress,
  revealPlaybackSpeed,
  revealFreezeMarker,
  onValidationModeChange,
  onDiagnosticChange,
  onRevealTestStateChange,
  onRevealPausedChange,
  onRevealScrubProgressChange,
  onRevealFreezeMarkerChange,
  onReplayReveal,
  onPlaybackSpeedChange,
}: ProductionStaticValidationPanelProps) {
  const instrumentation = useSyncExternalStore(
    subscribeProductionStaticBandInstrumentation,
    getProductionStaticBandInstrumentation,
    () => null,
  );
  const revealInstrumentation = useSyncExternalStore(
    subscribePreviewV2RevealInstrumentation,
    getPreviewV2RevealInstrumentation,
    () => null,
  );

  const revealControlsActive = revealTestState !== "static_reference";

  return (
    <div className="pointer-events-auto absolute bottom-3 left-3 z-20 max-h-[min(62vh,520px)] w-[min(92vw,380px)] overflow-y-auto rounded border border-amber-600/30 bg-background/92 px-3 py-2 text-xs shadow-sm backdrop-blur">
      <p className="mb-1 font-medium text-amber-800">Validation V2.2 — Product Presentation Arc</p>

      <label className="mb-2 flex flex-col gap-1">
        <span className="text-foreground/70">État test animation</span>
        <select
          data-reveal-test-state-select
          className="rounded border border-foreground/20 bg-background px-2 py-0.5"
          value={revealTestState}
          onChange={(e) =>
            onRevealTestStateChange(e.target.value as DevRevealTestState)
          }
        >
          {REVEAL_TEST_STATES.map((option) => (
            <option key={option.id} value={option.id}>
              {option.label}
            </option>
          ))}
        </select>
      </label>

      {revealControlsActive ? (
        <div className="mb-2 space-y-2 rounded border border-foreground/10 p-2">
          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              data-replay-reveal
              className="rounded border border-foreground/20 px-2 py-0.5 hover:bg-foreground/5"
              onClick={onReplayReveal}
            >
              Rejouer
            </button>
            <button
              type="button"
              data-pause-reveal
              className="rounded border border-foreground/20 px-2 py-0.5 hover:bg-foreground/5"
              onClick={() => onRevealPausedChange(!revealPaused)}
            >
              {revealPaused ? "Reprendre" : "Pause"}
            </button>
          </div>
          <div className="flex flex-wrap gap-1">
            {REVEAL_FREEZE_MARKERS.map((marker) => (
              <button
                key={marker.id}
                type="button"
                data-freeze-marker={marker.id}
                className={`rounded border px-2 py-0.5 text-[11px] ${
                  revealFreezeMarker === marker.id
                    ? "border-amber-600/60 bg-amber-500/15"
                    : "border-foreground/20 hover:bg-foreground/5"
                }`}
                onClick={() => {
                  onRevealFreezeMarkerChange(
                    revealFreezeMarker === marker.id ? null : marker.id,
                  );
                  onRevealPausedChange(true);
                }}
              >
                {marker.label}
              </button>
            ))}
          </div>
          <label className="flex flex-col gap-1">
            <span className="text-foreground/70">
              Timeline {Math.round(revealScrubProgress * 100)} %
            </span>
            <input
              type="range"
              min={0}
              max={100}
              step={1}
              value={Math.round(revealScrubProgress * 100)}
              disabled={revealTestState === "reveal_paused_50"}
              onChange={(e) => {
                onRevealFreezeMarkerChange(null);
                onRevealPausedChange(true);
                onRevealScrubProgressChange(Number(e.target.value) / 100);
              }}
            />
          </label>
          <label className="flex flex-col gap-1">
            <span className="text-foreground/70">Vitesse</span>
            <select
              className="rounded border border-foreground/20 bg-background px-2 py-0.5"
              value={revealPlaybackSpeed}
              onChange={(e) =>
                onPlaybackSpeedChange(Number(e.target.value) as DevRevealPlaybackSpeed)
              }
            >
              <option value={0.25}>0,25×</option>
              <option value={0.5}>0,5×</option>
              <option value={1}>1×</option>
            </select>
          </label>
          {revealInstrumentation ? (
            <div className="space-y-1 text-foreground/55">
              <p>
                Phase : <strong>{revealInstrumentation.phase}</strong> ·{" "}
                {Math.round(revealInstrumentation.elapsedMs)} ms · opacity{" "}
                {revealInstrumentation.opacity.toFixed(2)} · scale{" "}
                {revealInstrumentation.scaleY.toFixed(2)} · presentationT{" "}
                {revealInstrumentation.presentationT.toFixed(3)} · bandT{" "}
                {revealInstrumentation.bandT.toFixed(3)} · orbit{" "}
                {revealInstrumentation.orbitEnabled ? "on" : "off"}
              </p>
              <p>
                Rotation finale ({revealInstrumentation.finalPitchDeg.toFixed(1)}°,{" "}
                {revealInstrumentation.finalYawDeg.toFixed(1)}°,{" "}
                {revealInstrumentation.finalRollDeg.toFixed(1)}°) · présentation (
                {revealInstrumentation.presentationPitchDeg.toFixed(1)}°,{" "}
                {revealInstrumentation.presentationYawDeg.toFixed(1)}°,{" "}
                {revealInstrumentation.presentationRollDeg.toFixed(1)}°) · courante (
                {revealInstrumentation.pitchDeg.toFixed(1)}°,{" "}
                {revealInstrumentation.yawDeg.toFixed(1)}°,{" "}
                {revealInstrumentation.rollDeg.toFixed(1)}°)
              </p>
              <p>
                liftY {revealInstrumentation.liftY.toFixed(3)} · liftZ{" "}
                {revealInstrumentation.liftZ.toFixed(3)} · phase{" "}
                <strong>{revealInstrumentation.phase}</strong>
              </p>
            </div>
          ) : (
            <p className="text-foreground/45">Animation — en attente du mesh…</p>
          )}
        </div>
      ) : null}

      <label className="mb-2 flex flex-col gap-1">
        <span className="text-foreground/70">Mode comparatif (bande)</span>
        <select
          data-validation-mode-select
          className="rounded border border-foreground/20 bg-background px-2 py-0.5"
          value={validationMode}
          onChange={(e) =>
            onValidationModeChange(e.target.value as DevProductionStaticValidationMode)
          }
        >
          {DEV_PRODUCTION_STATIC_VALIDATION_MODES.map((option) => (
            <option key={option.id} value={option.id}>
              {option.label}
            </option>
          ))}
        </select>
      </label>
      <label className="mb-2 flex items-center gap-2">
        <input
          type="checkbox"
          checked={diagnosticEnabled}
          onChange={(e) => onDiagnosticChange(e.target.checked)}
        />
        <span>Masque diagnostic (lame / poignée / nervures)</span>
      </label>
      <p className="mb-1 text-foreground/55">
        Hero :{" "}
        {resolveHeroMomentEnabledForMode(validationMode)
          ? "presentation arc ~2,2 s + jump cut + handoff Orbit"
          : "désactivé"}
      </p>
      {instrumentation ? (
        <dl className="space-y-1 border-t border-foreground/10 pt-2 text-[11px] leading-snug">
          <div>
            <dt className="text-foreground/50">Espace</dt>
            <dd>{instrumentation.coordinateSpace}</dd>
          </div>
          <div>
            <dt className="text-foreground/50">functionalBandStart</dt>
            <dd>
              {instrumentation.functionalBandStart.toFixed(4)} (
              {formatMm(instrumentation.functionalBandStart, instrumentation.unitsPerMm)})
            </dd>
          </div>
          <div>
            <dt className="text-foreground/50">functionalBandEnd</dt>
            <dd>
              {instrumentation.functionalBandEnd.toFixed(4)} (
              {formatMm(instrumentation.functionalBandEnd, instrumentation.unitsPerMm)})
            </dd>
          </div>
          <div>
            <dt className="text-foreground/50">Hauteur lame coupante</dt>
            <dd>{instrumentation.cuttingZoneHeightMm.toFixed(2)} mm</dd>
          </div>
        </dl>
      ) : (
        <p className="border-t border-foreground/10 pt-2 text-foreground/45">
          Instrumentation bande — en attente du mesh…
        </p>
      )}
      <p className="mt-2 text-foreground/45">
        Console : <code>[preview-v2-reveal]</code>
      </p>
    </div>
  );
}
