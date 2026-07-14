import type { PreviewAssetView } from "@/features/product-viewer/types/preview-asset";
import type { CutterlabCompanionView } from "@/features/workshop/cutterlab-companion/cutterlab-companion-types";
import { CUTTERLAB_COMPANION_INTRO_FALLBACK } from "@/features/workshop/cutterlab-companion/cutterlab-companion-types";

type PreviewWithCompanion = PreviewAssetView & {
  companionIntro?: string;
  companionMessages?: string[];
  lowConfidenceNote?: string;
};

export function companionFromPreview(preview: PreviewAssetView | null): CutterlabCompanionView | null {
  if (!preview) return null;
  const manifest = preview as PreviewWithCompanion;
  const messages = manifest.companionMessages?.filter(Boolean) ?? [];
  if (messages.length === 0) return null;
  return {
    intro: manifest.companionIntro ?? CUTTERLAB_COMPANION_INTRO_FALLBACK,
    companionMessages: messages,
    lowConfidenceNote: manifest.lowConfidenceNote ?? null,
  };
}

export function companionMessagesKey(view: CutterlabCompanionView | null): string {
  if (!view) return "empty";
  return [view.intro, ...view.companionMessages, view.lowConfidenceNote ?? ""].join("\u0001");
}
