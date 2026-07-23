"""DÃ©cision topologique â€” rÃ´le gÃ©omÃ©trique vs intention produit.

SÃ©pare :
- rÃ´le gÃ©omÃ©trique (auto) ;
- intention produit (auto si confiance forte, sinon confirmation) ;
- active (ce qui entre dans motif.svg).

Ne tente pas de tout rÃ©soudre : le score dÃ©cide surtout si l'utilisateur
doit Ãªtre interrogÃ©. Vocabulaire technique rÃ©servÃ© au code / diagnostics.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal

from shapely.geometry import Polygon

from core.contour_fabrication import (
    BRIDGE_GAP_RATIO_MAX,
    PEER_AREA_RATIO_MIN,
    characteristic_size,
    is_usable_interior_hole,
    orphan_in_outer_hole,
    should_auto_bridge,
)
from core.hole_matching import GEOM_ERRORS

GeometricRole = Literal["outer", "interior", "separate_component", "insignificant_noise"]
ProductIntent = Literal["cut", "ignore", "mark"]
TopologyDecisionKind = Literal[
    "auto",
    "confirm_components",
    "confirm_interiors",
    "confirm_both",
]
ComponentMode = Literal["single_tool", "multiple_shapes"]
ProposedConnection = Literal["none", "bridge_suggested", "keep_separate"]

# Seuils de confiance (0â€“1)
AUTO_CONFIDENCE_MIN = 0.82
CONFIRM_CONFIDENCE_MAX = 0.82


@dataclass
class ContourProposal:
    contour_id: str
    geometric_role: GeometricRole
    proposed_intent: ProductIntent
    proposed_active: bool
    confidence: float
    reasons: list[str] = field(default_factory=list)
    # Composant Polygon propriÃ©taire d'un interior (outer ou separate_component).
    # Les raisons ``topology_interior_owner_missing`` /
    # ``topology_interior_owner_ambiguous`` classent le trou en ``ignore``
    # pendant l'observation (assess). Un choix utilisateur ``cut`` incompatible
    # est rejetÃ© par ``TopologyChoicesError`` â€” pas un soft-ignore.
    owner_component_id: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "contourId": self.contour_id,
            "geometricRole": self.geometric_role,
            "proposedIntent": self.proposed_intent,
            "proposedActive": self.proposed_active,
            "confidence": round(self.confidence, 3),
            "reasons": list(self.reasons),
            "ownerComponentId": self.owner_component_id,
        }


@dataclass
class TopologyDecision:
    """RÃ©sultat d'analyse â€” pilote le parcours Â« VÃ©rifiez le dessin dÃ©tectÃ© Â»."""

    decision: TopologyDecisionKind
    confidence: float
    reasons: list[str]
    proposals: list[ContourProposal]
    proposed_component_mode: ComponentMode | None
    proposed_connection: ProposedConnection
    needs_crop: bool = False
    proposed_crop_rect: dict[str, float] | None = None
    bridge_pair_ids: tuple[str, str] | None = None
    diagnostics: list[str] = field(default_factory=list)
    source_fingerprint: str | None = None

    @property
    def needs_user_confirmation(self) -> bool:
        return self.decision != "auto"

    @property
    def needs_components_step(self) -> bool:
        return self.decision in ("confirm_components", "confirm_both")

    @property
    def needs_interiors_step(self) -> bool:
        return self.decision in ("confirm_interiors", "confirm_both")

    def to_dict(self) -> dict[str, Any]:
        return {
            "decision": self.decision,
            "confidence": round(self.confidence, 3),
            "reasons": list(self.reasons),
            "proposals": [p.to_dict() for p in self.proposals],
            "proposedComponentMode": self.proposed_component_mode,
            "proposedConnection": self.proposed_connection,
            "needsCrop": self.needs_crop,
            "proposedCropRect": self.proposed_crop_rect,
            "bridgePairIds": list(self.bridge_pair_ids) if self.bridge_pair_ids else None,
            "diagnostics": list(self.diagnostics),
            "needsUserConfirmation": self.needs_user_confirmation,
            "needsComponentsStep": self.needs_components_step,
            "needsInteriorsStep": self.needs_interiors_step,
            "sourceFingerprint": self.source_fingerprint,
        }


class TopologyChoicesError(ValueError):
    """Payload de choix topologiques invalide ou obsolÃ¨te."""

    def __init__(self, message: str, *, code: str = "topology_choices_invalid") -> None:
        super().__init__(message)
        self.code = code


