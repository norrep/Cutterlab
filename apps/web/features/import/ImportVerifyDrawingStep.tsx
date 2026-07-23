"use client";

import { useMemo, useState } from "react";
import { SurfaceCard } from "@/components/ui/SurfaceCard";
import { cn } from "@/lib/cn";
import { ManualCropEditor } from "@/features/workshop/ManualCropEditor";
import { DEFAULT_MANUAL_CROP } from "@/features/workshop/import-workshop-drawing";
import type { WorkshopManualCropBox } from "@/features/workshop/import-workshop-drawing";
import {
  buildUserTopologyChoicesForSubmit,
  confirmBlockReason,
  initialUserTopologyChoices,
  isManualCropConfirmed,
  resolveProposedCropRect,
  resolveVerifyDrawingSteps,
  type ManualCropRect,
  type TopologyComponentMode,
  type TopologyDecision,
  type UserTopologyChoices,
  type VerifyDrawingStepId,
} from "./topology-decision";

export interface ImportVerifyDrawingResult {
  choices: UserTopologyChoices;
  manualCrop?: ManualCropRect;
}

interface ImportVerifyDrawingStepProps {
  topology: TopologyDecision;
  previewUrl?: string | null;
  sourceImageUrl?: string | null;
  initialCrop?: WorkshopManualCropBox | null;
  applying?: boolean;
  errorMessage?: string | null;
  onConfirm: (result: ImportVerifyDrawingResult) => void;
  onCancel?: () => void;
}

const STEP_LABELS: Record<VerifyDrawingStepId, string> = {
  crop: "Recadrage",
  components: "Parties du dessin",
  interiors: "Zones intérieures",
  fabrication: "Mode de fabrication",
  validate: "Validation",
};

function componentProposals(topology: TopologyDecision) {
  return topology.proposals.filter(
    (proposal) =>
      proposal.geometricRole === "outer" ||
      proposal.geometricRole === "separate_component",
  );
}

function interiorProposals(topology: TopologyDecision) {
  return topology.proposals.filter((proposal) => proposal.geometricRole === "interior");
}

function labelForComponent(
  proposal: TopologyDecision["proposals"][number],
  separateIndex: number,
): string {
  if (proposal.geometricRole === "outer") return "Forme principale";
  return `Partie ${separateIndex + 1}`;
}

function ownerLabel(
  topology: TopologyDecision,
  ownerComponentId: string | null | undefined,
): string | null {
  if (!ownerComponentId) return null;
  const components = componentProposals(topology);
  const owner = components.find((proposal) => proposal.contourId === ownerComponentId);
  if (!owner) return null;
  const separateIndex = components
    .filter((proposal) => proposal.geometricRole === "separate_component")
    .findIndex((proposal) => proposal.contourId === ownerComponentId);
  return labelForComponent(owner, Math.max(0, separateIndex));
}

