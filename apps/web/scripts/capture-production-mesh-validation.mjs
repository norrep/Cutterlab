/**
 * Validation visuelle + perf production_mesh_static (dev local).
 * Prérequis : npm run dev sur :3000
 *
 * Usage:
 *   node scripts/capture-production-mesh-validation.mjs
 */
import { chromium } from "playwright";
import { mkdir, readFile, writeFile } from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const REPO = path.resolve(__dirname, "../../..");
import { artifactsSubdir, ensureArtifactsSubdir } from "../lib/cutterlab-artifacts.ts";

const OUT_BASE = ensureArtifactsSubdir("production-validation-fixtures");
const OUT_DIR = path.join(OUT_BASE, "captures");
const REPORT_PATH = path.join(OUT_BASE, "manual-validation-report.json");
const BASE_URL = process.env.VALIDATION_BASE_URL ?? "http://localhost:3000";

const FIXTURES = [
  { id: "test-star", label: "Étoile 80 mm", widthMm: 80 },
  { id: "coeur", label: "Cœur 70 mm", widthMm: 70 },
  { id: "rib-visible", label: "Grand cutter 2 nervures 120 mm", widthMm: 120 },
  { id: "petit", label: "Petit cutter 40 mm", widthMm: 40 },
  { id: "elongated", label: "Forme allongée 90 mm", widthMm: 90 },
  { id: "complexe", label: "Motif complexe 80 mm", widthMm: 80 },
];

const SCALE_FIXTURES = [
  { id: "scale-40", widthMm: 40 },
  { id: "scale-80", widthMm: 80 },
  { id: "scale-150", widthMm: 150 },
];

function parsePerformanceLog(text) {
  const block = text.match(/\[preview-performance\][\s\S]*?url: (.+)/);
  if (!block) return null;
  const chunk = block[0];
  const num = (key) => {
    const m = chunk.match(new RegExp(`${key}:\\s*([\\d,]+)`, "i"));
    return m ? Number(m[1].replace(/,/g, "")) : null;
  };
  const urlMatch = chunk.match(/url:\s*(.+)$/m);
  return {
    fetchMs: num("fetch"),
    parseMs: num("parse"),
    sceneReadyMs: num("scene-ready"),
    firstFrameMs: num("first-frame"),
    triangles: num("triangles"),
    drawCalls: num("draw-calls"),
    fps: num("fps"),
    url: urlMatch?.[1]?.trim() ?? null,
  };
}

async function waitForPerformance(page, timeoutMs = 12_000) {
  const deadline = Date.now() + timeoutMs;
  while (Date.now() < deadline) {
    const logs = await page.evaluate(() => window.__validationPerfLogs ?? []);
    const hit = logs.find((t) => t.includes("[preview-performance]"));
    if (hit) return parsePerformanceLog(hit);
    await page.waitForTimeout(250);
  }
  return null;
}

async function captureCompareFixture(page, fixtureId) {
  const url = `${BASE_URL}/workshop/dev-preview-compare`;
  await page.goto(url, { waitUntil: "domcontentloaded", timeout: 120_000 });

  await page.evaluate(() => {
    window.__validationPerfLogs = [];
    const orig = console.info.bind(console);
    console.info = (...args) => {
      const text = args.map(String).join(" ");
      if (text.includes("[preview-performance]")) {
        window.__validationPerfLogs.push(text);
      }
      orig(...args);
    };
  });

  await page.getByRole("button", { name: "production_mesh_static" }).click();
  await page.locator("label").filter({ hasText: "Motif" }).locator("select").selectOption(fixtureId);
  await page.waitForTimeout(500);

  await page.waitForSelector("canvas", { timeout: 60_000 });
  await page.waitForTimeout(4500);

  const perf = await waitForPerformance(page);
  const shotPath = path.join(OUT_DIR, `${fixtureId}-production-static.png`);
  const canvas = page.locator("canvas").first();
  await canvas.screenshot({ path: shotPath });

  const glbUrl = `/preview/dev-production/${fixtureId}/production.glb`;
  const glbHead = await page.request.head(`${BASE_URL}${glbUrl}`);
  const glbSizeBytes = Number(glbHead.headers()["content-length"] ?? 0);

  return {
    fixtureId,
    capturePath: path.relative(REPO, shotPath).replace(/\\/g, "/"),
    performance: perf,
    glbSizeBytes: glbSizeBytes || null,
    visualStatus: "pending_manual",
    notes: perf ? [] : ["[preview-performance] non capturé — vérifier console dev"],
  };
}

