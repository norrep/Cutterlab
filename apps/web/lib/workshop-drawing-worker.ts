import { type ChildProcess, spawn } from "node:child_process";
import path from "node:path";
import type { UserTopologyChoices } from "@/features/import/topology-decision";
import { pythonExecutable, repoRoot } from "@/lib/workshop-python";
import type { CleaningPayload } from "@/lib/workshop-clean-payload";

const DAEMON_SCRIPT = "workshop_drawing_daemon.py";
const READY_TIMEOUT_MS = 60_000;
const IDLE_SHUTDOWN_MS = Number(process.env.WORKSHOP_DRAWING_IDLE_MS ?? 300_000);

export interface ContourWorkerPayload {
  sessionId: string;
  outputDir: string;
  widthMm: number;
  productType: string;
  cleaning: CleaningPayload;
  revision?: number;
  userTopologyChoices?: UserTopologyChoices | null;
}

export interface ContourWorkerResponse {
  ok: boolean;
  sessionId?: string;
  sourceType?: string;
  sourcePreviewUrl?: string;
  preview?: Record<string, unknown>;
  error?: string;
  errorCode?: string;
  warnings?: string[];
  _daemonMs?: number;
  revision?: number;
}

interface PendingById {
  revision: number;
  resolve: (value: ContourWorkerResponse) => void;
  reject: (reason: Error) => void;
}

type DaemonLine = {
  event?: string;
  warmMs?: number;
  pid?: number;
  id?: string;
  ok?: boolean;
  error?: string;
  errorCode?: string;
  revision?: number;
  [key: string]: unknown;
};

interface ContourSlot {
  revision: number;
  payload: ContourWorkerPayload;
  resolve: (value: ContourWorkerResponse) => void;
  reject: (reason: Error) => void;
}

declare global {
  // eslint-disable-next-line no-var
  var __cutterlabDrawingWorker: WorkshopDrawingWorker | undefined;
}

export function useDrawingWorkerForContour(): boolean {
  return process.env.WORKSHOP_CONTOUR_SPAWN !== "1";
}

function daemonScriptPath(): string {
  return path.join(repoRoot(), "scripts", DAEMON_SCRIPT);
}

function workerLog(message: string): void {
  console.info(`[drawing-worker] ${message}`);
}

export class WorkshopDrawingWorker {
  private child: ChildProcess | null = null;
  private readyPromise: Promise<void> | null = null;
  private stdoutBuffer = "";
  private requestCounter = 0;
  private contourInFlight = false;
  private contourSlot: ContourSlot | null = null;
  private pendingById = new Map<string, PendingById>();
  private idleTimer: ReturnType<typeof setTimeout> | null = null;
  private daemonPid: number | null = null;

  getDaemonPid(): number | null {
    return this.daemonPid;
  }

  /** Transporte la revision client — seul le client décide si une réponse est stale. */
  async runContour(
    payload: ContourWorkerPayload,
    signal?: AbortSignal,
    revision?: number,
  ): Promise<ContourWorkerResponse> {
    await this.ensureReady();
    this.touchIdleTimer();

    const rev = revision ?? 0;

    return new Promise<ContourWorkerResponse>((resolve, reject) => {
      const onAbort = () => {
        if (this.contourSlot?.revision === rev) {
          this.contourSlot = null;
        }
        reject(new Error("ABORTED"));
        void this.pumpContour();
      };

      signal?.addEventListener("abort", onAbort, { once: true });

      if (this.contourSlot) {
        const prev = this.contourSlot;
        this.contourSlot = null;
        prev.reject(new Error("SUPERSEDED"));
      }

      this.contourSlot = {
        revision: rev,
        payload: { ...payload, revision: rev },
        resolve: (value) => {
          signal?.removeEventListener("abort", onAbort);
          resolve(value);
        },
        reject: (error) => {
          signal?.removeEventListener("abort", onAbort);
          reject(error);
        },
      };

      workerLog(`contour queued rev=${rev} inFlight=${this.contourInFlight}`);
      void this.pumpContour();
    });
  }

  private async pumpContour(): Promise<void> {
    if (this.contourInFlight || !this.contourSlot) return;

    const job = this.contourSlot;
    this.contourSlot = null;
    this.contourInFlight = true;

    const id = String(++this.requestCounter);
    workerLog(`contour dispatch id=${id} rev=${job.revision} pid=${this.daemonPid ?? "?"}`);

    this.pendingById.set(id, {
      revision: job.revision,
      resolve: (value) => {
        this.contourInFlight = false;
        job.resolve(value);
        void this.pumpContour();
      },
      reject: (error) => {
        this.contourInFlight = false;
        job.reject(error);
        void this.pumpContour();
      },
    });

    this.enqueueWrite(
      JSON.stringify({
        id,
        command: "contour",
        payload: job.payload,
      }) + "\n",
    );
  }

  private touchIdleTimer(): void {
    if (this.idleTimer) clearTimeout(this.idleTimer);
    this.idleTimer = setTimeout(() => {
      this.shutdown("idle");
    }, IDLE_SHUTDOWN_MS);
  }

  private processing = false;
  private writeQueue: string[] = [];

  private enqueueWrite(line: string): void {
    this.writeQueue.push(line);
    void this.flushWriteQueue();
  }

  private async flushWriteQueue(): Promise<void> {
    if (this.processing || !this.child?.stdin?.writable) return;
    this.processing = true;
    try {
      while (this.writeQueue.length > 0 && this.child?.stdin?.writable) {
        const line = this.writeQueue.shift();
        if (!line) continue;
        const ok = this.child.stdin.write(line);
        if (!ok) {
          await new Promise<void>((resolve) => {
            this.child?.stdin?.once("drain", resolve);
          });
        }
      }
    } finally {
      this.processing = false;
      if (this.writeQueue.length > 0) {
        void this.flushWriteQueue();
      }
    }
  }

