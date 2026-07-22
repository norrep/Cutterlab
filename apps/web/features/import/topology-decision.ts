/** Contrat topologie Atelier — aligné sur ``core/topology_decision.py`` (transport FE1). */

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

export function isTopologyPendingErrorCode(
  errorCode: string | undefined,
): errorCode is "topology_pending_user_confirmation" {
  return errorCode === "topology_pending_user_confirmation";
}

/** Dérive les choix utilisateur depuis une ``topologyDecision`` — pas de défaut inventé. */
export function choicesFromTopologyDecision(
  topology: TopologyDecision,
): UserTopologyChoices {
  const kept = topology.proposals
    .filter(
      (proposal) =>
        proposal.geometricRole === "outer" ||
        proposal.geometricRole === "separate_component",
    )
    .map((proposal) => proposal.contourId);
  const interiorIntents: Record<string, TopologyProductIntent> = {};
  for (const proposal of topology.proposals) {
    if (proposal.geometricRole === "interior") {
      interiorIntents[proposal.contourId] = "cut";
    }
  }

  let componentMode: TopologyComponentMode =
    topology.proposedComponentMode ?? "multiple_shapes";
  let connectionGroup: string[] | null = null;

  if (
    topology.proposedConnection === "bridge_suggested" &&
    Array.isArray(topology.bridgePairIds) &&
    topology.bridgePairIds.length > 0
  ) {
    componentMode = "single_tool";
    connectionGroup = [...topology.bridgePairIds];
  }

  return {
    componentMode,
    keptComponentIds: componentMode === "multiple_shapes" ? kept : null,
    interiorIntents,
    connectionGroup,
    sourceFingerprint: topology.sourceFingerprint,
  };
}
