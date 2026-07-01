/** Shared SVG pattern defs — ceramic, paper, clay textures. */

export function VisualPatternDefs() {
  return (
    <svg aria-hidden className="absolute h-0 w-0 overflow-hidden">
      <defs>
        <pattern
          id="cl-pattern-paper"
          width="24"
          height="24"
          patternUnits="userSpaceOnUse"
        >
          <rect width="24" height="24" fill="#FAFAF8" />
          <circle cx="4" cy="6" r="0.6" fill="#1A1A1A" opacity="0.04" />
          <circle cx="18" cy="14" r="0.5" fill="#1A1A1A" opacity="0.03" />
          <circle cx="11" cy="20" r="0.4" fill="#1A1A1A" opacity="0.035" />
        </pattern>
        <pattern
          id="cl-pattern-clay"
          width="32"
          height="32"
          patternUnits="userSpaceOnUse"
        >
          <rect width="32" height="32" fill="#EDE6DC" />
          <path
            d="M0 16 Q8 12 16 16 T32 16"
            stroke="#1A1A1A"
            strokeWidth="0.5"
            opacity="0.06"
            fill="none"
          />
          <path
            d="M0 24 Q10 20 20 24 T40 24"
            stroke="#1A1A1A"
            strokeWidth="0.4"
            opacity="0.05"
            fill="none"
          />
        </pattern>
        <pattern
          id="cl-pattern-cream"
          width="20"
          height="20"
          patternUnits="userSpaceOnUse"
        >
          <rect width="20" height="20" fill="#F5F0E8" />
          <line
            x1="0"
            y1="10"
            x2="20"
            y2="10"
            stroke="#1A1A1A"
            strokeWidth="0.3"
            opacity="0.04"
          />
        </pattern>
        <linearGradient id="cl-gradient-clay" x1="0%" y1="0%" x2="100%" y2="100%">
          <stop offset="0%" stopColor="#F5F0E8" />
          <stop offset="100%" stopColor="#E8DFD2" />
        </linearGradient>
        <linearGradient id="cl-gradient-tool" x1="0%" y1="0%" x2="0%" y2="100%">
          <stop offset="0%" stopColor="#FFFCF7" />
          <stop offset="100%" stopColor="#EDE8E0" />
        </linearGradient>
      </defs>
    </svg>
  );
}
