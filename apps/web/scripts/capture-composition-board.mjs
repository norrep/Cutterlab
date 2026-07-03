/**
 * Capture PNG de la planche composition-board (A–J).
 * Prérequis : `npm run dev` sur le port 3000.
 *
 * Usage (depuis apps/web) :
 *   npx playwright install chromium
 *   node scripts/capture-composition-board.mjs
 */
import { chromium } from "playwright";
import { mkdir } from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const OUT_DIR = path.resolve(__dirname, "../../../docs/rendering/composition-board");
const BASE_URL = process.env.COMPOSITION_BOARD_URL ?? "http://localhost:3000/composition-board";

async function main() {
  await mkdir(OUT_DIR, { recursive: true });

  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1400, height: 2200 } });

  await page.goto(BASE_URL, { waitUntil: "networkidle", timeout: 120_000 });
  await page.waitForSelector("[data-composition-tile='A'] canvas", { timeout: 120_000 });
  await page.waitForTimeout(4000);

  await page.screenshot({
    path: path.join(OUT_DIR, "planche-contact-A-J.png"),
    fullPage: true,
  });

  const ids = "ABCDEFGHIJ".split("");
  for (const id of ids) {
    const tile = page.locator(`[data-composition-tile='${id}'] > div`).first();
    await tile.screenshot({ path: path.join(OUT_DIR, `${id}.png`) });
  }

  await browser.close();
  console.log(`Captures écrites dans ${OUT_DIR}`);
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
