import type { ToolChoiceId } from "@/features/home/mock-data";

/** Statut catalogue — extensible sans refonte du composant. */
export type WorkshopToolStatus = "available" | "coming-soon" | "beta" | "experimental";

export interface WorkshopToolCategory {
  id: string;
  label: string;
}

export interface WorkshopToolDefinition {
  id: ToolChoiceId | string;
  label: string;
  description: string;
  icon: string;
  categoryId: string;
  status: WorkshopToolStatus;
}

export interface WorkshopCatalogGroup {
  category: WorkshopToolCategory;
  tools: WorkshopToolDefinition[];
}

export const WORKSHOP_TOOL_STATUS_LABELS: Record<
  Exclude<WorkshopToolStatus, "available">,
  string
> = {
  "coming-soon": "Bientôt",
  beta: "Beta",
  experimental: "Expérimental",
};

export const WORKSHOP_TOOL_CATEGORIES: WorkshopToolCategory[] = [
  { id: "cutting", label: "Découpe" },
  { id: "texture", label: "Texture & Relief" },
  { id: "ceramic", label: "Céramique" },
];

export const WORKSHOP_TOOL_DEFINITIONS: WorkshopToolDefinition[] = [
  {
    id: "cutter",
    label: "Emporte-pièce",
    description: "Découper des formes dans votre matière.",
    icon: "✂️",
    categoryId: "cutting",
    status: "available",
  },
  {
    id: "stamp",
    label: "Tampon",
    description: "Marquer ou estamper un relief sur la pâte.",
    icon: "🔖",
    categoryId: "cutting",
    status: "available",
  },
  {
    id: "roller",
    label: "Texture Roller",
    description: "Rouleau à motifs pour textures continues.",
    icon: "🌀",
    categoryId: "texture",
    status: "coming-soon",
  },
  {
    id: "rib",
    label: "Rib",
    description: "Rainures et reliefs pour pâtes et argiles.",
    icon: "〰️",
    categoryId: "texture",
    status: "coming-soon",
  },
  {
    id: "mug-cutter",
    label: "Mug Cutter",
    description: "Découpe précise pour céramique et porcelaine.",
    icon: "☕",
    categoryId: "ceramic",
    status: "coming-soon",
  },
  {
    id: "extruder",
    label: "Extrudeur",
    description: "Profils continus pour pièces en argile.",
    icon: "🧱",
    categoryId: "ceramic",
    status: "coming-soon",
  },
];

export function isWorkshopToolSelectable(status: WorkshopToolStatus): boolean {
  return status === "available";
}

export function workshopCatalogGroups(): WorkshopCatalogGroup[] {
  return WORKSHOP_TOOL_CATEGORIES.map((category) => ({
    category,
    tools: WORKSHOP_TOOL_DEFINITIONS.filter((tool) => tool.categoryId === category.id),
  })).filter((group) => group.tools.length > 0);
}

export function countAvailableWorkshopTools(): number {
  return WORKSHOP_TOOL_DEFINITIONS.filter((tool) => tool.status === "available").length;
}

/** Outils affichés dans le Workshop — disponibles uniquement. */
export function availableWorkshopTools(): WorkshopToolDefinition[] {
  return WORKSHOP_TOOL_DEFINITIONS.filter((tool) => isWorkshopToolSelectable(tool.status));
}

export function hasUpcomingWorkshopTools(): boolean {
  return WORKSHOP_TOOL_DEFINITIONS.some((tool) => !isWorkshopToolSelectable(tool.status));
}
