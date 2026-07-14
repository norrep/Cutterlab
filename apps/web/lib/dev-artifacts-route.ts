import path from "node:path";

export type ResolveDevArtifactsResult =
  | { ok: true; filePath: string }
  | { ok: false; status: 403 | 404; reason: string };

/** Dev-only gate — production must never serve local artifact files. */
export function isDevArtifactsRouteEnabled(nodeEnv: string | undefined): boolean {
  return nodeEnv === "development";
}

function isUnsafeSegment(segment: string): boolean {
  if (!segment || segment === "." || segment === ".." || segment.includes("\0")) {
    return true;
  }
  if (path.isAbsolute(segment) || /^[a-zA-Z]:[\\/]/.test(segment)) {
    return true;
  }
  if (segment.includes("..") || segment.includes("/") || segment.includes("\\")) {
    return true;
  }
  return false;
}

/**
 * Resolve a request path under CUTTERLAB_ARTIFACTS_DIR.
 * Returns 403 for traversal / absolute segments; caller returns 404 if file missing.
 */
export function resolveDevArtifactsFile(
  segments: string[],
  artifactsDir: string,
): ResolveDevArtifactsResult {
  if (segments.length === 0) {
    return { ok: false, status: 404, reason: "empty path" };
  }

  for (const segment of segments) {
    if (isUnsafeSegment(segment)) {
      return { ok: false, status: 403, reason: `unsafe segment: ${segment}` };
    }
  }

  const base = path.resolve(artifactsDir);
  const filePath = path.resolve(base, ...segments);
  const basePrefix = base.endsWith(path.sep) ? base : `${base}${path.sep}`;

  if (filePath !== base && !filePath.startsWith(basePrefix)) {
    return { ok: false, status: 403, reason: "outside artifacts root" };
  }

  return { ok: true, filePath };
}
