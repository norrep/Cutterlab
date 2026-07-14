import fs from "node:fs";
import path from "node:path";

/**
 * Local diagnostics / capture output root.
 * Set CUTTERLAB_ARTIFACTS_DIR outside the repo to keep Cursor index lean.
 * Default: <repo>/tmp
 */
export function getArtifactsDir(): string {
  const env = process.env.CUTTERLAB_ARTIFACTS_DIR?.trim();
  if (env) return path.resolve(env);
  return path.join(process.cwd(), "..", "..", "tmp");
}

export function artifactsSubdir(name: string): string {
  return path.join(getArtifactsDir(), name);
}

/** Create ARTIFACTS_DIR / name if missing (for capture scripts). */
export function ensureArtifactsSubdir(name: string): string {
  const dir = artifactsSubdir(name);
  fs.mkdirSync(dir, { recursive: true });
  return dir;
}

/** Dev-only route that serves files from CUTTERLAB_ARTIFACTS_DIR (see app/api/dev/artifacts). */
export function artifactsDevUrl(...parts: string[]): string {
  return `/api/dev/artifacts/${parts.map((p) => p.replace(/^\/+/, "")).join("/")}`;
}
