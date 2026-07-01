import Link from "next/link";
import type { ButtonHTMLAttributes, ReactNode } from "react";
import { cn } from "@/lib/cn";
import { ds } from "@/lib/ds";

const base = cn(
  "inline-flex items-center justify-center gap-2 rounded-button text-sm font-semibold",
  ds.transition,
  ds.focusRing,
);

type ButtonProps = ButtonHTMLAttributes<HTMLButtonElement> & {
  fullWidth?: boolean;
  "data-component"?: string;
};

export function PrimaryButton({
  children,
  className = "",
  fullWidth = false,
  "data-component": dataComponent,
  ...props
}: ButtonProps) {
  return (
    <button
      type="button"
      data-component={dataComponent ?? "primary-button"}
      className={cn(
        base,
        "bg-foreground px-6 py-4 text-surface shadow-elevated hover:bg-foreground/90",
        fullWidth && "w-full",
        className,
      )}
      {...props}
    >
      {children}
    </button>
  );
}

export function SecondaryButton({
  children,
  className = "",
  fullWidth = false,
  "data-component": dataComponent,
  ...props
}: ButtonProps) {
  return (
    <button
      type="button"
      data-component={dataComponent ?? "secondary-button"}
      className={cn(
        base,
        "border border-border bg-surface px-4 py-2.5 font-medium text-foreground hover:border-accent-lime/35 hover:bg-background",
        fullWidth && "w-full",
        className,
      )}
      {...props}
    >
      {children}
    </button>
  );
}

export function GhostButton({
  children,
  className = "",
  fullWidth = false,
  "data-component": dataComponent,
  ...props
}: ButtonProps) {
  return (
    <button
      type="button"
      data-component={dataComponent ?? "ghost-button"}
      className={cn(
        base,
        "px-2 py-2 font-medium text-foreground/60 hover:bg-background/60 hover:text-foreground",
        fullWidth && "w-full",
        className,
      )}
      {...props}
    >
      {children}
    </button>
  );
}

interface IconButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  children: ReactNode;
  className?: string;
  "data-component"?: string;
}

export function IconButton({
  children,
  className = "",
  "data-component": dataComponent,
  ...props
}: IconButtonProps) {
  return (
    <button
      type="button"
      data-component={dataComponent ?? "icon-button"}
      className={cn(
        "inline-flex items-center justify-center rounded-full p-2",
        ds.transition,
        ds.focusRing,
        "text-foreground hover:bg-background/80",
        className,
      )}
      {...props}
    >
      {children}
    </button>
  );
}

interface SecondaryLinkProps {
  href: string;
  children: ReactNode;
  className?: string;
}

export function SecondaryLink({ href, children, className = "" }: SecondaryLinkProps) {
  return (
    <Link
      href={href}
      data-component="secondary-link"
      className={cn(
        base,
        "border border-border bg-surface/80 px-4 py-2.5 font-medium text-foreground hover:border-accent-lime/35 hover:bg-surface",
        className,
      )}
    >
      {children}
    </Link>
  );
}