class TopologyChoicesObsoleteError(TopologyChoicesError):
    def __init__(self, message: str = "Les choix topologiques sont obsolÃ¨tes.") -> None:
        super().__init__(message, code="topology_choices_obsolete")


class TopologyAssessmentError(ValueError):
    """Analyse topologique impossible â€” intÃ©gritÃ© du drawing, pas les choix utilisateur."""

    def __init__(
        self,
        message: str,
        *,
        code: str = "topology_assessment_failed",
    ) -> None:
        super().__init__(message)
        self.code = code


def compute_topology_source_fingerprint(
    polygons: list[Polygon],
    *,
    source_kind: str = "svg",
    manual_crop: dict[str, Any] | None = None,
    invert: bool = False,
) -> str:
    """
    Empreinte dÃ©terministe de la gÃ©omÃ©trie ayant servi Ã  la dÃ©cision.
    IndÃ©pendante de width_mm (changement de taille seul â†’ mÃªme fingerprint).
    """
    import hashlib
    import json

    from shapely.wkt import dumps as wkt_dumps

    parts: list[str] = [
        f"kind={source_kind}",
        f"invert={1 if invert else 0}",
    ]
    if manual_crop:
        crop_norm = {
            key: round(float(manual_crop[key]), 6)
            for key in ("x", "y", "width", "height")
            if key in manual_crop
        }
        parts.append("crop=" + json.dumps(crop_norm, sort_keys=True, separators=(",", ":")))
    else:
        parts.append("crop=none")

    ordered = sorted(
        [p for p in polygons if p is not None and not p.is_empty],
        key=lambda p: (-float(p.area), wkt_dumps(p, rounding_precision=3)),
    )
    for poly in ordered:
        parts.append(wkt_dumps(poly, rounding_precision=3))

    digest = hashlib.sha256("\n".join(parts).encode("utf-8")).hexdigest()
    return digest[:32]


@dataclass
class UserTopologyChoices:
    """Choix persistÃ©s â€” invalidÃ©s par nouvel import / nouveau crop."""

    component_mode: ComponentMode | None = None
    kept_component_ids: list[str] | None = None
    interior_intents: dict[str, ProductIntent] = field(default_factory=dict)
    connection_group: list[str] | None = None
    source_fingerprint: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "componentMode": self.component_mode,
            "keptComponentIds": self.kept_component_ids,
            "interiorIntents": dict(self.interior_intents),
            "connectionGroup": self.connection_group,
            "sourceFingerprint": self.source_fingerprint,
        }

    @classmethod
    def from_dict(
        cls,
        payload: dict[str, Any] | None,
        *,
        topology: TopologyDecision,
        expected_fingerprint: str | None = None,
    ) -> UserTopologyChoices | None:
        """
        FrontiÃ¨re sÃ»re de production : exige ``topology``, fingerprint et
        validation relationnelle. Pour le schÃ©ma seul, utiliser
        ``parse_topology_choices_payload``.
        """
        if topology is None:
            raise TopologyChoicesError(
                "from_dict exige une topology ; utiliser "
                "parse_topology_choices_payload pour le schÃ©ma seul.",
                code="topology_choices_context_required",
            )
        choices = parse_topology_choices_payload(payload)
        if choices is None:
            return None
        _enforce_choices_against_topology(
            choices,
            topology,
            expected_fingerprint=expected_fingerprint,
        )
        return choices


