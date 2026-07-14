/**
 * Domain types — stubs Sprint 1.
 * Will align with OpenAPI / packages/sdk from Sprint 6.
 */

export type ProductType = "cutter" | "stamp";

/** @deprecated Sprint 6 — use MaterialIntent */
export type UseCase = "ceramic" | "pastry" | "polymer" | "other";

export type MaterialIntent =
  | "clay"
  | "food_dough"
  | "creative_dough"
  | "polymer_clay";

export type ProjectStatus =
  | "draft"
  | "analyzing"
  | "ready"
  | "previewing"
  | "preview_ready"
  | "ordering"
  | "ordered"
  | "error";

export interface WorkshopSession {
  id: string;
  creationId?: string;
  toolDesignId?: string;
  updatedAt: string;
}

export interface Creation {
  id: string;
  contourReady: boolean;
  analysisMessage?: string;
  updatedAt: string;
}

export interface ToolDesign {
  id: string;
  creationId: string;
  productType?: ProductType;
  sizeCm?: number;
  /** @deprecated use materialIntent */
  useCase?: UseCase;
  materialIntent?: MaterialIntent;
  estimatedPriceEur?: number;
  updatedAt: string;
}
