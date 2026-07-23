import { NextResponse } from "next/server";
import type {
  TopologyDecision,
  UserTopologyChoices,
} from "@/features/import/topology-decision";
import {
  buildContourWorkerPayload,
  parseWorkshopCleanBody,
  type WorkshopCleanBody,
  workshopScriptPath,
} from "@/lib/workshop-clean-payload";
import {
  getWorkshopDrawingWorker,
  useDrawingWorkerForContour,
} from "@/lib/workshop-drawing-worker";
import { parseCliJsonLine, runPythonScript } from "@/lib/workshop-python";

const SLOW_STEP_MS = 2000;

function apiLog(tag: string, message: string, stepMs: number, totalMs: number): void {
  const slow = stepMs > SLOW_STEP_MS ? ` WARNING SLOW STEP (${Math.round(stepMs)}ms)` : "";
  console.info(
    `[${tag}] ${message} +${Math.round(stepMs)}ms (total ${Math.round(totalMs)}ms)${slow}`,
  );
}

interface CliResponse {
  ok: boolean;
  sessionId?: string;
  sourceType?: string;
  sourcePreviewUrl?: string;
  error?: string;
  errorCode?: string;
  stage?: string;
  debugMessage?: string;
  preview?: Record<string, unknown>;
  warnings?: string[];
  topologyDecision?: TopologyDecision;
  userDecisions?: UserTopologyChoices;
  _daemonMs?: number;
}

function topologyFieldsFromPayload(payload: CliResponse): {
  topologyDecision?: TopologyDecision;
  userDecisions?: UserTopologyChoices;
} {
  const preview = payload.preview;
  const topologyDecision =
    payload.topologyDecision ??
    (preview?.topologyDecision as TopologyDecision | undefined);
  const userDecisions =
    payload.userDecisions ??
    (preview?.userDecisions as UserTopologyChoices | undefined);
  return {
    ...(topologyDecision ? { topologyDecision } : {}),
    ...(userDecisions ? { userDecisions } : {}),
  };
}

function businessErrorStatus(errorCode: string | undefined): number {
  if (errorCode === "superseded" || errorCode === "aborted") {
    return 499;
  }
  if (
    errorCode === "topology_pending_user_confirmation" ||
    errorCode === "crop_confirmation_required" ||
    errorCode === "topology_choices_invalid" ||
    errorCode === "topology_choices_obsolete" ||
    errorCode === "topology_interior_owner_not_kept" ||
    errorCode === "session_not_found" ||
    errorCode === "contour_failed" ||
    errorCode === "workshop_failed" ||
    errorCode === "analyze_failed"
  ) {
    return 422;
  }
  return 500;
}

/** N1 contour — worker Python persistant (ADR-019 Phase 1 bis). */
export async function runWorkshopContourRoute(request: Request): Promise<NextResponse> {
  const t0 = performance.now();
  const routeId = crypto.randomUUID().slice(0, 8);
  let step = t0;
  try {
    apiLog("contour", `request ${routeId} received`, 0, 0);
    const body = (await request.json()) as WorkshopCleanBody;
    const revision = body.revision;
    step = performance.now();
    apiLog(
      "contour",
      `request ${routeId} parsed rev=${revision ?? "?"}`,
      step - t0,
      step - t0,
    );

    const parsed = parseWorkshopCleanBody(body);
    if ("error" in parsed) {
      return NextResponse.json(
        { ok: false, error: parsed.error, errorCode: "session_missing" },
        { status: parsed.status },
      );
    }

    const workerStart = performance.now();
    const worker = getWorkshopDrawingWorker();
    apiLog(
      "contour",
      `request ${routeId} dispatch pid=${worker.getDaemonPid() ?? "starting"} rev=${revision ?? "?"}`,
      workerStart - step,
      workerStart - t0,
    );

    let payload: CliResponse;
    try {
      if (useDrawingWorkerForContour()) {
        payload = await worker.runContour(
          buildContourWorkerPayload(
            parsed,
            body.cleaning ?? {},
            revision,
            body.userTopologyChoices ?? null,
          ),
          request.signal,
          revision,
        );
      } else {
        const { code, stdout, stderr, killed } = await runPythonScript(
          workshopScriptPath("workshop_contour_cli.py"),
          [
            ...parsed.cliArgs,
            "--width-mm",
            String(parsed.widthMm),
            "--product-type",
            parsed.productType,
          ],
          { signal: request.signal, sessionId: parsed.sessionId },
        );
        if (killed || request.signal.aborted) {
          return NextResponse.json(
            { ok: false, error: "Requête annulée.", errorCode: "aborted" },
            { status: 499 },
          );
        }
        if (stderr.trim()) console.info("[contour] python stderr:\n" + stderr.trim());
        payload = parseCliJsonLine<CliResponse>(stdout) ?? {
          ok: false,
          error: stderr.trim() || "Réponse contour illisible.",
          errorCode: "contour_failed",
        };
        if (!payload.ok && code !== 0) {
          payload.errorCode = payload.errorCode ?? "contour_failed";
        }
      }
    } catch (error) {
      if (request.signal.aborted || (error instanceof Error && error.message === "ABORTED")) {
        return NextResponse.json(
          { ok: false, error: "Requête annulée.", errorCode: "aborted" },
          { status: 499 },
        );
      }
      if (error instanceof Error && error.message === "SUPERSEDED") {
        return NextResponse.json(
          {
            ok: false,
            error: "Requête remplacée par une plus récente.",
            errorCode: "superseded",
          },
          { status: 499 },
        );
      }
      throw error;
    }

    const workerEnd = performance.now();
    const daemonNote =
      typeof payload._daemonMs === "number" ? ` daemon=${Math.round(payload._daemonMs)}ms` : "";
    apiLog(
      "contour",
      `worker done${daemonNote}`,
      workerEnd - workerStart,
      workerEnd - t0,
    );

    if (!payload.ok) {
      const status = businessErrorStatus(payload.errorCode);
      const isDev = process.env.NODE_ENV === "development";
      return NextResponse.json(
        {
          ok: false,
          error: payload.error ?? "Impossible de mettre à jour le contour.",
          errorCode: payload.errorCode ?? "contour_failed",
          sessionId: parsed.sessionId,
          stage: "contour",
          requestId: routeId,
          ...topologyFieldsFromPayload(payload),
          ...(isDev
            ? {
                userMessage: payload.error ?? "Impossible de mettre à jour le contour.",
                debugMessage:
                  (payload as { debugMessage?: string }).debugMessage ?? payload.error,
              }
            : {}),
        },
        { status },
      );
    }

    apiLog(
      "contour",
      `request ${routeId} response ok rev=${revision ?? "?"} total=${Math.round(performance.now() - t0)}ms`,
      performance.now() - workerEnd,
      performance.now() - t0,
    );
    return NextResponse.json({
      ok: true,
      sessionId: payload.sessionId ?? parsed.sessionId,
      sourceType: payload.sourceType,
      sourcePreviewUrl: payload.sourcePreviewUrl,
      preview: payload.preview,
      warnings: payload.warnings ?? [],
      revision,
      ...topologyFieldsFromPayload(payload),
    });
  } catch (error) {
    if (request.signal.aborted) {
      return NextResponse.json(
        { ok: false, error: "Requête annulée.", errorCode: "aborted" },
        { status: 499 },
      );
    }
    const message = error instanceof Error ? error.message : "Erreur serveur inattendue.";
    apiLog("contour", `response sent (exception: ${message})`, performance.now() - step, performance.now() - t0);
    return NextResponse.json(
      { ok: false, error: message, errorCode: "server_error" },
      { status: 500 },
    );
  }
}