def parse_topology_choices_payload(
    payload: dict[str, Any] | None,
) -> UserTopologyChoices | None:
    """
    Validation de forme / types uniquement â€” **sans** validation relationnelle
    ni fingerprint. Utilisable par les tests de schÃ©ma.
    """
    if payload is None:
        return None
    if not isinstance(payload, dict):
        raise TopologyChoicesError(
            "userTopologyChoices doit Ãªtre un objet.",
            code="topology_choices_invalid",
        )
    allowed_keys = {
        "componentMode",
        "keptComponentIds",
        "interiorIntents",
        "connectionGroup",
        "sourceFingerprint",
    }
    unexpected = set(payload.keys()) - allowed_keys
    if unexpected:
        raise TopologyChoicesError(
            f"Champs inattendus dans userTopologyChoices : {sorted(unexpected)}",
            code="topology_choices_invalid",
        )

    mode_raw = payload.get("componentMode")
    if mode_raw is not None and mode_raw not in ("single_tool", "multiple_shapes"):
        raise TopologyChoicesError(
            "componentMode doit Ãªtre single_tool, multiple_shapes ou null.",
            code="topology_choices_invalid",
        )

    kept_raw = payload.get("keptComponentIds")
    if kept_raw is not None:
        if not isinstance(kept_raw, list) or any(not isinstance(x, str) for x in kept_raw):
            raise TopologyChoicesError(
                "keptComponentIds doit Ãªtre une liste de chaÃ®nes ou null.",
                code="topology_choices_invalid",
            )
        if len(kept_raw) != len(set(kept_raw)):
            raise TopologyChoicesError(
                "keptComponentIds contient des doublons.",
                code="topology_choices_invalid",
            )

    intents_raw = payload.get("interiorIntents")
    if intents_raw is None:
        intents: dict[str, ProductIntent] = {}
    else:
        if not isinstance(intents_raw, dict):
            raise TopologyChoicesError(
                "interiorIntents doit Ãªtre un objet.",
                code="topology_choices_invalid",
            )
        intents = {}
        for key, value in intents_raw.items():
            if not isinstance(key, str):
                raise TopologyChoicesError(
                    "Les clÃ©s interiorIntents doivent Ãªtre des chaÃ®nes.",
                    code="topology_choices_invalid",
                )
            if value == "mark":
                raise TopologyChoicesError(
                    "L'intention mark n'est pas disponible pour l'emporte-piÃ¨ce.",
                    code="topology_choices_invalid",
                )
            if value not in ("cut", "ignore"):
                raise TopologyChoicesError(
                    "interiorIntents n'accepte que cut ou ignore.",
                    code="topology_choices_invalid",
                )
            intents[key] = value  # type: ignore[assignment]

    conn_raw = payload.get("connectionGroup")
    if conn_raw is not None:
        if not isinstance(conn_raw, list) or any(not isinstance(x, str) for x in conn_raw):
            raise TopologyChoicesError(
                "connectionGroup doit Ãªtre une liste de chaÃ®nes ou null.",
                code="topology_choices_invalid",
            )
        if len(conn_raw) != len(set(conn_raw)):
            raise TopologyChoicesError(
                "connectionGroup contient des doublons.",
                code="topology_choices_invalid",
            )

    fp_raw = payload.get("sourceFingerprint")
    if fp_raw is not None:
        if not isinstance(fp_raw, str) or not fp_raw.strip():
            raise TopologyChoicesError(
                "sourceFingerprint doit Ãªtre une chaÃ®ne non vide ou null.",
                code="topology_choices_invalid",
            )
        fp_raw = fp_raw.strip()

    return UserTopologyChoices(
        component_mode=mode_raw,  # type: ignore[arg-type]
        kept_component_ids=list(kept_raw) if kept_raw is not None else None,
        interior_intents=intents,
        connection_group=list(conn_raw) if conn_raw is not None else None,
        source_fingerprint=fp_raw,
    )


def _enforce_choices_against_topology(
    choices: UserTopologyChoices,
    topology: TopologyDecision,
    *,
    expected_fingerprint: str | None = None,
) -> None:
    """Fingerprint + validation relationnelle â€” partagÃ© par from_dict et resolve."""
    expected = expected_fingerprint
    if expected is None:
        expected = topology.source_fingerprint
    if choices.source_fingerprint and expected and choices.source_fingerprint != expected:
        raise TopologyChoicesObsoleteError()
    if expected and choices.source_fingerprint is None:
        raise TopologyChoicesObsoleteError(
            "Fingerprint manquant pour rÃ©appliquer les choix topologiques."
        )
    _validate_choices_against_topology(choices, topology)


