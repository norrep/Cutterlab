/**
 * Exporte les 12 frames Hero Moment + planche contact.
 * Usage : node scripts/capture-hero-moment-storyboard.mjs
 */
import { chromium } from "playwright";
import { mkdir } from "node:fs/promises";
import path from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const HTML = path.resolve(__dirname, "../../../docs/product/hero-moment/storyboard-12-frames.html");
const OUT_DIR = path.dirname(HTML);
const FRAMES_DIR = path.join(OUT_DIR, "frames");

async function main() {
  await mkdir(FRAMES_DIR, { recursive: true });

  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1320, height: 2200 } });

  await page.goto(pathToFileURL(HTML).href, { waitUntil: "networkidle", timeout: 60_000 });
  await page.waitForTimeout(600);

  await page.screenshot({
    path: path.join(OUT_DIR, "storyboard-planche.png"),
    fullPage: true,
  });

  for (let i = 1; i <= 12; i += 1) {
    const id = String(i).padStart(2, "0");
    const panel = page.locator(`[data-frame="${id}"] .panel`);
    await panel.screenshot({ path: path.join(FRAMES_DIR, `${id}.png`) });
  }

  await browser.close();
  console.log(`Planche : ${path.join(OUT_DIR, "storyboard-planche.png")}`);
  console.log(`Frames  : ${FRAMES_DIR}/01.png … 12.png`);
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
