import type { ChildProcess } from "node:child_process";

const activeBySession = new Map<string, ChildProcess>();

export function killSessionJob(sessionId: string): void {
  const child = activeBySession.get(sessionId);
  if (!child || child.killed) {
    activeBySession.delete(sessionId);
    return;
  }
  try {
    child.kill("SIGTERM");
  } catch {
    /* process may already be gone */
  }
  activeBySession.delete(sessionId);
}

export function registerSessionJob(sessionId: string, child: ChildProcess): void {
  killSessionJob(sessionId);
  activeBySession.set(sessionId, child);
  child.once("close", () => {
    if (activeBySession.get(sessionId) === child) {
      activeBySession.delete(sessionId);
    }
  });
}
