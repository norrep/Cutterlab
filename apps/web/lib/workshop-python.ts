import { spawn } from "node:child_process";
import { existsSync } from "node:fs";
import path from "node:path";
import { registerSessionJob } from "@/lib/workshop-session-jobs";

export function repoRoot(): string {
  return path.resolve(process.cwd(), "../..");
}

export function pythonExecutable(): string {
  if (process.env.CUTTERLAB_PYTHON) {
    return process.env.CUTTERLAB_PYTHON;
  }
  const venvPython =
    process.platform === "win32"
      ? path.join(repoRoot(), "venv", "Scripts", "python.exe")
      : path.join(repoRoot(), "venv", "bin", "python3");
  if (existsSync(venvPython)) {
    return venvPython;
  }
  return process.platform === "win32" ? "python" : "python3";
}

export function sessionOutputDir(sessionId: string): string {
  return path.join(repoRoot(), "apps", "web", "public", "preview", "sessions", sessionId);
}

export interface RunPythonScriptOptions {
  signal?: AbortSignal;
  sessionId?: string;
}

export function runPythonScript(
  scriptPath: string,
  args: string[],
  options: RunPythonScriptOptions = {},
): Promise<{ code: number; stdout: string; stderr: string; killed: boolean }> {
  return new Promise((resolve, reject) => {
    const child = spawn(pythonExecutable(), [scriptPath, ...args], {
      cwd: repoRoot(),
      windowsHide: true,
      env: {
        ...process.env,
        PYTHONIOENCODING: "utf-8",
        PYTHONUTF8: "1",
        ...(process.env.NODE_ENV === "development"
          ? {
              CUTTERLAB_WORKSHOP_DEBUG: "1",
              CUTTERLAB_PREVIEW_PIPELINE_MODE:
                process.env.CUTTERLAB_PREVIEW_PIPELINE_MODE ?? "production_mesh_static",
            }
          : {}),
      },
    });

    if (options.sessionId) {
      registerSessionJob(options.sessionId, child);
    }

    let stdout = "";
    let stderr = "";
    let killed = false;

    const onAbort = () => {
      killed = true;
      try {
        child.kill("SIGTERM");
      } catch {
        /* ignore */
      }
    };

    options.signal?.addEventListener("abort", onAbort);

    child.stdout.on("data", (chunk: Buffer) => {
      stdout += chunk.toString("utf8");
    });
    child.stderr.on("data", (chunk: Buffer) => {
      stderr += chunk.toString("utf8");
    });
    child.on("error", (error) => {
      options.signal?.removeEventListener("abort", onAbort);
      reject(error);
    });
    child.on("close", (code) => {
      options.signal?.removeEventListener("abort", onAbort);
      resolve({ code: code ?? 1, stdout, stderr, killed });
    });
  });
}

export function parseCliJsonLine<T>(stdout: string): T | null {
  const jsonLine = stdout
    .trim()
    .split("\n")
    .map((line) => line.trim())
    .filter(Boolean)
    .at(-1);

  if (!jsonLine) return null;
  try {
    return JSON.parse(jsonLine) as T;
  } catch {
    return null;
  }
}
