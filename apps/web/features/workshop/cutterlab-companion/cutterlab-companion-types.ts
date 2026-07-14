export interface CutterlabCompanionView {
  intro: string;
  companionMessages: string[];
  lowConfidenceNote?: string | null;
}

export type CutterlabCompanionStatus = "preparing" | "ready";

export const CUTTERLAB_COMPANION_INTRO_FALLBACK =
  "Nous préparons automatiquement un outil adapté à votre projet.";

/** @deprecated — préférer companionTitleForPhase */
export const CUTTERLAB_COMPANION_TITLE_PREPARING = "Nous préparons votre outil";
/** @deprecated — préférer companionTitleForPhase */
export const CUTTERLAB_COMPANION_TITLE_READY = "Votre outil est prêt";
/** @deprecated */
export const CUTTERLAB_COMPANION_TITLE = CUTTERLAB_COMPANION_TITLE_PREPARING;