export async function runWorkshopCliRoute(
  request: Request,
  scriptName: string,
  tag: string,
  options: { includeGenerateArgs?: boolean } = {},
): Promise<NextResponse> {
  const t0 = performance.now();
  const routeId = crypto.randomUUID().slice(0, 8);
  let step = t0;
  try {
    apiLog(tag, `request ${routeId} received`, 0, 0);
    const body = (await request.json()) as WorkshopCleanBody;
    step = performance.now();
    apiLog(tag, "body parsed", step - t0, step - t0);

    const parsed = parseWorkshopCleanBody(body);
    if ("error" in parsed) {
      return NextResponse.json(
        { ok: false, error: parsed.error, errorCode: "session_missing" },
        { status: parsed.status },
      );
    }

    const spawnStart = performance.now();
    apiLog(tag, "python spawn start", spawnStart - step, spawnStart - t0);
    const generateArgs = options.includeGenerateArgs
      ? ["--width-mm", String(parsed.widthMm), "--product-type", parsed.productType]
      : [];
    const { code, stdout, stderr, killed } = await runPythonScript(
      workshopScriptPath(scriptName),
      [...parsed.cliArgs, ...generateArgs],
      { signal: request.signal, sessionId: parsed.sessionId },
    );
    const spawnEnd = performance.now();
    apiLog(tag, "python spawn done", spawnEnd - spawnStart, spawnEnd - t0);

    if (stderr.trim()) {
      console.info(`[${tag}] python stderr:\n` + stderr.trim());
    }

    if (killed || request.signal.aborted) {
      apiLog(tag, `request ${routeId} cancelled`, performance.now() - spawnEnd, performance.now() - t0);
      return NextResponse.json(
        { ok: false, error: "Requête annulée.", errorCode: "aborted" },
        { status: 499 },
      );
    }

    const payload = parseCliJsonLine<CliResponse>(stdout);

    if (!payload?.ok) {
      const message =
        payload?.error ?? (stderr.trim() || "Impossible de traiter la session.");
      apiLog(tag, "response sent (error)", performance.now() - spawnEnd, performance.now() - t0);
      const errorCode = payload?.errorCode ?? "workshop_failed";
      return NextResponse.json(
        {
          ok: false,
          error: message,
          errorCode,
          sessionId: parsed.sessionId,
          stage: payload?.stage,
          ...(payload ? topologyFieldsFromPayload(payload) : {}),
        },
        { status: businessErrorStatus(errorCode) },
      );
    }

    apiLog(tag, `request ${routeId} done total=${Math.round(performance.now() - t0)}ms`, performance.now() - spawnEnd, performance.now() - t0);
    return NextResponse.json({
      ok: true,
      sessionId: payload.sessionId ?? parsed.sessionId,
      sourceType: payload.sourceType,
      sourcePreviewUrl: payload.sourcePreviewUrl,
      preview: payload.preview,
      warnings: payload.warnings ?? [],
      ...topologyFieldsFromPayload(payload),
    });
  } catch (error) {
    if (request.signal.aborted) {
      return NextResponse.json(
        { ok: false, error: "Requête annulée.", errorCode: "aborted" },
        { status: 499 },
      );
    }
    const message = error instanceof Error ? error.message : "Erreur serveur inattendue.";
    apiLog(tag, `response sent (exception: ${message})`, performance.now() - step, performance.now() - t0);
    return NextResponse.json(
      { ok: false, error: message, errorCode: "server_error" },
      { status: 500 },
    );
  }
}
