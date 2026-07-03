"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import { MarketingContainer } from "@/components/layout/MarketingContainer";
import { WorkspaceContainer } from "@/components/layout/WorkspaceContainer";
import { cn } from "@/lib/cn";
import { ds } from "@/lib/ds";
import { useWorkshopDraft } from "@/features/workshop/useWorkshopDraft";

const navItems = [
  { href: "/workshop", label: "Créer", match: "/workshop" },
  { href: "/gallery", label: "Gallery" },
  { href: "/shop", label: "Boutique" },
  { href: "#compte", label: "Compte", muted: true },
  { href: "#panier", label: "Panier", muted: true },
] as const;

function ProjectNameEditor({ className = "" }: { className?: string }) {
  const { draft, hydrated, updateDraft } = useWorkshopDraft();
  const [editing, setEditing] = useState(false);
  const [value, setValue] = useState("");
  const inputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    if (editing) inputRef.current?.select();
  }, [editing]);

  function startEditing() {
    setValue(draft.projectName);
    setEditing(true);
  }

  function commit() {
    const trimmed = value.trim();
    if (trimmed) updateDraft({ projectName: trimmed });
    else setValue(draft.projectName);
    setEditing(false);
  }

  function cancel() {
    setValue(draft.projectName);
    setEditing(false);
  }

  if (!hydrated) {
    return (
      <span
        data-project-name
        className={cn("truncate text-sm font-medium text-foreground", className)}
      >
        {draft.projectName}
      </span>
    );
  }

  if (editing) {
    return (
      <input
        ref={inputRef}
        type="text"
        value={value}
        data-project-name-input
        aria-label="Nom du projet"
        onChange={(event) => setValue(event.target.value)}
        onKeyDown={(event) => {
          if (event.key === "Enter") {
            event.preventDefault();
            commit();
          }
          if (event.key === "Escape") {
            event.preventDefault();
            cancel();
          }
        }}
        onBlur={commit}
        className={cn(
          "max-w-full truncate rounded-button border border-border bg-background px-3 py-1.5 text-center text-sm font-medium text-foreground outline-none focus-visible:border-accent-lime/50 focus-visible:ring-2 focus-visible:ring-accent-lime/20",
          className,
        )}
      />
    );
  }

  return (
    <button
      type="button"
      data-project-name
      onClick={startEditing}
      className={cn(
        "group inline-flex max-w-full items-center gap-1.5 truncate text-sm font-medium text-foreground",
        ds.transition,
        "hover:text-foreground/80",
        className,
      )}
    >
      <span className="truncate">{draft.projectName}</span>
      <span
        className="shrink-0 text-foreground/35 transition-colors group-hover:text-foreground/55"
        aria-hidden
      >
        ✎
      </span>
    </button>
  );
}

export function AppHeader() {
  const pathname = usePathname();
  const isWorkshop = pathname.startsWith("/workshop");
  const HeaderContainer = isWorkshop ? WorkspaceContainer : MarketingContainer;

  return (
    <header data-component="app-header" className={ds.header}>
      <HeaderContainer
        className={cn(
          "flex h-16 items-center gap-4",
          isWorkshop && "grid grid-cols-[1fr_auto_1fr] justify-normal",
        )}
      >
        <Link href="/" className="flex shrink-0 items-baseline gap-1.5 tracking-tight">
          <span className="text-lg font-semibold text-foreground">Cutterlab</span>
          {isWorkshop ? (
            <span className="text-sm font-normal text-muted md:text-base">/ Atelier</span>
          ) : null}
        </Link>

        {isWorkshop ? (
          <div className="hidden min-w-0 justify-center sm:flex">
            <ProjectNameEditor className="max-w-[240px] md:max-w-[320px]" />
          </div>
        ) : null}

        <nav
          className={cn(
            "flex items-center gap-3 overflow-x-auto md:gap-6",
            isWorkshop && "justify-end",
          )}
          aria-label="Principal"
        >
          {navItems.map((item) => {
            const isActive = "match" in item && pathname.startsWith(item.match);
            const className = cn(
              "shrink-0 rounded-button px-3 py-1.5 text-sm",
              ds.transition,
              isActive
                ? "bg-accent-lime/12 font-semibold text-foreground hover:bg-accent-lime/18"
                : "muted" in item && item.muted
                  ? "text-muted/70 hover:text-muted"
                  : "text-muted hover:text-foreground",
            );

            if (item.href.startsWith("#")) {
              return (
                <a key={item.label} href={item.href} className={className}>
                  {item.label}
                </a>
              );
            }

            return (
              <Link key={item.label} href={item.href} className={className}>
                {item.label}
              </Link>
            );
          })}
        </nav>
      </HeaderContainer>

      {isWorkshop ? (
        <WorkspaceContainer className="flex justify-center border-t border-border/60 py-2 sm:hidden">
          <ProjectNameEditor className="max-w-full" />
        </WorkspaceContainer>
      ) : null}
    </header>
  );
}