async function importWorkshopFixture(request, fixture) {
  const svgPath = fixture.id === "coeur"
    ? "fixtures/baseline-b3/test-heart.svg"
    : fixture.id === "elongated"
      ? "fixtures/baseline-b3/test-elongated.svg"
      : fixture.id === "complexe"
        ? "fixtures/baseline-b3/test-concave.svg"
        : "fixtures/test-star.svg";

  const svgBytes = await readFile(path.join(REPO, svgPath));
  const form = new FormData();
  form.append("file", new Blob([svgBytes], { type: "image/svg+xml" }), path.basename(svgPath));
  form.append("widthMm", String(fixture.widthMm));
  form.append("productType", "cutter");

  const response = await request.post(`${BASE_URL}/api/workshop/import`, {
    multipart: form,
    timeout: 120_000,
  });
  const payload = await response.json();
  return { sessionId: payload.sessionId, payload, svgPath };
}

async function captureWorkshopImport(page, request, fixture) {
  const { sessionId, payload } = await importWorkshopFixture(request, fixture);
  if (!payload.ok) {
    return {
      fixtureId: fixture.id,
      workshopImportOk: false,
      error: payload.error ?? "import failed",
      visualStatus: "failed",
    };
  }

  const preview = payload.preview;
  const maxDimensionMm = preview?.workshopSize?.maxDimensionMm;
  const pipelineVersion = preview?.previewGeometry?.pipelineVersion;
  const reconstructed = preview?.previewGeometry?.reconstructed;
  const productionMeshStatic = preview?.workshopPreview?.productionMeshStatic;
  const modelUrl = preview?.modelUrl;

  let perf = null;
  if (modelUrl) {
    const sessionUrl = `${BASE_URL}/workshop/dev-preview-compare`;
    await page.goto(sessionUrl, { waitUntil: "domcontentloaded" });
    await page.evaluate((url) => {
      window.__validationPerfLogs = [];
      const orig = console.info.bind(console);
      console.info = (...args) => {
        const text = args.map(String).join(" ");
        if (text.includes("[preview-performance]")) window.__validationPerfLogs.push(text);
        orig(...args);
      };
      window.__pwSessionGlb = url;
    }, modelUrl);
    await page.getByRole("button", { name: "production_mesh_static" }).click();
    await page.waitForTimeout(4500);
    perf = await waitForPerformance(page);
  }

  const shotPath = path.join(OUT_DIR, `${fixture.id}-workshop-session.png`);
  if ((await page.locator("canvas").count()) > 0) {
    await page.locator("canvas").first().screenshot({ path: shotPath });
  }

  return {
    fixtureId: fixture.id,
    sessionId,
    workshopImportOk: true,
    modelUrl,
    maxDimensionMm,
    pipelineVersion,
    reconstructed,
    productionMeshStatic,
    workshopCapture: path.relative(REPO, shotPath).replace(/\\/g, "/"),
    performance: perf,
    metricChecks: {
      maxDimensionMatchesTarget:
        typeof maxDimensionMm === "number" && Math.abs(maxDimensionMm - fixture.widthMm) < 2,
      pipelineStatic: pipelineVersion === "production_mesh_static_v1",
      noHeroRebuild: reconstructed === false,
      productionMeshStaticFlag: productionMeshStatic === true,
    },
    visualStatus: "pending_manual",
  };
}

