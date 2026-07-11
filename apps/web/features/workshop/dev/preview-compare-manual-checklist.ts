/** Checklist validation visuelle manuelle — dev-only, jamais auto-approuvée. */

export interface ManualChecklistCase {
  id: string;
  label: string;
  fixtureAvailable: boolean;
}

export const MANUAL_VISUAL_CHECKLIST_CASES: ManualChecklistCase[] = [
  { id: "test-star", label: "test-star (80 mm)", fixtureAvailable: true },
  { id: "coeur", label: "cœur (70 mm)", fixtureAvailable: true },
  { id: "rib-visible", label: "cutter nervures (120 mm)", fixtureAvailable: true },
  { id: "petit", label: "petit cutter (40 mm)", fixtureAvailable: false },
  { id: "complexe", label: "dessin complexe (monstera 90 mm)", fixtureAvailable: false },
];

export const MANUAL_VISUAL_CHECKS = [
  "Bande verte sur la zone coupante réelle (pas sur la poignée)",
  "Mesh complet sans trou ni face manquante",
  "Contour détecté aligné sur l'empreinte lame",
  "Animation lisible et sans artefact de clipping",
  "Caméra et orbit corrects après révélation",
] as const;

export const PENDING_MANUAL_VISUAL_VALIDATION = {
  status: "pending" as const,
  validatedBy: null,
  validatedAt: null,
  notes: [] as string[],
};
