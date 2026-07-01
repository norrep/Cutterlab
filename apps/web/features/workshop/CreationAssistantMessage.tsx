import {
  creationAssistantMessage,
  type UseCaseId,
} from "@/features/workshop/workshop-types";

interface CreationAssistantMessageProps {
  useCase: UseCaseId;
}

export function CreationAssistantMessage({ useCase }: CreationAssistantMessageProps) {
  return (
    <div
      data-component="creation-assistant-message"
      data-use-case={useCase}
      className="rounded-card border border-accent-lime/25 bg-accent-lime/10 px-4 py-4 text-sm leading-relaxed text-foreground/75"
      role="status"
    >
      {creationAssistantMessage(useCase)}
    </div>
  );
}
