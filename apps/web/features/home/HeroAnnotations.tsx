/**
 * Décorations visuelles Home Hero — exception expressive, hors Atelier.
 */
export function HeroAnnotations() {
  return (
    <div
      data-component="hero-annotations"
      className="pointer-events-none absolute inset-0 overflow-hidden"
      aria-hidden
    >
      <svg
        viewBox="0 0 1200 800"
        className="absolute -right-8 top-24 hidden h-auto w-[min(42vw,520px)] opacity-[0.55] lg:block"
        preserveAspectRatio="xMaxYMin meet"
      >
        <path
          d="M720 120 Q860 80 980 180"
          fill="none"
          stroke="#C5EF00"
          strokeWidth="2"
          strokeDasharray="6 8"
          opacity="0.7"
        />
        <path
          d="M980 180 L968 172 M980 180 L974 192"
          fill="none"
          stroke="#1A1A1A"
          strokeWidth="1.5"
          opacity="0.25"
        />
      </svg>

      <p
        className="absolute right-[8%] top-[18%] hidden max-w-[140px] rotate-[6deg] text-base leading-snug text-foreground/45 lg:block"
        style={{ fontFamily: "'Segoe Print', 'Bradley Hand', 'Comic Sans MS', cursive" }}
      >
        votre croquis
        <br />
        devient outil ✨
      </p>

      <p
        className="absolute left-[4%] top-[32%] hidden max-w-[120px] -rotate-[8deg] text-sm text-foreground/40 md:block"
        style={{ fontFamily: "'Segoe Print', 'Bradley Hand', 'Comic Sans MS', cursive" }}
      >
        tracez · scannez · créez
      </p>

      <svg
        viewBox="0 0 200 120"
        className="absolute bottom-[18%] left-[6%] hidden h-16 w-28 opacity-40 md:block"
      >
        <path
          d="M20 90 Q60 30 120 70 Q150 90 180 50"
          fill="none"
          stroke="#1A1A1A"
          strokeWidth="1.5"
          strokeLinecap="round"
          opacity="0.35"
        />
        <ellipse cx="55" cy="58" rx="22" ry="16" fill="none" stroke="#C5EF00" strokeWidth="1.5" opacity="0.5" />
      </svg>
    </div>
  );
}
