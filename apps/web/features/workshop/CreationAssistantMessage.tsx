import {
  creationAssistantMessage,
  type UseCaseId,
} from "@/features/workshop/workshop-types";
import { cn } from "@/lib/cn";
import { ds } from "@/lib/ds";

interface CreationAssistantMessageProps {
  useCase: UseCaseId;
}

export function CreationAssistantMessage({ useCase }: CreationAssistantMessageProps) {
  return (
    <p
      data-component="creation-assistant-message"
      data-use-case={useCase}
      className={cn(ds.text.caption, "text-foreground/45")}
      role="status"
    >
      {creationAssistantMessage(useCase)}
    </p>
  );
}
