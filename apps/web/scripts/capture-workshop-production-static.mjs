/**
 * Capture /workshop après import — grille + renforts production_mesh_static.
 * Prérequis : npm run dev sur :3000
 */
import { chromium } from "playwright";
import { mkdir, readFile } from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { artifactsSubdir } from "../lib/cutterlab-artifacts.ts";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const REPO = path.resolve(__dirname, "../../..");
const OUT = path.join(artifactsSubdir("production-validation-fixtures"), "captures");
const BASE = process.env.VALIDATION_BASE_URL ?? "http://localhost:3000";

async function main() {
  await mkdir(OUT, { recursive: true });
  const browser = await chromium.launch();
  const context = await browser.newContext({ viewport: { width: 1400, height: 900 } });
  const page = await context.newPage();
  const request = context.request;

  const svgBytes = await readFile(path.join(REPO, "fixtures/test-star.svg"));
  const form = new FormData();
  form.append("file", new Blob([svgBytes], { type: "image/svg+xml" }), "test-star.svg");
  form.append("widthMm", "80");
  form.append("productType", "cutter");

  const importRes = await request.post(`${BASE}/api/workshop/import`, {
    multipart: form,
    timeout: 120_000,
  });
  const payload = await importRes.json();
  if (!payload.ok) {
    throw new Error(`Import failed: ${payload.error}`);
  }

  const draft = {
    projectName: "test-star",
    hasDrawing: true,
    drawingLabel: "test-star.svg",
    toolType: "cutter",
    sizeCm: 8,
    aspectRatio: 1,
    materialIntent: "clay",
    analysisReady: true,
    importStatus: "ready",
    importError: null,
    importSessionId: payload.sessionId,
    preview: payload.preview,
    lastValidPreview: payload.preview,
    detectedContourUrl: payload.preview?.detectedContour?.svgUrl ?? null,
    sourceType: "svg",
    sourcePreviewUrl: null,
    cleaning: { mode: "auto", contourFidelity: "inside", manualCrop: null },
    correctionOpen: false,
    manualCropOpen: false,
    previewRevision: 1,
    contourRevision: 0,
    pipelineStatus: "idle",
    pipelineError: null,
    previewStale: false,
    lastAppliedCleaning: null,
  };

  await page.goto(`${BASE}/workshop`, { waitUntil: "domcontentloaded", timeout: 120_000 });
  await page.evaluate((stored) => {
    window.localStorage.setItem("cutterlab-workshop-draft", JSON.stringify(stored));
  }, draft);
  await page.reload({ waitUntil: "domcontentloaded" });
  await page.waitForTimeout(6000);
  await page.waitForSelector("canvas", { timeout: 60_000 });
  await page.waitForTimeout(3000);

  const workshopPath = path.join(OUT, "workshop-production-static-grid-ribs.png");
  await page.locator("canvas").first().screenshot({ path: workshopPath });

  const debugSelect = page.locator("select").filter({ hasText: /Atelier statique/ });
  if ((await debugSelect.count()) > 0) {
    await debugSelect.selectOption("standard_raw");
    await page.waitForTimeout(2000);
    await page.locator("canvas").first().screenshot({
      path: path.join(OUT, "workshop-production-static-standard-raw.png"),
    });
  }

  await browser.close();
  console.log(`Workshop capture: ${workshopPath}`);
  console.log(`Pipeline: ${payload.preview?.previewGeometry?.pipelineVersion}`);
  console.log(`productionMeshStatic: ${payload.preview?.workshopPreview?.productionMeshStatic}`);
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
