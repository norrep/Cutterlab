"use client";

import { CollapsibleSection } from "@/components/ui/CollapsibleSection";
import { RangeField, ToggleField } from "@/components/ui/RangeField";
import type { ToolChoiceId } from "@/features/home/mock-data";
import { WorkshopSection } from "@/features/workshop/WorkshopSection";
import {
  WORKSHOP_DEPTH,
  WORKSHOP_SIZE,
  type WorkshopAdvancedSettings,
} from "@/features/workshop/workshop-types";

interface ToolParamsSectionProps {
  toolType: ToolChoiceId;
  sizeCm: number;
  depthMm: number;
  solidity: number;
  detailLevel: number;
  brandMark: boolean;
  advanced: WorkshopAdvancedSettings;
  disabled?: boolean;
  onSizeChange: (value: number) => void;
  onDepthChange: (value: number) => void;
  onSolidityChange: (value: number) => void;
  onDetailChange: (value: number) => void;
  onBrandMarkChange: (value: boolean) => void;
  onAdvancedChange: (patch: Partial<WorkshopAdvancedSettings>) => void;
}

export function ToolParamsSection({
  toolType,
  sizeCm,
  depthMm,
  solidity,
  detailLevel,
  brandMark,
  advanced,
  disabled = false,
  onSizeChange,
  onDepthChange,
  onSolidityChange,
  onDetailChange,
  onBrandMarkChange,
  onAdvancedChange,
}: ToolParamsSectionProps) {
  const depthConfig = WORKSHOP_DEPTH[toolType];

  return (
    <WorkshopSection
      step={3}
      title="Réglages essentiels"
      description="Quelques choix simples — nous nous chargeons de la partie technique."
    >
      <fieldset disabled={disabled} className="space-y-6 disabled:opacity-50">
        <RangeField
          id="tool-size"
          label="Taille de l’outil"
          hint="Largeur maximale une fois fabriqué — pensez à la taille de vos pièces."
          value={sizeCm}
          min={WORKSHOP_SIZE.min}
          max={WORKSHOP_SIZE.max}
          step={0.5}
          unit="cm"
          onChange={onSizeChange}
        />

        <RangeField
          id="tool-depth"
          label={depthConfig.label}
          hint={
            toolType === "cutter"
              ? "Hauteur des parois de coupe — plus haut pour des plaques épaisses."
              : "Profondeur de l’empreinte dans la matière."
          }
          value={depthMm}
          min={depthConfig.min}
          max={depthConfig.max}
          unit={depthConfig.unit}
          onChange={onDepthChange}
        />

        <RangeField
          id="tool-solidity"
          label="Solidité"
          hint="Plus solide = parois plus épaisses, idéal pour un usage régulier en atelier."
          value={solidity}
          min={30}
          max={100}
          unit="%"
          onChange={onSolidityChange}
        />

        <RangeField
          id="tool-detail"
          label="Détail du dessin"
          hint="Préserve les traits fins ou privilégie des formes plus robustes."
          value={detailLevel}
          min={20}
          max={100}
          unit="%"
          onChange={onDetailChange}
        />

        <ToggleField
          id="brand-mark"
          label="Marquage Cutterlab"
          hint="Petit logo discret au dos de l’outil — optionnel."
          checked={brandMark}
          onChange={onBrandMarkChange}
        />
      </fieldset>

      <CollapsibleSection
        title="Réglages avancés"
        summary="Réservés aux cas particuliers — laissez les valeurs par défaut dans la plupart des cas."
      >
        <RangeField
          id="edge-offset"
          label="Marge autour du contour"
          hint="Écart entre le trait du dessin et le bord de coupe."
          value={advanced.edgeOffsetMm}
          min={0}
          max={3}
          step={0.5}
          unit="mm"
          onChange={(value) => onAdvancedChange({ edgeOffsetMm: value })}
        />
        <ToggleField
          id="smooth-corners"
          label="Adoucir les angles"
          hint="Arrondit légèrement les coins pour faciliter le démoulage."
          checked={advanced.smoothCorners}
          onChange={(value) => onAdvancedChange({ smoothCorners: value })}
        />
      </CollapsibleSection>
    </WorkshopSection>
  );
}
