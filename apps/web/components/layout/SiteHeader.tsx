import Link from "next/link";

const navItems = [
  { href: "/workshop", label: "Créer", highlight: true },
  { href: "/gallery", label: "Gallery" },
  { href: "/shop", label: "Boutique" },
  { href: "#compte", label: "Compte", muted: true },
  { href: "#panier", label: "Panier", muted: true },
] as const;

export function SiteHeader() {
  return (
    <header className="sticky top-0 z-50 border-b border-border bg-surface/95 backdrop-blur-sm">
      <div className="mx-auto flex h-16 max-w-7xl items-center justify-between gap-4 px-6 md:px-10">
        <Link
          href="/"
          className="flex shrink-0 items-center gap-2 text-lg font-semibold tracking-tight text-foreground"
        >
          <span
            className="flex h-7 w-7 items-center justify-center rounded-md bg-accent-lime text-xs font-bold text-foreground"
            aria-hidden
          >
            CL
          </span>
          Cutterlab
        </Link>
        <nav
          className="flex items-center gap-3 overflow-x-auto md:gap-6"
          aria-label="Principal"
        >
          {navItems.map((item) => (
            <Link
              key={item.label}
              href={item.href}
              className={`shrink-0 rounded-button px-3 py-1.5 text-sm transition-colors ${
                "highlight" in item && item.highlight
                  ? "bg-accent-lime/15 font-semibold text-foreground hover:bg-accent-lime/25"
                  : "muted" in item && item.muted
                    ? "text-muted/70 hover:text-muted"
                    : "text-muted hover:text-foreground"
              }`}
            >
              {item.label}
            </Link>
          ))}
        </nav>
      </div>
    </header>
  );
}