export function ImportVerifyDrawingStep({
  topology,
  previewUrl,
  sourceImageUrl,
  initialCrop,
  applying = false,
  errorMessage = null,
  onConfirm,
  onCancel,
}: ImportVerifyDrawingStepProps) {
  const cropPending = Boolean(topology.needsCrop);
  const steps = useMemo(
    () =>
      resolveVerifyDrawingSteps(topology, {
        cropPending: cropPending && !isManualCropConfirmed({ useManualCrop: false }),
      }),
    [topology, cropPending],
  );
  const proposedCrop = resolveProposedCropRect(topology, initialCrop ?? DEFAULT_MANUAL_CROP);
  const components = useMemo(() => componentProposals(topology), [topology]);
  const interiors = useMemo(() => interiorProposals(topology), [topology]);
  const showFabrication =
    topology.needsComponentsStep &&
    (components.length > 1 || topology.proposedConnection === "bridge_suggested");

  const [stepIndex, setStepIndex] = useState(0);
  const [choices, setChoices] = useState<UserTopologyChoices>(() =>
    initialUserTopologyChoices(topology),
  );
  const [bridgeLinkConfirmed, setBridgeLinkConfirmed] = useState(false);
  const [confirmedCrop, setConfirmedCrop] = useState<ManualCropRect | null>(null);

  const step = steps[stepIndex] ?? "validate";
  const isLast = stepIndex >= steps.length - 1;
  const keptSet = new Set(choices.keptComponentIds ?? components.map((part) => part.contourId));

  const blockReason = step === "crop" ? null : confirmBlockReason(topology, choices);
  const confirmDisabled =
    applying ||
    (step === "crop" ? !sourceImageUrl || !proposedCrop : Boolean(blockReason && isLast));

  function setComponentMode(mode: TopologyComponentMode) {
    setBridgeLinkConfirmed(false);
    setChoices((prev) => ({
      ...prev,
      componentMode: mode,
      connectionGroup: null,
      keptComponentIds:
        mode === "multiple_shapes"
          ? prev.keptComponentIds ?? components.map((part) => part.contourId)
          : null,
    }));
  }

  function confirmSuggestedBridge() {
    if (!topology.bridgePairIds?.length) return;
    setBridgeLinkConfirmed(true);
    setChoices((prev) => ({
      ...prev,
      componentMode: "single_tool",
      connectionGroup: [...topology.bridgePairIds!],
      keptComponentIds: null,
    }));
  }

  function setComponentKept(contourId: string, kept: boolean) {
    setChoices((prev) => {
      const current = new Set(prev.keptComponentIds ?? components.map((part) => part.contourId));
      if (kept) current.add(contourId);
      else current.delete(contourId);
      return {
        ...prev,
        keptComponentIds: [...current],
        componentMode: prev.componentMode ?? "multiple_shapes",
      };
    });
  }

  function setInteriorIntent(contourId: string, intent: "cut" | "ignore") {
    setChoices((prev) => ({
      ...prev,
      interiorIntents: { ...prev.interiorIntents, [contourId]: intent },
    }));
  }

  function goNext() {
    if (step === "crop") {
      if (!confirmedCrop) return;
      setStepIndex((index) => Math.min(index + 1, steps.length - 1));
      return;
    }
    if (isLast) {
      onConfirm({
        choices: topology.needsUserConfirmation
          ? buildUserTopologyChoicesForSubmit(topology, choices)
          : {
              componentMode: null,
              keptComponentIds: null,
              interiorIntents: {},
              connectionGroup: null,
              sourceFingerprint: topology.sourceFingerprint,
            },
        ...(confirmedCrop ? { manualCrop: confirmedCrop } : {}),
      });
      return;
    }
    setStepIndex((index) => Math.min(index + 1, steps.length - 1));
  }

  function handleCropApply(crop: WorkshopManualCropBox) {
    setConfirmedCrop(crop);
    setStepIndex((index) => Math.min(index + 1, steps.length - 1));
  }

  let separateCounter = 0;

  return (
    <div
      data-component="import-verify-drawing"
      className="fixed inset-0 z-50 flex items-center justify-center bg-background/92 p-3 backdrop-blur-sm sm:p-4 md:p-6"
      role="dialog"
      aria-modal="true"
      aria-labelledby="verify-drawing-title"
    >
      <SurfaceCard className="w-full max-w-3xl border-border/70 bg-surface px-4 py-4 shadow-xl sm:px-6 sm:py-5">
        <header className="mb-4 space-y-1">
          <h2
            id="verify-drawing-title"
            className="text-lg font-medium tracking-tight text-foreground sm:text-xl"
          >
            Vérifiez votre dessin
          </h2>
          <p className="text-sm text-muted-foreground">
            {STEP_LABELS[step]}
            {steps.length > 1 ? ` · ${stepIndex + 1}/${steps.length}` : null}
          </p>
        </header>

        {previewUrl ? (
          <div className="mb-4 flex max-h-56 items-center justify-center overflow-hidden rounded-xl bg-muted/40">
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img src={previewUrl} alt="Aperçu du dessin importé" className="max-h-56 max-w-full object-contain" />
          </div>
        ) : null}

        {errorMessage ? (
          <p className="mb-4 rounded-xl border border-destructive/30 bg-destructive/5 px-3 py-2 text-sm text-destructive">
            {errorMessage}
          </p>
        ) : null}

        {step === "crop" && sourceImageUrl && proposedCrop ? (
          <section className="space-y-3" data-step="crop" aria-labelledby="verify-crop-heading">
            <p id="verify-crop-heading" className="text-sm text-foreground">
              Ajustez le cadre autour de votre dessin, puis continuez.
            </p>
            <ManualCropEditor
              variant="inline"
              imageUrl={sourceImageUrl}
              initialCrop={confirmedCrop ?? proposedCrop}
              applying={applying}
              onApply={handleCropApply}
            />
          </section>
        ) : null}

        {step === "components" ? (
          <section className="space-y-3" data-step="components" aria-labelledby="verify-components-heading">
            <p id="verify-components-heading" className="text-sm text-foreground">
              Indiquez les parties à conserver dans votre outil.
            </p>
            <ul className="space-y-2">
              {components.map((proposal) => {
                const separateIndex =
                  proposal.geometricRole === "separate_component" ? separateCounter++ : 0;
                const label = labelForComponent(proposal, separateIndex);
                const kept = keptSet.has(proposal.contourId);
                return (
                  <li
                    key={proposal.contourId}
                    className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-border px-3 py-2"
                  >
                    <span className="text-sm font-medium text-foreground">{label}</span>
                    <div className="flex gap-2" role="radiogroup" aria-label={`Choix pour ${label}`}>
                      <button
                        type="button"
                        role="radio"
                        aria-checked={kept}
                        className={cn(
                          "rounded-lg border px-3 py-1.5 text-xs font-medium transition",
                          kept
                            ? "border-foreground/40 bg-foreground/8 text-foreground ring-2 ring-foreground/15"
                            : "border-border text-muted-foreground hover:border-foreground/25",
                        )}
                        onClick={() => setComponentKept(proposal.contourId, true)}
                      >
                        Conserver
                      </button>
                      <button
                        type="button"
                        role="radio"
                        aria-checked={!kept}
                        className={cn(
                          "rounded-lg border px-3 py-1.5 text-xs font-medium transition",
                          !kept
                            ? "border-foreground/40 bg-foreground/8 text-foreground ring-2 ring-foreground/15"
                            : "border-border text-muted-foreground hover:border-foreground/25",
                        )}
                        onClick={() => setComponentKept(proposal.contourId, false)}
                      >
                        Ignorer
                      </button>
                    </div>
                  </li>
                );
              })}
            </ul>
          </section>
        ) : null}

        {step === "interiors" ? (
          <section className="space-y-3" data-step="interiors" aria-labelledby="verify-interiors-heading">
            <p id="verify-interiors-heading" className="text-sm text-foreground">
              Souhaitez-vous aussi découper ces zones intérieures ?
            </p>
            <ul className="space-y-2">
              {interiors.map((proposal, index) => {
                const intent = choices.interiorIntents[proposal.contourId] ?? "ignore";
                const owner = ownerLabel(topology, proposal.ownerComponentId);
                const label = owner
                  ? `Zone intérieure ${index + 1} · ${owner}`
                  : `Zone intérieure ${index + 1}`;
                return (
                  <li
                    key={proposal.contourId}
                    className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-border px-3 py-2"
                  >
                    <span className="text-sm font-medium text-foreground">{label}</span>
                    <div className="flex gap-2" role="radiogroup" aria-label={`Choix pour ${label}`}>
                      <button
                        type="button"
                        role="radio"
                        aria-checked={intent === "cut"}
                        className={cn(
                          "rounded-lg border px-3 py-1.5 text-xs font-medium transition",
                          intent === "cut"
                            ? "border-foreground/40 bg-foreground/8 text-foreground ring-2 ring-foreground/15"
                            : "border-border text-muted-foreground hover:border-foreground/25",
                        )}
                        onClick={() => setInteriorIntent(proposal.contourId, "cut")}
                      >
                        Découper
                      </button>
                      <button
                        type="button"
                        role="radio"
                        aria-checked={intent === "ignore"}
                        className={cn(
                          "rounded-lg border px-3 py-1.5 text-xs font-medium transition",
                          intent === "ignore"
                            ? "border-foreground/40 bg-foreground/8 text-foreground ring-2 ring-foreground/15"
                            : "border-border text-muted-foreground hover:border-foreground/25",
                        )}
                        onClick={() => setInteriorIntent(proposal.contourId, "ignore")}
                      >
                        Ignorer
                      </button>
                    </div>
                  </li>
                );
              })}
            </ul>
          </section>
        ) : null}

        {step === "fabrication" && showFabrication ? (
          <section className="space-y-3" data-step="fabrication" aria-labelledby="verify-fabrication-heading">
            <p id="verify-fabrication-heading" className="text-sm text-foreground">
              Comment souhaitez-vous fabriquer cet outil ?
            </p>
            <div className="grid gap-2 sm:grid-cols-2">
              <button
                type="button"
                aria-pressed={choices.componentMode === "single_tool"}
                className={cn(
                  "rounded-xl border px-4 py-3 text-left text-sm transition",
                  choices.componentMode === "single_tool"
                    ? "border-foreground/40 bg-foreground/8 ring-2 ring-foreground/15"
                    : "border-border hover:border-foreground/25",
                )}
                onClick={() => setComponentMode("single_tool")}
              >
                <span className="font-medium">Un seul outil</span>
                <span className="mt-1 block text-muted-foreground">
                  Les parties conservées seront reliées si nécessaire.
                </span>
              </button>
              <button
                type="button"
                aria-pressed={choices.componentMode === "multiple_shapes"}
                className={cn(
                  "rounded-xl border px-4 py-3 text-left text-sm transition",
                  choices.componentMode === "multiple_shapes"
                    ? "border-foreground/40 bg-foreground/8 ring-2 ring-foreground/15"
                    : "border-border hover:border-foreground/25",
                )}
                onClick={() => setComponentMode("multiple_shapes")}
              >
                <span className="font-medium">Plusieurs formes séparées</span>
                <span className="mt-1 block text-muted-foreground">
                  Chaque partie reste une lame distincte sur une base commune.
                </span>
              </button>
            </div>
            {topology.proposedConnection === "bridge_suggested" &&
            choices.componentMode === "single_tool" ? (
              <div className="space-y-2">
                <p className="text-xs text-muted-foreground">
                  Une liaison est proposée entre la forme principale et une autre partie.
                </p>
                {bridgeLinkConfirmed && choices.connectionGroup?.length ? (
                  <p className="text-xs text-foreground" role="status">
                    Liaison confirmée.
                  </p>
                ) : (
                  <button
                    type="button"
                    className="rounded-lg border border-border px-3 py-1.5 text-xs font-medium text-foreground transition hover:border-foreground/25"
                    onClick={confirmSuggestedBridge}
                  >
                    Confirmer la liaison proposée
                  </button>
                )}
              </div>
            ) : null}
          </section>
        ) : null}

        {step === "validate" ? (
          <section className="space-y-2" data-step="validate">
            <p className="text-sm text-muted-foreground">
              Validez pour préparer la preview de votre outil.
            </p>
          </section>
        ) : null}

        <footer className="mt-6 space-y-2">
          {blockReason && isLast ? (
            <p className="text-xs text-muted-foreground" role="status">
              {blockReason}
            </p>
          ) : null}
          <div className="flex flex-wrap items-center justify-end gap-2">
            {onCancel ? (
              <button
                type="button"
                className="rounded-xl px-4 py-2 text-sm text-muted-foreground hover:text-foreground"
                onClick={onCancel}
                disabled={applying}
              >
                Annuler
              </button>
            ) : null}
            {stepIndex > 0 ? (
              <button
                type="button"
                className="rounded-xl border border-border px-4 py-2 text-sm"
                onClick={() => setStepIndex((index) => Math.max(0, index - 1))}
                disabled={applying}
              >
                Retour
              </button>
            ) : null}
            {step !== "crop" ? (
            <button
              type="button"
              className="rounded-xl bg-foreground px-4 py-2 text-sm text-background disabled:cursor-not-allowed disabled:opacity-60"
              onClick={goNext}
              disabled={confirmDisabled && isLast}
              aria-disabled={confirmDisabled && isLast}
            >
              {isLast ? (applying ? "Préparation…" : "Confirmer") : "Continuer"}
            </button>
            ) : null}
          </div>
        </footer>
      </SurfaceCard>
    </div>
  );
}
