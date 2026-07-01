export type ToolChoiceId = "cutter" | "stamp";

export interface ToolChoice {
  id: ToolChoiceId | string;
  label: string;
  available: boolean;
}

export const HERO_TOOL_CHOICES: ToolChoice[] = [
  { id: "cutter", label: "Emporte-pièce", available: true },
  { id: "stamp", label: "Tampon", available: true },
  { id: "roller", label: "Rouleau à empreinte", available: false },
  { id: "profile", label: "Profil de tournage", available: false },
  { id: "rib", label: "Rib", available: false },
];

/** Gallery mosaic: hero left (3×2) + stack right (3×1 ×2) + balanced footer row (2×1 ×3) */
export const GALLERY_TEASER_ITEMS = [
  {
    id: "ceramic",
    label: "Céramique",
    subtitle: "Bols, plaques et motifs d'atelier",
    colSpan: 3,
    rowSpan: 2,
    mediaMinHeight: "min-h-[200px] md:min-h-0 md:h-full",
  },
  {
    id: "pastry",
    label: "Pâtisserie",
    subtitle: "Empreintes et décors sucrés",
    colSpan: 3,
    rowSpan: 1,
    mediaMinHeight: "min-h-[160px] md:min-h-[11rem]",
  },
  {
    id: "polymer",
    label: "Pâte polymère",
    subtitle: "Motifs fins et répétables",
    colSpan: 3,
    rowSpan: 1,
    mediaMinHeight: "min-h-[160px] md:min-h-[11rem]",
  },
  {
    id: "modeling",
    label: "Pâte à modeler",
    subtitle: "Formes douces et organiques",
    colSpan: 2,
    rowSpan: 1,
    mediaMinHeight: "min-h-[150px] md:min-h-[10.5rem]",
  },
  {
    id: "jewelry",
    label: "Bijouterie",
    subtitle: "Petites empreintes précises",
    colSpan: 2,
    rowSpan: 1,
    mediaMinHeight: "min-h-[150px] md:min-h-[10.5rem]",
  },
  {
    id: "soap",
    label: "Savonnerie",
    subtitle: "Motifs et reliefs délicats",
    colSpan: 2,
    rowSpan: 1,
    mediaMinHeight: "min-h-[150px] md:min-h-[10.5rem]",
  },
] as const;

/** Tools mosaic: hero cutter (3×2) + stamp (3×1) + bientôt row (2×1 ×3) */
export const TOOL_CARDS = [
  {
    id: "cutter",
    label: "Emporte-pièce",
    description: "Découpez une forme dans votre plaque de terre.",
    available: true,
    colSpan: 3,
    rowSpan: 2,
    mediaMinHeight: "min-h-[200px] md:min-h-0 md:h-full",
  },
  {
    id: "stamp",
    label: "Tampon",
    description: "Imprimez un motif en relief dans la matière.",
    available: true,
    colSpan: 3,
    rowSpan: 2,
    mediaMinHeight: "min-h-[200px] md:min-h-0 md:h-full",
  },
  {
    id: "roller",
    label: "Rouleau à empreinte",
    description: "Répétez un motif sur une grande surface.",
    available: false,
    colSpan: 2,
    rowSpan: 1,
    mediaMinHeight: "min-h-[140px] md:min-h-[10.5rem]",
  },
  {
    id: "profile",
    label: "Profil de tournage",
    description: "Formez vos pièces au tour avec un profil sur mesure.",
    available: false,
    colSpan: 2,
    rowSpan: 1,
    mediaMinHeight: "min-h-[140px] md:min-h-[10.5rem]",
  },
  {
    id: "rib",
    label: "Rib",
    description: "Concevez un rib adapté à vos pièces tournées.",
    available: false,
    colSpan: 2,
    rowSpan: 1,
    mediaMinHeight: "min-h-[140px] md:min-h-[10.5rem]",
  },
] as const;

/** Shop mosaic: hero product (3×2) + 2 stacked (3×1) + wide banner (6×1) */
export const SHOP_PREVIEW_PRODUCTS = [
  {
    id: "1",
    name: "Kit emporte-pièce floral",
    category: "Céramique",
    colSpan: 3,
    rowSpan: 2,
    mediaMinHeight: "min-h-[200px] md:min-h-0 md:h-full",
  },
  {
    id: "2",
    name: "Tampon signature",
    category: "Atelier",
    colSpan: 3,
    rowSpan: 1,
    mediaMinHeight: "min-h-[160px] md:min-h-[11rem]",
  },
  {
    id: "3",
    name: "Emporte-pièce géométrique",
    category: "Pâtisserie",
    colSpan: 3,
    rowSpan: 1,
    mediaMinHeight: "min-h-[160px] md:min-h-[11rem]",
  },
  {
    id: "4",
    name: "Motif feuille",
    category: "Modelage",
    colSpan: 6,
    rowSpan: 1,
    mediaMinHeight: "min-h-[140px] md:min-h-[9.5rem]",
  },
] as const;
