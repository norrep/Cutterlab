/**
 * Capture PNG de la planche Sprint DA (13 concepts).
 * Ouvre le HTML local — pas de serveur requis.
 */
import { chromium } from "playwright";
import { mkdir } from "node:fs/promises";
import path from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const HTML_PATH = path.resolve(__dirname, "../../../docs/rendering/da-exploration/planche-13-concepts.html");
const OUT_DIR = path.dirname(HTML_PATH);

async function main() {
  await mkdir(OUT_DIR, { recursive: true });

  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1320, height: 2400 } });

  await page.goto(pathToFileURL(HTML_PATH).href, { waitUntil: "networkidle", timeout: 60_000 });
  await page.waitForTimeout(800);

  await page.screenshot({
    path: path.join(OUT_DIR, "planche-13-concepts.png"),
    fullPage: true,
  });

  await browser.close();
  console.log(`Planche écrite : ${path.join(OUT_DIR, "planche-13-concepts.png")}`);
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
