import { readFileSync } from "node:fs";
import path from "node:path";
import { persistRasterImportSession } from "@/lib/workshop-import-session";
import { mkdir, rm } from "node:fs/promises";
import { tmpdir } from "node:os";

function assert(condition: boolean, message: string): void {
  if (!condition) throw new Error(message);
}

async function testRasterSessionCleaningUsesSnakeCase(): Promise<void> {
  const outputDir = path.join(tmpdir(), `cutterlab-session-${Date.now()}`);
  await mkdir(outputDir, { recursive: true });
  try {
    await persistRasterImportSession({
      outputDir,
      fileName: "motif.png",
      fileBytes: Buffer.from("fake"),
    });
    const session = JSON.parse(
      readFileSync(path.join(outputDir, "session.json"), "utf-8"),
    ) as { cleaning: Record<string, unknown> };
    assert("auto_crop" in session.cleaning, "session.json uses auto_crop");
    assert(!("autoCrop" in session.cleaning), "session.json must not use autoCrop");
    assert("contour_fidelity" in session.cleaning, "session.json uses contour_fidelity");
  } finally {
    await rm(outputDir, { recursive: true, force: true });
  }
}

void testRasterSessionCleaningUsesSnakeCase().then(() => {
  console.info("workshop-raster-session.test.ts OK");
});