def _validate_choices_against_topology(
    choices: UserTopologyChoices,
    topology: TopologyDecision,
) -> None:
    by_id = {p.contour_id: p for p in topology.proposals}
    known = set(by_id)
    outer_ids = {
        p.contour_id for p in topology.proposals if p.geometric_role == "outer"
    }
    separate_ids = {
        p.contour_id
        for p in topology.proposals
        if p.geometric_role == "separate_component"
    }

    def _require_known(ids: list[str], label: str) -> None:
        missing = [i for i in ids if i not in known]
        if missing:
            raise TopologyChoicesError(
                f"{label} rÃ©fÃ©rence des contours inconnus : {missing}",
                code="topology_choices_invalid",
            )

    def _reject_duplicates(ids: list[str], label: str) -> None:
        if len(ids) != len(set(ids)):
            raise TopologyChoicesError(
                f"{label} contient des doublons.",
                code="topology_choices_invalid",
            )

    kept = choices.kept_component_ids
    if kept is not None:
        _reject_duplicates(kept, "keptComponentIds")
        _require_known(kept, "keptComponentIds")
        for cid in kept:
            role = by_id[cid].geometric_role
            if role not in ("outer", "separate_component"):
                raise TopologyChoicesError(
                    f"keptComponentIds ne peut pas inclure {cid} (rÃ´le {role}).",
                    code="topology_choices_invalid",
                )
        if outer_ids and not any(cid in outer_ids for cid in kept):
            raise TopologyChoicesError(
                "keptComponentIds doit inclure le contour outer.",
                code="topology_choices_invalid",
            )

    for cid, intent in choices.interior_intents.items():
        if cid not in known:
            raise TopologyChoicesError(
                f"interiorIntents rÃ©fÃ©rence un contour inconnu : {cid}",
                code="topology_choices_invalid",
            )
        prop = by_id[cid]
        if prop.geometric_role != "interior":
            raise TopologyChoicesError(
                f"interiorIntents appliquÃ© Ã  un non-intÃ©rieur : {cid}",
                code="topology_choices_invalid",
            )
        # IntÃ©rieur non citÃ© ailleurs â†’ ignore (choix partiel). Ici seul cut
        # exige un propriÃ©taire exploitable.
        if intent != "cut":
            continue
        if "topology_interior_owner_ambiguous" in prop.reasons:
            raise TopologyChoicesError(
                f"interiorIntents cut refuse le trou {cid} : propriÃ©taire ambigu.",
                code="topology_interior_owner_ambiguous",
            )
        if (
            prop.owner_component_id is None
            or "topology_interior_owner_missing" in prop.reasons
        ):
            raise TopologyChoicesError(
                f"interiorIntents cut refuse le trou {cid} : propriÃ©taire manquant.",
                code="topology_interior_owner_missing",
            )
        owner = by_id.get(prop.owner_component_id)
        if owner is None or owner.geometric_role not in (
            "outer",
            "separate_component",
        ):
            raise TopologyChoicesError(
                f"interiorIntents cut : propriÃ©taire {prop.owner_component_id!r} "
                f"inconnu ou non composant pour le trou {cid}.",
                code="topology_interior_owner_unknown",
            )
        if kept is not None and prop.owner_component_id not in kept:
            raise TopologyChoicesError(
                f"interiorIntents cut : propriÃ©taire {prop.owner_component_id!r} "
                f"du trou {cid} absent de keptComponentIds.",
                code="topology_interior_owner_not_kept",
            )

    conn = choices.connection_group
    if conn is not None:
        _reject_duplicates(conn, "connectionGroup")
        _require_known(conn, "connectionGroup")
        for cid in conn:
            role = by_id[cid].geometric_role
            if role not in ("outer", "separate_component"):
                raise TopologyChoicesError(
                    f"connectionGroup ne peut pas inclure {cid} (rÃ´le {role}).",
                    code="topology_choices_invalid",
                )

    mode = choices.component_mode

    if mode == "multiple_shapes":
        if conn:
            raise TopologyChoicesError(
                "multiple_shapes refuse un connectionGroup (aucun pont).",
                code="topology_choices_invalid",
            )
        return

    if mode == "single_tool":
        if kept is not None:
            kept_separates = [cid for cid in kept if cid in separate_ids]
        else:
            kept_separates = sorted(separate_ids)

        if kept_separates:
            if not conn:
                raise TopologyChoicesError(
                    "single_tool exige un connectionGroup non vide "
                    "lorsqu'un composant sÃ©parÃ© est conservÃ©.",
                    code="topology_choices_invalid",
                )
            if not any(cid in outer_ids for cid in conn):
                raise TopologyChoicesError(
                    "connectionGroup doit contenir le contour outer.",
                    code="topology_choices_invalid",
                )
            if not any(cid in separate_ids for cid in conn):
                raise TopologyChoicesError(
                    "connectionGroup doit contenir au moins un separate_component.",
                    code="topology_choices_invalid",
                )
            missing_from_group = [cid for cid in kept_separates if cid not in conn]
            if missing_from_group:
                raise TopologyChoicesError(
                    "single_tool : composants conservÃ©s absents du connectionGroup "
                    f"(plusieurs groupes non supportÃ©s) : {missing_from_group}",
                    code="topology_choices_invalid",
                )
            if kept is not None:
                extra_sep = [
                    cid for cid in conn if cid in separate_ids and cid not in kept
                ]
                if extra_sep:
                    raise TopologyChoicesError(
                        "connectionGroup rÃ©fÃ©rence des composants non conservÃ©s : "
                        f"{extra_sep}",
                        code="topology_choices_invalid",
                    )
        elif conn:
            if any(cid in separate_ids for cid in conn):
                raise TopologyChoicesError(
                    "connectionGroup contient des separate_component non conservÃ©s.",
                    code="topology_choices_invalid",
                )
        return

    if mode is None and topology.needs_components_step and conn:
        raise TopologyChoicesError(
            "connectionGroup sans componentMode : confirmation composants requise.",
            code="topology_choices_invalid",
        )


