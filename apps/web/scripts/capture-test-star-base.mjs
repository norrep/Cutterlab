/**
 * Capture PNG de référence 3D (photo produit) pour la planche DA.
 * Prérequis : dev server sur :3000
 */
import { chromium } from "playwright";
import { mkdir } from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const OUT = path.resolve(__dirname, "../../../docs/rendering/da-exploration/base-test-star.png");
const URL = process.env.COMPOSITION_BOARD_URL ?? "http://localhost:3000/composition-board";

async function main() {
  await mkdir(path.dirname(OUT), { recursive: true });
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 400, height: 360 } });
  await page.goto(URL, { waitUntil: "networkidle", timeout: 120_000 });
  await page.waitForSelector("[data-composition-tile='A'] canvas", { timeout: 120_000 });
  await page.waitForTimeout(5000);
  const tile = page.locator("[data-composition-tile='A'] > div").first();
  await tile.screenshot({ path: OUT });
  await browser.close();
  console.log(`Base 3D : ${OUT}`);
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
