import type { ReactNode } from "react";
import { BrandBadge } from "@/components/visuals/BrandBadge";
import { BrandSignature } from "@/components/visuals/BrandSignature";
import { VisualPatternDefs } from "@/components/visuals/VisualPatternDefs";

type GalleryVisualId =
  | "ceramic"
  | "pastry"
  | "polymer"
  | "modeling"
  | "jewelry"
  | "soap";

export type { GalleryVisualId };
export type ToolVisualId = "cutter" | "stamp" | "roller" | "profile" | "rib";
export type ProductVisualId = "1" | "2" | "3" | "4";

function GalleryVisualFrame({ children, tone }: { children: ReactNode; tone: string }) {
  return (
    <div className={`relative h-full w-full min-h-[inherit] overflow-hidden ${tone}`}>
      <VisualPatternDefs />
      <div className="relative flex h-full min-h-[inherit] w-full items-center justify-center p-5">
        {children}
      </div>
    </div>
  );
}

const visuals: Record<GalleryVisualId, ReactNode> = {
  ceramic: (
    <GalleryVisualFrame tone="bg-[#EDE6DC]">
      <svg viewBox="0 0 160 140" className="h-full w-full max-w-[200px]" aria-hidden>
        <rect width="160" height="140" fill="url(#cl-pattern-clay)" opacity="0.5" />
        <ellipse cx="80" cy="118" rx="48" ry="8" fill="#1A1A1A" opacity="0.1" />
        <path
          d="M40 118 Q40 55 80 48 Q120 55 120 118 Z"
          fill="#F5F0E8"
          stroke="#C4BAB0"
          strokeWidth="2"
        />
        <path
          d="M55 118 L55 70 Q80 58 105 70 L105 118"
          fill="none"
          stroke="#1A1A1A"
          strokeWidth="1.5"
          opacity="0.2"
        />
      </svg>
    </GalleryVisualFrame>
  ),
  pastry: (
    <GalleryVisualFrame tone="bg-[#FAF6F0]">
      <svg viewBox="0 0 160 140" className="h-full w-full max-w-[200px]" aria-hidden>
        <circle cx="80" cy="72" r="44" fill="#F5E6D0" stroke="#E8D4BC" strokeWidth="2" />
        <circle cx="80" cy="72" r="28" fill="none" stroke="#C5EF00" strokeWidth="2.5" opacity="0.75" />
        <path d="M56 52 Q80 38 104 52" fill="none" stroke="#1A1A1A" strokeWidth="1.5" opacity="0.35" />
      </svg>
    </GalleryVisualFrame>
  ),
  polymer: (
    <GalleryVisualFrame tone="bg-[#F3EFF8]">
      <svg viewBox="0 0 160 140" className="h-full w-full max-w-[200px]" aria-hidden>
        <rect x="48" y="40" width="64" height="64" rx="12" fill="#E8DFF5" stroke="#C9BBE0" strokeWidth="2" />
        <path d="M60 72 L100 72 M80 52 L80 92" stroke="#C5EF00" strokeWidth="2.5" strokeLinecap="round" />
      </svg>
    </GalleryVisualFrame>
  ),
  modeling: (
    <GalleryVisualFrame tone="bg-[#F0EDE6]">
      <svg viewBox="0 0 160 140" className="h-full w-full max-w-[200px]" aria-hidden>
        <ellipse cx="80" cy="88" rx="40" ry="24" fill="#E8DFD2" stroke="#C4BAB0" strokeWidth="2" />
        <path d="M64 64 Q80 48 96 64 L96 88 L64 88 Z" fill="#F5F0E8" stroke="#C4BAB0" strokeWidth="1.5" />
      </svg>
    </GalleryVisualFrame>
  ),
  jewelry: (
    <GalleryVisualFrame tone="bg-[#F8F8F6]">
      <svg viewBox="0 0 160 140" className="h-full w-full max-w-[200px]" aria-hidden>
        <circle cx="80" cy="58" r="22" fill="none" stroke="#1A1A1A" strokeWidth="2" />
        <path d="M80 80 L80 108 M68 98 L92 98" stroke="#C4BAB0" strokeWidth="2" strokeLinecap="round" />
        <circle cx="80" cy="58" r="6" fill="#C5EF00" opacity="0.8" />
      </svg>
    </GalleryVisualFrame>
  ),
  soap: (
    <GalleryVisualFrame tone="bg-[#F0F5F2]">
      <svg viewBox="0 0 160 140" className="h-full w-full max-w-[200px]" aria-hidden>
        <rect x="44" y="48" width="72" height="48" rx="8" fill="#E8F0EC" stroke="#C5D8CE" strokeWidth="2" />
        <path d="M52 68 Q80 58 108 68" fill="none" stroke="#C5EF00" strokeWidth="2" opacity="0.7" />
      </svg>
    </GalleryVisualFrame>
  ),
};

export function GalleryMockVisual({ id }: { id: GalleryVisualId }) {
  return visuals[id];
}

