/** Logs dev-only du flux Smart Import raster (diagnostic pipeline). */
export function logSmartImportFlow(
  state: string,
  details: Record<string, unknown> = {},
): void {
  if (process.env.NODE_ENV !== "development") return;
  console.info("[smart-import-flow]", {
    state,
    ...details,
  });
}