  private async ensureReady(): Promise<void> {
    if (this.child && this.readyPromise) {
      return this.readyPromise;
    }
    this.readyPromise = this.startDaemon();
    return this.readyPromise;
  }

  private startDaemon(): Promise<void> {
    return new Promise((resolve, reject) => {
      workerLog("starting daemon process");
      const child = spawn(pythonExecutable(), [daemonScriptPath()], {
        cwd: repoRoot(),
        windowsHide: true,
        stdio: ["pipe", "pipe", "pipe"],
        env: { ...process.env, PYTHONUNBUFFERED: "1" },
      });

      this.child = child;
      let settled = false;

      const fail = (error: Error) => {
        if (settled) return;
        settled = true;
        this.readyPromise = null;
        reject(error);
      };

      const readyTimeout = setTimeout(() => {
        fail(new Error("Drawing daemon ready timeout"));
        this.shutdown("ready-timeout");
      }, READY_TIMEOUT_MS);

      child.stdout?.on("data", (chunk: Buffer) => {
        this.onStdout(chunk.toString("utf8"), () => {
          if (settled) return;
          settled = true;
          clearTimeout(readyTimeout);
          this.touchIdleTimer();
          resolve();
        });
      });

      child.stderr?.on("data", (chunk: Buffer) => {
        const text = chunk.toString("utf8").trim();
        if (text) console.info(text);
      });

      child.on("error", (error) => {
        fail(error);
      });

      child.on("close", (code) => {
        this.onChildClosed(code);
        if (!settled) {
          fail(new Error(`Drawing daemon exited before ready (code ${code ?? "?"})`));
        }
      });
    });
  }

  private onStdout(chunk: string, onReady?: () => void): void {
    this.stdoutBuffer += chunk;
    let newlineIndex = this.stdoutBuffer.indexOf("\n");
    while (newlineIndex >= 0) {
      const line = this.stdoutBuffer.slice(0, newlineIndex).trim();
      this.stdoutBuffer = this.stdoutBuffer.slice(newlineIndex + 1);
      if (line) {
        this.handleLine(line, onReady);
      }
      newlineIndex = this.stdoutBuffer.indexOf("\n");
    }
  }

  private handleLine(line: string, onReady?: () => void): void {
    let parsed: DaemonLine;
    try {
      parsed = JSON.parse(line) as DaemonLine;
    } catch {
      console.warn("[drawing-worker] ignored non-JSON stdout:", line.slice(0, 120));
      return;
    }

    if (parsed.event === "ready") {
      this.daemonPid = typeof parsed.pid === "number" ? parsed.pid : null;
      workerLog(`ready warmMs=${parsed.warmMs ?? "?"} pid=${this.daemonPid ?? "?"}`);
      onReady?.();
      return;
    }

    const id = parsed.id;
    if (!id) return;

    const pending = this.pendingById.get(id);
    if (!pending) {
      workerLog(`response ignored (no pending) id=${id} errorCode=${parsed.errorCode ?? "ok"}`);
      if (this.contourInFlight) {
        this.contourInFlight = false;
        void this.pumpContour();
      }
      return;
    }

    this.pendingById.delete(id);
    const duration =
      typeof parsed._daemonMs === "number" ? ` duration=${Math.round(parsed._daemonMs)}ms` : "";
    workerLog(
      `contour response id=${id} rev=${pending.revision}${duration} ok=${parsed.ok !== false} code=${parsed.errorCode ?? "ok"}`,
    );

    if (parsed.errorCode === "superseded") {
      pending.reject(new Error("SUPERSEDED"));
      return;
    }

    pending.resolve(parsed as ContourWorkerResponse);
  }

  private onChildClosed(code: number | null): void {
    workerLog(`daemon closed code=${code ?? "?"}`);
    const error = new Error(`Drawing daemon exited (code ${code ?? "?"})`);
    for (const [, pending] of this.pendingById) {
      pending.reject(error);
    }
    this.pendingById.clear();
    if (this.contourSlot) {
      this.contourSlot.reject(error);
      this.contourSlot = null;
    }
    this.contourInFlight = false;
    this.child = null;
    this.readyPromise = null;
    this.writeQueue = [];
    this.daemonPid = null;
    if (this.idleTimer) {
      clearTimeout(this.idleTimer);
      this.idleTimer = null;
    }
  }

  shutdown(reason: string): void {
    if (!this.child) return;
    workerLog(`shutdown (${reason})`);
    try {
      this.child.stdin?.write("shutdown\n");
    } catch {
      /* ignore */
    }
    try {
      this.child.kill("SIGTERM");
    } catch {
      /* ignore */
    }
    this.onChildClosed(null);
  }
}

function isValidDrawingWorker(value: unknown): value is WorkshopDrawingWorker {
  if (!value || typeof value !== "object") return false;
  const candidate = value as WorkshopDrawingWorker;
  return (
    typeof candidate.runContour === "function" &&
    typeof candidate.getDaemonPid === "function"
  );
}

export function getWorkshopDrawingWorker(): WorkshopDrawingWorker {
  const existing = globalThis.__cutterlabDrawingWorker;
  if (isValidDrawingWorker(existing)) {
    return existing;
  }
  const worker = new WorkshopDrawingWorker();
  globalThis.__cutterlabDrawingWorker = worker;
  return worker;
}
