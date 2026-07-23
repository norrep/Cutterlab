import type { PreviewAssetView } from "@/features/product-viewer/types/preview-asset";
import type {
  TopologyDecision,
  UserTopologyChoices,
} from "@/features/import/topology-decision";
import type {
  WorkshopCleaningSettings,
  WorkshopImportResponse,
} from "@/features/workshop/import-workshop-drawing";
import { logWorkshopImportFailure } from "@/features/workshop/workshop-import-errors";
import {
  CLEANUP_JOB_TIMEOUT_MS,
  CONTOUR_JOB_TIMEOUT_MS,
  GENERATE_JOB_TIMEOUT_MS,
} from "@/features/workshop/workshop-cleanup-pipeline";

export interface WorkshopCleanResponse {
  ok: boolean;
  sessionId?: string;
  sourceType?: "svg" | "image";
  sourcePreviewUrl?: string;
  preview?: PreviewAssetView;
  error?: string;
  errorCode?: string;
  revision?: number;
  topologyDecision?: TopologyDecision;
  userDecisions?: UserTopologyChoices;
}

async function fetchJsonWithTimeout<T>(
  input: RequestInfo,
  init: RequestInit,
  timeoutMs: number,
  externalSignal?: AbortSignal,
): Promise<{ response: Response; payload: T }> {
  const controller = new AbortController();
  let timedOut = false;
  const timer = window.setTimeout(() => {
    timedOut = true;
    controller.abort();
  }, timeoutMs);

  const abortExternal = () => controller.abort();
  externalSignal?.addEventListener("abort", abortExternal);

  try {
    const response = await fetch(input, {
      ...init,
      signal: controller.signal,
    });
    let payload: T;
    try {
      payload = (await response.json()) as T;
    } catch {
      throw new Error("Réponse serveur illisible.");
    }
    return { response, payload };
  } catch (error) {
    if (timedOut) {
      throw new Error("TIMEOUT");
    }
    if (error instanceof DOMException && error.name === "AbortError") {
      if (externalSignal?.aborted) {
        throw new Error("ABORTED");
      }
      throw new Error("La mise à jour a pris trop de temps — réessayez.");
    }
    if (error instanceof Error && error.message === "ABORTED") {
      throw error;
    }
    if (error instanceof Error) throw error;
    throw new Error("Impossible de contacter le serveur.");
  } finally {
    window.clearTimeout(timer);
    externalSignal?.removeEventListener("abort", abortExternal);
  }
}

function workshopCleanBody(options: {
  sessionId: string;
  widthMm: number;
  productType?: string;
  cleaning: WorkshopCleaningSettings;
  userTopologyChoices?: UserTopologyChoices | null;
}) {
  return {
    sessionId: options.sessionId,
    widthMm: options.widthMm,
    productType: options.productType ?? "cutter",
    cleaning: options.cleaning,
    ...(options.userTopologyChoices
      ? { userTopologyChoices: options.userTopologyChoices }
      : {}),
  };
}