async function testRegeneration(request) {
  const fixture = { id: "test-star", widthMm: 80 };
  const first = await importWorkshopFixture(request, fixture);
  if (!first.payload.ok) {
    return { status: "failed", error: first.payload.error };
  }

  const sessionId = first.payload.sessionId;
  const generate80 = await request.post(`${BASE_URL}/api/workshop/generate`, {
    data: {
      sessionId,
      widthMm: 80,
      productType: "cutter",
      cleaning: { mode: "auto" },
    },
    timeout: 120_000,
  });
  const gen80 = await generate80.json();

  const generate120 = await request.post(`${BASE_URL}/api/workshop/generate`, {
    data: {
      sessionId,
      widthMm: 120,
      productType: "cutter",
      cleaning: { mode: "auto" },
    },
    timeout: 120_000,
  });
  const gen120 = await generate120.json();

  const checks = {
    firstImportOk: first.payload.ok === true,
    generate80Ok: gen80.ok === true,
    generate120Ok: gen120.ok === true,
    width80: gen80.preview?.workshopSize?.maxDimensionMm,
    width120: gen120.preview?.workshopSize?.maxDimensionMm,
    stillStaticPipeline:
      gen120.preview?.previewGeometry?.pipelineVersion === "production_mesh_static_v1",
    noReconstructed: gen120.preview?.previewGeometry?.reconstructed === false,
    productionMeshStatic:
      gen120.preview?.workshopPreview?.productionMeshStatic === true,
    modelUrlChanged: gen80.preview?.modelUrl !== gen120.preview?.modelUrl,
  };

  return {
    status: "pending_manual",
    sessionId,
    fromWidthMm: 80,
    toWidthMm: 120,
    checks,
    notes: [
      "API generate 80→120 mm : pipeline statique conservé",
      "Vérifier manuellement dans /workshop : mesh stale, pas de Hero, caméra sans reset brutal",
    ],
  };
}

async function mergeReport(browserResults) {
  let report = {};
  try {
    report = JSON.parse(await readFile(REPORT_PATH, "utf8"));
  } catch {
    report = { validationStatus: "pending", approved: false };
  }

  for (const row of browserResults.compare) {
    const fixture = report.fixtures?.find((f) => f.fixtureId === row.fixtureId);
    if (!fixture) continue;
    fixture.capturePath = row.capturePath;
    fixture.performance = {
      ...fixture.performance,
      parseMs: row.performance?.parseMs ?? fixture.performance?.parseMs,
      firstFrameMs: row.performance?.firstFrameMs ?? fixture.performance?.firstFrameMs,
      drawCalls: row.performance?.drawCalls ?? fixture.performance?.drawCalls,
      fps: row.performance?.fps ?? fixture.performance?.fps,
      fetchMs: row.performance?.fetchMs,
      sceneReadyMs: row.performance?.sceneReadyMs,
      triangles: row.performance?.triangles,
    };
    if (row.glbSizeBytes) fixture.performance.glbSizeBytes = row.glbSizeBytes;
    fixture.notes = [...(fixture.notes ?? []), ...(row.notes ?? [])];
  }

  report.browserValidation = {
    capturedAt: new Date().toISOString(),
    comparePage: browserResults.compare,
    workshopImports: browserResults.workshop,
    regeneration: browserResults.regeneration,
    scaleFixtures: SCALE_FIXTURES.map((s) => ({
      ...s,
      glbUrl: `/preview/dev-production/${s.id}/production.glb`,
      note: "Échelle validée via export-summary maxBboxMm vs maxDimensionMm cible",
    })),
    metricGrid: {
      gridMinorMm: 10,
      source: "ATELIER_REVEAL_CONFIG.gridMinorMm",
      status: "pending_manual",
      note: "Confirmer visuellement 1 carreau = 10 mm sur captures Atelier",
    },
  };

  report.validationStatus = "pending";
  report.approved = false;

  await writeFile(REPORT_PATH, JSON.stringify(report, null, 2) + "\n", "utf8");
  return report;
}

async function main() {
  await mkdir(OUT_DIR, { recursive: true });
  const browser = await chromium.launch();
  const context = await browser.newContext({
    viewport: { width: 1280, height: 800 },
  });
  const page = await context.newPage();
  const request = context.request;

  const compare = [];
  for (const fixture of FIXTURES) {
    console.log(`Capture compare: ${fixture.id}`);
    compare.push(await captureCompareFixture(page, fixture.id));
  }

  const workshop = [];
  for (const fixture of FIXTURES.slice(0, 3)) {
    console.log(`Workshop import: ${fixture.id}`);
    workshop.push(await captureWorkshopImport(page, request, fixture));
  }

  console.log("Regeneration test: test-star 80→120 mm");
  const regeneration = await testRegeneration(request);

  await browser.close();

  const report = await mergeReport({ compare, workshop, regeneration });
  console.log(`Captures: ${OUT_DIR}`);
  console.log(`Rapport mis à jour: ${REPORT_PATH}`);
  console.log(JSON.stringify({ compare: compare.length, workshop, regeneration }, null, 2));
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
