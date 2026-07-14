/**
 * Capture des 3 modes validation V2 sur fixtures dev-production.
 * Prérequis : npm run dev sur :3000
 *
 * Usage: node apps/web/scripts/capture-v2-validation-modes.mjs
 */
import { chromium } from "playwright";
import { mkdir } from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const REPO = path.resolve(__dirname, "../../..");
import { ensureArtifactsSubdir } from "../lib/cutterlab-artifacts.ts";

const OUT_DIR = path.join(ensureArtifactsSubdir("preview-v2-validation"), "captures");
const BASE_URL = process.env.VALIDATION_BASE_URL ?? "http://localhost:3000";

const FIXTURES = [
  { id: "petit", label: "Étoile 40 mm" },
  { id: "test-star", label: "Étoile 80 mm" },
  { id: "scale-150", label: "Étoile 150 mm" },
  { id: "coeur", label: "Cœur" },
  { id: "elongated", label: "Allongé" },
  { id: "complexe", label: "Concave" },
];

const MODES = [
  { id: "production_static_reference", label: "Référence statique" },
  { id: "functional_band_only", label: "Bande seule" },
  { id: "functional_band_and_reveal", label: "Bande + reveal" },
];

async function captureCompareFixture(page, fixtureId, modeId) {
  const url = `${BASE_URL}/workshop/dev-preview-compare`;
  await page.goto(url, { waitUntil: "domcontentloaded", timeout: 120_000 });
  await page.getByRole("button", { name: "production_mesh_static" }).click();
  await page.locator("label").filter({ hasText: "Motif" }).locator("select").selectOption(fixtureId);
  await page.locator("[data-validation-mode-select]").selectOption(modeId);

  await page.waitForSelector("canvas", { timeout: 60_000 });
  const waitMs = modeId === "functional_band_and_reveal" ? 2500 : 1200;
  await page.waitForTimeout(waitMs);

  const shotPath = path.join(OUT_DIR, `${fixtureId}-${modeId}.png`);
  await page.locator("canvas").first().screenshot({ path: shotPath });
  return path.relative(REPO, shotPath).replace(/\\/g, "/");
}

async function main() {
  await mkdir(OUT_DIR, { recursive: true });
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1280, height: 800 } });
  const results = [];

  for (const fixture of FIXTURES) {
    for (const mode of MODES) {
      console.log(`Capture ${fixture.id} — ${mode.id}`);
      try {
        const capturePath = await captureCompareFixture(page, fixture.id, mode.id);
        results.push({ fixtureId: fixture.id, mode: mode.id, capturePath, ok: true });
      } catch (error) {
        results.push({
          fixtureId: fixture.id,
          mode: mode.id,
          ok: false,
          error: String(error),
        });
      }
    }
  }

  await browser.close();
  console.log(JSON.stringify({ captures: results, outDir: OUT_DIR }, null, 2));
}

main().catch((error) => {
  console.error(error);
  process.exit(1);
});
