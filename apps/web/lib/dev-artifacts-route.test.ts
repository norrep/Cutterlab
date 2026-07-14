import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";
import {
  isDevArtifactsRouteEnabled,
  resolveDevArtifactsFile,
} from "./dev-artifacts-route";

function assert(condition: boolean, message: string): void {
  if (!condition) throw new Error(message);
}

const artifactsRoot = fs.mkdtempSync(path.join(os.tmpdir(), "cutterlab-dev-artifacts-"));
const validFile = path.join(artifactsRoot, "production-validation-fixtures", "test-star", "production.glb");
fs.mkdirSync(path.dirname(validFile), { recursive: true });
fs.writeFileSync(validFile, "glb-smoke", "utf8");

const outsideFile = path.join(os.tmpdir(), "cutterlab-outside-secret.txt");
fs.writeFileSync(outsideFile, "secret", "utf8");

assert(isDevArtifactsRouteEnabled("development"), "development should enable route");
assert(!isDevArtifactsRouteEnabled("production"), "production must disable route");
assert(!isDevArtifactsRouteEnabled("test"), "test env must disable route");
assert(!isDevArtifactsRouteEnabled(undefined), "undefined env must disable route");

const valid = resolveDevArtifactsFile(
  ["production-validation-fixtures", "test-star", "production.glb"],
  artifactsRoot,
);
assert(valid.ok, "valid relative path should resolve");
if (valid.ok) {
  assert(fs.existsSync(valid.filePath), "resolved file should exist on disk");
  assert(
    path.resolve(valid.filePath) === path.resolve(validFile),
    "resolved path should match fixture file",
  );
}

const parentTraversal = resolveDevArtifactsFile(["..", "cutterlab-outside-secret.txt"], artifactsRoot);
assert(!parentTraversal.ok && parentTraversal.status === 403, "parent traversal must be 403");

const embeddedTraversal = resolveDevArtifactsFile(
  ["production-validation-fixtures", "..", "..", "etc", "passwd"],
  artifactsRoot,
);
assert(!embeddedTraversal.ok && embeddedTraversal.status === 403, "embedded .. must be 403");

const absoluteSegment = resolveDevArtifactsFile(["/etc/passwd"], artifactsRoot);
assert(!absoluteSegment.ok && absoluteSegment.status === 403, "absolute-like segment must be 403");

const dotDotSegment = resolveDevArtifactsFile(["foo..bar"], artifactsRoot);
assert(!dotDotSegment.ok && dotDotSegment.status === 403, "segment containing .. must be 403");

const empty = resolveDevArtifactsFile([], artifactsRoot);
assert(!empty.ok && empty.status === 404, "empty path must be 404");

try {
  const routePath = path.join(
    path.dirname(fileURLToPath(import.meta.url)),
    "..",
    "app",
    "api",
    "dev",
    "artifacts",
    "[...path]",
    "route.ts",
  );
  const source = fs.readFileSync(routePath, "utf8");
  assert(source.includes("isDevArtifactsRouteEnabled"), "route must gate on development");
  assert(source.includes("resolveDevArtifactsFile"), "route must use shared resolver");
} catch (error) {
  throw new Error(`route source audit failed: ${String(error)}`);
}

fs.rmSync(artifactsRoot, { recursive: true, force: true });
fs.rmSync(outsideFile, { force: true });

console.info("dev-artifacts-route.test.ts OK");
