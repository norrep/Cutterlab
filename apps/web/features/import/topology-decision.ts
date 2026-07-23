/** Contrat topologie Atelier — aligné sur ``core/topology_decision.py`` (transport FE1). */

/** Fractions 0–1 of source image (naturalWidth × naturalHeight).
 * Origin: top-left. Backend applies on image resized max 2400px (aspect preserved).
 * Submit only after user confirmation; never invent silent crop. */
export interface ManualCropRect {
  x: number;
  y: number;
  width: number;
  height: number;
}

export type TopologyComponentMode = "single_tool" | "multiple_shapes";
export type TopologyProductIntent = "cut" | "ignore" | "mark";
export type TopologyGeometricRole =
  | "outer"
  | "interior"
  | "separate_component"
  | "insignificant_noise";

export interface TopologyContourProposal {
  contourId: string;
  geometricRole: TopologyGeometricRole;
  proposedIntent: TopologyProductIntent;
  proposedActive: boolean;
  confidence: number;
  reasons?: string[];
  ownerComponentId?: string | null;
}

export interface TopologyDecision {
  decision: string;
  confidence: number;
  reasons: string[];
  proposals: TopologyContourProposal[];
  proposedComponentMode: TopologyComponentMode | null;
  proposedConnection: "none" | "bridge_suggested" | "keep_separate";
  needsCrop?: boolean;
  proposedCropRect?: ManualCropRect | null;
  bridgePairIds?: string[] | null;
  diagnostics?: string[];
  needsUserConfirmation: boolean;
  needsComponentsStep?: boolean;
  needsInteriorsStep?: boolean;
  sourceFingerprint: string;
}

export interface UserTopologyChoices {
  componentMode: TopologyComponentMode | null;
  keptComponentIds: string[] | null;
  interiorIntents: Record<string, TopologyProductIntent>;
  connectionGroup: string[] | null;
  sourceFingerprint: string;
}

export type VerifyDrawingStepId = "crop" | "components" | "interiors" | "fabrication" | "validate";

export interface TopologyChoicesValidation {
  ok: boolean;
  reason?: string;
}

export function isTopologyPendingErrorCode(
  errorCode: string | undefined,
): errorCode is "topology_pending_user_confirmation" {
  return errorCode === "topology_pending_user_confirmation";
}

export function isCropConfirmationRequiredErrorCode(
  errorCode: string | undefined,
): errorCode is "crop_confirmation_required" {
  return errorCode === "crop_confirmation_required";
}

/** Recadrage manuel confirmé — ne plus redemander needsCrop. */
export function isManualCropConfirmed(
  cleaning: { useManualCrop?: boolean; manualCrop?: ManualCropRect | null },
): boolean {
  return Boolean(cleaning.useManualCrop && cleaning.manualCrop);
}

export function resolveProposedCropRect(
  topology: Pick<TopologyDecision, "proposedCropRect"> | null | undefined,
  fallback?: ManualCropRect | null,
): ManualCropRect | null {
  if (topology?.proposedCropRect) return { ...topology.proposedCropRect };
  if (fallback) return { ...fallback };
  return null;
}

function componentProposalIds(topology: TopologyDecision): string[] {
  return topology.proposals
    .filter(
      (proposal) =>
        proposal.geometricRole === "outer" ||
        proposal.geometricRole === "separate_component",
    )
    .map((proposal) => proposal.contourId);
}

/** Suggestion affichable uniquement — ne constitue jamais un choix utilisateur. */
export function suggestedBridgePairIds(topology: TopologyDecision): string[] | null {
  if (topology.proposedConnection !== "bridge_suggested") return null;
  if (!Array.isArray(topology.bridgePairIds) || topology.bridgePairIds.length === 0) {
    return null;
  }
  return [...topology.bridgePairIds];
}

/** Étapes conditionnelles du parcours « Vérifiez votre dessin ». */
export function resolveVerifyDrawingSteps(
  topology: Pick<
    TopologyDecision,
    "needsCrop" | "needsComponentsStep" | "needsInteriorsStep" | "needsUserConfirmation"
  >,
  options?: { cropPending?: boolean },
): VerifyDrawingStepId[] {
  const cropPending = options?.cropPending ?? Boolean(topology.needsCrop);
  if (!cropPending && !topology.needsUserConfirmation) return [];
  const steps: VerifyDrawingStepId[] = [];
  if (cropPending) steps.push("crop");
  if (topology.needsComponentsStep) steps.push("components");
  if (topology.needsInteriorsStep) steps.push("interiors");
  if (topology.needsComponentsStep) steps.push("fabrication");
  steps.push("validate");
  return steps;
}

