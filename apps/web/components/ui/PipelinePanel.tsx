import type { ReactNode } from "react";

export type PipelineMediaKind = "drawing" | "contour" | "preview3d" | "custom";

export interface PipelineStepData {
  id: string;
  label: string;
  mediaKind: PipelineMediaKind;
  /** Future: URL of real drawing / contour / preview capture */
  imageSrc?: string;
  imageAlt?: string;
  /** Live or mock media slot — R3F canvas, SVG, etc. */
  media?: ReactNode;
}

interface PipelinePanelProps {
  steps: PipelineStepData[];
  caption?: ReactNode;
  className?: string;
}

function PipelineStepMedia({ step }: { step: PipelineStepData }) {
  if (step.imageSrc) {
    return (
      // eslint-disable-next-line @next/next/no-img-element
      <img
        src={step.imageSrc}
        alt={step.imageAlt ?? step.label}
        className="h-full w-full object-contain"
        data-pipeline-live="true"
      />
    );
  }

  if (step.media) {
    return (
      <div
        data-pipeline-media={step.mediaKind}
        className="h-full min-h-[140px] w-full md:min-h-[160px]"
      >
        {step.media}
      </div>
    );
  }

  return (
    <div
      data-pipeline-media={step.mediaKind}
      data-pipeline-placeholder="true"
      className="flex h-full w-full items-center justify-center text-muted/30"
      aria-hidden
    >
      ◻
    </div>
  );
}

export function PipelinePanel({ steps, caption, className = "" }: PipelinePanelProps) {
  return (
    <aside
      data-component="pipeline-panel"
      className={`rounded-card border border-accent-lime/20 bg-surface p-6 shadow-card md:p-8 ${className}`}
    >
      <ol className="flex flex-col gap-3" aria-label="Étapes de transformation">
        {steps.map((step, index) => (
          <li key={step.id} className="flex flex-col items-center">
            <div
              data-pipeline-step={step.id}
              className="w-full overflow-hidden rounded-card bg-background"
            >
                <PipelineStepMedia step={step} />
              <p className="border-t border-border px-4 py-3 text-center text-xs font-semibold uppercase tracking-wide text-foreground/65">
                {step.label}
              </p>
            </div>
            {index < steps.length - 1 ? (
              <span className="my-2 text-muted" aria-hidden>
                ↓
              </span>
            ) : null}
          </li>
        ))}
      </ol>
      {caption ? (
        <p className="mt-6 text-center text-sm leading-relaxed text-foreground/60 md:text-left">
          {caption}
        </p>
      ) : null}
    </aside>
  );
}
