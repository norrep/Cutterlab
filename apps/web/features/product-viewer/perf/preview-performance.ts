/**
 * Métriques preview — console dev uniquement.
 * Format : bloc [preview-performance] demandé Phase 1.5.
 */

export interface PreviewPerformanceSnapshot {
  fetchMs: number;
  payloadBytes: number;
  parseMs: number;
  sceneReadyMs: number;
  firstFrameMs: number;
  triangles: number;
  drawCalls: number;
  fps: number;
  url: string;
}

type PreviewPerformanceReporter = {
  markFetchStart: () => void;
  markFetchEnd: (payloadBytes: number) => void;
  markParseEnd: () => void;
  markSceneReady: () => void;
  markFirstFrame: (stats: { triangles: number; drawCalls: number }) => void;
  startFpsSample: (getStats: () => { triangles: number; drawCalls: number }) => void;
};

const reporters = new Map<string, PreviewPerformanceReporter>();

function formatKb(bytes: number): string {
  if (bytes >= 1024 * 1024) return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
  return `${Math.round(bytes / 1024)} KB`;
}

function logSnapshot(snapshot: PreviewPerformanceSnapshot): void {
  if (process.env.NODE_ENV !== "development") return;
  console.info(
    [
      "[preview-performance]",
      `fetch: ${snapshot.fetchMs} ms`,
      `payload: ${formatKb(snapshot.payloadBytes)}`,
      `parse: ${snapshot.parseMs} ms`,
      `scene-ready: ${snapshot.sceneReadyMs} ms`,
      `first-frame: ${snapshot.firstFrameMs} ms`,
      `triangles: ${snapshot.triangles.toLocaleString("fr-FR")}`,
      `draw-calls: ${snapshot.drawCalls}`,
      `fps: ${snapshot.fps}`,
      `url: ${snapshot.url}`,
    ].join("\n"),
  );
}

export function createPreviewPerformanceReporter(url: string): PreviewPerformanceReporter {
  const existing = reporters.get(url);
  if (existing) return existing;

  const t0 = performance.now();
  let fetchStart = t0;
  let fetchEnd = t0;
  let payloadBytes = 0;
  let parseEnd = t0;
  let sceneReady = t0;
  let firstFrame = t0;
  let trianglesAtFirstFrame = 0;
  let drawCallsAtFirstFrame = 0;
  let fpsSampleDone = false;

  const reporter: PreviewPerformanceReporter = {
    markFetchStart() {
      fetchStart = performance.now();
    },
    markFetchEnd(bytes: number) {
      fetchEnd = performance.now();
      payloadBytes = bytes;
    },
    markParseEnd() {
      parseEnd = performance.now();
    },
    markSceneReady() {
      sceneReady = performance.now();
    },
    markFirstFrame(stats) {
      firstFrame = performance.now();
      trianglesAtFirstFrame = stats.triangles;
      drawCallsAtFirstFrame = stats.drawCalls;
    },
    startFpsSample(getStats) {
      if (fpsSampleDone || process.env.NODE_ENV !== "development") return;
      fpsSampleDone = true;
      const sampleStart = performance.now();
      let frames = 0;
      const sampleMs = 3000;

      const tick = () => {
        frames += 1;
        if (performance.now() - sampleStart < sampleMs) {
          requestAnimationFrame(tick);
          return;
        }
        const stats = getStats();
        const fps = Math.round((frames * 1000) / sampleMs);
        logSnapshot({
          fetchMs: Math.round(fetchEnd - fetchStart),
          payloadBytes,
          parseMs: Math.round(parseEnd - fetchEnd),
          sceneReadyMs: Math.round(sceneReady - parseEnd),
          firstFrameMs: Math.round(firstFrame - t0),
          triangles: stats.triangles || trianglesAtFirstFrame,
          drawCalls: stats.drawCalls || drawCallsAtFirstFrame,
          fps,
          url,
        });
      };
      requestAnimationFrame(tick);
    },
  };

  reporters.set(url, reporter);
  return reporter;
}

export async function fetchWithPerformanceTracking(
  url: string,
): Promise<ArrayBuffer> {
  const reporter = createPreviewPerformanceReporter(url);
  reporter.markFetchStart();
  const response = await fetch(url);
  if (!response.ok) {
    throw new Error(`Échec fetch preview : ${response.status} ${url}`);
  }
  const buffer = await response.arrayBuffer();
  reporter.markFetchEnd(buffer.byteLength);
  return buffer;
}