export function shouldOpenVerifyDrawing(
  topology: Pick<TopologyDecision, "needsCrop" | "needsUserConfirmation"> | null | undefined,
  options?: { cropPending?: boolean },
): boolean {
  const cropPending = options?.cropPending ?? Boolean(topology?.needsCrop);
  if (cropPending) return true;
  return Boolean(topology?.needsUserConfirmation);
}

export function hasAppliedUserTopologyChoices(
  choices: UserTopologyChoices | null | undefined,
): boolean {
  if (!choices) return false;
  return Boolean(
    choices.componentMode ||
      Object.keys(choices.interiorIntents ?? {}).length > 0,
  );
}

/** Dérive les choix utilisateur depuis une ``topologyDecision`` — pas de défaut inventé. */
export function choicesFromTopologyDecision(
  topology: TopologyDecision,
): UserTopologyChoices {
  const kept = componentProposalIds(topology);
  const interiorIntents: Record<string, TopologyProductIntent> = {};
  for (const proposal of topology.proposals) {
    if (proposal.geometricRole === "interior") {
      interiorIntents[proposal.contourId] = "cut";
    }
  }

  const componentMode: TopologyComponentMode =
    topology.proposedComponentMode ?? "multiple_shapes";

  return {
    componentMode,
    keptComponentIds: componentMode === "multiple_shapes" ? kept : null,
    interiorIntents,
    connectionGroup: null,
    sourceFingerprint: topology.sourceFingerprint,
  };
}

/** Choix initiaux pour l'UI — intentions proposées par le backend. */
export function initialUserTopologyChoices(
  topology: TopologyDecision,
): UserTopologyChoices {
  const base = choicesFromTopologyDecision(topology);
  const interiorIntents: Record<string, TopologyProductIntent> = {};
  for (const proposal of topology.proposals) {
    if (proposal.geometricRole !== "interior") continue;
    interiorIntents[proposal.contourId] =
      proposal.proposedIntent === "cut" ? "cut" : "ignore";
  }
  return { ...base, interiorIntents };
}