export function ToolMockVisual({ id }: { id: ToolVisualId }) {
  if (id === "cutter") {
    return (
      <div className="relative h-full w-full min-h-[inherit] bg-gradient-to-br from-[#F5F0E8] to-[#E8DFD2]">
        <VisualPatternDefs />
        <svg viewBox="0 0 240 180" className="h-full w-full" preserveAspectRatio="xMidYMid meet" aria-hidden>
          <ellipse cx="120" cy="158" rx="70" ry="12" fill="#1A1A1A" opacity="0.07" />
          <path
            d="M52 148 L52 58 Q120 28 188 58 L188 148 Z"
            fill="url(#cl-gradient-tool)"
            stroke="#C4BAB0"
            strokeWidth="2"
          />
          <path
            d="M78 148 L78 72 Q120 52 162 72 L162 148 Z"
            fill="#FFFCF7"
            stroke="#D8CFC4"
            strokeWidth="1.5"
          />
        </svg>
        <div className="absolute bottom-4 right-4 flex flex-col items-end gap-1.5">
          <BrandBadge />
          <BrandSignature />
        </div>
      </div>
    );
  }

  if (id === "stamp") {
    return (
      <div className="relative h-full w-full min-h-[inherit] bg-gradient-to-br from-[#FAF6F0] to-[#EDE6DC]">
        <svg viewBox="0 0 240 180" className="h-full w-full" aria-hidden>
          <rect x="88" y="36" width="64" height="88" rx="8" fill="#F5F0E8" stroke="#C4BAB0" strokeWidth="2" />
          <rect x="96" y="124" width="48" height="24" rx="4" fill="#E8DFD2" stroke="#C4BAB0" strokeWidth="1.5" />
          <circle cx="120" cy="72" r="22" fill="none" stroke="#C5EF00" strokeWidth="3" />
          <path d="M108 72 Q120 58 132 72" fill="none" stroke="#1A1A1A" strokeWidth="1.5" opacity="0.3" />
        </svg>
        <div className="absolute bottom-4 right-4 flex flex-col items-end gap-1.5">
          <BrandBadge />
          <BrandSignature />
        </div>
      </div>
    );
  }

  return (
    <div className="relative h-full w-full min-h-[inherit] overflow-hidden border border-dashed border-border/70 bg-[#EEEBE6]">
      <div
        className="absolute inset-0 opacity-[0.35]"
        aria-hidden
        style={{
          backgroundImage:
            "repeating-linear-gradient(-45deg, transparent, transparent 8px, rgba(26,26,26,0.03) 8px, rgba(26,26,26,0.03) 9px)",
        }}
      />
      <svg
        viewBox="0 0 240 180"
        className="relative h-full w-full opacity-30"
        aria-hidden
      >
        <path
          d="M60 120 Q120 40 180 120"
          fill="none"
          stroke="#9A948C"
          strokeWidth="2.5"
          strokeDasharray="10 8"
        />
      </svg>
    </div>
  );
}

export function ProductMockVisual({ id }: { id: ProductVisualId }) {
  const configs: Record<ProductVisualId, { bg: string; label: string }> = {
    "1": { bg: "from-[#EDE6DC] to-[#E0D5C8]", label: "Floral" },
    "2": { bg: "from-[#F5F0E8] to-[#E8DFD2]", label: "Signature" },
    "3": { bg: "from-[#FAF6F0] to-[#F0E4D4]", label: "Geo" },
    "4": { bg: "from-[#F0EDE6] to-[#E5DDD0]", label: "Feuille" },
  };

  const cfg = configs[id];

  return (
    <div className={`relative h-full w-full min-h-[inherit] bg-gradient-to-br ${cfg.bg}`}>
      <VisualPatternDefs />
      <svg viewBox="0 0 200 160" className="absolute inset-0 h-full w-full p-6" aria-hidden>
        <rect width="200" height="160" fill="url(#cl-pattern-cream)" opacity="0.4" />
        {id === "1" && (
          <g transform="translate(100 80)">
            {[0, 72, 144, 216, 288].map((rot) => (
              <ellipse
                key={rot}
                cx="0"
                cy="-28"
                rx="12"
                ry="18"
                fill="#F5F0E8"
                stroke="#C4BAB0"
                strokeWidth="1"
                transform={`rotate(${rot})`}
              />
            ))}
          </g>
        )}
        {id === "2" && (
          <rect x="60" y="48" width="80" height="64" rx="6" fill="#FFFCF7" stroke="#C4BAB0" strokeWidth="2" />
        )}
        {id === "3" && (
          <polygon
            points="100,40 140,120 60,120"
            fill="#FFFCF7"
            stroke="#C5EF00"
            strokeWidth="2"
          />
        )}
        {id === "4" && (
          <path
            d="M70 110 Q100 35 130 110 Q115 95 100 110 Q85 95 70 110"
            fill="#FFFCF7"
            stroke="#1A1A1A"
            strokeWidth="1.5"
            opacity="0.7"
          />
        )}
      </svg>
      <div className="absolute bottom-3 left-3 flex flex-col gap-1">
        <div className="rounded-full bg-surface/95 px-2.5 py-1 text-[10px] font-semibold uppercase tracking-wider text-foreground/70 backdrop-blur-sm">
          {cfg.label}
        </div>
        {id === "1" ? <BrandSignature className="pl-1" /> : null}
      </div>
    </div>
  );
}
