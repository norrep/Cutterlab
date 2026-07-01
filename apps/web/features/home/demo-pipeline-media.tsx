import { BrandBadge } from "@/components/visuals/BrandBadge";
import { BrandSignature } from "@/components/visuals/BrandSignature";
import { VisualPatternDefs } from "@/components/visuals/VisualPatternDefs";

function MockVisualFrame({
  children,
  pattern = "paper",
}: {
  children: React.ReactNode;
  pattern?: "paper" | "clay" | "cream";
}) {
  const fill =
    pattern === "clay"
      ? "url(#cl-pattern-clay)"
      : pattern === "cream"
        ? "url(#cl-pattern-cream)"
        : "url(#cl-pattern-paper)";

  return (
    <div className="relative h-full w-full min-h-[inherit] overflow-hidden">
      <VisualPatternDefs />
      <svg
        className="absolute inset-0 h-full w-full"
        preserveAspectRatio="xMidYMid slice"
        aria-hidden
      >
        <rect width="100%" height="100%" fill={fill} />
      </svg>
      <div className="relative flex h-full min-h-[inherit] w-full items-center justify-center p-4">
        {children}
      </div>
    </div>
  );
}

export function MockDrawingVisual() {
  return (
    <MockVisualFrame pattern="paper">
      <svg viewBox="0 0 200 160" className="h-full max-h-36 w-full max-w-[220px]" aria-hidden>
        <rect x="12" y="12" width="176" height="136" rx="6" fill="#FFF" stroke="#E8E8E4" />
        <path
          d="M48 108 Q100 42 152 108"
          fill="none"
          stroke="#1A1A1A"
          strokeWidth="3"
          strokeLinecap="round"
        />
        <path
          d="M72 88 Q100 68 128 88"
          fill="none"
          stroke="#1A1A1A"
          strokeWidth="2"
          opacity="0.35"
          strokeLinecap="round"
        />
        <circle cx="68" cy="72" r="6" fill="#1A1A1A" />
        <path
          d="M40 120 L160 120"
          stroke="#E8E8E4"
          strokeWidth="1"
          strokeDasharray="4 4"
        />
      </svg>
    </MockVisualFrame>
  );
}

export function MockContourVisual() {
  return (
    <MockVisualFrame pattern="paper">
      <svg viewBox="0 0 200 160" className="h-full max-h-36 w-full max-w-[220px]" aria-hidden>
        <rect x="12" y="12" width="176" height="136" rx="6" fill="#FFF" stroke="#E8E8E4" />
        <path
          d="M52 104 Q100 38 148 104 Z"
          fill="rgba(197,239,0,0.12)"
          stroke="#C5EF00"
          strokeWidth="3"
          strokeLinejoin="round"
        />
        <circle cx="100" cy="72" r="4" fill="#C5EF00" />
      </svg>
    </MockVisualFrame>
  );
}

export function MockTool3dVisual() {
  return (
    <div className="relative h-full w-full min-h-[inherit]">
      <MockVisualFrame pattern="cream">
        <svg viewBox="0 0 200 160" className="h-full max-h-40 w-full max-w-[240px]" aria-hidden>
          <defs>
            <linearGradient id="tool-body-step" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#FFFCF7" />
              <stop offset="100%" stopColor="#DDD5C8" />
            </linearGradient>
          </defs>
          <ellipse cx="100" cy="128" rx="52" ry="10" fill="#1A1A1A" opacity="0.08" />
          <path
            d="M58 118 L58 52 Q100 28 142 52 L142 118 Z"
            fill="url(#tool-body-step)"
            stroke="#C4BAB0"
            strokeWidth="1.5"
          />
          <path
            d="M72 118 L72 58 Q100 42 128 58 L128 118 Z"
            fill="#F5F0E8"
            stroke="#D8CFC4"
            strokeWidth="1"
          />
          <ellipse cx="100" cy="52" rx="30" ry="8" fill="#EDE8E0" stroke="#C4BAB0" strokeWidth="1" />
        </svg>
      </MockVisualFrame>
      <div className="pointer-events-none absolute bottom-3 right-3 flex flex-col items-end gap-1">
        <BrandBadge size="sm" />
        <BrandSignature />
      </div>
    </div>
  );
}

export const DEMO_PIPELINE_STEPS = [
  {
    id: "drawing",
    label: "Dessin",
    mediaKind: "drawing" as const,
    media: <MockDrawingVisual />,
  },
  {
    id: "contour",
    label: "Contour détecté",
    mediaKind: "contour" as const,
    media: <MockContourVisual />,
  },
  {
    id: "tool",
    label: "Outil 3D",
    mediaKind: "preview3d" as const,
    media: <MockTool3dVisual />,
  },
];
