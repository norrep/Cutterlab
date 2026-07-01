import Link from "next/link";

interface WorkshopHeaderProps {
  projectName: string;
}

const navItems = [
  { href: "/gallery", label: "Inspiration" },
  { href: "/shop", label: "Boutique" },
  { href: "#aide", label: "Aide", muted: true },
  { href: "#panier", label: "Panier", muted: true },
  { href: "#compte", label: "Compte", muted: true },
] as const;

export function WorkshopHeader({ projectName }: WorkshopHeaderProps) {
  return (
    <header
      data-component="workshop-header"
      className="sticky top-0 z-50 border-b border-border bg-surface/95 backdrop-blur-sm"
    >
      <div className="mx-auto grid h-16 max-w-[1600px] grid-cols-[1fr_auto_1fr] items-center gap-4 px-4 md:px-8">
        <Link
          href="/"
          className="flex shrink-0 items-center gap-2 text-sm font-semibold tracking-tight text-foreground md:text-base"
        >
          <span
            className="flex h-7 w-7 items-center justify-center rounded-md bg-accent-lime text-xs font-bold text-foreground"
            aria-hidden
          >
            CL
          </span>
          <span>
            Cutterlab
            <span className="ml-2 font-normal text-foreground/50">· Atelier</span>
          </span>
        </Link>

        <p
          data-project-name
          className="hidden truncate text-center text-sm font-medium text-foreground sm:block md:text-base"
        >
          {projectName}
        </p>

        <nav
          className="flex items-center justify-end gap-2 overflow-x-auto md:gap-4"
          aria-label="Atelier"
        >
          {navItems.map((item) => (
            <Link
              key={item.label}
              href={item.href}
              className={`shrink-0 rounded-button px-2.5 py-1.5 text-xs transition-colors md:px-3 md:text-sm ${
                "muted" in item && item.muted
                  ? "text-muted/70 hover:text-muted"
                  : "text-muted hover:text-foreground"
              }`}
            >
              {item.label}
            </Link>
          ))}
        </nav>
      </div>

      <p className="truncate border-t border-border/60 px-4 py-2 text-center text-xs font-medium text-foreground/70 sm:hidden">
        {projectName}
      </p>
    </header>
  );
}
