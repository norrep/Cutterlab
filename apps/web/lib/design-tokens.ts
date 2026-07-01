/**
 * Design tokens Cutterlab V2 — source de vérité pour valeurs partagées en TS.
 * Les variables CSS correspondantes sont dans app/globals.css.
 */
export const tokens = {
  color: {
    background: "#FAFAF8",
    surface: "#FFFFFF",
    foreground: "#1A1A1A",
    muted: "#525252",
    border: "#E8E8E4",
    accentLime: "#C5EF00",
    accentLimeHover: "#B3DC00",
    accentLimeSoft: "rgba(197, 239, 0, 0.14)",
    clay: "#EDE6DC",
    cream: "#F5F0E8",
  },
  spacing: {
    1: "0.5rem",
    2: "1rem",
    3: "1.5rem",
    4: "2rem",
    6: "3rem",
    8: "4rem",
  },
  radius: {
    card: "1rem",
    button: "0.75rem",
    full: "9999px",
  },
  shadow: {
    card: "0 1px 3px rgba(26, 26, 26, 0.04)",
    elevated: "0 4px 12px rgba(26, 26, 26, 0.06)",
  },
  motion: {
    duration: "200ms",
    ease: "ease-out",
  },
  font: {
    sans: "var(--font-geist-sans), system-ui, sans-serif",
  },
} as const;