export function validateUserTopologyChoices(
  topology: TopologyDecision,
  choices: UserTopologyChoices,
): TopologyChoicesValidation {
  if (choices.sourceFingerprint !== topology.sourceFingerprint) {
    return { ok: false, reason: "Votre dessin a changé — revérifiez vos choix." };
  }

  const byId = new Map(topology.proposals.map((proposal) => [proposal.contourId, proposal]));
  const outerIds = new Set(
    topology.proposals
      .filter((proposal) => proposal.geometricRole === "outer")
      .map((proposal) => proposal.contourId),
  );
  const separateIds = new Set(
    topology.proposals
      .filter((proposal) => proposal.geometricRole === "separate_component")
      .map((proposal) => proposal.contourId),
  );

  const requireKnown = (ids: string[], label: string): string | null => {
    const missing = ids.filter((id) => !byId.has(id));
    if (missing.length > 0) {
      return `${label} contient une partie inconnue.`;
    }
    return null;
  };

  const rejectDuplicates = (ids: string[], label: string): string | null => {
    if (new Set(ids).size !== ids.length) {
      return `${label} contient des doublons.`;
    }
    return null;
  };

  const kept = choices.keptComponentIds;
  if (kept != null) {
    const dup = rejectDuplicates(kept, "Les parties conservées");
    if (dup) return { ok: false, reason: dup };
    const known = requireKnown(kept, "Les parties conservées");
    if (known) return { ok: false, reason: known };
    for (const id of kept) {
      const role = byId.get(id)?.geometricRole;
      if (role !== "outer" && role !== "separate_component") {
        return { ok: false, reason: "Une partie sélectionnée n'est pas utilisable." };
      }
    }
    if (outerIds.size > 0 && !kept.some((id) => outerIds.has(id))) {
      return { ok: false, reason: "Conservez au moins la forme principale." };
    }
  }

  for (const [contourId, intent] of Object.entries(choices.interiorIntents)) {
    const proposal = byId.get(contourId);
    if (!proposal) {
      return { ok: false, reason: "Une zone intérieure n'est plus valide." };
    }
    if (proposal.geometricRole !== "interior") {
      return { ok: false, reason: "Un choix intérieur ne correspond pas à une zone intérieure." };
    }
    if (intent !== "cut") continue;
    if (proposal.reasons?.includes("topology_interior_owner_ambiguous")) {
      return { ok: false, reason: "Cette zone intérieure ne peut pas être découpée telle quelle." };
    }
    if (
      !proposal.ownerComponentId ||
      proposal.reasons?.includes("topology_interior_owner_missing")
    ) {
      return { ok: false, reason: "Cette zone intérieure n'a pas de forme associée." };
    }
    const owner = byId.get(proposal.ownerComponentId);
    if (
      !owner ||
      (owner.geometricRole !== "outer" && owner.geometricRole !== "separate_component")
    ) {
      return { ok: false, reason: "Une zone intérieure référence une forme manquante." };
    }
    if (kept != null && !kept.includes(proposal.ownerComponentId)) {
      return { ok: false, reason: "Conservez la forme qui porte cette zone intérieure." };
    }
  }

  const conn = choices.connectionGroup;
  if (conn != null) {
    const dup = rejectDuplicates(conn, "La liaison");
    if (dup) return { ok: false, reason: dup };
    const known = requireKnown(conn, "La liaison");
    if (known) return { ok: false, reason: known };
    for (const id of conn) {
      const role = byId.get(id)?.geometricRole;
      if (role !== "outer" && role !== "separate_component") {
        return { ok: false, reason: "La liaison inclut une partie non utilisable." };
      }
    }
  }

  const mode = choices.componentMode;
  if (mode === "multiple_shapes") {
    if (conn && conn.length > 0) {
      return { ok: false, reason: "Plusieurs formes séparées n'utilisent pas de liaison." };
    }
    if (!kept || kept.length === 0) {
      return { ok: false, reason: "Conservez au moins une partie du dessin." };
    }
    return { ok: true };
  }

  if (mode === "single_tool") {
    const keptSeparates =
      kept != null
        ? kept.filter((id) => separateIds.has(id))
        : [...separateIds];
    if (keptSeparates.length > 0) {
      if (!conn || conn.length === 0) {
        return {
          ok: false,
          reason: "Choisissez comment relier les parties pour un seul outil.",
        };
      }
      if (!conn.some((id) => outerIds.has(id))) {
        return { ok: false, reason: "La liaison doit inclure la forme principale." };
      }
      if (!conn.some((id) => separateIds.has(id))) {
        return { ok: false, reason: "La liaison doit inclure au moins une autre partie." };
      }
      const missingFromGroup = keptSeparates.filter((id) => !conn.includes(id));
      if (missingFromGroup.length > 0) {
        return {
          ok: false,
          reason: "Reliez toutes les parties conservées dans un seul outil.",
        };
      }
    }
    return { ok: true };
  }

  if (topology.needsComponentsStep) {
    return { ok: false, reason: "Choisissez comment fabriquer votre outil." };
  }

  return { ok: true };
}

export function confirmBlockReason(
  topology: TopologyDecision,
  choices: UserTopologyChoices,
): string | null {
  const validation = validateUserTopologyChoices(topology, choices);
  return validation.ok ? null : (validation.reason ?? "Choix incomplets.");
}

/** Payload exact pour reprocess — parties non cochées exclues ; empreinte inchangée. */
export function buildUserTopologyChoicesForSubmit(
  topology: TopologyDecision,
  draft: UserTopologyChoices,
): UserTopologyChoices {
  const componentIds = componentProposalIds(topology);
  const keptSet = new Set(draft.keptComponentIds ?? componentIds);
  const mode = draft.componentMode ?? topology.proposedComponentMode ?? "multiple_shapes";

  if (mode === "single_tool") {
    return {
      componentMode: "single_tool",
      keptComponentIds: null,
      interiorIntents: { ...draft.interiorIntents },
      connectionGroup: draft.connectionGroup,
      sourceFingerprint: topology.sourceFingerprint,
    };
  }

  const keptComponentIds = componentIds.filter((id) => keptSet.has(id));
  return {
    componentMode: "multiple_shapes",
    keptComponentIds,
    interiorIntents: { ...draft.interiorIntents },
    connectionGroup: null,
    sourceFingerprint: topology.sourceFingerprint,
  };
}
