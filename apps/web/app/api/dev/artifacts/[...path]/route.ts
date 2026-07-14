import fs from "node:fs";
import path from "node:path";
import { type NextRequest, NextResponse } from "next/server";
import { getArtifactsDir } from "@/lib/cutterlab-artifacts";
import {
  isDevArtifactsRouteEnabled,
  resolveDevArtifactsFile,
} from "@/lib/dev-artifacts-route";

const MIME: Record<string, string> = {
  ".glb": "model/gltf-binary",
  ".stl": "model/stl",
  ".json": "application/json",
  ".png": "image/png",
  ".jpg": "image/jpeg",
  ".jpeg": "image/jpeg",
  ".svg": "image/svg+xml",
  ".html": "text/html; charset=utf-8",
  ".md": "text/markdown; charset=utf-8",
};

export async function GET(
  _request: NextRequest,
  context: { params: Promise<{ path: string[] }> },
) {
  if (!isDevArtifactsRouteEnabled(process.env.NODE_ENV)) {
    return new NextResponse("Not found", { status: 404 });
  }

  const segments = (await context.params).path;
  const resolved = resolveDevArtifactsFile(segments, getArtifactsDir());
  if (!resolved.ok) {
    return new NextResponse(resolved.status === 403 ? "Forbidden" : "Not found", {
      status: resolved.status,
    });
  }

  const filePath = resolved.filePath;
  if (!fs.existsSync(filePath) || !fs.statSync(filePath).isFile()) {
    return new NextResponse("Not found", { status: 404 });
  }

  const data = fs.readFileSync(filePath);
  const ext = path.extname(filePath).toLowerCase();
  return new NextResponse(data, {
    headers: { "Content-Type": MIME[ext] ?? "application/octet-stream" },
  });
}
