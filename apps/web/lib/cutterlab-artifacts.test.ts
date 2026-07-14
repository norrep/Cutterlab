import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { getArtifactsDir, artifactsSubdir } from "./cutterlab-artifacts";

function assert(condition: boolean, message: string): void {
  if (!condition) throw new Error(message);
}

const here = path.dirname(fileURLToPath(import.meta.url));
const repoRoot = path.resolve(here, "..", "..", "..");

delete process.env.CUTTERLAB_ARTIFACTS_DIR;
const defaultDir = getArtifactsDir();
assert(
  path.resolve(defaultDir) === path.resolve(repoRoot, "tmp"),
  `default artifacts dir should be repo tmp, got ${defaultDir}`,
);

const spaced = path.join(os.tmpdir(), "Cutterlab Artifacts Test");
process.env.CUTTERLAB_ARTIFACTS_DIR = spaced;
assert(
  getArtifactsDir() === path.resolve(spaced),
  "env override should resolve paths with spaces",
);

process.env.CUTTERLAB_ARTIFACTS_DIR = spaced;
assert(
  artifactsSubdir("captures").endsWith(`${path.sep}captures`),
  "artifactsSubdir should append folder name",
);

console.info("cutterlab-artifacts.test.ts OK");
