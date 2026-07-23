/** UX Import V1.1 — étapes visibles par pipeline (sans toucher au moteur preview). */

export type ImportPipelineKind = "svg" | "raster";

/** crop = recadrage ; verify = topologie ; atelier = parcours normal. */
export type ImportUxStep = "crop" | "verify" | "atelier";

export interface ImportPipelineDefinition {
  kind: ImportPipelineKind;
  steps: ImportUxStep[];
  suppressedSteps: ImportUxStep[];
}

export interface ImportDetectionSnapshot {
  confidence: number;
  /** Raison principale affichée dans l'UI. */
  reason: string;
  reasons: string[];
  componentCount: number;
}

/** États logiques du parcours raster (dérivés, non persistés). */
export type ImportFlowPhase =
  | "idle"
  | "analyzing"
  | "auto_approved"
  | "crop_required"
  | "crop_confirmed"
  | "processing"
  | "workshop";
