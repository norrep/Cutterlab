/** Checklist validation visuelle manuelle — production_mesh_static, jamais auto-approuvée. */

export interface ManualChecklistCase {
  id: string;
  label: string;
  fixtureAvailable: boolean;
  productionGlbUrl?: string;
}

export const MANUAL_VISUAL_CHECKLIST_CASES: ManualChecklistCase[] = [
  {
    id: "test-star",
    label: "étoile 80 mm",
    fixtureAvailable: true,
    productionGlbUrl: "/preview/dev-production/test-star/production.glb",
  },
  {
    id: "coeur",
    label: "cœur 70 mm",
    fixtureAvailable: true,
    productionGlbUrl: "/preview/dev-production/coeur/production.glb",
  },
  {
    id: "rib-visible",
    label: "grand cutter 2 nervures 120 mm",
    fixtureAvailable: true,
    productionGlbUrl: "/preview/dev-production/rib-visible/production.glb",
  },
  {
    id: "petit",
    label: "petit cutter 40 mm",
    fixtureAvailable: true,
    productionGlbUrl: "/preview/dev-production/petit/production.glb",
  },
  {
    id: "elongated",
    label: "forme allongée 90 mm",
    fixtureAvailable: true,
    productionGlbUrl: "/preview/dev-production/elongated/production.glb",
  },
  {
    id: "complexe",
    label: "motif complexe concave 80 mm",
    fixtureAvailable: true,
    productionGlbUrl: "/preview/dev-production/complexe/production.glb",
  },
];

export const MANUAL_VISUAL_CHECKS = [
  "Géométrie identique au STL (pas de reconstruction legacy)",
  "Ouverture centrale correcte",
  "Poignée correcte",
  "Renforts complets et ancrés",
  "Aucune face parasite",
  "Orientation et pose sur grille correctes",
  "Carreau grille = 10 mm (viewerUnitsPerMm)",
  "Cote affichée = workshopSize.maxDimensionMm",
  "Orbit et zoom fluides",
  "Régénération taille : dernier mesh visible pendant stale, pas de Hero",
] as const;

export const PENDING_MANUAL_VISUAL_VALIDATION = {
  status: "pending" as const,
  validatedBy: null,
  validatedAt: null,
  notes: [] as string[],
};