def _role_from_record(record: Any) -> GeometricRole:
    kind = (record.metadata or {}).get("kind")
    if kind == "interior" or record.role == "secondary" and kind == "interior":
        return "interior"
    if record.role == "outer":
        return "outer"
    if record.role == "orphan":
        return "separate_component"
    if record.role == "secondary":
        return "interior"
    return "insignificant_noise"


def _assign_interior_owners(drawing: Any, proposals: list[ContourProposal]) -> None:
    """
    Pour chaque interior : propriÃ©taire = plus petit composant (outer /
    separate_component) qui contient gÃ©omÃ©triquement le trou.

    Raisons ``topology_interior_owner_*`` â†’ proposition ``ignore`` (observation).
    Un ``cut`` utilisateur sur un tel trou est rejetÃ© plus tard par
    ``TopologyChoicesError`` (validation relationnelle), pas soft-appliquÃ©.
    """
    by_id = {rec.id: rec for rec in drawing.contours}
    components: list[tuple[str, Polygon]] = []
    for prop in proposals:
        if prop.geometric_role not in ("outer", "separate_component"):
            continue
        rec = by_id.get(prop.contour_id)
        if rec is None or rec.geometry is None or rec.geometry.is_empty:
            continue
        shell = Polygon(rec.geometry.exterior.coords)
        if shell.is_empty:
            continue
        components.append((prop.contour_id, shell))

    for prop in proposals:
        if prop.geometric_role != "interior":
            continue
        rec = by_id.get(prop.contour_id)
        if rec is None or rec.geometry is None or rec.geometry.is_empty:
            prop.owner_component_id = None
            prop.reasons.append("topology_interior_owner_missing")
            prop.proposed_intent = "ignore"
            prop.proposed_active = False
            continue

        hole = rec.geometry
        containing: list[tuple[str, float]] = []
        geos_failed = False
        for cid, shell in components:
            try:
                pt = hole.representative_point()
                if shell.contains(pt) or hole.within(shell):
                    containing.append((cid, float(shell.area)))
            except GEOM_ERRORS:
                geos_failed = True
                break

        if geos_failed:
            prop.owner_component_id = None
            prop.reasons.append("topology_interior_owner_ambiguous")
            prop.proposed_intent = "ignore"
            prop.proposed_active = False
            prop.confidence = min(prop.confidence, 0.25)
            continue

        if not containing:
            prop.owner_component_id = None
            prop.reasons.append("topology_interior_owner_missing")
            prop.proposed_intent = "ignore"
            prop.proposed_active = False
            prop.confidence = min(prop.confidence, 0.3)
            continue

        containing.sort(key=lambda item: item[1])
        # Ã‰galitÃ© d'aire entre deux candidats â†’ ambigu
        if len(containing) >= 2 and abs(containing[0][1] - containing[1][1]) < 1e-9:
            prop.owner_component_id = None
            prop.reasons.append("topology_interior_owner_ambiguous")
            prop.proposed_intent = "ignore"
            prop.proposed_active = False
            prop.confidence = min(prop.confidence, 0.25)
            continue

        prop.owner_component_id = containing[0][0]