async function postWorkshopEndpoint(
  endpoint: "/api/workshop/contour" | "/api/workshop/generate" | "/api/workshop/clean",
  options: {
    sessionId: string;
    widthMm: number;
    productType?: string;
    materialIntent?: string;
    cleaning: WorkshopCleaningSettings;
    revision?: number;
    userTopologyChoices?: UserTopologyChoices | null;
  },
  signal: AbortSignal | undefined,
  timeoutMs: number,
): Promise<WorkshopCleanResponse> {
  try {
    const { response, payload } = await fetchJsonWithTimeout<WorkshopCleanResponse>(
      endpoint,
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          sessionId: options.sessionId,
          widthMm: options.widthMm,
          productType: options.productType ?? "cutter",
          materialIntent: options.materialIntent,
          cleaning: options.cleaning,
          revision: options.revision,
          userTopologyChoices: options.userTopologyChoices ?? undefined,
        }),
      },
      timeoutMs,
      signal,
    );

    if (!response.ok && payload.ok !== false) {
      return {
        ok: false,
        error: "Impossible de contacter le serveur.",
        errorCode: "network_error",
      };
    }
    return payload;
  } catch (error) {
    if (error instanceof Error && error.message === "ABORTED") {
      return { ok: false, error: "ABORTED", errorCode: "aborted" };
    }
    if (error instanceof Error && error.message === "SUPERSEDED") {
      return {
        ok: false,
        error: "Requête remplacée par une plus récente.",
        errorCode: "superseded",
      };
    }
    if (error instanceof Error && error.message === "TIMEOUT") {
      return {
        ok: false,
        error: "La mise à jour a pris trop de temps — réessayez.",
        errorCode: "timeout",
      };
    }
    return {
      ok: false,
      error: error instanceof Error ? error.message : "Erreur réseau inattendue.",
      errorCode: "network_error",
    };
  }
}

export async function reprocessWorkshopContour(
  options: {
    sessionId: string;
    widthMm: number;
    productType?: string;
    cleaning: WorkshopCleaningSettings;
    revision?: number;
    userTopologyChoices?: UserTopologyChoices | null;
  },
  signal?: AbortSignal,
  timeoutMs: number = CONTOUR_JOB_TIMEOUT_MS,
): Promise<WorkshopCleanResponse> {
  return postWorkshopEndpoint("/api/workshop/contour", options, signal, timeoutMs);
}

export async function generateWorkshopPreview(
  options: {
    sessionId: string;
    widthMm: number;
    productType?: string;
    materialIntent?: string;
    cleaning: WorkshopCleaningSettings;
    userTopologyChoices?: UserTopologyChoices | null;
  },
  signal?: AbortSignal,
  timeoutMs: number = GENERATE_JOB_TIMEOUT_MS,
): Promise<WorkshopCleanResponse> {
  return postWorkshopEndpoint("/api/workshop/generate", options, signal, timeoutMs);
}

/** Legacy monolith — préférer contour + generate. */
export async function reprocessWorkshopDrawing(
  options: {
    sessionId: string;
    widthMm: number;
    productType?: string;
    cleaning: WorkshopCleaningSettings;
    userTopologyChoices?: UserTopologyChoices | null;
  },
  signal?: AbortSignal,
  timeoutMs: number = GENERATE_JOB_TIMEOUT_MS,
): Promise<WorkshopCleanResponse> {
  return postWorkshopEndpoint("/api/workshop/clean", options, signal, timeoutMs);
}

export async function importWorkshopDrawing(
  file: File,
  options: { widthMm: number; productType?: string },
): Promise<WorkshopImportResponse & { sourcePreviewUrl?: string }> {
  const formData = new FormData();
  formData.append("file", file);
  formData.append("widthMm", String(options.widthMm));
  formData.append("productType", options.productType ?? "cutter");

  try {
    const { response, payload } = await fetchJsonWithTimeout<
      WorkshopImportResponse & { sourcePreviewUrl?: string }
    >(
      "/api/workshop/import",
      { method: "POST", body: formData },
      CLEANUP_JOB_TIMEOUT_MS * 3,
    );

    if (!response.ok && payload.ok !== false) {
      return {
        ok: false,
        error: "Impossible de contacter le serveur d'analyse.",
        errorCode: "network_error",
      };
    }
    if (!payload.ok) {
      logWorkshopImportFailure(payload);
    }
    return payload;
  } catch (error) {
    if (error instanceof Error && error.message === "TIMEOUT") {
      return {
        ok: false,
        error: "L'analyse a pris trop de temps — réessayez.",
        errorCode: "timeout",
      };
    }
    return {
      ok: false,
      error: error instanceof Error ? error.message : "Erreur réseau inattendue.",
      errorCode: "network_error",
    };
  }
}
