import path from "node:path";
import type { ToolChoiceId } from "@/features/home/mock-data";
import type { UserTopologyChoices } from "@/features/import/topology-decision";
import {
  clampMaxDimensionMmForTool,
  workshopSizeBoundsForTool,
} from "@/features/workshop/workshop-types";
import {
  WORKSHOP_DEFAULT_SMOOTH,
  type WorkshopContourFidelity,
} from "@/features/workshop/import-workshop-drawing";
import { repoRoot, sessionOutputDir } from "@/lib/workshop-python";

function resolveProductType(productType: string | undefined): ToolChoiceId {
  return productType?.trim() === "stamp" ? "stamp" : "cutter";
}

function normalizeMaxDimensionMm(
  raw: number | undefined,
  productType: ToolChoiceId,
): number {
  const bounds = workshopSizeBoundsForTool(productType);
  const fallback = bounds.defaultCm * 10;
  const value = Number.isFinite(raw) ? Number(raw) : fallback;
  return clampMaxDimensionMmForTool(value, productType);
}

interface ManualCropPayload {
  x?: number;
  y?: number;
  width?: number;
  height?: number;
}

export interface CleaningPayload {
  denoise?: number;
  smooth?: number;
  invert?: boolean;
  autoCrop?: boolean;
  useManualCrop?: boolean;
  manualCrop?: ManualCropPayload | null;
  contourFidelity?: "inside" | "center" | "outside";
}

export interface WorkshopCleanBody {
  sessionId?: string;
  widthMm?: number;
  productType?: string;
  materialIntent?: string;
  /** @deprecated — migration payloads legacy. */
  useCase?: string;
  cleaning?: CleaningPayload;
  /** Corrélation latest-wins côté client. */
  revision?: number;
  /** Choix topologiques — forwarding brut vers Python CLI. */
  userTopologyChoices?: UserTopologyChoices | null;
}

function resolveContourFidelity(value: CleaningPayload["contourFidelity"]): WorkshopContourFidelity {
  if (value === "inside" || value === "center" || value === "outside") return value;
  return "center";
}

function clamp01(value: number, fallback: number): number {
  if (!Number.isFinite(value)) return fallback;
  return Math.max(0, Math.min(1, value));
}

export function parseCompanionRequestBody(body: {
  widthMm?: number;
  productType?: string;
  materialIntent?: string;
  useCase?: string;
}): { widthMm: number; productType: string; materialIntent: string } {
  const productType = resolveProductType(body.productType);
  const widthMm = normalizeMaxDimensionMm(body.widthMm, productType);
  const materialIntent = body.materialIntent?.trim() || body.useCase?.trim() || "clay";
  return { widthMm, productType, materialIntent };
}

export function parseWorkshopCleanBody(body: WorkshopCleanBody): {
  sessionId: string;
  widthMm: number;
  productType: string;
  outputDir: string;
  cliArgs: string[];
} | { error: string; status: number } {
  const sessionId = body.sessionId?.trim();
  if (!sessionId) {
    return { error: "Session manquante.", status: 400 };
  }

  const cleaning = body.cleaning ?? {};
  const productType = resolveProductType(body.productType);
  const widthMm = normalizeMaxDimensionMm(body.widthMm, productType);
  const outputDir = sessionOutputDir(sessionId);
  const manualCrop = cleaning.manualCrop;
  const manualCropJson =
    cleaning.useManualCrop && manualCrop
      ? JSON.stringify({
          x: clamp01(Number(manualCrop.x), 0.1),
          y: clamp01(Number(manualCrop.y), 0.1),
          width: Math.max(0.05, clamp01(Number(manualCrop.width), 0.8)),
          height: Math.max(0.05, clamp01(Number(manualCrop.height), 0.8)),
        })
      : "";

  const sharedArgs = [
    "--session-id",
    sessionId,
    "--output-dir",
    outputDir,
    "--width-mm",
    String(widthMm),
    ...(body.materialIntent?.trim()
      ? ["--material-intent", body.materialIntent.trim()]
      : body.useCase?.trim()
        ? ["--use-case", body.useCase.trim()]
        : []),
    "--denoise",
    String(Math.max(0, Math.min(8, Number(cleaning.denoise ?? 0)))),
    "--smooth",
    String(Math.max(0, Math.min(8, Number(cleaning.smooth ?? WORKSHOP_DEFAULT_SMOOTH)))),
    "--invert",
    cleaning.invert ? "true" : "false",
    "--auto-crop",
    cleaning.autoCrop === false ? "false" : "true",
    "--use-manual-crop",
    cleaning.useManualCrop ? "true" : "false",
    "--manual-crop",
    manualCropJson,
    "--contour-fidelity",
    resolveContourFidelity(cleaning.contourFidelity),
    ...(body.userTopologyChoices
      ? ["--user-topology-choices", JSON.stringify(body.userTopologyChoices)]
      : []),
  ];

  return {
    sessionId,
    widthMm,
    productType,
    outputDir,
    cliArgs: sharedArgs,
  };
}

export function buildContourWorkerPayload(
  parsed: {
    sessionId: string;
    outputDir: string;
    widthMm: number;
    productType: string;
  },
  cleaning: CleaningPayload = {},
  revision?: number,
  userTopologyChoices?: UserTopologyChoices | null,
): {
  sessionId: string;
  outputDir: string;
  widthMm: number;
  productType: string;
  cleaning: CleaningPayload;
  revision?: number;
  userTopologyChoices?: UserTopologyChoices | null;
} {
  return {
    sessionId: parsed.sessionId,
    outputDir: parsed.outputDir,
    widthMm: parsed.widthMm,
    productType: parsed.productType,
    revision,
    userTopologyChoices: userTopologyChoices ?? null,
    cleaning: {
      denoise: cleaning.denoise ?? 0,
      smooth: cleaning.smooth ?? WORKSHOP_DEFAULT_SMOOTH,
      invert: cleaning.invert ?? false,
      autoCrop: cleaning.autoCrop !== false,
      useManualCrop: cleaning.useManualCrop ?? false,
      manualCrop: cleaning.manualCrop ?? null,
      contourFidelity: resolveContourFidelity(cleaning.contourFidelity),
    },
  };
}

export function workshopScriptPath(name: string): string {
  return path.join(repoRoot(), "scripts", name);
}
