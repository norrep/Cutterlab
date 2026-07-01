/**
 * Design System Cutterlab — classes Tailwind partagées.
 * Les tokens CSS correspondants sont dans app/globals.css.
 */
export const ds = {
  transition: "transition-all duration-200 ease-out",
  focusRing:
    "focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent-lime",
  card: {
    base: "rounded-card border border-border bg-surface shadow-card",
    inset: "rounded-card border border-border bg-background",
    padding: "p-5 md:p-6",
    paddingLg: "p-6 md:p-8",
    interactive: "hover:border-accent-lime/30 hover:shadow-elevated",
  },
  text: {
    sectionTitle:
      "text-2xl font-semibold leading-snug tracking-tight text-foreground md:text-3xl md:leading-snug",
    cardTitle: "text-base font-semibold leading-snug text-foreground",
    panelTitle: "text-2xl font-semibold tracking-tight text-foreground",
    label: "text-sm font-semibold text-foreground",
    body: "text-sm leading-relaxed text-foreground/55",
    caption: "text-xs leading-relaxed text-foreground/50",
    overline: "text-xs font-medium uppercase tracking-wider text-foreground/45",
  },
  spacing: {
    section: "py-16 md:py-24",
    sectionSpacious: "py-24 md:py-32",
    stackSm: "space-y-4",
    stackMd: "space-y-6",
    stackLg: "space-y-8",
    stackXl: "space-y-10",
    gapGrid: "gap-6 md:gap-8",
  },
  container: "mx-auto w-full max-w-7xl px-6 md:px-10",
  containerWide: "mx-auto w-full max-w-[1600px] px-4 md:px-8",
  header: "sticky top-0 z-50 border-b border-border bg-surface/95 backdrop-blur-sm",
  headerInner: "mx-auto flex h-16 max-w-7xl items-center gap-4 px-6 md:px-10",
} as const;
