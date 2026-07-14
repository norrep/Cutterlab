/** Logs temporaires pipeline correction — dev uniquement. */

function timestamp(): string {
  return new Date().toISOString().slice(11, 23);
}

export function cleanupLog(message: string, jobId?: number): void {
  if (process.env.NODE_ENV === "production") return;
  const suffix = jobId != null ? ` id=${jobId}` : "";
  console.info(`[cleanup] ${timestamp()} ${message}${suffix}`);
}
