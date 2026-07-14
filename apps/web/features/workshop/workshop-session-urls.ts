/** URLs preview session Atelier — dérivées du sessionId si absentes du manifest. */

const SOURCE_EXTENSIONS = [".png", ".jpg", ".jpeg", ".webp"] as const;

export function resolveWorkshopSourcePreviewUrl(options: {
  sessionId: string | null;
  sourceType: "svg" | "image" | null;
  sourcePreviewUrl: string | null;
  drawingLabel?: string;
}): string | null {
  if (options.sourcePreviewUrl) return options.sourcePreviewUrl;
  if (options.sourceType !== "image" || !options.sessionId) return null;

  const labelExt = options.drawingLabel?.match(/(\.[a-z0-9]+)$/i)?.[1]?.toLowerCase();
  if (labelExt && SOURCE_EXTENSIONS.some((ext) => ext === labelExt)) {
    return `/preview/sessions/${options.sessionId}/source/original${labelExt}`;
  }

  return `/preview/sessions/${options.sessionId}/source/original.png`;
}
