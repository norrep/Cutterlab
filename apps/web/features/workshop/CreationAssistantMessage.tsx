import {
  creationAssistantMessage,
  type UseCaseId,
} from "@/features/workshop/workshop-types";
import { SurfaceCard } from "@/components/ui/SurfaceCard";
import { cn } from "@/lib/cn";
import { ds } from "@/lib/ds";

interface CreationAssistantMessageProps {
  useCase: UseCaseId;
}

export function CreationAssistantMessage({ useCase }: CreationAssistantMessageProps) {
  return (
    <SurfaceCard
      data-component="creation-assistant-message"
      data-use-case={useCase}
      variant="accent"
      padding="md"
      className={cn(ds.text.body, "text-foreground/45")}
      role="status"
    >
      <span className="mr-1.5 text-xs text-foreground/30" aria-hidden>
        ✨
      </span>
      {creationAssistantMessage(useCase)}
    </SurfaceCard>
  );
}
