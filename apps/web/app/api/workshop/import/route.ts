import { randomUUID } from "node:crypto";
import { mkdir, rm, writeFile } from "node:fs/promises";
import path from "node:path";
import { NextResponse } from "next/server";
import {
  isRasterImportExtension,
  persistRasterImportSession,
} from "@/lib/workshop-import-session";
import {
  parseCliJsonLine,
  repoRoot,
  runPythonScript,
  sessionOutputDir,
} from "@/lib/workshop-python";

export const runtime = "nodejs";
export const maxDuration = 120;

const MAX_UPLOAD_BYTES = 12 * 1024 * 1024;
const ALLOWED_EXTENSIONS = new Set([".svg", ".png", ".jpg", ".jpeg", ".webp"]);

function workshopImportScript(): string {
  return path.join(repoRoot(), "scripts", "workshop_import_cli.py");
}

interface CliImportResponse {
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
  topologyDecision?: Record<string, unknown>;
  userDecisions?: Record<string, unknown>;
}

function runWorkshopImportCli(args: string[]) {
  return runPythonScript(workshopImportScript(), args);
}

export async function POST(request: Request) {
  let tempInputPath: string | null = null;

  try {
    const formData = await request.formData();
    const file = formData.get("file");
    const widthMmRaw = formData.get("widthMm");
    const productType = String(formData.get("productType") ?? "cutter");
    const widthMm = widthMmRaw ? Number(widthMmRaw) : 80;

    if (!(file instanceof File)) {
      return NextResponse.json(
        { ok: false, error: "Aucun fichier reçu.", errorCode: "file_missing" },
        { status: 400 },
      );
    }

    const extension = path.extname(file.name).toLowerCase();
    if (!ALLOWED_EXTENSIONS.has(extension)) {
      return NextResponse.json(
        {
          ok: false,
          error: "Format non reconnu. Utilisez SVG, PNG ou JPG.",
          errorCode: "format_unknown",
        },
        { status: 400 },
      );
    }

    const fileBuffer = Buffer.from(await file.arrayBuffer());
    if (fileBuffer.length === 0) {
      return NextResponse.json(
        { ok: false, error: "Le fichier est vide ou illisible.", errorCode: "file_empty" },
        { status: 400 },
      );
    }
    if (fileBuffer.length > MAX_UPLOAD_BYTES) {
      return NextResponse.json(
        { ok: false, error: "Fichier trop volumineux.", errorCode: "file_too_large" },
        { status: 413 },
      );
    }

    const sessionId = randomUUID().replace(/-/g, "");
    const outputDir = sessionOutputDir(sessionId);
    await mkdir(outputDir, { recursive: true });

    // Raster — session seule : pas de contour / mesh / GLB avant validation crop.
    if (isRasterImportExtension(extension)) {
      const { sourcePreviewUrl } = await persistRasterImportSession({
        outputDir,
        fileName: file.name,
        fileBytes: fileBuffer,
      });
      return NextResponse.json({
        ok: true,
        sessionId,
        sourceType: "image",
        sourcePreviewUrl,
        warnings: [],
      });
    }

    const tempDir = path.join(repoRoot(), "data", "temp", "workshop-uploads");
    await mkdir(tempDir, { recursive: true });
    tempInputPath = path.join(tempDir, `${sessionId}${extension}`);
    await writeFile(tempInputPath, fileBuffer);

    const cliArgs = [
      "--input",
      tempInputPath,
      "--file-name",
      file.name,
      "--mime",
      file.type || "",
      "--session-id",
      sessionId,
      "--output-dir",
      outputDir,
      "--width-mm",
      String(Number.isFinite(widthMm) ? widthMm : 80),
      "--product-type",
      productType,
    ];

    const { code, stdout, stderr } = await runWorkshopImportCli(cliArgs);

    const payload = parseCliJsonLine<CliImportResponse>(stdout);

    if (!payload?.ok) {
      const message =
        payload?.error ??
        (stderr.trim() || "Analyse impossible — vérifiez le fichier ou réessayez.");
      const errorCode = payload?.errorCode ?? "analyze_failed";
      const isDev = process.env.NODE_ENV === "development";
      if (isDev) {
        console.error("[workshop-import] import failed", {
          errorCode,
          stage: payload?.stage,
          debugMessage: payload?.debugMessage ?? stderr.trim(),
          message,
        });
      }
      const topologyDecision =
        payload?.topologyDecision ??
        (payload?.preview?.topologyDecision as Record<string, unknown> | undefined);
      const userDecisions =
        payload?.userDecisions ??
        (payload?.preview?.userDecisions as Record<string, unknown> | undefined);
      const isPending = errorCode === "topology_pending_user_confirmation";
      return NextResponse.json(
        {
          ok: false,
          error: message,
          errorCode,
          stage: payload?.stage,
          ...(topologyDecision ? { topologyDecision } : {}),
          ...(userDecisions ? { userDecisions } : {}),
          ...(isDev
            ? {
                debugMessage: (payload?.debugMessage ?? stderr.trim()) || undefined,
                userMessage: message,
              }
            : {}),
          sessionId,
        },
        { status: isPending || code === 0 ? 422 : 500 },
      );
    }

    return NextResponse.json({
      ok: true,
      sessionId: payload.sessionId ?? sessionId,
      sourceType: payload.sourceType,
      sourcePreviewUrl: payload.sourcePreviewUrl,
      preview: payload.preview,
      warnings: payload.warnings ?? [],
    });
  } catch (error) {
    const message = error instanceof Error ? error.message : "Erreur serveur inattendue.";
    return NextResponse.json(
      { ok: false, error: message, errorCode: "server_error" },
      { status: 500 },
    );
  } finally {
    if (tempInputPath) {
      await rm(tempInputPath, { force: true }).catch(() => undefined);
    }
  }
}