def assess_topology_decision(drawing: Any) -> TopologyDecision:
    """
    Analyse un DrawingContours classifiÃ© (avant ou aprÃ¨s select produit).

    Ne relie pas automatiquement : propose bridge_suggested seulement si
    l'heuristique tÃªte/corps est compatible, et exige confirmation.
    """
    reasons: list[str] = []
    diagnostics: list[str] = []
    proposals: list[ContourProposal] = []

    try:
        outer = drawing.outer()
    except KeyError as exc:
        raise TopologyAssessmentError(
            "Contour outer introuvable pour l'analyse topologique.",
            code="topology_outer_missing",
        ) from exc

    outer_shell = Polygon(outer.geometry.exterior.coords)
    outer_area = max(float(outer_shell.area), 1e-9)
    significant_separates: list[Any] = []
    ambiguous_interiors: list[Any] = []
    clear_letter_interiors: list[Any] = []
    noise: list[Any] = []
    noise_ids: set[str] = set()

    for record in drawing.contours:
        meta = record.metadata or {}
        kind = meta.get("kind")
        geom: Polygon = record.geometry
        if record.role == "outer":
            proposals.append(
                ContourProposal(
                    contour_id=record.id,
                    geometric_role="outer",
                    proposed_intent="cut",
                    proposed_active=True,
                    confidence=0.95,
                    reasons=["primary_silhouette"],
                )
            )
            continue

        if kind == "interior" or (
            record.role == "secondary" and kind == "interior"
        ):
            # Un trou structurellement embarquÃ© sur un composant peer dÃ©jÃ 
            # jugÃ© insignifiant (bruit de rasterisation) est lui-mÃªme du
            # bruit : ne pas lui chercher un propriÃ©taire gÃ©omÃ©trique de
            # repli (ce qui le rattacherait par erreur Ã  l'outer, cf. Lot A
            # test_terrain_abc_*).
            record_parent_id = getattr(record, "parent_id", None)
            if record_parent_id is not None and record_parent_id in noise_ids:
                noise.append(record)
                noise_ids.add(record.id)
                proposals.append(
                    ContourProposal(
                        contour_id=record.id,
                        geometric_role="insignificant_noise",
                        proposed_intent="ignore",
                        proposed_active=False,
                        confidence=0.9,
                        reasons=["parent_component_noise"],
                    )
                )
                continue

            usable = is_usable_interior_hole(geom, outer_shell)
            ratio = float(geom.area) / outer_area
            letter_like = usable and 0.015 <= ratio <= 0.40
            if letter_like:
                clear_letter_interiors.append(record)
                proposals.append(
                    ContourProposal(
                        contour_id=record.id,
                        geometric_role="interior",
                        proposed_intent="cut",
                        proposed_active=True,
                        confidence=0.78,
                        reasons=["usable_counter_shape"],
                    )
                )
            elif usable:
                ambiguous_interiors.append(record)
                proposals.append(
                    ContourProposal(
                        contour_id=record.id,
                        geometric_role="interior",
                        proposed_intent="ignore",
                        proposed_active=False,
                        confidence=0.45,
                        reasons=["interior_ambiguous"],
                    )
                )
            else:
                noise.append(record)
                noise_ids.add(record.id)
                proposals.append(
                    ContourProposal(
                        contour_id=record.id,
                        geometric_role="insignificant_noise",
                        proposed_intent="ignore",
                        proposed_active=False,
                        confidence=0.9,
                        reasons=["interior_below_fabricable"],
                    )
                )
            continue

        ratio = float(geom.area) / outer_area
        if ratio < PEER_AREA_RATIO_MIN:
            noise.append(record)
            noise_ids.add(record.id)
            proposals.append(
                ContourProposal(
                    contour_id=record.id,
                    geometric_role="insignificant_noise",
                    proposed_intent="ignore",
                    proposed_active=False,
                    confidence=0.88,
                    reasons=["small_relative_area"],
                )
            )
            continue

        if orphan_in_outer_hole(geom, outer.geometry):
            noise.append(record)
            noise_ids.add(record.id)
            proposals.append(
                ContourProposal(
                    contour_id=record.id,
                    geometric_role="insignificant_noise",
                    proposed_intent="ignore",
                    proposed_active=False,
                    confidence=0.85,
                    reasons=["redundant_with_counter"],
                )
            )
            continue

        significant_separates.append(record)
        proposals.append(
            ContourProposal(
                contour_id=record.id,
                geometric_role="separate_component",
                proposed_intent="cut",
                proposed_active=True,
                confidence=0.55,
                reasons=["significant_separate_component"],
            )
        )

    _assign_interior_owners(drawing, proposals)

    n_sep = len(significant_separates)
    n_amb_int = len(ambiguous_interiors)
    n_clear_int = len(clear_letter_interiors)

    proposed_connection: ProposedConnection = "none"
    proposed_mode: ComponentMode | None = None
    bridge_pair: tuple[str, str] | None = None
    confidence = 0.92

    confirm_components = False
    if n_sep == 0 and n_amb_int == 0:
        reasons.append("single_component_clear")
        proposed_mode = None
    elif n_sep == 1:
        other = significant_separates[0]
        can_bridge = should_auto_bridge(
            outer.geometry,
            other.geometry,
            significant_count=2,
            others=[],
        )
        gap = float(outer.geometry.distance(other.geometry))
        scale = min(
            characteristic_size(outer.geometry),
            characteristic_size(other.geometry),
        )
        linkable = can_bridge or gap <= scale * BRIDGE_GAP_RATIO_MAX * 1.75
        confirm_components = True
        bridge_pair = (outer.id, other.id)
        if linkable:
            proposed_mode = "single_tool"
            proposed_connection = "bridge_suggested"
            confidence = min(confidence, 0.62 if can_bridge else 0.55)
            reasons.append(
                "possible_head_body_link" if can_bridge else "two_parts_linkable"
            )
            diagnostics.append(
                "Liaison suggÃ©rÃ©e entre deux parties (confirmation requise)."
            )
        else:
            proposed_mode = "multiple_shapes"
            proposed_connection = "keep_separate"
            bridge_pair = None
            confidence = min(confidence, 0.58)
            reasons.append("two_independent_objects")
    elif n_sep >= 2:
        confirm_components = True
        proposed_mode = "multiple_shapes"
        proposed_connection = "keep_separate"
        confidence = min(confidence, 0.55)
        reasons.append("multiple_separate_components")
        diagnostics.append(
            f"{n_sep} parties distinctes â€” proposer plusieurs formes."
        )

    confirm_interiors = False
    if n_amb_int > 0:
        confirm_interiors = True
        confidence = min(confidence, 0.5)
        reasons.append("ambiguous_interiors")
    elif n_clear_int > 0 and n_sep == 0 and not confirm_components:
        reasons.append("clear_letter_counters_auto")
        confidence = min(confidence, 0.8)
    elif n_clear_int > 0 and confirm_components:
        confirm_interiors = True
        confidence = min(confidence, 0.6)
        reasons.append("letter_counters_with_multipart")

    if confirm_components and confirm_interiors:
        decision: TopologyDecisionKind = "confirm_both"
    elif confirm_components:
        decision = "confirm_components"
    elif confirm_interiors:
        decision = "confirm_interiors"
    else:
        decision = "auto"
        if confidence < AUTO_CONFIDENCE_MIN:
            confidence = AUTO_CONFIDENCE_MIN

    if decision == "auto":
        reasons.append("auto_without_question")

    return TopologyDecision(
        decision=decision,
        confidence=float(confidence),
        reasons=reasons,
        proposals=proposals,
        proposed_component_mode=proposed_mode,
        proposed_connection=proposed_connection,
        bridge_pair_ids=bridge_pair,
        diagnostics=diagnostics,
    )


