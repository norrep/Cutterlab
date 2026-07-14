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