def resolve_fabrication_state(
    drawing: Any,
    topology: TopologyDecision,
    choices: UserTopologyChoices | None,
    *,
    product_type: str = "cutter",
) -> list[str]:
    """
    Orchestration unique : rÃ´les + intents + active pour la fabrication.

    - auto : applique les propositions.
    - confirm sans choix : pending / ignore selon le rÃ´le (pas de pont silencieux).
    - choix partiel : n'applique que les champs explicitement fournis
      (pas les autres propositions).

    Toute instance ``UserTopologyChoices`` est re-validÃ©e (fingerprint +
    relations) â€” impossible de contourner ``from_dict``.
    """
    diag: list[str] = []
    proposal_by_id = {p.contour_id: p for p in topology.proposals}
    drawing.product_type = product_type

    if choices is not None:
        _enforce_choices_against_topology(choices, topology)

    if product_type != "cutter":
        for record in drawing.contours:
            if product_type == "stamp":
                record.active = record.role in ("outer", "secondary")
            else:
                record.active = record.role == "outer"
        diag.append(f"product_policy={product_type}")
        return diag

    mode: ComponentMode | None = None
    if choices and choices.component_mode:
        mode = choices.component_mode
    elif choices is None and topology.decision == "auto":
        mode = topology.proposed_component_mode

    if mode:
        drawing.diagnostics.append(f"component_mode={mode}")
        diag.append(f"component_mode={mode}")

    kept = None
    if choices and choices.kept_component_ids is not None:
        kept = set(choices.kept_component_ids)

    # Pas de soft-fill depuis bridge_pair_ids : connectionGroup doit Ãªtre explicite.
    connection = None
    if choices and choices.connection_group is not None:
        connection = set(choices.connection_group)

    for record in drawing.contours:
        prop = proposal_by_id.get(record.id)
        role = prop.geometric_role if prop else _role_from_record(record)
        record.metadata["geometricRole"] = role
        # Write-or-clear : un ownerComponentId pÃ©rimÃ© (ex. rÃ´le rÃ©Ã©valuÃ©
        # ambigu/manquant sur ce passage) ne doit jamais persister depuis un
        # Ã©tat antÃ©rieur â€” pas d'Ã©criture partielle.
        if prop and prop.owner_component_id is not None:
            record.metadata["ownerComponentId"] = prop.owner_component_id
        else:
            record.metadata.pop("ownerComponentId", None)

        if role == "interior":
            if choices is not None and record.id in choices.interior_intents:
                intent = choices.interior_intents[record.id]
            elif choices is not None and topology.needs_interiors_step:
                intent = "ignore"
            elif choices is None and topology.needs_interiors_step:
                intent = "ignore"
            elif prop and (
                topology.decision == "auto"
                or "usable_counter_shape" in prop.reasons
                or not topology.needs_interiors_step
            ):
                intent = prop.proposed_intent
            elif prop:
                intent = prop.proposed_intent
            else:
                intent = "ignore"
            if prop and (
                "topology_interior_owner_missing" in prop.reasons
                or "topology_interior_owner_ambiguous" in prop.reasons
            ):
                intent = "ignore"
            record.intent = intent if intent in ("cut", "ignore", "mark") else "ignore"
            record.active = record.intent == "cut"
            record.metadata["fab_role"] = (
                "interior_usable" if record.active else "interior_ignored"
            )
            continue

        if role == "insignificant_noise":
            record.intent = "ignore"
            record.active = False
            record.metadata["fab_role"] = "orphan_ignored_small"
            continue

        if role == "outer":
            record.intent = "cut"
            record.active = True
            record.metadata["fab_role"] = "outer"
            continue

        if kept is not None and record.id not in kept:
            record.intent = "ignore"
            record.active = False
            record.metadata["fab_role"] = "component_ignored_by_user"
            continue

        record.intent = "cut"
        if mode == "multiple_shapes":
            record.active = True
            record.metadata["fab_role"] = "peer_silhouette"
        elif mode == "single_tool" and connection and record.id in connection:
            record.active = False
            record.metadata["fab_role"] = "bridge_candidate"
            record.metadata["connectionGroup"] = sorted(connection)
        elif mode == "single_tool":
            record.active = False
            record.metadata["fab_role"] = "pending_user_choice"
            diag.append(f"single_tool_orphan_component={record.id}")
        elif topology.needs_components_step and choices is None:
            record.active = False
            record.metadata["fab_role"] = "pending_user_choice"
        elif choices is not None and topology.needs_components_step and mode is None:
            record.active = False
            record.metadata["fab_role"] = "pending_user_choice"
        else:
            record.active = bool(prop.proposed_active) if prop else False
            record.metadata["fab_role"] = (
                "peer_silhouette" if record.active else "pending_user_choice"
            )

    if choices:
        # Remplir user_decisions uniquement aprÃ¨s validation complÃ¨te (ci-dessus).
        drawing.user_decisions = choices.to_dict()
        drawing.diagnostics.append("user_topology_choices_applied")
        diag.append("user_topology_choices_applied")
    elif topology.needs_user_confirmation:
        drawing.diagnostics.append("topology_pending_user_confirmation")
        diag.append("topology_pending_user_confirmation")

    return diag


def apply_user_choices_to_drawing(
    drawing: Any,
    topology: TopologyDecision,
    choices: UserTopologyChoices | None,
) -> list[str]:
    """Compat â€” prÃ©fÃ©rer ``resolve_fabrication_state``."""
    return resolve_fabrication_state(
        drawing, topology, choices, product_type=drawing.product_type or "cutter"
    )
